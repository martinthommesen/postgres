#!/usr/bin/env python3
"""Prepared SELECT parameter OID tests for derived sources, VALUES, views and CTEs."""

import os
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_copy_transactions as harness
from test_extended_recovery import (
    ExtendedIntegrationTestCase,
    field_shape,
    read_events,
)


SETUP_SQL = [
    "CREATE TABLE derived_items (id integer, name text, amount bigint)",
    "CREATE VIEW derived_view AS SELECT id, name FROM derived_items",
    "CREATE VIEW derived_view_cols(item_id, item_name) AS "
    "SELECT id, name FROM derived_items",
]

DERIVED_CASES = [
    (
        "SELECT * FROM (SELECT $1::int AS x, $2::text AS y) s "
        "WHERE s.x = $3 AND s.y = $4",
        [23, 25, 23, 25],
    ),
    ("SELECT * FROM (SELECT 1 AS n) s WHERE s.n = $1", [23]),
    (
        "SELECT * FROM (SELECT id, name FROM derived_items) d "
        "WHERE d.id = $1 AND d.name = $2",
        [23, 25],
    ),
    (
        "SELECT * FROM (SELECT id AS ident FROM derived_items) d "
        "WHERE d.ident = $1",
        [23],
    ),
    (
        "SELECT * FROM (SELECT id FROM derived_items) d(ident) "
        "WHERE d.ident = $1",
        [23],
    ),
    (
        "SELECT s.x + 1 FROM (SELECT $1::bigint AS x) s WHERE s.x = $2",
        [20, 20],
    ),
    (
        "SELECT * FROM (SELECT id FROM derived_items WHERE name = $1) d "
        "WHERE d.id = $2",
        [25, 23],
    ),
]

VALUES_CASES = [
    (
        "SELECT * FROM (VALUES ($1::int, $2::text)) v(id, label) "
        "WHERE v.id = $3 AND v.label = $4",
        [23, 25, 23, 25],
    ),
    (
        "SELECT * FROM (VALUES ($1, $2)) v(id, label) "
        "WHERE v.id = $3 AND v.label = $4",
        [25, 25, 25, 25],
    ),
    (
        "SELECT * FROM (VALUES (1, 'a'), ($1, $2)) v(id, label) "
        "WHERE v.id = $3",
        [23, 25, 23],
    ),
    (
        "SELECT * FROM (VALUES ($1, 'a'), (1, 'b')) v(id, label) "
        "WHERE v.id = $2",
        [23, 23],
    ),
    (
        "SELECT * FROM (VALUES (1, 'a')) v "
        "WHERE v.column1 = $1 AND v.column2 = $2",
        [23, 25],
    ),
    (
        "SELECT a.k FROM (VALUES (1), ($1)) a(k) "
        "JOIN (VALUES (2)) b(k) ON a.k = b.k WHERE a.k = $2",
        [23, 23],
    ),
]

VIEW_CASES = [
    (
        "SELECT * FROM derived_view WHERE id = $1 AND name = $2",
        [23, 25],
    ),
    (
        "SELECT * FROM derived_view_cols "
        "WHERE item_id = $1 AND item_name = $2",
        [23, 25],
    ),
    (
        "SELECT * FROM (SELECT * FROM derived_view) v WHERE v.id = $1",
        [23],
    ),
    (
        "SELECT * FROM derived_view v "
        "JOIN (SELECT $1::int AS id) d ON v.id = d.id "
        "WHERE v.name = $2",
        [23, 25],
    ),
    (
        "SELECT * FROM derived_view v "
        "JOIN derived_view_cols c ON v.id = c.item_id "
        "WHERE c.item_name = $1",
        [25],
    ),
]

CTE_CASES = [
    ("WITH c AS (SELECT $1::int AS x) SELECT 1", [23]),
    (
        "WITH c AS (SELECT $1::int AS x) SELECT * FROM c WHERE x = $2",
        [23, 23],
    ),
    ("WITH c(x) AS (SELECT 1) SELECT * FROM c WHERE x = $1", [23]),
    (
        "WITH c(a, b) AS (VALUES (1, 'x')) SELECT * FROM c "
        "WHERE a = $1 AND b = $2",
        [23, 25],
    ),
    (
        "WITH c AS (SELECT id, name FROM derived_items) SELECT * FROM c "
        "WHERE c.id = $1 AND c.name = $2",
        [23, 25],
    ),
    (
        "WITH c AS (SELECT $1::int AS x), d AS (SELECT x FROM c) "
        "SELECT * FROM d WHERE x = $2",
        [23, 23],
    ),
    (
        "WITH c AS (SELECT $1::int AS x) SELECT * FROM c a "
        "JOIN c b ON a.x = b.x WHERE a.x = $2",
        [23, 23],
    ),
    (
        "WITH c AS (SELECT id FROM derived_items) SELECT * FROM c "
        "JOIN derived_items t ON t.id = c.id "
        "WHERE t.name = $1 AND c.id = $2",
        [25, 23],
    ),
]

