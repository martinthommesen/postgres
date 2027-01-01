#!/usr/bin/env python3
"""Wire-protocol parity tests for C and Blood postgresd."""

import hashlib
import os
from pathlib import Path
import socket
import struct
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_copy_transactions as harness
from test_extended_recovery import ExtendedConn, read_events

BINARY_SIGNATURE = b"PGCOPY\n\xff\r\n\x00"
BINARY_HEADER = BINARY_SIGNATURE + struct.pack("!ii", 0, 0)


def read_raw(conn, until_ready=True, count=None):
    events = []
    while True:
        if count is not None and len(events) >= count:
            break
        tag, payload = conn._frame()
        events.append((tag, payload))
        if tag == b"Z" and (until_ready or count is None):
            break
    return events


def error_fields(payload):
    return harness.parse_error(payload)


def startup_frames(port, payload, timeout=5):
    sock = socket.create_connection(("127.0.0.1", port), timeout)
    sock.settimeout(timeout)
    try:
        sock.sendall(struct.pack("!I", len(payload) + 4) + payload)
        frames = []
        buf = bytearray()
        closed = False
        while True:
            while len(buf) < 5:
                try:
                    chunk = sock.recv(65536)
                except socket.timeout:
                    return frames, buf, False, "timeout"
                if not chunk:
                    closed = True
                    break
                buf.extend(chunk)
            if closed:
                return frames, buf, True, None
            tag = bytes(buf[:1])
            length = struct.unpack("!I", buf[1:5])[0]
            while len(buf) < 1 + length:
                chunk = sock.recv(65536)
                if not chunk:
                    closed = True
                    break
                buf.extend(chunk)
            if closed:
                return frames, buf, True, None
            body = bytes(buf[5:1 + length])
            del buf[:1 + length]
            frames.append((tag, body))
            if tag == b"Z":
                return frames, buf, False, None
    finally:
        sock.close()


def startup_payload(version=196608, params=None):
    if params is None:
        params = b"user\x00postgres\x00database\x00postgres\x00"
    return struct.pack("!I", version) + params + b"\x00"


