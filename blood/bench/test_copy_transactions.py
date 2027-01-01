#!/usr/bin/env python3
"""Optional protocol-level COPY transaction tests for C and Blood postgresd."""

from contextlib import contextmanager
import os
from pathlib import Path
import shutil
import socket
import struct
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import differential


def env_bins(*names):
    return all(os.environ.get(name) for name in names)


class QueryResult:
    def __init__(self):
        self.errors = []
        self.tags = []
        self.fields = []
        self.rows = []
        self.statuses = []
        self.copy_in = False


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
        table_oid, attnum, type_oid, typlen, typmod, fmt = struct.unpack(
            "!IhIhiH", payload[at:at + 18]
        )
        at += 18
        fields.append((name, table_oid, attnum, type_oid, typlen, typmod, fmt))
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


class PgConn:
    """Minimal PostgreSQL v3 client using simple query frames only."""

    def __init__(self, port):
        self.sock = socket.create_connection(("127.0.0.1", port), 10)
        self.buf = bytearray()
        params = b"user\x00postgres\x00database\x00postgres\x00\x00"
        self.sock.sendall(struct.pack("!II", len(params) + 8, 196608) + params)
        self._read()

    def close(self):
        try:
            self._send(b"X", b"")
        except OSError:
            pass
        self.sock.close()

    def _send(self, tag, payload):
        self.sock.sendall(tag + struct.pack("!I", len(payload) + 4) + payload)

    def _frame(self):
        while len(self.buf) < 5:
            chunk = self.sock.recv(65536)
            if not chunk:
                raise EOFError("server closed connection")
            self.buf.extend(chunk)
        tag = bytes(self.buf[:1])
        length = struct.unpack("!I", self.buf[1:5])[0]
        while len(self.buf) < 1 + length:
            chunk = self.sock.recv(65536)
            if not chunk:
                raise EOFError("server closed connection")
            self.buf.extend(chunk)
        payload = bytes(self.buf[5:1 + length])
        del self.buf[:1 + length]
        return tag, payload

    def _read(self, stop_at_copy_in=False):
        res = QueryResult()
        while True:
            tag, payload = self._frame()
            if tag == b"E":
                res.errors.append(parse_error(payload))
            elif tag == b"C":
                res.tags.append(payload.rstrip(b"\x00").decode("utf-8", "replace"))
            elif tag == b"T":
                res.fields.append(parse_row_description(payload))
            elif tag == b"D":
                res.rows.append(parse_data_row(payload))
            elif tag == b"G":
                res.copy_in = True
                if stop_at_copy_in:
                    return res
            elif tag == b"Z":
                res.statuses.append(payload[:1].decode("ascii"))
                return res

    def query(self, sql):
        self._send(b"Q", sql.encode() + b"\x00")
        return self._read(stop_at_copy_in=True)

    def copy_data(self, data):
        self._send(b"d", data)

    def copy_done(self):
        self._send(b"c", b"")
        return self._read()

    def copy_fail(self, reason):
        self._send(b"f", reason.encode() + b"\x00")
        return self._read()


@contextmanager
def c_server(extra_options=""):
    initdb = os.environ["BLOOD_DIFF_INITDB"]
    pg_ctl = os.environ["BLOOD_DIFF_PG_CTL"]
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        port = differential.free_port()
        sock_dir = Path(tempfile.mkdtemp(prefix="pgt-", dir="/tmp"))
        cdata = td / "cdata"
        started = False
        try:
            init = differential.run([
                initdb, "-D", str(cdata), "--no-locale", "-E", "UTF8",
                "-A", "trust", "-U", "postgres",
            ])
            if init.returncode != 0:
                raise RuntimeError(init.stderr)
            options = f"-p {port} -h 127.0.0.1 -k {sock_dir}"
            if extra_options:
                options = f"{options} {extra_options}"
            start = differential.run([
                pg_ctl, "-D", str(cdata),
                "-o", options,
                "-l", str(td / "pg.log"), "-w", "start",
            ])
            if start.returncode != 0:
                raise RuntimeError(start.stderr)
            started = True
            differential.wait_port(port)
            yield port
        finally:
            if started:
                differential.run([pg_ctl, "-D", str(cdata), "-m", "immediate", "stop"])
            shutil.rmtree(sock_dir, ignore_errors=True)


@contextmanager
def blood_server(extra_env=None):
    with tempfile.TemporaryDirectory() as td:
        port = differential.free_port()
        env = os.environ.copy()
        env["BLOOD_PG_PORT"] = str(port)
        env["BLOOD_PG_DATA"] = str(Path(td) / "blooddata")
        if extra_env:
            env.update(extra_env)
        log_path = Path(td) / "blood.log"
        with open(log_path, "w") as log:
            proc = subprocess.Popen(
                [os.environ["BLOOD_DIFF_BLOOD_BIN"]],
                env=env, stdout=log, stderr=subprocess.STDOUT,
            )
            try:
                try:
                    differential.wait_port(port)
                except RuntimeError as exc:
                    raise RuntimeError(
                        f"blood server failed to start: {log_path.read_text(errors='replace')}"
                    ) from exc
                yield port
            finally:
                proc.terminate()
                try:
                    proc.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait()


