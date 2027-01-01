#!/usr/bin/env python3
"""Wire tests for cursors, prepared transactions, and LISTEN/NOTIFY."""

import os
import socket
import struct
import sys
import time
import unittest
from contextlib import contextmanager
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import differential
import test_copy_transactions as harness


def available_kinds():
    kinds = []
    if harness.env_bins("BLOOD_DIFF_INITDB", "BLOOD_DIFF_PG_CTL"):
        kinds.append("c")
    if os.environ.get("BLOOD_DIFF_BLOOD_BIN"):
        kinds.append("blood")
    return kinds


@contextmanager
def configured_server(kind, max_prepared=None):
    if kind == "c":
        options = ""
        if max_prepared is not None:
            options = f"-c max_prepared_transactions={max_prepared}"
        with harness.c_server(options) as port:
            yield port
    else:
        extra = None
        if max_prepared is not None:
            extra = {"BLOOD_PG_MAX_PREPARED_TRANSACTIONS": str(max_prepared)}
        with harness.blood_server(extra) as port:
            yield port


class Result:
    def __init__(self):
        self.errors = []
        self.tags = []
        self.fields = []
        self.raw_rows = []
        self.notifications = []
        self.statuses = []
        self.events = []

    @property
    def rows(self):
        rows = []
        for row in self.raw_rows:
            rows.append([None if cell is None else cell.decode("utf-8", "replace") for cell in row])
        return rows

    def error_codes(self):
        return [error.get("C") for error in self.errors]


def parse_error(payload):
    fields = {}
    at = 0
    while at < len(payload) and payload[at] != 0:
        kind = chr(payload[at])
        at += 1
        end = payload.index(0, at)
        fields[kind] = payload[at:end].decode("utf-8", "replace")
        at = end + 1
    return fields


def parse_row_description(payload):
    count = struct.unpack("!H", payload[:2])[0]
    at = 2
    fields = []
    for _ in range(count):
        end = payload.index(0, at)
        name = payload[at:end].decode("utf-8", "replace")
        at = end + 1
        table_oid, attnum, type_oid, type_size, typmod, fmt = struct.unpack("!IhIhiH", payload[at:at + 18])
        at += 18
        fields.append({
            "name": name,
            "table_oid": table_oid,
            "attnum": attnum,
            "type_oid": type_oid,
            "type_size": type_size,
            "typmod": typmod,
            "format": fmt,
        })
    return fields


def parse_data_row(payload):
    count = struct.unpack("!H", payload[:2])[0]
    at = 2
    row = []
    for _ in range(count):
        size = struct.unpack("!i", payload[at:at + 4])[0]
        at += 4
        if size < 0:
            row.append(None)
        else:
            row.append(payload[at:at + size])
            at += size
    return row


def parse_notification(payload):
    pid = struct.unpack("!I", payload[:4])[0]
    end = payload.index(0, 4)
    channel = payload[4:end].decode("utf-8", "replace")
    rest = payload[end + 1:]
    terminator = rest.index(0)
    body = rest[:terminator].decode("utf-8", "replace")
    return pid, channel, body


def message(tag, payload=b""):
    return tag + struct.pack("!I", len(payload) + 4) + payload


def parse_msg(name, query, types=()):
    payload = name.encode() + b"\x00" + query.encode() + b"\x00"
    payload += struct.pack("!H", len(types))
    payload += b"".join(struct.pack("!I", oid) for oid in types)
    return message(b"P", payload)


def bind_msg(portal, statement, params=(), result_formats=()):
    payload = portal.encode() + b"\x00" + statement.encode() + b"\x00"
    payload += struct.pack("!H", 0)
    payload += struct.pack("!H", len(params))
    for value in params:
        if value is None:
            payload += struct.pack("!i", -1)
        else:
            payload += struct.pack("!I", len(value)) + value
    payload += struct.pack("!H", len(result_formats))
    payload += b"".join(struct.pack("!H", fmt) for fmt in result_formats)
    return message(b"B", payload)