JOIN_CASES = [
    (
        "SELECT * FROM derived_items t "
        "JOIN (SELECT id AS did FROM derived_items) d ON d.did = t.id "
        "WHERE t.name = $1 AND d.did = $2",
        [25, 23],
    ),
    (
        "SELECT * FROM derived_items t "
        "LEFT JOIN (SELECT $1::int AS did) d ON d.did = t.id "
        "WHERE t.name = $2",
        [23, 25],
    ),
    (
        "SELECT * FROM derived_items t, (VALUES (1, 'x')) v(id, label) "
        "WHERE t.id = v.id AND v.label = $1",
        [25],
    ),
]


@unittest.skipUnless(
    harness.env_bins("BLOOD_DIFF_INITDB", "BLOOD_DIFF_PG_CTL")
    or os.environ.get("BLOOD_DIFF_BLOOD_BIN"),
    "set BLOOD_DIFF_INITDB/PG_CTL and/or BLOOD_DIFF_BLOOD_BIN to run "
    "derived parameter integration tests",
)
class DerivedParameterIntegrationTests(ExtendedIntegrationTestCase):
    def describe_parameters(self, conn, name, sql, status="I"):
        conn.parse(name, sql)
        conn.describe("S", name)
        conn.sync()
        events = read_events(conn, field_shape=field_shape)
        self.assertEqual(events[0], ("parse",), events)
        self.assertEqual(events[-1], ("ready", status), events)
        self.assertNotIn("error", [event[0] for event in events], events)
        parameters = [
            event[1] for event in events if event[0] == "parameters"
        ]
        self.assertEqual(len(parameters), 1, events)
        return parameters[0]

    def check_cases(self, conn, cases):
        for index, (sql, expected) in enumerate(cases):
            with self.subTest(sql=sql):
                self.assertEqual(
                    self.describe_parameters(conn, f"derived_{index}", sql),
                    expected,
                )

    def test_derived_table_parameters_and_column_aliases(self):
        def check(conn):
            self.check_cases(conn, DERIVED_CASES)

        self.run_for_each_server(SETUP_SQL, check)

    def test_values_subquery_parameters_and_column_aliases(self):
        def check(conn):
            self.check_cases(conn, VALUES_CASES)

        self.run_for_each_server(SETUP_SQL, check)

    def test_view_parameters_and_column_aliases(self):
        def check(conn):
            self.check_cases(conn, VIEW_CASES)

        self.run_for_each_server(SETUP_SQL, check)

    def test_nonrecursive_cte_parameters_and_column_aliases(self):
        def check(conn):
            self.check_cases(conn, CTE_CASES)

        self.run_for_each_server(SETUP_SQL, check)

    def test_join_parameters_and_column_resolution(self):
        def check(conn):
            self.check_cases(conn, JOIN_CASES)

        self.run_for_each_server(SETUP_SQL, check)

    def test_transaction_catalog_view_parameters(self):
        def check(conn):
            res = conn.query("BEGIN")
            self.assertEqual(res.errors, [], res.errors)
            self.assertEqual(res.tags, ["BEGIN"])
            self.assertEqual(res.statuses, ["T"])
            for sql in [
                "CREATE TABLE pending_items (id integer, label text)",
                "CREATE VIEW pending_view AS SELECT id, label FROM pending_items",
            ]:
                res = conn.query(sql)
                self.assertEqual(res.errors, [], res.errors)
                self.assertEqual(res.statuses, ["T"])
            self.assertEqual(
                self.describe_parameters(
                    conn,
                    "pending_view_stmt",
                    "SELECT * FROM pending_view WHERE id = $1 AND label = $2",
                    "T",
                ),
                [23, 25],
            )
            res = conn.query("ROLLBACK")
            self.assertEqual(res.errors, [], res.errors)
            self.assertEqual(res.tags, ["ROLLBACK"])
            self.assertEqual(res.statuses, ["I"])

        self.run_for_each_server([], check)


if __name__ == "__main__":
    unittest.main()
