#!/usr/bin/env python3
"""Prepared statement and portal lifecycle tests for C and Blood postgresd."""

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
    "set BLOOD_DIFF_INITDB/PG_CTL and/or BLOOD_DIFF_BLOOD_BIN to run prepared lifecycle integration tests",
)
class PreparedLifecycleIntegrationTests(ExtendedIntegrationTestCase):
    def test_duplicate_named_prepared_statement_errors_42p05(self):
        def check(conn):
            conn.parse("dup_stmt", "SELECT 1")
            conn.sync()
            self.assertEqual(read_events(conn), [("parse",), ("ready", "I")])

            conn.parse("dup_stmt", "SELECT 2")
            conn.sync()
            self.assertEqual(
                read_events(conn),
                [("error", "42P05"), ("ready", "I")],
            )

            # The original prepared statement remains usable after the error.
            conn.bind("dup_portal", "dup_stmt")
            conn.execute("dup_portal")
            conn.sync()
            self.assertEqual(read_events(conn), [
                ("bind",),
                ("data", [b"1"]),
                ("command", "SELECT 1"),
                ("ready", "I"),
            ])
        self.run_for_each_server([], check)

    def test_duplicate_named_portal_errors_42p03(self):
        def check(conn):
            conn.parse("pipe_stmt", "SELECT 1")
            conn.bind("pipe_portal", "pipe_stmt")
            conn.bind("pipe_portal", "pipe_stmt")
            conn.sync()
            self.assertEqual(read_events(conn), [
                ("parse",),
                ("bind",),
                ("error", "42P03"),
                ("ready", "I"),
            ])
            res = conn.query("SELECT 1")
            self.assertEqual(res.errors, [])
            self.assertEqual(res.tags, ["SELECT 1"])
            self.assertEqual(res.rows, [[b"1"]])
            self.assertEqual(res.statuses, ["I"])

            res = conn.query("BEGIN")
            self.assertEqual(res.errors, [])
            self.assertEqual(res.tags, ["BEGIN"])
            self.assertEqual(res.statuses, ["T"])

            conn.parse("tx_stmt", "SELECT 1")
            conn.bind("tx_portal", "tx_stmt")
            conn.sync()
            self.assertEqual(read_events(conn), [
                ("parse",),
                ("bind",),
                ("ready", "T"),
            ])

            conn.bind("tx_portal", "tx_stmt")
            conn.sync()
            self.assertEqual(
                read_events(conn),
                [("error", "42P03"), ("ready", "E")],
            )
            self.assert_single_error(conn.query("SELECT 1"), "25P02", "E")
            res = conn.query("ROLLBACK")
            self.assertEqual(res.errors, [])
            self.assertEqual(res.tags, ["ROLLBACK"])
            self.assertEqual(res.statuses, ["I"])
        self.run_for_each_server([], check)

    def test_completed_insert_portal_execute_twice_errors_55000_and_rolls_back(self):
        def check(conn):
            res = conn.query("BEGIN")
            self.assertEqual(res.errors, [])
            self.assertEqual(res.tags, ["BEGIN"])
            self.assertEqual(res.statuses, ["T"])

            conn.parse(
                "ins_stmt",
                "INSERT INTO prepared_lifecycle_rows (id) VALUES ($1)",
                [23],
            )
            conn.bind("ins_portal", "ins_stmt", [b"1"])
            conn.execute("ins_portal")
            conn.sync()
            self.assertEqual(read_events(conn), [
                ("parse",),
                ("bind",),
                ("command", "INSERT 0 1"),
                ("ready", "T"),
            ])

            conn.execute("ins_portal")
            conn.sync()
            self.assertEqual(
                read_events(conn),
                [("error", "55000"), ("ready", "E")],
            )
            self.assert_single_error(conn.query("SELECT 1"), "25P02", "E")

            res = conn.query("COMMIT")
            self.assertEqual(res.errors, [])
            self.assertEqual(res.tags, ["ROLLBACK"])
            self.assertEqual(res.statuses, ["I"])
            self.assert_count(conn, "prepared_lifecycle_rows", 0)
        self.run_for_each_server(
            ["CREATE TABLE prepared_lifecycle_rows (id integer)"],
            check,
        )

    def test_simple_transaction_end_invalidates_named_portals(self):
        def check(conn):
            for end_command in ("COMMIT", "ROLLBACK"):
                with self.subTest(end_command=end_command):
                    res = conn.query("BEGIN")
                    self.assertEqual(res.errors, [])
                    self.assertEqual(res.tags, ["BEGIN"])
                    self.assertEqual(res.statuses, ["T"])

                    statement = f"{end_command.lower()}_stmt"
                    portal = f"{end_command.lower()}_portal"
                    conn.parse(statement, "SELECT 1")
                    conn.bind(portal, statement)
                    conn.sync()
                    self.assertEqual(read_events(conn), [
                        ("parse",),
                        ("bind",),
                        ("ready", "T"),
                    ])

                    res = conn.query(end_command)
                    self.assertEqual(res.errors, [])
                    self.assertEqual(res.tags, [end_command])
                    self.assertEqual(res.statuses, ["I"])

                    conn.execute(portal)
                    conn.sync()
                    self.assertEqual(
                        read_events(conn),
                        [("error", "34000"), ("ready", "I")],
                    )

                    # Named prepared statements outlive the portal.
                    conn.bind(f"{portal}_fresh", statement)
                    conn.execute(f"{portal}_fresh")
                    conn.sync()
                    self.assertEqual(read_events(conn), [
                        ("bind",),
                        ("data", [b"1"]),
                        ("command", "SELECT 1"),
                        ("ready", "I"),
                    ])
        self.run_for_each_server([], check)

    def test_simple_query_erases_unnamed_prepared_statement(self):
        def check(conn):
            conn.parse("", "SELECT 1")
            conn.sync()
            self.assertEqual(read_events(conn), [("parse",), ("ready", "I")])

            res = conn.query("SELECT 2")
            self.assertEqual(res.errors, [])
            self.assertEqual(res.tags, ["SELECT 1"])
            self.assertEqual(res.rows, [[b"2"]])
            self.assertEqual(res.statuses, ["I"])

            conn.bind("", "")
            conn.execute("")
            conn.sync()
            self.assertEqual(
                read_events(conn),
                [("error", "26000"), ("ready", "I")],
            )
        self.run_for_each_server([], check)

    def test_bind_parameter_and_format_count_errors_08p01(self):
        def check(conn):
            conn.parse("one_param", "SELECT $1::integer", [23])
            conn.sync()
            self.assertEqual(read_events(conn), [("parse",), ("ready", "I")])

            conn.bind("too_many_params", "one_param", [b"1", b"2"])
            conn.sync()
            self.assertEqual(
                read_events(conn),
                [("error", "08P01"), ("ready", "I")],
            )

            conn.bind("too_few_params", "one_param", [])
            conn.sync()
            self.assertEqual(
                read_events(conn),
                [("error", "08P01"), ("ready", "I")],
            )

            conn.bind(
                "too_many_param_formats",
                "one_param",
                [b"1"],
                [0, 0],
            )
            conn.sync()
            self.assertEqual(
                read_events(conn),
                [("error", "08P01"), ("ready", "I")],
            )

            conn.bind(
                "too_many_result_formats",
                "one_param",
                [b"1"],
                [],
                [0, 0],
            )
            conn.sync()
            self.assertEqual(
                read_events(conn),
                [("error", "08P01"), ("ready", "I")],
            )

            conn.parse(
                "two_params",
                "SELECT $1::integer + $2::integer",
                [23, 23],
            )
            conn.sync()
            self.assertEqual(read_events(conn), [("parse",), ("ready", "I")])

            conn.bind(
                "three_formats_two_params",
                "two_params",
                [b"1", b"2"],
                [0, 0, 0],
            )
            conn.sync()
            self.assertEqual(
                read_events(conn),
                [("error", "08P01"), ("ready", "I")],
            )

            conn.bind("valid_portal", "one_param", [b"7"], [], [])
            conn.execute("valid_portal")
            conn.sync()
            self.assertEqual(read_events(conn), [
                ("bind",),
                ("data", [b"7"]),
                ("command", "SELECT 1"),
                ("ready", "I"),
            ])
        self.run_for_each_server([], check)


if __name__ == "__main__":
    unittest.main()