def describe_msg(kind, name):
    return message(b"D", kind.encode() + name.encode() + b"\x00")


def execute_msg(portal, max_rows=0):
    return message(b"E", portal.encode() + b"\x00" + struct.pack("!I", max_rows))


def close_msg(kind, name):
    return message(b"C", kind.encode() + name.encode() + b"\x00")


def sync_msg():
    return message(b"S")


class WireConn:
    def __init__(self, port):
        self.sock = socket.create_connection(("127.0.0.1", port), 10)
        self.buf = bytearray()
        self.backlog = []
        self.notifications = []
        self.backend_pid = 0
        params = b"user\x00postgres\x00database\x00postgres\x00\x00"
        self.sock.sendall(struct.pack("!II", len(params) + 8, 196608) + params)
        startup = self._read_until_ready()
        if startup.errors:
            raise RuntimeError(startup.errors)

    def close(self):
        try:
            self._send(b"X", b"")
        except OSError:
            pass
        self.sock.close()

    def _send(self, tag, payload=b""):
        self.sock.sendall(tag + struct.pack("!I", len(payload) + 4) + payload)

    def _recv_into_buf(self, needed, timeout):
        self.sock.settimeout(timeout)
        while len(self.buf) < needed:
            chunk = self.sock.recv(65536)
            if not chunk:
                raise EOFError("server closed connection")
            self.buf.extend(chunk)

    def _next_frame(self, timeout=10):
        if self.backlog:
            return self.backlog.pop(0)
        self._recv_into_buf(5, timeout)
        tag = bytes(self.buf[:1])
        length = struct.unpack("!I", self.buf[1:5])[0]
        self._recv_into_buf(1 + length, timeout)
        payload = bytes(self.buf[5:1 + length])
        del self.buf[:1 + length]
        return tag, payload

    def _handle_notification(self, payload, result):
        notification = parse_notification(payload)
        self.notifications.append(notification)
        if result is not None:
            result.notifications.append(notification)
            result.events.append(("A", notification))
        return notification

    def _read_until_ready(self, timeout=10):
        result = Result()
        while True:
            tag, payload = self._next_frame(timeout)
            if tag == b"A":
                self._handle_notification(payload, result)
            elif tag == b"C":
                text = payload.rstrip(b"\x00").decode("utf-8", "replace")
                result.tags.append(text)
                result.events.append(("C", text))
            elif tag == b"E":
                error = parse_error(payload)
                result.errors.append(error)
                result.events.append(("E", error))
            elif tag == b"T":
                fields = parse_row_description(payload)
                result.fields.append(fields)
            elif tag == b"D":
                result.raw_rows.append(parse_data_row(payload))
            elif tag == b"K":
                self.backend_pid = struct.unpack("!I", payload[:4])[0]
            elif tag == b"Z":
                status = payload[:1].decode("ascii")
                result.statuses.append(status)
                result.events.append(("Z", status))
                return result
            elif tag == b"s":
                result.events.append(("s", None))
            elif tag in (b"1", b"2", b"3", b"n", b"t"):
                result.events.append((tag.decode("ascii"), payload))

    def query(self, sql):
        self._send(b"Q", sql.encode() + b"\x00")
        return self._read_until_ready()

    def extended(self, payload):
        self.sock.sendall(payload)
        return self._read_until_ready()

    def wait_notifications(self, count, timeout=3.0):
        deadline = time.time() + timeout
        while len(self.notifications) < count:
            remaining = deadline - time.time()
            if remaining <= 0:
                raise TimeoutError(f"expected {count} notifications, got {self.notifications}")
            try:
                tag, payload = self._next_frame(remaining)
            except socket.timeout as exc:
                raise TimeoutError(f"expected {count} notifications, got {self.notifications}") from exc
            if tag == b"A":
                self._handle_notification(payload, None)
            else:
                self.backlog.append((tag, payload))
        return self.notifications[:count]

    def clear_notifications(self):
        self.notifications.clear()


