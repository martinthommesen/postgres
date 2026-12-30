#!/usr/bin/env python3
"""Prepared statement catalog-invalidation tests for C and Blood postgresd."""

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
    "set BLOOD_DIFF_INITDB/PG_CTL and/or BLOOD_DIFF_BLOOD_BIN to run prepared catalog integration tests",
)
class PreparedCatalogIntegrationTests(ExtendedIntegrationTestCase):
    def test_prepared_select_star_after_add_column_errors_0a000_at_bind(self):
        def check(conn):
            conn.parse("star_stmt", "SELECT * FROM prepared_catalog_star")
            conn.sync()
            self.assertEqual(read_events(conn), [
                ("parse",),
                ("ready", "I"),
            ])

            res = conn.query(
                "ALTER TABLE prepared_catalog_star ADD COLUMN note text"
            )
            self.assertEqual(res.errors, [], res.errors)
            self.assertEqual(res.tags, ["ALTER TABLE"])
            self.assertEqual(res.statuses, ["I"])

            conn.bind("star_portal", "star_stmt")
            conn.sync()
            self.assertEqual(read_events(conn), [
                ("error", "0A000"),
                ("ready", "I"),
            ])

            res = conn.query("SELECT id FROM prepared_catalog_star")
            self.assertEqual(res.errors, [], res.errors)
            self.assertEqual(res.tags, ["SELECT 1"])
            self.assertEqual(res.rows, [[b"1"]])
            self.assertEqual(res.statuses, ["I"])

        self.run_for_each_server([
            "CREATE TABLE prepared_catalog_star (id integer)",
            "INSERT INTO prepared_catalog_star VALUES (1)",
        ], check)

    def test_prepared_select_id_remains_valid_after_add_column(self):
        def check(conn):
            conn.parse("id_stmt", "SELECT id FROM prepared_catalog_id")
            conn.sync()
            self.assertEqual(read_events(conn), [
                ("parse",),
                ("ready", "I"),
            ])

            res = conn.query(
                "ALTER TABLE prepared_catalog_id ADD COLUMN note text"
            )
            self.assertEqual(res.errors, [], res.errors)
            self.assertEqual(res.tags, ["ALTER TABLE"])
            self.assertEqual(res.statuses, ["I"])

            conn.bind("id_portal", "id_stmt")
            conn.execute("id_portal")
            conn.sync()
            self.assertEqual(read_events(conn), [
                ("bind",),
                ("data", [b"1"]),
                ("data", [b"2"]),
                ("command", "SELECT 2"),
                ("ready", "I"),
            ])

        self.run_for_each_server([
            "CREATE TABLE prepared_catalog_id (id integer)",
            "INSERT INTO prepared_catalog_id VALUES (1), (2)",
        ], check)

    def test_prepared_query_after_drop_relation_errors_42p01(self):
        def check(conn):
            conn.parse("drop_stmt", "SELECT id FROM prepared_catalog_drop")
            conn.sync()
            self.assertEqual(read_events(conn), [
                ("parse",),
                ("ready", "I"),
            ])

            res = conn.query("DROP TABLE prepared_catalog_drop")
            self.assertEqual(res.errors, [], res.errors)
            self.assertEqual(res.tags, ["DROP TABLE"])
            self.assertEqual(res.statuses, ["I"])

            conn.bind("drop_portal", "drop_stmt")
            conn.execute("drop_portal")
            conn.sync()
            self.assertEqual(read_events(conn), [
                ("error", "42P01"),
                ("ready", "I"),
            ])

        self.run_for_each_server([
            "CREATE TABLE prepared_catalog_drop (id integer)",
        ], check)

    def test_describe_after_uncommitted_create_and_select_in_same_pipeline(self):
        def check(conn):
            conn.parse(
                "create_stmt",
                "CREATE TABLE prepared_catalog_pipe (id integer)",
            )
            conn.bind("create_portal", "create_stmt")
            conn.execute("create_portal")
            conn.parse(
                "select_stmt",
                "SELECT id FROM prepared_catalog_pipe",
            )
            conn.describe("S", "select_stmt")
            conn.bind("select_portal", "select_stmt")
            conn.describe("P", "select_portal")
            conn.execute("select_portal")
            conn.sync()
            self.assertEqual(read_events(conn), [
                ("parse",),
                ("bind",),
                ("command", "CREATE TABLE"),
                ("parse",),
                ("parameters", []),
                ("row_description", [("id", 23)]),
                ("bind",),
                ("row_description", [("id", 23)]),
                ("command", "SELECT 0"),
                ("ready", "I"),
            ])

            res = conn.query("SELECT id FROM prepared_catalog_pipe")
            self.assertEqual(res.errors, [], res.errors)
            self.assertEqual(res.tags, ["SELECT 0"])
            self.assertEqual(res.statuses, ["I"])

        self.run_for_each_server([], check)


if __name__ == "__main__":
    unittest.main()
