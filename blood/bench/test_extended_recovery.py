#!/usr/bin/env python3
"""Optional extended-protocol error recovery tests for C and Blood postgresd."""

import os
from pathlib import Path
import struct
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_copy_transactions as harness


class ExtendedConn(harness.PgConn):
    """Minimal v3 client adding Parse/Bind/Describe/Execute/Sync frames."""

    def parse(self, statement, query, param_types=()):
        payload = statement.encode() + b"\x00" + query.encode() + b"\x00"
        payload += struct.pack("!H", len(param_types))
        payload += b"".join(struct.pack("!I", oid) for oid in param_types)
        self._send(b"P", payload)

    def bind(self, portal, statement, params=(), param_formats=(), result_formats=()):
        payload = portal.encode() + b"\x00" + statement.encode() + b"\x00"
        payload += struct.pack("!H", len(param_formats))
        payload += b"".join(struct.pack("!H", fmt) for fmt in param_formats)
        payload += struct.pack("!H", len(params))
        for value in params:
            if value is None:
                payload += struct.pack("!i", -1)
            else:
                payload += struct.pack("!i", len(value)) + value
        payload += struct.pack("!H", len(result_formats))
        payload += b"".join(struct.pack("!H", fmt) for fmt in result_formats)
        self._send(b"B", payload)

    def describe(self, kind, name):
        self._send(b"D", kind.encode() + name.encode() + b"\x00")

    def execute(self, portal="", max_rows=0):
        self._send(b"E", portal.encode() + b"\x00" + struct.pack("!I", max_rows))

    def sync(self):
        self._send(b"S", b"")

    def read(self):
        return self._read()


def parse_parameter_description(payload):
    count = struct.unpack("!H", payload[:2])[0]
    return [
        struct.unpack("!I", payload[2 + 4 * i:6 + 4 * i])[0]
        for i in range(count)
    ]


def field_shape(fields):
    return [
        (field[0], field[3], field[4], field[5], field[6])
        for field in fields
    ]


def read_events(conn, until_ready=False, count=None, field_shape=None):
    """Read wire frames into compact, exact event tuples."""
    events = []
    while True:
        if count is not None and len(events) >= count:
            break
        tag, payload = conn._frame()
        if tag == b"1":
            events.append(("parse",))
        elif tag == b"2":
            events.append(("bind",))
        elif tag == b"t":
            events.append(("parameters", parse_parameter_description(payload)))
        elif tag == b"T":
            fields = harness.parse_row_description(payload)
            if field_shape is not None:
                shape = field_shape(fields)
            else:
                shape = [(field[0], field[3]) for field in fields]
            events.append(("row_description", shape))
        elif tag == b"n":
            events.append(("no_data",))
        elif tag == b"E":
            events.append(("error", harness.parse_error(payload).get("C")))
        elif tag == b"C":
            events.append((
                "command",
                payload.rstrip(b"\x00").decode("utf-8", "replace"),
            ))
        elif tag == b"D":
            events.append(("data", harness.parse_data_row(payload)))
        elif tag == b"s":
            events.append(("suspended",))
        elif tag == b"Z":
            events.append(("ready", payload[:1].decode("ascii")))
            if until_ready or count is None:
                break
        else:
            events.append((tag.decode("ascii", "replace"), payload))
    return events


class ExtendedIntegrationTestCase(unittest.TestCase):
    def run_for_each_server(self, setup_sql, check, pass_port=False):
        for name, server in harness.available_servers():
            with self.subTest(server=name), server() as port:
                conn = ExtendedConn(port)
                try:
                    for sql in setup_sql:
                        res = conn.query(sql)
                        self.assertEqual(res.errors, [], res.errors)
                    if pass_port:
                        check(conn, port)
                    else:
                        check(conn)
                finally:
                    conn.close()

    def assert_single_error(self, res, code, status):
        self.assertEqual([e.get("C") for e in res.errors], [code], res.errors)
        self.assertEqual(res.statuses, [status])
        self.assertEqual(res.tags, [])

    def assert_count(self, conn, table, count):
        res = conn.query(f"SELECT count(*) FROM {table}")
        self.assertEqual(res.errors, [], res.errors)
        self.assertEqual(res.tags, ["SELECT 1"])
        self.assertEqual(res.rows, [[str(count).encode()]])
        self.assertEqual(res.statuses, ["I"])