@unittest.skipUnless(
    available_kinds(),
    "set BLOOD_DIFF_INITDB/BLOOD_DIFF_PG_CTL and/or BLOOD_DIFF_BLOOD_BIN to run wire tests",
)
class CursorWireTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.servers = {}
        for kind in available_kinds():
            context = configured_server(kind)
            cls.servers[kind] = (context, context.__enter__())
        cls.addClassCleanup(cls._cleanup)

    @classmethod
    def _cleanup(cls):
        for context, _ in cls.servers.values():
            context.__exit__(None, None, None)

    def connect(self, port):
        conn = WireConn(port)
        self.addCleanup(conn.close)
        return conn

    def setup_table(self, conn):
        conn.query("DROP TABLE IF EXISTS wire_cur")
        res = conn.query("CREATE TABLE wire_cur (id int, label text)")
        self.assertEqual(res.errors, [])
        res = conn.query("INSERT INTO wire_cur VALUES (1, 'a'), (2, 'b'), (3, 'c'), (4, 'd'), (5, 'e')")
        self.assertEqual(res.tags, ["INSERT 0 5"])

    def test_cursor_fetch_move_hold_and_errors(self):
        for kind, (_, port) in self.servers.items():
            with self.subTest(server=kind):
                conn = self.connect(port)
                self.setup_table(conn)
                res = conn.query("DECLARE outside CURSOR FOR SELECT 1")
                self.assertEqual(res.error_codes(), ["25P01"])
                self.assertEqual(res.statuses, ["I"])
                res = conn.query("BEGIN")
                self.assertEqual(res.tags, ["BEGIN"])
                res = conn.query("DECLARE c SCROLL CURSOR FOR SELECT id FROM wire_cur ORDER BY id")
                self.assertEqual(res.tags, ["DECLARE CURSOR"])
                self.assertEqual(conn.query("FETCH c").tags, ["FETCH 1"])
                res = conn.query("FETCH NEXT c")
                self.assertEqual((res.tags, res.rows), (["FETCH 1"], [["2"]]))
                res = conn.query("MOVE c")
                self.assertEqual(res.tags, ["MOVE 1"])
                res = conn.query("FETCH c")
                self.assertEqual((res.tags, res.rows), (["FETCH 1"], [["4"]]))
                res = conn.query("FETCH ABSOLUTE -1 c")
                self.assertEqual((res.tags, res.rows), (["FETCH 1"], [["5"]]))
                res = conn.query("FETCH BACKWARD 2 c")
                self.assertEqual((res.tags, res.rows), (["FETCH 2"], [["4"], ["3"]]))
                res = conn.query("MOVE ABSOLUTE 0 c")
                self.assertEqual(res.tags, ["MOVE 0"])
                res = conn.query("CLOSE c")
                self.assertEqual(res.tags, ["CLOSE CURSOR"])
                res = conn.query("FETCH c")
                self.assertEqual(res.error_codes(), ["34000"])
                self.assertEqual(res.statuses, ["E"])
                res = conn.query("ROLLBACK")
                self.assertEqual(res.statuses, ["I"])
                res = conn.query("FETCH missing")
                self.assertEqual(res.error_codes(), ["34000"])
                res = conn.query("CLOSE missing")
                self.assertEqual(res.error_codes(), ["34000"])

                conn.query("BEGIN")
                conn.query("DECLARE ns NO SCROLL CURSOR FOR SELECT id FROM wire_cur ORDER BY id")
                self.assertEqual(conn.query("FETCH ns").rows, [["1"]])
                res = conn.query("FETCH PRIOR ns")
                self.assertEqual(res.error_codes(), ["55000"])
                self.assertEqual(res.statuses, ["E"])
                conn.query("ROLLBACK")

                conn.query("BEGIN")
                conn.query("DECLARE h CURSOR WITH HOLD FOR SELECT id FROM wire_cur ORDER BY id")
                self.assertEqual(conn.query("FETCH h").rows, [["1"]])
                res = conn.query("COMMIT")
                self.assertEqual(res.tags, ["COMMIT"])
                self.assertEqual(conn.query("FETCH h").rows, [["2"]])
                conn.query("BEGIN")
                self.assertEqual(conn.query("FETCH h").rows, [["3"]])
                conn.query("ROLLBACK")
                self.assertEqual(conn.query("FETCH h").rows, [["4"]])
                conn.query("CLOSE h")
                res = conn.query("FETCH h")
                self.assertEqual(res.error_codes(), ["34000"])

                conn.query("BEGIN")
                conn.query("DECLARE gone CURSOR WITH HOLD FOR SELECT 1")
                conn.query("ROLLBACK")
                res = conn.query("FETCH gone")
                self.assertEqual(res.error_codes(), ["34000"])

    def test_binary_cursor_wire_format(self):
        observed = {}
        for kind, (_, port) in self.servers.items():
            with self.subTest(server=kind):
                conn = self.connect(port)
                self.setup_table(conn)
                conn.query("INSERT INTO wire_cur VALUES (6, NULL)")
                conn.query("BEGIN")
                res = conn.query("DECLARE bc BINARY CURSOR FOR SELECT id, label FROM wire_cur ORDER BY id")
                self.assertEqual(res.tags, ["DECLARE CURSOR"])
                res = conn.query("FETCH 2 bc")
                self.assertEqual(res.tags, ["FETCH 2"])
                fields = [(f["name"], f["type_oid"], f["type_size"], f["typmod"], f["format"]) for f in res.fields[0]]
                self.assertEqual(fields, [("id", 23, 4, -1, 1), ("label", 25, -1, -1, 1)])
                self.assertEqual(res.raw_rows, [[struct.pack("!i", 1), b"a"], [struct.pack("!i", 2), b"b"]])
                res = conn.query("FETCH FORWARD ALL bc")
                self.assertEqual(res.raw_rows[-1], [struct.pack("!i", 6), None])
                observed[kind] = (fields, res.raw_rows)
                conn.query("ROLLBACK")
        if len(observed) == 2:
            self.assertEqual(observed["c"], observed["blood"])

    def test_portal_cursor_interaction_and_extended_fetch(self):
        for kind, (_, port) in self.servers.items():
            with self.subTest(server=kind):
                conn = self.connect(port)
                self.setup_table(conn)
                conn.query("BEGIN")
                res = conn.extended(
                    parse_msg("s_portal", "SELECT id FROM wire_cur ORDER BY id")
                    + bind_msg("p_portal", "s_portal")
                    + sync_msg()
                )
                self.assertEqual(res.errors, [])
                self.assertEqual(conn.query("FETCH p_portal").rows, [["1"]])
                self.assertEqual(conn.query("MOVE p_portal").tags, ["MOVE 1"])
                res = conn.extended(execute_msg("p_portal") + sync_msg())
                self.assertEqual(res.rows, [["3"], ["4"], ["5"]])
                self.assertEqual(res.tags, ["SELECT 3"])
                self.assertEqual(conn.query("FETCH NEXT p_portal").tags, ["FETCH 0"])
                res = conn.extended(close_msg("P", "p_portal") + sync_msg())
                self.assertEqual(res.errors, [])
                res = conn.query("FETCH p_portal")
                self.assertEqual(res.error_codes(), ["34000"])
                conn.query("ROLLBACK")

                conn.query("BEGIN")
                conn.query("DECLARE sql_cur CURSOR FOR SELECT id FROM wire_cur ORDER BY id")
                self.assertEqual(conn.query("FETCH sql_cur").rows, [["1"]])
                conn.extended(close_msg("P", "sql_cur") + sync_msg())
                res = conn.query("FETCH sql_cur")
                self.assertEqual(res.error_codes(), ["34000"])
                conn.query("ROLLBACK")

                conn.query("BEGIN")
                conn.query("DECLARE dup_cur CURSOR FOR SELECT id FROM wire_cur ORDER BY id")
                conn.extended(parse_msg("s_dup", "SELECT 1") + sync_msg())
                res = conn.extended(bind_msg("dup_cur", "s_dup") + sync_msg())
                self.assertEqual(res.error_codes(), ["42P03"])
                self.assertEqual(res.statuses, ["E"])
                conn.query("ROLLBACK")

                conn.query("BEGIN")
                conn.query("DECLARE fcur CURSOR FOR SELECT id, label FROM wire_cur ORDER BY id")
                res = conn.extended(
                    parse_msg("fstmt", "FETCH NEXT fcur")
                    + describe_msg("S", "fstmt")
                    + sync_msg()
                )
                self.assertEqual(res.errors, [])
                field = res.fields[0][0]
                self.assertEqual((field["name"], field["type_oid"], field["format"]), ("id", 23, 0))
                self.assertEqual((res.fields[0][1]["name"], res.fields[0][1]["type_oid"]), ("label", 25))
                res = conn.extended(
                    bind_msg("fportal", "fstmt")
                    + describe_msg("P", "fportal")
                    + execute_msg("fportal")
                    + sync_msg()
                )
                self.assertEqual(res.rows, [["1", "a"]])
                self.assertEqual(res.tags, ["FETCH 1"])
                res = conn.extended(bind_msg("fportal2", "fstmt") + execute_msg("fportal2") + sync_msg())
                self.assertEqual(res.rows, [["2", "b"]])
                conn.query("ROLLBACK")