@unittest.skipUnless(
    harness.env_bins("BLOOD_DIFF_INITDB", "BLOOD_DIFF_PG_CTL")
    or os.environ.get("BLOOD_DIFF_BLOOD_BIN"),
    "set BLOOD_DIFF_INITDB/PG_CTL and/or BLOOD_DIFF_BLOOD_BIN to run wire parity tests",
)
class WireParityIntegrationTests(unittest.TestCase):
    def run_for_each_server(self, setup_sql, check):
        for name, server in harness.available_servers():
            with self.subTest(server=name), server() as port:
                conn = ExtendedConn(port)
                try:
                    for sql in setup_sql:
                        res = conn.query(sql)
                        self.assertEqual(res.errors, [], res.errors)
                    check(conn, port)
                finally:
                    conn.close()

    def test_extended_copy_out_and_in_text(self):
        def check(conn, port):
            conn.parse("cpout", "COPY wire_copy TO STDOUT")
            conn.bind("po", "cpout")
            conn.execute("po")
            conn.sync()
            events = read_raw(conn)
            self.assertEqual([tag for tag, _ in events[:3]], [b"1", b"2", b"H"])
            self.assertEqual(events[2][1], b"\x00\x00\x02\x00\x00\x00\x00")
            data = b"".join(p for t, p in events if t == b"d")
            self.assertEqual(data, b"1\ta\n2\t\\N\n")
            self.assertEqual([t for t, _ in events[-3:]], [b"c", b"C", b"Z"])
            self.assertEqual(events[-2][1].rstrip(b"\x00"), b"COPY 2")
            self.assertEqual(events[-1][1], b"I")

            conn.parse("cpin", "COPY wire_copy FROM STDIN")
            conn.bind("pi", "cpin")
            conn.execute("pi")
            initial = read_raw(conn, count=3)
            self.assertEqual([t for t, _ in initial], [b"1", b"2", b"G"])
            self.assertEqual(initial[2][1], b"\x00\x00\x02\x00\x00\x00\x00")
            conn._send(b"d", b"3\tc\n4\t\\N\n")
            conn._send(b"c", b"")
            conn.sync()
            done = read_raw(conn)
            self.assertEqual([t for t, _ in done], [b"C", b"Z"])
            self.assertEqual(done[0][1].rstrip(b"\x00"), b"COPY 2")
            self.assertEqual(done[1][1], b"I")

            res = conn.query("SELECT id, name FROM wire_copy ORDER BY id")
            self.assertEqual(res.errors, [])
            self.assertEqual(res.rows, [[b"1", b"a"], [b"2", None], [b"3", b"c"], [b"4", None]])

        self.run_for_each_server([
            "CREATE TABLE wire_copy (id integer, name text)",
            "INSERT INTO wire_copy VALUES (1, 'a'), (2, NULL)",
        ], check)

    def test_extended_binary_copy_round_trip(self):
        payloads = []
        numeric_payloads = []

        def check(conn, port):
            conn.parse("binout", "COPY wire_bin (id, name) TO STDOUT (FORMAT binary)")
            conn.bind("pbo", "binout")
            conn.execute("pbo")
            conn.sync()
            events = read_raw(conn)
            self.assertEqual([t for t, _ in events[:3]], [b"1", b"2", b"H"])
            self.assertEqual(events[2][1], b"\x01\x00\x02\x00\x01\x00\x01")
            payload = b"".join(p for t, p in events if t == b"d")
            payloads.append(payload)
            self.assertEqual(
                payload,
                BINARY_HEADER
                + b"\x00\x02\x00\x00\x00\x04\x00\x00\x00\x01\x00\x00\x00\x01a"
                + b"\x00\x02\x00\x00\x00\x04\x00\x00\x00\x02\xff\xff\xff\xff"
                + b"\xff\xff",
            )
            self.assertEqual([t for t, _ in events[-3:]], [b"c", b"C", b"Z"])
            self.assertEqual(events[-2][1].rstrip(b"\x00"), b"COPY 2")

            conn.query("DELETE FROM wire_bin")
            conn.parse("binin", "COPY wire_bin (id, name) FROM STDIN (FORMAT binary)")
            conn.bind("pbi", "binin")
            conn.execute("pbi")
            initial = read_raw(conn, count=3)
            self.assertEqual([t for t, _ in initial], [b"1", b"2", b"G"])
            self.assertEqual(initial[2][1], b"\x01\x00\x02\x00\x01\x00\x01")
            conn._send(b"d", payload[:13])
            conn._send(b"d", payload[13:])
            conn._send(b"c", b"")
            conn.sync()
            done = read_raw(conn)
            self.assertEqual([t for t, _ in done], [b"C", b"Z"])
            self.assertEqual(done[0][1].rstrip(b"\x00"), b"COPY 2")
            res = conn.query("SELECT id, name FROM wire_bin ORDER BY id")
            self.assertEqual(res.errors, [])
            self.assertEqual(res.rows, [[b"1", b"a"], [b"2", None]])

            # Numeric binary values (positive, negative fraction, zero) must
            # round-trip and match the C server byte-for-byte.
            conn.parse("numout", "COPY wire_num TO STDOUT (FORMAT binary)")
            conn.bind("pno", "numout")
            conn.execute("pno")
            conn.sync()
            num_events = read_raw(conn)
            self.assertEqual(num_events[2][1], b"\x01\x00\x02\x00\x01\x00\x01")
            num_payload = b"".join(p for t, p in num_events if t == b"d")
            numeric_payloads.append(num_payload)
            self.assertTrue(num_payload.startswith(BINARY_SIGNATURE))
            self.assertTrue(num_payload.endswith(b"\xff\xff"))
            conn.query("DELETE FROM wire_num")
            conn.parse("numin", "COPY wire_num FROM STDIN (FORMAT binary)")
            conn.bind("pni", "numin")
            conn.execute("pni")
            self.assertEqual([t for t, _ in read_raw(conn, count=3)], [b"1", b"2", b"G"])
            conn._send(b"d", num_payload)
            conn._send(b"c", b"")
            conn.sync()
            num_done = read_raw(conn)
            self.assertEqual([t for t, _ in num_done], [b"C", b"Z"])
            res = conn.query("SELECT id, amount FROM wire_num ORDER BY id")
            self.assertEqual(res.errors, [])
            self.assertEqual(res.rows, [[b"1", b"12.34"], [b"2", b"-0.5"], [b"3", b"0"]])

        self.run_for_each_server([
            "CREATE TABLE wire_bin (id integer, name text)",
            "INSERT INTO wire_bin VALUES (1, 'a'), (2, NULL)",
            "CREATE TABLE wire_num (id integer, amount numeric)",
            "INSERT INTO wire_num VALUES (1, 12.34), (2, -0.5), (3, 0)",
        ], check)
        self.assertEqual(len(set(payloads)), 1)
        self.assertEqual(len(set(numeric_payloads)), 1)

    def test_binary_copy_reports_header_and_trailer_errors(self):
        def check(conn, port):
            for sql, code, message in [
                ("COPY wire_err TO STDOUT (FORMAT binary, DELIMITER ',')", "42601", "cannot specify DELIMITER in BINARY mode"),
                ("COPY wire_err TO STDOUT (FORMAT binary, HEADER true)", "0A000", "cannot specify HEADER in BINARY mode"),
            ]:
                res = conn.query(sql)
                self.assertEqual([e.get("C") for e in res.errors], [code], res.errors)
                self.assertEqual([e.get("M") for e in res.errors], [message], res.errors)
                self.assertEqual(res.statuses, ["I"])

            def binary_copy_in(data):
                conn.parse("", "COPY wire_err FROM STDIN (FORMAT binary)")
                conn.bind("", "")
                conn.execute("")
                initial = read_raw(conn, count=3)
                self.assertEqual([t for t, _ in initial], [b"1", b"2", b"G"])
                conn._send(b"d", data)
                conn._send(b"c", b"")
                conn.sync()
                return read_raw(conn)

            bad_sig = binary_copy_in(b"BADBINARY")
            self.assertEqual([t for t, _ in bad_sig], [b"E", b"Z"])
            fields = error_fields(bad_sig[0][1])
            self.assertEqual(fields.get("C"), "22P04")
            self.assertEqual(fields.get("M"), "COPY file signature not recognized")
            self.assertEqual(bad_sig[1][1], b"I")

            trailing = binary_copy_in(BINARY_HEADER + b"\xff\xffXYZ")
            self.assertEqual([t for t, _ in trailing], [b"E", b"Z"])
            fields = error_fields(trailing[0][1])
            self.assertEqual(fields.get("C"), "22P04")
            self.assertEqual(fields.get("M"), "received copy data after EOF marker")
            self.assertEqual(trailing[1][1], b"I")

        self.run_for_each_server(["CREATE TABLE wire_err (id integer)"], check)

    def test_extended_copy_errors_abort_or_rollback_like_postgresql(self):
        def check(conn, port):
            conn.query("BEGIN")
            conn.parse("failin", "COPY wire_fail FROM STDIN")
            conn.bind("pfi", "failin")
            conn.execute("pfi")
            self.assertEqual([t for t, _ in read_raw(conn, count=3)], [b"1", b"2", b"G"])
            conn._send(b"d", b"not-an-int\n")
            conn._send(b"c", b"")
            conn.sync()
            events = read_raw(conn)
            self.assertEqual([t for t, _ in events], [b"E", b"Z"])
            fields = error_fields(events[0][1])
            self.assertEqual(fields.get("C"), "22P02")
            self.assertEqual(events[1][1], b"E")
            res = conn.query("SELECT count(*) FROM wire_fail")
            self.assertEqual([e.get("C") for e in res.errors], ["25P02"])
            self.assertEqual(res.statuses, ["E"])
            res = conn.query("ROLLBACK")
            self.assertEqual(res.statuses, ["I"])

            conn.parse("cancelin", "COPY wire_fail FROM STDIN")
            conn.bind("pci", "cancelin")
            conn.execute("pci")
            self.assertEqual([t for t, _ in read_raw(conn, count=3)], [b"1", b"2", b"G"])
            conn._send(b"f", b"client aborted\x00")
            conn.sync()
            events = read_raw(conn)
            self.assertEqual([t for t, _ in events], [b"E", b"Z"])
            fields = error_fields(events[0][1])
            self.assertEqual(fields.get("C"), "57014")
            self.assertEqual(fields.get("M"), "COPY from stdin failed: client aborted")
            self.assertEqual(events[1][1], b"I")
            res = conn.query("SELECT count(*) FROM wire_fail")
            self.assertEqual(res.errors, [])
            self.assertEqual(res.rows, [[b"0"]])

        self.run_for_each_server(["CREATE TABLE wire_fail (id integer)"], check)

    def test_bind_format_codes_and_result_format_validation(self):
        def check(conn, port):
            conn.parse("param", "SELECT $1::integer", [23])
            conn.bind("bp", "param", [b"1"], param_formats=[2])
            conn.sync()
            events = read_events(conn, until_ready=True)
            self.assertEqual(events[0], ("parse",))
            self.assertEqual(events[1][0], "error")
            self.assertEqual(events[1][1], "22023")
            self.assertEqual(events[2], ("ready", "I"))

            conn.parse("two", "SELECT 1, 2")
            conn.bind("bc", "two", result_formats=[0, 0, 0])
            conn.sync()
            events = read_events(conn, until_ready=True)
            self.assertEqual(events[0], ("parse",))
            self.assertEqual(events[1][0], "error")
            self.assertEqual(events[1][1], "08P01")
            self.assertEqual(events[2], ("ready", "I"))

            conn.query("BEGIN")
            conn.parse("sel", "SELECT 1")
            conn.bind("sp", "sel", result_formats=[2])
            conn.describe("P", "sp")
            conn.sync()
            events = read_events(conn, until_ready=True, field_shape=lambda fields: [f[6] for f in fields])
            self.assertEqual(events[:3], [("parse",), ("bind",), ("row_description", [2])])
            self.assertEqual(events[3], ("ready", "T"))
            conn.execute("sp")
            conn.sync()
            events = read_events(conn, until_ready=True)
            self.assertEqual(events[0][0], "error")
            self.assertEqual(events[0][1], "22023")
            self.assertEqual(events[1], ("ready", "E"))
            conn.query("ROLLBACK")

            conn.query("BEGIN")
            conn.parse("zero", "SELECT 1 WHERE false")
            conn.bind("zp", "zero", result_formats=[2])
            conn.execute("zp")
            conn.sync()
            self.assertEqual(read_events(conn, until_ready=True), [
                ("parse",), ("bind",), ("command", "SELECT 0"), ("ready", "T"),
            ])
            conn.query("ROLLBACK")

            conn.parse("ins", "INSERT INTO wire_fmt VALUES (9, 'z')")
            conn.bind("ip", "ins", result_formats=[1, 0])
            conn.execute("ip")
            conn.sync()
            self.assertEqual(read_events(conn, until_ready=True), [
                ("parse",), ("bind",), ("command", "INSERT 0 1"), ("ready", "I"),
            ])

        self.run_for_each_server(["CREATE TABLE wire_fmt (id integer, name text)"], check)

    def test_copy_from_stdin_ignores_flush_sync_and_rejects_other_messages(self):
        def check(conn, port):
            res = conn.query("COPY wire_copy FROM STDIN")
            self.assertTrue(res.copy_in)
            conn._send(b"H", b"")
            conn._send(b"S", b"")
            conn.copy_data(b"5\te\n")
            done = conn.copy_done()
            self.assertEqual(done.errors, [])
            self.assertEqual(done.tags, ["COPY 1"])
            self.assertEqual(done.statuses, ["I"])
            res = conn.query("SELECT count(*) FROM wire_copy")
            self.assertEqual(res.rows, [[b"3"]])

            res = conn.query("COPY wire_copy FROM STDIN")
            self.assertTrue(res.copy_in)
            conn._send(b"Q", b"SELECT 1\x00")
            tag, payload = conn._frame()
            self.assertEqual(tag, b"E")
            fields = error_fields(payload)
            self.assertEqual(fields.get("S"), "ERROR")
            self.assertEqual(fields.get("C"), "08P01")
            self.assertEqual(fields.get("M"), "unexpected message type 0x51 during COPY from stdin")
            tag, payload = conn._frame()
            self.assertEqual(tag, b"E")
            fields = error_fields(payload)
            self.assertEqual(fields.get("S"), "FATAL")
            self.assertEqual(fields.get("C"), "08P01")
            self.assertEqual(fields.get("M"), "terminating connection because protocol synchronization was lost")
            with self.assertRaises(EOFError):
                conn._frame()

        self.run_for_each_server([
            "CREATE TABLE wire_copy (id integer, name text)",
            "INSERT INTO wire_copy VALUES (1, 'a'), (2, NULL)",
        ], check)

    def test_stray_copy_messages_are_ignored(self):
        def check(conn, port):
            conn._send(b"d", b"junk")
            conn._send(b"c", b"")
            conn._send(b"f", b"late\x00")
            conn.sync()
            self.assertEqual(read_raw(conn), [(b"Z", b"I")])
            res = conn.query("SELECT 1")
            self.assertEqual(res.errors, [])
            self.assertEqual(res.rows, [[b"1"]])
            self.assertEqual(res.statuses, ["I"])

        self.run_for_each_server([], check)

    def test_describe_aborted_transaction_parity(self):
        def check(conn, port):
            conn.query("BEGIN")
            conn.parse("sel", "SELECT 1")
            conn.bind("p", "sel")
            conn.parse("nodata", "INSERT INTO wire_tx VALUES (99)")
            conn.bind("np", "nodata")
            conn.sync()
            self.assertEqual(read_events(conn, until_ready=True), [
                ("parse",), ("bind",), ("parse",), ("bind",), ("ready", "T"),
            ])
            conn.parse("dup", "INSERT INTO wire_tx (id) VALUES ($1)", [23])
            conn.bind("dp", "dup", [b"1"])
            conn.execute("dp")
            conn.sync()
            events = read_events(conn, until_ready=True)
            self.assertEqual(events[-2], ("error", "23505"))
            self.assertEqual(events[-1], ("ready", "E"))

            conn.describe("S", "sel")
            conn.sync()
            events = read_events(conn, until_ready=True)
            self.assertEqual(events[0], ("error", "25P02"))
            self.assertEqual(events[1], ("ready", "E"))

            conn.describe("S", "nodata")
            conn.sync()
            self.assertEqual(read_events(conn, until_ready=True), [
                ("parameters", []), ("no_data",), ("ready", "E"),
            ])

            conn.describe("P", "p")
            conn.sync()
            events = read_events(conn, until_ready=True)
            self.assertEqual(events[0], ("error", "25P02"))
            self.assertEqual(events[1], ("ready", "E"))

            conn.describe("P", "np")
            conn.sync()
            self.assertEqual(read_events(conn, until_ready=True), [
                ("no_data",), ("ready", "E"),
            ])

            conn.describe("S", "missing")
            conn.sync()
            events = read_events(conn, until_ready=True)
            self.assertEqual(events[0], ("error", "26000"))
            self.assertEqual(events[1], ("ready", "E"))

            res = conn.query("ROLLBACK")
            self.assertEqual(res.statuses, ["I"])
            conn.describe("P", "p")
            conn.sync()
            events = read_events(conn, until_ready=True)
            self.assertEqual(events[0], ("error", "34000"))
            self.assertEqual(events[1], ("ready", "I"))

        self.run_for_each_server([
            "CREATE TABLE wire_tx (id integer PRIMARY KEY)",
            "INSERT INTO wire_tx VALUES (1)",
        ], check)

    def test_simple_query_drops_unnamed_statement_and_portal(self):
        def check(conn, port):
            conn.query("BEGIN")
            conn.parse("", "SELECT 1")
            conn.bind("", "")
            conn.execute("")
            conn.sync()
            self.assertEqual(read_events(conn, until_ready=True), [
                ("parse",), ("bind",), ("data", [b"1"]), ("command", "SELECT 1"), ("ready", "T"),
            ])
            res = conn.query("SELECT 2")
            self.assertEqual(res.statuses, ["T"])
            conn.execute("")
            conn.sync()
            events = read_events(conn, until_ready=True)
            self.assertEqual(events[0][0], "error")
            self.assertEqual(events[0][1], "34000")
            self.assertEqual(events[1], ("ready", "E"))
            conn.query("ROLLBACK")

            conn.query("BEGIN")
            conn.parse("", "SELECT 1")
            conn.sync()
            self.assertEqual(read_events(conn, until_ready=True), [("parse",), ("ready", "T")])
            res = conn.query("SELECT 2")
            self.assertEqual(res.statuses, ["T"])
            conn.bind("p", "")
            conn.sync()
            events = read_events(conn, until_ready=True)
            self.assertEqual(events[0][0], "error")
            self.assertEqual(events[0][1], "26000")
            self.assertEqual(events[1], ("ready", "E"))
            conn.query("ROLLBACK")

        self.run_for_each_server([], check)

    def test_startup_parameter_status_and_fatal_errors(self):
        def check(conn, port):
            frames, _, closed, _ = startup_frames(
                port,
                startup_payload(params=b"user\x00postgres\x00database\x00postgres\x00application_name\x00probe\x00"),
            )
            self.assertFalse(closed)
            statuses = {}
            for tag, payload in frames:
                if tag == b"S":
                    name, value = payload.split(b"\x00")[:2]
                    statuses[name.decode()] = value.decode()
            expected = {
                "application_name": "probe",
                "client_encoding": "UTF8",
                "DateStyle": "ISO, MDY",
                "default_transaction_read_only": "off",
                "in_hot_standby": "off",
                "integer_datetimes": "on",
                "IntervalStyle": "postgres",
                "is_superuser": "on",
                "scram_iterations": "4096",
                "search_path": '"$user", public',
                "server_encoding": "UTF8",
                "session_authorization": "postgres",
                "standard_conforming_strings": "on",
            }
            for key, value in expected.items():
                self.assertEqual(statuses.get(key), value, (key, statuses))
            self.assertIn("server_version", statuses)
            self.assertIn("TimeZone", statuses)

            v31, _, closed, _ = startup_frames(port, startup_payload(version=(3 << 16) | 1))
            self.assertFalse(closed)
            self.assertEqual(v31[-1], (b"Z", b"I"))

            cases = [
                (startup_payload(params=b"database\x00postgres\x00"), "28000", "no PostgreSQL user name specified in startup packet"),
                (startup_payload(version=(4 << 16)), "0A000", "unsupported frontend protocol 4.0: server supports 3.0 to 3.2"),
                (startup_payload(params=b"user\x00postgres\x00replication\x00bogus\x00"), "22023", 'invalid value for parameter "replication": "bogus"'),
            ]
            for payload, code, message in cases:
                frames, _, closed, _ = startup_frames(port, payload)
                self.assertTrue(closed)
                errors = [error_fields(p) for t, p in frames if t == b"E"]
                self.assertEqual(len(errors), 1, frames)
                self.assertEqual(errors[0].get("S"), "FATAL")
                self.assertEqual(errors[0].get("C"), code)
                self.assertEqual(errors[0].get("M"), message)

            # Invalid startup layout: extra bytes after terminator.
            frames, _, closed, _ = startup_frames(
                port, struct.pack("!I", 196608) + b"user\x00postgres\x00\x00EXTRA"
            )
            self.assertTrue(closed)
            errors = [error_fields(p) for t, p in frames if t == b"E"]
            self.assertEqual(len(errors), 1)
            self.assertEqual(errors[0].get("S"), "FATAL")
            self.assertEqual(errors[0].get("C"), "08P01")
            self.assertEqual(errors[0].get("M"), "invalid startup packet layout: expected terminator as last byte")

            # Unknown frontend message type after a successful startup.
            sock = socket.create_connection(("127.0.0.1", port), 5)
            sock.settimeout(5)
            try:
                params = b"user\x00postgres\x00database\x00postgres\x00\x00"
                sock.sendall(struct.pack("!II", len(params) + 8, 196608) + params)
                buf = bytearray()
                while True:
                    while len(buf) < 5:
                        buf.extend(sock.recv(65536))
                    tag = bytes(buf[:1])
                    length = struct.unpack("!I", buf[1:5])[0]
                    while len(buf) < 1 + length:
                        buf.extend(sock.recv(65536))
                    del buf[:1 + length]
                    if tag == b"Z":
                        break
                sock.sendall(b"?" + struct.pack("!I", 4))
                header = sock.recv(5)
                self.assertEqual(header[:1], b"E")
                length = struct.unpack("!I", header[1:5])[0]
                body = b""
                while len(body) < length - 4:
                    body += sock.recv(length - 4 - len(body))
                fields = error_fields(body)
                self.assertEqual(fields.get("S"), "FATAL")
                self.assertEqual(fields.get("C"), "08P01")
                self.assertEqual(fields.get("M"), "invalid frontend message type 63")
                self.assertEqual(sock.recv(1), b"")
            finally:
                sock.close()

        self.run_for_each_server([], check)


if __name__ == "__main__":
    unittest.main()