@unittest.skipUnless(
    harness.env_bins("BLOOD_DIFF_INITDB", "BLOOD_DIFF_PG_CTL")
    or os.environ.get("BLOOD_DIFF_BLOOD_BIN"),
    "set BLOOD_DIFF_INITDB/PG_CTL and/or BLOOD_DIFF_BLOOD_BIN to run extended recovery integration tests",
)
class ExtendedRecoveryIntegrationTests(ExtendedIntegrationTestCase):
    def test_missing_relation_in_extended_transaction_rolls_back(self):
        def check(conn):
            res = conn.query("BEGIN")
            self.assertEqual(res.tags, ["BEGIN"])
            self.assertEqual(res.statuses, ["T"])
            res = conn.query("INSERT INTO ext_tx (id) VALUES (1)")
            self.assertEqual(res.tags, ["INSERT 0 1"])
            self.assertEqual(res.statuses, ["T"])

            conn.parse("missing", "SELECT id FROM missing_ext_tx WHERE id = $1", [23])
            conn.bind("missing_portal", "missing", [b"1"])
            conn.describe("S", "missing")
            conn.sync()
            self.assertEqual(read_events(conn), [("error", "42P01"), ("ready", "E")])

            res = conn.query("COMMIT")
            self.assertEqual(res.errors, [])
            self.assertEqual(res.tags, ["ROLLBACK"])
            self.assertEqual(res.statuses, ["I"])
            self.assert_count(conn, "ext_tx", 0)
        self.run_for_each_server(["CREATE TABLE ext_tx (id integer)"], check)

    def test_invalid_parameter_in_extended_transaction_recovers_after_rollback(self):
        def check(conn):
            res = conn.query("BEGIN")
            self.assertEqual(res.tags, ["BEGIN"])
            self.assertEqual(res.statuses, ["T"])

            conn.parse("bad", "INSERT INTO ext_tx (id) VALUES ($1)", [23])
            conn.bind("bad_portal", "bad", [b"not-an-int"])
            conn.execute("bad_portal")
            conn.sync()
            self.assert_single_error(conn.read(), "22P02", "E")

            res = conn.query("ROLLBACK")
            self.assertEqual(res.errors, [])
            self.assertEqual(res.tags, ["ROLLBACK"])
            self.assertEqual(res.statuses, ["I"])
            res = conn.query("SELECT 1")
            self.assertEqual(res.errors, [])
            self.assertEqual(res.tags, ["SELECT 1"])
            self.assertEqual(res.rows, [[b"1"]])
            self.assertEqual(res.statuses, ["I"])
            self.assert_count(conn, "ext_tx", 0)
        self.run_for_each_server(["CREATE TABLE ext_tx (id integer)"], check)

    def test_duplicate_insert_skips_pipelined_extended_insert_until_sync(self):
        def check(conn):
            conn.parse("dup", "INSERT INTO ext_dup (id) VALUES ($1)", [23])
            conn.bind("dup_portal", "dup", [b"1"])
            conn.execute("dup_portal")
            conn.parse("after", "INSERT INTO ext_dup (id) VALUES ($1)", [23])
            conn.bind("after_portal", "after", [b"2"])
            conn.execute("after_portal")
            conn._send(b"Q", b"INSERT INTO ext_dup VALUES (3)\x00")
            conn.sync()
            self.assert_single_error(conn.read(), "23505", "I")

            self.assert_count(conn, "ext_dup", 1)
            res = conn.query("SELECT id FROM ext_dup")
            self.assertEqual(res.errors, [])
            self.assertEqual(res.rows, [[b"1"]])
            self.assertEqual(res.statuses, ["I"])
        self.run_for_each_server([
            "CREATE TABLE ext_dup (id integer PRIMARY KEY)",
            "INSERT INTO ext_dup (id) VALUES (1)",
        ], check)


if __name__ == "__main__":
    unittest.main()