@unittest.skipUnless(
    available_kinds(),
    "set BLOOD_DIFF_INITDB/BLOOD_DIFF_PG_CTL and/or BLOOD_DIFF_BLOOD_BIN to run wire tests",
)
class PreparedTransactionWireTests(unittest.TestCase):
    def connect(self, port):
        conn = WireConn(port)
        self.addCleanup(conn.close)
        return conn

    def test_prepared_lifecycle_catalog_locks_and_errors(self):
        for kind in available_kinds():
            with self.subTest(server=kind), configured_server(kind, max_prepared=10) as port:
                c1 = self.connect(port)
                c2 = self.connect(port)
                self.assertEqual(c1.query("SHOW max_prepared_transactions").rows, [["10"]])
                c1.query("CREATE TABLE wire_px (id int primary key, label text)")
                c1.query("INSERT INTO wire_px VALUES (1, 'a')")
                c1.query("BEGIN")
                c1.query("SELECT * FROM wire_px WHERE id = 1 FOR UPDATE")
                c1.query("INSERT INTO wire_px VALUES (2, 'b')")
                res = c1.query("PREPARE TRANSACTION 'wire_g1'")
                self.assertEqual((res.tags, res.statuses), (["PREPARE TRANSACTION"], ["I"]))
                self.assertEqual(c2.query("SELECT id FROM wire_px ORDER BY id").rows, [["1"]])
                catalog = c2.query("SELECT gid, owner, database FROM pg_prepared_xacts")
                self.assertEqual(catalog.rows, [["wire_g1", "postgres", "postgres"]])
                locked = c2.query("SELECT * FROM wire_px WHERE id = 1 FOR UPDATE NOWAIT")
                self.assertEqual(locked.error_codes(), ["55P03"])
                res = c2.query("COMMIT PREPARED 'wire_g1'")
                self.assertEqual((res.tags, res.statuses), (["COMMIT PREPARED"], ["I"]))
                self.assertEqual(c2.query("SELECT id, label FROM wire_px ORDER BY id").rows, [["1", "a"], ["2", "b"]])
                self.assertEqual(c2.query("SELECT * FROM wire_px WHERE id = 1 FOR UPDATE NOWAIT").errors, [])
                self.assertEqual(c2.query("SELECT gid FROM pg_prepared_xacts").rows, [])

                c1.query("BEGIN")
                c1.query("UPDATE wire_px SET label = 'changed' WHERE id = 1")
                c1.query("PREPARE TRANSACTION 'wire_g2'")
                self.assertEqual(c2.query("SELECT label FROM wire_px WHERE id = 1").rows, [["a"]])
                self.assertEqual(c2.query("ROLLBACK PREPARED 'wire_g2'").tags, ["ROLLBACK PREPARED"])
                self.assertEqual(c2.query("SELECT label FROM wire_px WHERE id = 1").rows, [["a"]])

                self.assertEqual(c1.query("COMMIT PREPARED 'missing'").error_codes(), ["42704"])
                self.assertEqual(c1.query("ROLLBACK PREPARED 'missing'").error_codes(), ["42704"])
                self.assertEqual(c1.query("PREPARE TRANSACTION 'outside'").tags, ["ROLLBACK"])
                c1.query("BEGIN")
                res = c1.query("COMMIT PREPARED 'missing'")
                self.assertEqual(res.error_codes(), ["25001"])
                self.assertEqual(res.statuses, ["E"])
                c1.query("ROLLBACK")

                c1.query("BEGIN")
                c1.query("INSERT INTO wire_px VALUES (3, 'c')")
                self.assertEqual(c1.query("PREPARE TRANSACTION 'dup_gid'").tags, ["PREPARE TRANSACTION"])
                c1.query("BEGIN")
                c1.query("INSERT INTO wire_px VALUES (4, 'd')")
                res = c1.query("PREPARE TRANSACTION 'dup_gid'")
                self.assertEqual(res.error_codes(), ["42710"])
                self.assertEqual(res.statuses, ["I"])
                self.assertEqual(c1.query("ROLLBACK PREPARED 'dup_gid'").tags, ["ROLLBACK PREPARED"])
                self.assertEqual(c2.query("SELECT id FROM wire_px ORDER BY id").rows, [["1"], ["2"]])

                c1.query("BEGIN")
                c1.query("NOTIFY wire_ch, 'x'")
                res = c1.query("PREPARE TRANSACTION 'bad_notify'")
                self.assertEqual(res.error_codes(), ["0A000"])
                self.assertEqual(res.statuses, ["I"])
                c1.query("BEGIN")
                c1.query("LISTEN wire_ch")
                self.assertEqual(c1.query("PREPARE TRANSACTION 'bad_listen'").error_codes(), ["0A000"])
                c1.query("BEGIN")
                c1.query("DECLARE hold_bad CURSOR WITH HOLD FOR SELECT 1")
                self.assertEqual(c1.query("PREPARE TRANSACTION 'bad_cursor'").error_codes(), ["0A000"])

    def test_prepared_limit_and_disabled_mode(self):
        for kind in available_kinds():
            for max_prepared in (0, 1):
                with self.subTest(server=kind, max_prepared=max_prepared), configured_server(kind, max_prepared=max_prepared) as port:
                    conn = self.connect(port)
                    self.assertEqual(conn.query("SHOW max_prepared_transactions").rows, [[str(max_prepared)]])
                    conn.query("BEGIN")
                    res = conn.query("PREPARE TRANSACTION 'limit_a'")
                    if max_prepared == 0:
                        self.assertEqual(res.error_codes(), ["55000"])
                        self.assertEqual(res.statuses, ["I"])
                        continue
                    self.assertEqual(res.tags, ["PREPARE TRANSACTION"])
                    conn.query("BEGIN")
                    res = conn.query("PREPARE TRANSACTION 'limit_b'")
                    self.assertEqual(res.error_codes(), ["53200"])
                    self.assertEqual(res.statuses, ["I"])
                    self.assertEqual(conn.query("ROLLBACK PREPARED 'limit_a'").tags, ["ROLLBACK PREPARED"])


