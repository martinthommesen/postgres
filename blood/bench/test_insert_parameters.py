#!/usr/bin/env python3
"""Wire-level parameter OID tests for INSERT ... SELECT and ON CONFLICT."""

from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_copy_transactions as harness
from test_extended_recovery import ExtendedIntegrationTestCase, read_events


SETUP = [
    "CREATE TABLE ins_src (id integer PRIMARY KEY, label text, amount bigint, "
    "active boolean)",
    "CREATE TABLE ins_dst (id integer PRIMARY KEY, label text, amount bigint, "
    "active boolean, note text DEFAULT 'x')",
]


@unittest.skipUnless(
    harness.env_bins("BLOOD_DIFF_INITDB", "BLOOD_DIFF_PG_CTL")
    or harness.env_bins("BLOOD_DIFF_BLOOD_BIN"),
    "set BLOOD_DIFF_INITDB/PG_CTL and/or BLOOD_DIFF_BLOOD_BIN to run "
    "INSERT parameter integration tests",
)
class InsertParameterIntegrationTests(ExtendedIntegrationTestCase):
    def check_queries(self, queries):
        def check(conn):
            for index, (sql, param_types, columns) in enumerate(queries):
                with self.subTest(sql=sql):
                    statement = f"ins_stmt_{index}"
                    conn.parse(statement, sql)
                    conn.describe("S", statement)
                    conn.sync()
                    expected = [("parse",), ("parameters", param_types)]
                    if columns is None:
                        expected.append(("no_data",))
                    else:
                        expected.append(("row_description", columns))
                    expected.append(("ready", "I"))
                    self.assertEqual(read_events(conn), expected)
        self.run_for_each_server(SETUP, check)

    def test_insert_select_parameter_oids(self):
        self.check_queries([
            ("INSERT INTO ins_dst (id) SELECT $1 WHERE $2 LIMIT $3", [23, 16, 20], None),
            (
                "INSERT INTO ins_dst (label, id, amount, active) "
                "SELECT $1, $2, $3, $4 FROM ins_src",
                [25, 23, 20, 16],
                None,
            ),
            (
                "INSERT INTO ins_dst (id, label, amount) "
                "SELECT $1::bigint, $2::text, $3 + 1 FROM ins_src",
                [20, 25, 23],
                None,
            ),
            (
                "INSERT INTO ins_dst (id, label) "
                "SELECT ins_src.id, $1 FROM ins_src "
                "WHERE ins_src.id = $2 AND ins_src.active = $3 "
                "ORDER BY ins_src.id LIMIT $4 OFFSET $5",
                [25, 23, 16, 20, 20],
                None,
            ),
            (
                "INSERT INTO ins_dst (id, label) "
                "SELECT $1, $2 FROM ins_src WHERE ins_src.label = $3",
                [23, 25, 25],
                None,
            ),
            (
                "INSERT INTO ins_dst (id, label) "
                "SELECT $1, $2 FROM ins_src WHERE $3 = ins_src.id",
                [23, 25, 23],
                None,
            ),
            (
                "INSERT INTO ins_dst (id, label) "
                "SELECT $1, $2 FROM ins_src WHERE ins_src.id = $1",
                [23, 25],
                None,
            ),
            (
                "INSERT INTO ins_dst (id, label) "
                "SELECT id, $1 FROM ins_src UNION ALL "
                "SELECT id, $2 FROM ins_src WHERE id = $3",
                [25, 25, 23],
                None,
            ),
            (
                "INSERT INTO ins_dst (id, label) "
                "SELECT $1::int, $2::text UNION ALL SELECT $3, $4",
                [23, 25, 23, 25],
                None,
            ),
            (
                "INSERT INTO ins_dst (id, label) "
                "SELECT $1, $2 FROM ins_src RETURNING id + $3, label = $4, $5",
                [23, 25, 23, 25, 25],
                [
                    ("?column?", 23),
                    ("?column?", 16),
                    ("?column?", 25),
                ],
            ),
        ])

    def test_on_conflict_update_parameter_oids(self):
        self.check_queries([
            (
                "INSERT INTO ins_dst (id, label) VALUES ($1, $2) "
                "ON CONFLICT (id) DO UPDATE SET label = $3 "
                "WHERE ins_dst.id = $4",
                [23, 25, 25, 23],
                None,
            ),
            (
                "INSERT INTO ins_dst (id, label, amount) VALUES ($1, $2, $3) "
                "ON CONFLICT (id) DO UPDATE SET label = $4, amount = $5 "
                "WHERE excluded.amount > $6 AND ins_dst.active = $7",
                [23, 25, 20, 25, 20, 20, 16],
                None,
            ),
            (
                "INSERT INTO ins_dst (id, label, amount) VALUES ($1, $2, $3) "
                "ON CONFLICT (id) DO UPDATE SET amount = $4::bigint, "
                "label = $5::text WHERE ins_dst.id = $6",
                [23, 25, 20, 20, 25, 23],
                None,
            ),
            (
                "INSERT INTO ins_dst (id, label) VALUES ($1, $2) "
                "ON CONFLICT (id) DO UPDATE SET label = excluded.label || $3 "
                "WHERE ins_dst.label = $4",
                [23, 25, 25, 25],
                None,
            ),
            (
                "INSERT INTO ins_dst (id, label) VALUES ($1, $2) "
                "ON CONFLICT (id) DO UPDATE SET label = $3 "
                "WHERE ins_dst.id IN ($4, $5)",
                [23, 25, 25, 23, 23],
                None,
            ),
            (
                "INSERT INTO ins_dst (id, label) VALUES ($1, $2) "
                "ON CONFLICT (id) DO UPDATE SET label = $3 "
                "WHERE ins_dst.id BETWEEN $4 AND $5",
                [23, 25, 25, 23, 23],
                None,
            ),
            (
                "INSERT INTO ins_dst (id, label) VALUES ($1, $2) "
                "ON CONFLICT (id) DO UPDATE SET label = $3 "
                "WHERE ins_dst.id = $4 RETURNING id = $5, $6",
                [23, 25, 25, 23, 23, 25],
                [("?column?", 16), ("?column?", 25)],
            ),
            (
                "INSERT INTO ins_dst (id, label) SELECT $1, $2 FROM ins_src "
                "WHERE ins_src.id = $3 ON CONFLICT (id) DO UPDATE "
                "SET label = $4 WHERE ins_dst.label = $5 "
                "RETURNING id, label, amount",
                [23, 25, 23, 25, 25],
                [("id", 23), ("label", 25), ("amount", 20)],
            ),
            (
                "INSERT INTO ins_dst (label, id) "
                "SELECT $1::text, $2::int FROM ins_src "
                "ON CONFLICT (id) DO UPDATE SET note = $3 || 'x' "
                "WHERE excluded.label = $4 RETURNING label || $5",
                [25, 23, 25, 25, 25],
                [("?column?", 25)],
            ),
            (
                "INSERT INTO ins_dst (id, label) SELECT $1, $2 FROM ins_src "
                "ON CONFLICT DO NOTHING RETURNING id = $3",
                [23, 25, 23],
                [("?column?", 16)],
            ),
            (
                "INSERT INTO ins_dst (id, label) VALUES ($1, $2) "
                "ON CONFLICT (id) DO UPDATE SET label = $3, active = $4 "
                "WHERE $5",
                [23, 25, 25, 16, 16],
                None,
            ),
        ])


if __name__ == "__main__":
    unittest.main()
