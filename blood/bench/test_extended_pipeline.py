#!/usr/bin/env python3
"""Extended-protocol pipeline and implicit transaction tests for C and Blood postgresd."""

import os
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_copy_transactions as harness
from test_extended_recovery import ExtendedConn


def read_events(conn, until_ready=False, count=None):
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
        elif tag == b"E":
            events.append(("error", harness.parse_error(payload).get("C")))
        elif tag == b"C":
            events.append(("command", payload.rstrip(b"\x00").decode("utf-8", "replace")))
        elif tag == b"T":
            fields = harness.parse_row_description(payload)
            events.append(("row_description", [(f[0], f[3]) for f in fields]))
        elif tag == b"D":
            events.append(("data", harness.parse_data_row(payload)))
        elif tag == b"Z":
            events.append(("ready", payload[:1].decode("ascii")))
            if until_ready:
                break
        else:
            events.append((tag.decode("ascii", "replace"), payload))
    return events


@unittest.skipUnless(
    harness.env_bins("BLOOD_DIFF_INITDB", "BLOOD_DIFF_PG_CTL")
    or os.environ.get("BLOOD_DIFF_BLOOD_BIN"),
    "set BLOOD_DIFF_INITDB/PG_CTL and/or BLOOD_DIFF_BLOOD_BIN to run extended pipeline integration tests",
)
class ExtendedPipelineIntegrationTests(unittest.TestCase):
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

    def test_implicit_pipeline_rolls_back_first_insert_on_duplicate(self):
        def check(conn, port):
            conn.parse("", "INSERT INTO ext_pipe_dup (id) VALUES ($1)", [23])
            conn.bind("", "", [b"1"])
            conn.execute("")
            conn.parse("", "INSERT INTO ext_pipe_dup (id) VALUES ($1)", [23])
            conn.bind("", "", [b"1"])
            conn.execute("")
            conn.sync()
            self.assertEqual(read_events(conn, until_ready=True), [
                ("parse",),
                ("bind",),
                ("command", "INSERT 0 1"),
                ("parse",),
                ("bind",),
                ("error", "23505"),
                ("ready", "I"),
            ])
            self.assert_count(conn, "ext_pipe_dup", 0)
            res = conn.query("SELECT 1")
            self.assertEqual(res.errors, [])
            self.assertEqual(res.tags, ["SELECT 1"])
            self.assertEqual(res.rows, [[b"1"]])
            self.assertEqual(res.statuses, ["I"])

        self.run_for_each_server([
            "CREATE TABLE ext_pipe_dup (id integer PRIMARY KEY)",
        ], check)

    def test_implicit_pipeline_rolls_back_first_insert_on_bind_error(self):
        def check(conn, port):
            conn.parse("", "INSERT INTO ext_pipe_bind (id) VALUES ($1)", [23])
            conn.bind("", "", [b"1"])
            conn.execute("")
            conn.parse("", "INSERT INTO ext_pipe_bind (id) VALUES ($1)", [23])
            conn.bind("", "", [b"not-an-int"])
            conn.execute("")
            conn.parse("", "INSERT INTO ext_pipe_bind (id) VALUES ($1)", [23])
            conn.bind("", "", [b"2"])
            conn.execute("")
            conn.sync()
            self.assertEqual(read_events(conn, until_ready=True), [
                ("parse",),
                ("bind",),
                ("command", "INSERT 0 1"),
                ("parse",),
                ("error", "22P02"),
                ("ready", "I"),
            ])
            self.assert_count(conn, "ext_pipe_bind", 0)
            res = conn.query("SELECT 1")
            self.assertEqual(res.errors, [])
            self.assertEqual(res.tags, ["SELECT 1"])
            self.assertEqual(res.rows, [[b"1"]])
            self.assertEqual(res.statuses, ["I"])

        self.run_for_each_server([
            "CREATE TABLE ext_pipe_bind (id integer PRIMARY KEY)",
        ], check)

    def test_implicit_pipeline_visibility_after_flush_then_sync(self):
        def check(conn, port):
            other = ExtendedConn(port)
            try:
                conn.parse("", "INSERT INTO ext_pipe_vis (id) VALUES ($1)", [23])
                conn.bind("", "", [b"7"])
                conn.execute("")
                conn._send(b"H", b"")
                self.assertEqual(read_events(conn, count=3), [
                    ("parse",),
                    ("bind",),
                    ("command", "INSERT 0 1"),
                ])
                self.assert_count(other, "ext_pipe_vis", 0)

                conn.sync()
                self.assertEqual(read_events(conn, until_ready=True), [
                    ("ready", "I"),
                ])
                self.assert_count(other, "ext_pipe_vis", 1)
            finally:
                other.close()

        self.run_for_each_server([
            "CREATE TABLE ext_pipe_vis (id integer PRIMARY KEY)",
        ], check)

    def test_explicit_transaction_stays_open_through_sync_and_failed_status(self):
        def check(conn, port):
            other = ExtendedConn(port)
            try:
                conn.parse("begin_stmt", "BEGIN")
                conn.bind("begin_portal", "begin_stmt")
                conn.execute("begin_portal")
                conn.sync()
                self.assertEqual(read_events(conn, until_ready=True), [
                    ("parse",),
                    ("bind",),
                    ("command", "BEGIN"),
                    ("ready", "T"),
                ])

                conn.parse("ins_stmt", "INSERT INTO ext_pipe_tx (id) VALUES ($1)", [23])
                conn.bind("ins_portal", "ins_stmt", [b"9"])
                conn.execute("ins_portal")
                conn._send(b"H", b"")
                self.assertEqual(read_events(conn, count=3), [
                    ("parse",),
                    ("bind",),
                    ("command", "INSERT 0 1"),
                ])
                self.assert_count(other, "ext_pipe_tx", 0)

                conn.sync()
                self.assertEqual(read_events(conn, until_ready=True), [
                    ("ready", "T"),
                ])
                self.assert_count(other, "ext_pipe_tx", 0)

                conn.parse("bad_stmt", "SELECT $1::integer", [23])
                conn.bind("bad_portal", "bad_stmt", [b"nope"])
                conn.execute("bad_portal")
                conn.sync()
                self.assertEqual(read_events(conn, until_ready=True), [
                    ("parse",),
                    ("error", "22P02"),
                    ("ready", "E"),
                ])

                self.assert_single_error(conn.query("SELECT 1"), "25P02", "E")
                res = conn.query("COMMIT")
                self.assertEqual(res.errors, [])
                self.assertEqual(res.tags, ["ROLLBACK"])
                self.assertEqual(res.statuses, ["I"])
                self.assert_count(other, "ext_pipe_tx", 0)
            finally:
                other.close()

        self.run_for_each_server([
            "CREATE TABLE ext_pipe_tx (id integer PRIMARY KEY)",
        ], check)

    def test_simple_query_before_sync_ends_implicit_transaction(self):
        def check(conn, port):
            other = ExtendedConn(port)
            try:
                conn.parse("", "INSERT INTO ext_pipe_simple (id) VALUES ($1)", [23])
                conn.bind("", "", [b"5"])
                conn.execute("")
                conn._send(b"Q", b"SELECT count(*) FROM ext_pipe_simple\x00")
                self.assertEqual(read_events(conn, until_ready=True), [
                    ("parse",),
                    ("bind",),
                    ("command", "INSERT 0 1"),
                    ("row_description", [("count", 20)]),
                    ("data", [b"1"]),
                    ("command", "SELECT 1"),
                    ("ready", "I"),
                ])
                self.assert_count(other, "ext_pipe_simple", 1)

                conn.sync()
                self.assertEqual(read_events(conn, until_ready=True), [
                    ("ready", "I"),
                ])
                self.assert_count(conn, "ext_pipe_simple", 1)
            finally:
                other.close()

        self.run_for_each_server([
            "CREATE TABLE ext_pipe_simple (id integer PRIMARY KEY)",
        ], check)

    def test_disconnect_after_flush_rolls_back_implicit_transaction(self):
        def check(conn, port):
            conn.parse("", "INSERT INTO ext_pipe_disc (id) VALUES ($1)", [23])
            conn.bind("", "", [b"8"])
            conn.execute("")
            conn._send(b"H", b"")
            self.assertEqual(read_events(conn, count=3), [
                ("parse",),
                ("bind",),
                ("command", "INSERT 0 1"),
            ])
            conn.sock.close()

            other = ExtendedConn(port)
            try:
                res = other.query("INSERT INTO ext_pipe_disc (id) VALUES (8)")
                self.assertEqual(res.errors, [], res.errors)
                self.assertEqual(res.tags, ["INSERT 0 1"])
                self.assertEqual(res.statuses, ["I"])
                self.assert_count(other, "ext_pipe_disc", 1)
            finally:
                other.close()

        self.run_for_each_server([
            "CREATE TABLE ext_pipe_disc (id integer PRIMARY KEY)",
        ], check)


if __name__ == "__main__":
    unittest.main()
