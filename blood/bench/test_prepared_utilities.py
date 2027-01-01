#!/usr/bin/env python3
"""Prepared statement and utility interaction tests for C and Blood postgresd."""

import os
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_copy_transactions as harness
from test_extended_recovery import (
    ExtendedIntegrationTestCase,
    read_events,
)


@unittest.skipUnless(
    harness.env_bins("BLOOD_DIFF_INITDB", "BLOOD_DIFF_PG_CTL")
    or os.environ.get("BLOOD_DIFF_BLOOD_BIN"),
    "set BLOOD_DIFF_INITDB/PG_CTL and/or BLOOD_DIFF_BLOOD_BIN to run "
    "prepared utility integration tests",
)
class PreparedUtilityIntegrationTests(ExtendedIntegrationTestCase):
    def assert_command(self, res, tag, status="I"):
        self.assertEqual(res.errors, [], res.errors)
        self.assertEqual(res.statuses, [status])
        self.assertEqual(res.tags, [tag])
        self.assertEqual(res.fields, [])
        self.assertEqual(res.rows, [])

    def assert_error(self, res, code, status="I"):
        self.assertEqual([e.get("C") for e in res.errors], [code], res.errors)
        self.assertEqual(res.statuses, [status])
        self.assertEqual(res.tags, [])
        self.assertEqual(res.fields, [])
        self.assertEqual(res.rows, [])

    def assert_select_one(self, res, row, status="I"):
        self.assertEqual(res.errors, [], res.errors)
        self.assertEqual(res.statuses, [status])
        self.assertEqual(res.tags, ["SELECT 1"])
        self.assertEqual(res.rows, [[row]])

    def parse_ok(self, conn, name, sql):
        conn.parse(name, sql)
        conn.sync()
        self.assertEqual(read_events(conn), [("parse",), ("ready", "I")])

    def test_simple_query_lex_error_invalidates_named_portal(self):
        def check(conn):
            conn.parse("s", "SELECT 1")
            conn.bind("p", "s")
            conn.sync()
            self.assertEqual(read_events(conn), [
                ("parse",),
                ("bind",),
                ("ready", "I"),
            ])

            res = conn.query("SELECT 'unterminated")
            self.assert_error(res, "42601")

            conn.execute("p")
            conn.sync()
            self.assertEqual(read_events(conn), [
                ("error", "34000"),
                ("ready", "I"),
            ])
        self.run_for_each_server([], check)

    def test_unnamed_statement_survives_extended_deallocate_all(self):
        def check(conn):
            conn.parse("", "SELECT 1")
            conn.sync()
            self.assertEqual(read_events(conn), [("parse",), ("ready", "I")])

            conn.parse("dealloc", "DEALLOCATE ALL")
            conn.bind("dealloc_portal", "dealloc")
            conn.execute("dealloc_portal")
            conn.sync()
            self.assertEqual(read_events(conn), [
                ("parse",),
                ("bind",),
                ("command", "DEALLOCATE ALL"),
                ("ready", "I"),
            ])

            conn.bind("", "")
            conn.execute("")
            conn.sync()
            self.assertEqual(read_events(conn), [
                ("bind",),
                ("data", [b"1"]),
                ("command", "SELECT 1"),
                ("ready", "I"),
            ])
        self.run_for_each_server([], check)

    def test_prepared_select_star_after_rename_column_errors_0a000(self):
        def check(conn):
            self.assert_command(conn.query("PREPARE p AS SELECT * FROM t"), "PREPARE")
            self.assert_command(
                conn.query("ALTER TABLE t RENAME COLUMN a TO b"),
                "ALTER TABLE",
            )
            self.assert_error(conn.query("EXECUTE p"), "0A000")
        self.run_for_each_server(["CREATE TABLE t (a integer)"], check)

    def test_sql_execute_of_protocol_prepared_utilities(self):
        def check(conn):
            self.assert_command(conn.query("PREPARE q AS SELECT 1"), "PREPARE")

            self.parse_ok(conn, "exec_q", "EXECUTE q")
            self.assert_select_one(conn.query("EXECUTE exec_q"), b"1")

            self.parse_ok(conn, "prep_b", "PREPARE b AS SELECT 2")
            self.assert_command(conn.query("EXECUTE prep_b"), "PREPARE")
            self.assert_select_one(conn.query("EXECUTE b"), b"2")

            self.parse_ok(conn, "dealloc_b", "DEALLOCATE b")
            self.assert_command(conn.query("EXECUTE dealloc_b"), "DEALLOCATE")
            self.assert_error(conn.query("EXECUTE b"), "26000")

            self.parse_ok(conn, "empty", "")
            self.assert_command(conn.query("EXECUTE empty"), "EXECUTE")
        self.run_for_each_server([], check)

    def test_keyword_named_prepare_can_be_deallocated(self):
        def check(conn):
            self.assert_command(conn.query("PREPARE prepare AS SELECT 1"), "PREPARE")
            self.assert_command(conn.query("DEALLOCATE prepare"), "DEALLOCATE")
            self.assert_error(conn.query("EXECUTE prepare"), "26000")
        self.run_for_each_server([], check)

    def test_protocol_execute_of_sql_execute_after_deallocate_errors_26000(self):
        def check(conn):
            self.assert_command(conn.query("PREPARE q AS SELECT 3"), "PREPARE")
            self.parse_ok(conn, "exec", "EXECUTE q")
            self.assert_command(conn.query("DEALLOCATE q"), "DEALLOCATE")

            # Bind completes, then Execute observes the deallocation in the
            # same implicit transaction before Sync.
            conn.bind("exec_portal", "exec")
            conn.execute("exec_portal")
            conn.sync()
            self.assertEqual(read_events(conn), [
                ("bind",),
                ("error", "26000"),
                ("ready", "I"),
            ])
        self.run_for_each_server([], check)


if __name__ == "__main__":
    unittest.main()
