#!/usr/bin/env python3
"""Standalone SQL VALUES wire and result tests for C and Blood postgresd."""

import os
from pathlib import Path
import struct
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_copy_transactions as harness
from test_extended_recovery import (
    ExtendedIntegrationTestCase,
    field_shape,
    read_events,
)


COLUMN1_INT4 = [("column1", 23, 4, -1, 0)]
COLUMN1_INT8 = [("column1", 20, 8, -1, 0)]
COLUMN1_TEXT = [("column1", 25, -1, -1, 0)]
COLUMN1_NUMERIC = [("column1", 1700, -1, -1, 0)]
COLUMNS_INT4_TEXT = [
    ("column1", 23, 4, -1, 0),
    ("column2", 25, -1, -1, 0),
]
ID_LABEL = [
    ("id", 23, 4, -1, 0),
    ("label", 25, -1, -1, 0),
]
GROUPED = [
    ("k", 23, 4, -1, 0),
    ("count", 20, 8, -1, 0),
]


@unittest.skipUnless(
    harness.env_bins("BLOOD_DIFF_INITDB", "BLOOD_DIFF_PG_CTL")
    or os.environ.get("BLOOD_DIFF_BLOOD_BIN"),
    "set BLOOD_DIFF_INITDB/PG_CTL and/or BLOOD_DIFF_BLOOD_BIN to run "
    "VALUES integration tests",
)
class ValuesWireIntegrationTests(ExtendedIntegrationTestCase):
    def assert_result(self, res, tag, shape, rows, status="I"):
        self.assertEqual(res.errors, [], res.errors)
        self.assertEqual(res.statuses, [status])
        self.assertEqual(res.tags, [tag])
        self.assertEqual(len(res.fields), 1, res.fields)
        self.assertEqual(field_shape(res.fields[0]), shape)
        self.assertEqual(res.rows, rows)

    def assert_command(self, res, tag, status="I"):
        self.assertEqual(res.errors, [], res.errors)
        self.assertEqual(res.statuses, [status])
        self.assertEqual(res.tags, [tag])
        self.assertEqual(res.fields, [])
        self.assertEqual(res.rows, [])

    def test_standalone_values_column_names_and_inferred_types(self):
        def check(conn):
            for sql, tag, shape, rows in [
                (
                    "VALUES (1, 'a'), (2, 'b')",
                    "SELECT 2",
                    COLUMNS_INT4_TEXT,
                    [[b"1", b"a"], [b"2", b"b"]],
                ),
                (
                    "VALUES (NULL), ('abc')",
                    "SELECT 2",
                    COLUMN1_TEXT,
                    [[None], [b"abc"]],
                ),
                (
                    "VALUES (NULL), (1)",
                    "SELECT 2",
                    COLUMN1_INT4,
                    [[None], [b"1"]],
                ),
                (
                    "VALUES (1::bigint), (2), (NULL)",
                    "SELECT 3",
                    COLUMN1_INT8,
                    [[b"1"], [b"2"], [None]],
                ),
                (
                    "VALUES (1::numeric), (NUMERIC '2.5')",
                    "SELECT 2",
                    COLUMN1_NUMERIC,
                    [[b"1"], [b"2.5"]],
                ),
                (
                    "VALUES (1::numeric), ('2.5')",
                    "SELECT 2",
                    COLUMN1_NUMERIC,
                    [[b"1"], [b"2.5"]],
                ),
                (
                    "VALUES (NULL, 'a'), (1, 'b')",
                    "SELECT 2",
                    COLUMNS_INT4_TEXT,
                    [[None, b"a"], [b"1", b"b"]],
                ),
            ]:
                with self.subTest(sql=sql):
                    self.assert_result(conn.query(sql), tag, shape, rows)

        self.run_for_each_server([], check)

    def test_ordering_pagination_alias_list_and_cte_body(self):
        def check(conn):
            for sql, tag, shape, rows in [
                (
                    "VALUES (3, 'c'), (1, 'a'), (4, 'd'), (2, 'b') "
                    "ORDER BY column1 DESC LIMIT 2 OFFSET 1",
                    "SELECT 2",
                    COLUMNS_INT4_TEXT,
                    [[b"3", b"c"], [b"2", b"b"]],
                ),
                (
                    "SELECT * FROM (VALUES (2, 'b'), (1, 'a')) "
                    "AS v(id, label) ORDER BY id",
                    "SELECT 2",
                    ID_LABEL,
                    [[b"1", b"a"], [b"2", b"b"]],
                ),
                (
                    "SELECT column1, column2 FROM (VALUES (2, 'b'), (1, 'a')) "
                    "AS v ORDER BY column1",
                    "SELECT 2",
                    COLUMNS_INT4_TEXT,
                    [[b"1", b"a"], [b"2", b"b"]],
                ),
                (
                    "WITH v(id, label) AS (VALUES (2, 'b'), (1, 'a')) "
                    "SELECT id, label FROM v ORDER BY id",
                    "SELECT 2",
                    ID_LABEL,
                    [[b"1", b"a"], [b"2", b"b"]],
                ),
                (
                    "WITH v AS (VALUES (2, 'b'), (1, 'a')) "
                    "SELECT column1, column2 FROM v ORDER BY column1",
                    "SELECT 2",
                    COLUMNS_INT4_TEXT,
                    [[b"1", b"a"], [b"2", b"b"]],
                ),
            ]:
                with self.subTest(sql=sql):
                    self.assert_result(conn.query(sql), tag, shape, rows)

        self.run_for_each_server([], check)

    def test_join_group_by_and_union_all_over_values(self):
        def check(conn):
            self.assert_result(
                conn.query(
                    "SELECT a.k, count(*) "
                    "FROM (VALUES (1), (2), (1)) AS a(k) "
                    "JOIN (VALUES (1, 'x'), (1, 'y'), (2, 'z')) AS b(k, label) "
                    "ON a.k = b.k GROUP BY a.k ORDER BY a.k"
                ),
                "SELECT 2",
                GROUPED,
                [[b"1", b"4"], [b"2", b"1"]],
            )
            self.assert_result(
                conn.query(
                    "VALUES (1, 'a') UNION ALL VALUES (2, 'b') "
                    "ORDER BY column1"
                ),
                "SELECT 2",
                COLUMNS_INT4_TEXT,
                [[b"1", b"a"], [b"2", b"b"]],
            )
            self.assert_result(
                conn.query(
                    "VALUES (1::int) UNION ALL VALUES (2::bigint) "
                    "ORDER BY column1"
                ),
                "SELECT 2",
                COLUMN1_INT8,
                [[b"1"], [b"2"]],
            )

        self.run_for_each_server([], check)

    def test_prepare_and_execute_values(self):
        def check(conn):
            self.assert_command(
                conn.query(
                    "PREPARE values_prepared AS "
                    "VALUES ($1, $2), (1, 'a')"
                ),
                "PREPARE",
            )
            self.assert_result(
                conn.query("EXECUTE values_prepared(2, 'b')"),
                "SELECT 2",
                COLUMNS_INT4_TEXT,
                [[b"2", b"b"], [b"1", b"a"]],
            )
            self.assert_result(
                conn.query("EXECUTE values_prepared(NULL, 'c')"),
                "SELECT 2",
                COLUMNS_INT4_TEXT,
                [[None, b"c"], [b"1", b"a"]],
            )
            self.assert_command(
                conn.query("DEALLOCATE values_prepared"),
                "DEALLOCATE",
            )

        self.run_for_each_server([], check)

    def test_extended_describe_and_binary_bind_infers_parameters(self):
        def check(conn):
            conn.parse("values_stmt", "VALUES ($1, $2), (1, 'a')")
            conn.describe("S", "values_stmt")
            conn.bind(
                "values_portal",
                "values_stmt",
                [struct.pack("!i", 7), b"hi"],
                [1, 1],
            )
            conn.describe("P", "values_portal")
            conn.execute("values_portal")
            conn.sync()
            self.assertEqual(read_events(conn, field_shape=field_shape), [
                ("parse",),
                ("parameters", [23, 25]),
                ("row_description", COLUMNS_INT4_TEXT),
                ("bind",),
                ("row_description", COLUMNS_INT4_TEXT),
                ("data", [b"7", b"hi"]),
                ("data", [b"1", b"a"]),
                ("command", "SELECT 2"),
                ("ready", "I"),
            ])

        self.run_for_each_server([], check)

    def test_values_negative_cases(self):
        def check(conn):
            for sql, code in [
                ("VALUES (1), (2, 3)", "42601"),
                ("VALUES (DEFAULT)", "42601"),
                ("VALUES (1, DEFAULT)", "42601"),
                ("VALUES (1), (true)", "42804"),
                ("VALUES (1::int), (DATE '2020-01-01')", "42804"),
                ("VALUES (1), ('a')", "22P02"),
                ("VALUES (1) ORDER BY missing", "42703"),
                ("VALUES (1) ORDER BY 2", "42P10"),
                ("VALUES (1) ORDER BY 1 NULLS", "42601"),
            ]:
                with self.subTest(sql=sql):
                    self.assert_single_error(conn.query(sql), code, "I")
                    conn.parse("", sql)
                    conn.sync()
                    self.assertEqual(read_events(conn), [
                        ("error", code),
                        ("ready", "I"),
                    ])
            res = conn.query("SELECT 1")
            self.assertEqual(res.errors, [], res.errors)
            self.assertEqual(res.tags, ["SELECT 1"])
            self.assertEqual(res.rows, [[b"1"]])
            self.assertEqual(res.statuses, ["I"])

        self.run_for_each_server([], check)


if __name__ == "__main__":
    unittest.main()