def available_servers():
    servers = []
    if env_bins("BLOOD_DIFF_INITDB", "BLOOD_DIFF_PG_CTL"):
        servers.append(("c", c_server))
    if os.environ.get("BLOOD_DIFF_BLOOD_BIN"):
        servers.append(("blood", blood_server))
    return servers


@unittest.skipUnless(
    env_bins("BLOOD_DIFF_INITDB", "BLOOD_DIFF_PG_CTL")
    or os.environ.get("BLOOD_DIFF_BLOOD_BIN"),
    "set BLOOD_DIFF_INITDB/PG_CTL and/or BLOOD_DIFF_BLOOD_BIN to run COPY protocol integration test",
)
class CopyTransactionIntegrationTests(unittest.TestCase):
    def run_for_each_server(self, check):
        for name, server in available_servers():
            with self.subTest(server=name), server() as port:
                conn = PgConn(port)
                try:
                    setup = conn.query("CREATE TABLE copy_tx (id integer)")
                    self.assertEqual(setup.errors, [])
                    check(conn)
                finally:
                    conn.close()

    def assert_error(self, res, code, status):
        self.assertEqual([e.get("C") for e in res.errors], [code], res.errors)
        self.assertEqual(res.statuses, [status])
        self.assertFalse(res.copy_in)

    def test_copy_from_error_aborts_transaction_and_rolls_back(self):
        def check(conn):
            res = conn.query("BEGIN")
            self.assertEqual(res.tags, ["BEGIN"])
            self.assertEqual(res.statuses, ["T"])
            res = conn.query("INSERT INTO copy_tx VALUES (1)")
            self.assertEqual(res.tags, ["INSERT 0 1"])
            self.assertEqual(res.statuses, ["T"])
            res = conn.query("COPY copy_tx FROM STDIN")
            self.assertTrue(res.copy_in)
            self.assertEqual(res.errors, [])
            conn.copy_data(b"2\nnot-an-int\n")
            self.assert_error(conn.copy_done(), "22P02", "E")
            self.assert_error(conn.query("SELECT count(*) FROM copy_tx"), "25P02", "E")
            res = conn.query("COMMIT")
            self.assertEqual(res.tags, ["ROLLBACK"])
            self.assertEqual(res.statuses, ["I"])
            res = conn.query("SELECT count(*) FROM copy_tx")
            self.assertEqual(res.errors, [])
            self.assertEqual(res.tags, ["SELECT 1"])
            self.assertEqual(res.rows, [[b"0"]])
            self.assertEqual(res.statuses, ["I"])
        self.run_for_each_server(check)

    def test_copy_fail_aborts_transaction_and_rolls_back(self):
        def check(conn):
            res = conn.query("BEGIN")
            self.assertEqual(res.statuses, ["T"])
            res = conn.query("COPY copy_tx FROM STDIN")
            self.assertTrue(res.copy_in)
            self.assert_error(conn.copy_fail("client aborted"), "57014", "E")
            res = conn.query("ROLLBACK")
            self.assertEqual(res.tags, ["ROLLBACK"])
            self.assertEqual(res.statuses, ["I"])
            res = conn.query("SELECT count(*) FROM copy_tx")
            self.assertEqual(res.errors, [])
            self.assertEqual(res.rows, [[b"0"]])
            self.assertEqual(res.statuses, ["I"])
        self.run_for_each_server(check)

    def test_bad_copy_option_keeps_connection_usable_and_failed_tx_rejects_copy(self):
        def check(conn):
            res = conn.query("COPY copy_tx FROM STDIN WITH (BOGUS 'x')")
            self.assert_error(res, "42601", "I")
            res = conn.query("SELECT 1")
            self.assertEqual(res.errors, [])
            self.assertEqual(res.rows, [[b"1"]])
            self.assertEqual(res.statuses, ["I"])

            res = conn.query("BEGIN")
            self.assertEqual(res.statuses, ["T"])
            res = conn.query("SELECT 'not-an-int'::integer")
            self.assertEqual([e.get("C") for e in res.errors], ["22P02"], res.errors)
            self.assertEqual(res.statuses, ["E"])
            self.assert_error(conn.query("COPY copy_tx FROM STDIN"), "25P02", "E")
            res = conn.query("ROLLBACK")
            self.assertEqual(res.tags, ["ROLLBACK"])
            self.assertEqual(res.statuses, ["I"])
            res = conn.query("SELECT count(*) FROM copy_tx")
            self.assertEqual(res.errors, [])
            self.assertEqual(res.rows, [[b"0"]])
            self.assertEqual(res.statuses, ["I"])
        self.run_for_each_server(check)


if __name__ == "__main__":
    unittest.main()