@unittest.skipUnless(
    available_kinds(),
    "set BLOOD_DIFF_INITDB/BLOOD_DIFF_PG_CTL and/or BLOOD_DIFF_BLOOD_BIN to run wire tests",
)
class NotificationWireTests(unittest.TestCase):
    def connect(self, port):
        conn = WireConn(port)
        self.addCleanup(conn.close)
        return conn

    def test_multi_connection_delivery_transactionality_and_ordering(self):
        for kind in available_kinds():
            with self.subTest(server=kind), configured_server(kind) as port:
                listener = self.connect(port)
                sender = self.connect(port)
                self.assertNotEqual(listener.backend_pid, sender.backend_pid)
                self.assertEqual(listener.query("LISTEN ch_a").tags, ["LISTEN"])
                self.assertEqual(listener.query("LISTEN ch_b").tags, ["LISTEN"])
                channels = listener.query("SELECT pg_listening_channels() ORDER BY 1")
                self.assertEqual(channels.rows, [["ch_a"], ["ch_b"]])
                self.assertEqual(listener.query("SELECT pg_notification_queue_usage()").rows, [["0"]])

                listener.clear_notifications()
                sender.query("BEGIN")
                sender.query("NOTIFY ch_a, 'one'")
                sender.query("NOTIFY ch_a, 'one'")
                sender.query("SELECT pg_notify('ch_a', 'two')")
                sender.query("NOTIFY ch_b, 'three'")
                sender.query("NOTIFY ch_a")
                with self.assertRaises(TimeoutError):
                    listener.wait_notifications(1, timeout=0.2)
                self.assertEqual(sender.query("COMMIT").tags, ["COMMIT"])
                delivered = listener.wait_notifications(4, timeout=3.0)
                self.assertEqual(delivered, [
                    (sender.backend_pid, "ch_a", "one"),
                    (sender.backend_pid, "ch_a", "two"),
                    (sender.backend_pid, "ch_b", "three"),
                    (sender.backend_pid, "ch_a", ""),
                ])

                listener.clear_notifications()
                sender.query("BEGIN")
                sender.query("NOTIFY ch_a, 'rolled'")
                sender.query("ROLLBACK")
                with self.assertRaises(TimeoutError):
                    listener.wait_notifications(1, timeout=0.2)

                listener.clear_notifications()
                listener.query("UNLISTEN ch_a")
                self.assertEqual(listener.query("SELECT pg_listening_channels() ORDER BY 1").rows, [["ch_b"]])
                sender.query("NOTIFY ch_a, 'ignored'")
                with self.assertRaises(TimeoutError):
                    listener.wait_notifications(1, timeout=0.2)

                listener.query("BEGIN")
                listener.query("LISTEN ch_c")
                during = listener.query("SELECT pg_listening_channels() ORDER BY 1")
                self.assertEqual(during.rows, [["ch_b"]])
                listener.query("COMMIT")
                after = listener.query("SELECT pg_listening_channels() ORDER BY 1")
                self.assertEqual(after.rows, [["ch_b"], ["ch_c"]])

                listener.query("BEGIN")
                listener.query("UNLISTEN ch_b")
                during_unlisten = listener.query("SELECT pg_listening_channels() ORDER BY 1")
                self.assertEqual(during_unlisten.rows, [["ch_b"], ["ch_c"]])
                listener.clear_notifications()
                sender.query("NOTIFY ch_b, 'before_unlisten_commit'")
                with self.assertRaises(TimeoutError):
                    listener.wait_notifications(1, timeout=0.2)
                listener.query("COMMIT")
                with self.assertRaises(TimeoutError):
                    listener.wait_notifications(1, timeout=0.2)
                sender.query("NOTIFY ch_b, 'after_unlisten_commit'")
                with self.assertRaises(TimeoutError):
                    listener.wait_notifications(1, timeout=0.2)

                self.assertEqual(sender.query("SELECT pg_notify('', 'x')").error_codes(), ["22023"])
                self.assertEqual(sender.query("SELECT pg_notify('ch_a')").error_codes(), ["42883"])
                self.assertEqual(sender.query("NOTIFY ch_a, NULL").error_codes(), ["42601"])

                self_conn = self.connect(port)
                self_conn.query("LISTEN self_ch")
                self_conn.query("BEGIN")
                self_conn.query("NOTIFY self_ch, 'self'")
                res = self_conn.query("COMMIT")
                self.assertEqual(res.events, [
                    ("C", "COMMIT"),
                    ("A", (self_conn.backend_pid, "self_ch", "self")),
                    ("Z", "I"),
                ])


if __name__ == "__main__":
    unittest.main()
