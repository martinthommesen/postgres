#!/usr/bin/env python3
"""Extended-protocol Parse/Describe/Bind/Describe/Execute metadata tests."""

import struct
import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_copy_transactions as harness
from test_extended_recovery import (
    ExtendedIntegrationTestCase,
    field_shape,
    read_events,
)


@unittest.skipUnless(
    harness.env_bins("BLOOD_DIFF_INITDB", "BLOOD_DIFF_PG_CTL")
    or harness.env_bins("BLOOD_DIFF_BLOOD_BIN"),
    "set BLOOD_DIFF_INITDB/PG_CTL and/or BLOOD_DIFF_BLOOD_BIN to run prepared metadata integration tests",
)
class PreparedMetadataIntegrationTests(ExtendedIntegrationTestCase):
    def test_describe_preserves_numeric_precision_and_scale(self):
        def check(conn):
            conn.parse("", "SELECT $1::numeric(10,2), b::numeric(8,2), n::numeric, n, i::bigint, 3::int FROM t")
            conn.describe("S", "")
            conn.sync()
            self.assertEqual(read_events(conn, field_shape=field_shape), [
                ("parse",), ("parameters", [1700]),
                ("row_description", [
                    ("numeric", 1700, -1, (10 << 16) + 6, 0),
                    ("b", 1700, -1, (8 << 16) + 6, 0),
                    ("n", 1700, -1, -1, 0),
                    ("n", 1700, -1, (10 << 16) + 6, 0),
                    ("i", 20, 8, -1, 0), ("int4", 23, 4, -1, 0),
                ]), ("ready", "I"),
            ])
        self.run_for_each_server(["CREATE TABLE t (i int, b bigint, n numeric(10,2))"], check)

    def test_invalid_star_references_fail_at_parse(self):
        def check(conn):
            for query, code in [("SELECT *", "42601"), ("SELECT x.* FROM t", "42P01")]:
                with self.subTest(sql=query):
                    conn.parse("", query)
                    conn.sync()
                    self.assertEqual(read_events(conn), [("error", code), ("ready", "I")])
        self.run_for_each_server(["CREATE TABLE t (n int)"], check)

    def test_describe_composed_queries(self):
        def check(conn):
            for query, param_types, columns in [
                ("WITH q(a, b) AS (SELECT $1, 4 / id FROM m) SELECT a, b FROM q",
                 [1082], [("a", 1082), ("b", 23)]),
                ("SELECT sum(id + $1), bool_or(id > 0), array_agg(id ORDER BY id) FROM m",
                 [20], [("sum", 1700), ("bool_or", 16), ("array_agg", 1007)]),
                ("WITH RECURSIVE q(n) AS (SELECT 1 UNION ALL SELECT n + 1 FROM q WHERE n < 4) SELECT sum(n) FROM q",
                 [], [("sum", 20)]),
                ("SELECT 1 AS x UNION ALL SELECT $1", [20], [("x", 20)]),
                ("SELECT * FROM generate_series(1, 10) WITH ORDINALITY AS s(i, j)",
                 [], [("i", 23), ("j", 20)]),
            ]:
                with self.subTest(sql=query):
                    conn.parse("", query, param_types)
                    conn.describe("S", "")
                    conn.sync()
                    self.assertEqual(read_events(conn), [
                        ("parse",), ("parameters", param_types),
                        ("row_description", columns), ("ready", "I"),
                    ])
        self.run_for_each_server(["CREATE TABLE m (id int)", "INSERT INTO m VALUES (0)"], check)

    def test_small_int8_parameter_keeps_eight_byte_binary_encoding(self):
        def check(conn):
            value = struct.pack("!q", 7)
            conn.parse("", "SELECT $1, $2", [20, 1082])
            conn.bind("", "", [value, None], [1], [1])
            conn.describe("P", "")
            conn.execute("")
            conn.sync()
            self.assertEqual(read_events(conn), [
                ("parse",), ("bind",),
                ("row_description", [("?column?", 20), ("?column?", 1082)]),
                ("data", [value, None]), ("command", "SELECT 1"), ("ready", "I"),
            ])
        self.run_for_each_server([], check)

    def test_untyped_insert_values_infers_binary_parameters_and_returning(self):
        def check(conn):
            conn.parse(
                "ins",
                "INSERT INTO prepared_meta (id, d, n, label) "
                "VALUES ($1, $2, $3, $4) "
                "RETURNING id, d, n, label",
            )
            conn.describe("S", "ins")
            conn.bind(
                "ins_portal",
                "ins",
                [
                    struct.pack("!i", 7),
                    struct.pack("!i", 1),
                    struct.pack("!q", 9000000000),
                    b"hello",
                ],
                [1, 1, 1, 1],
            )
            conn.describe("P", "ins_portal")
            conn.execute("ins_portal")
            conn.sync()
            self.assertEqual(read_events(conn), [
                ("parse",),
                ("parameters", [23, 1082, 20, 25]),
                ("row_description", [
                    ("id", 23),
                    ("d", 1082),
                    ("n", 20),
                    ("label", 25),
                ]),
                ("bind",),
                ("row_description", [
                    ("id", 23),
                    ("d", 1082),
                    ("n", 20),
                    ("label", 25),
                ]),
                ("data", [b"7", b"2000-01-02", b"9000000000", b"hello"]),
                ("command", "INSERT 0 1"),
                ("ready", "I"),
            ])
        self.run_for_each_server(
            ["CREATE TABLE prepared_meta (id integer PRIMARY KEY, "
             "d date, n bigint, label text)"],
            check,
        )

    def test_standalone_cast_infers_int4_parameter_and_row_description(self):
        def check(conn):
            conn.parse("cast_stmt", "SELECT $1::int")
            conn.describe("S", "cast_stmt")
            conn.bind("cast_portal", "cast_stmt", [struct.pack("!i", 42)], [1])
            conn.describe("P", "cast_portal")
            conn.execute("cast_portal")
            conn.sync()
            self.assertEqual(read_events(conn), [
                ("parse",),
                ("parameters", [23]),
                ("row_description", [("int4", 23)]),
                ("bind",),
                ("row_description", [("int4", 23)]),
                ("data", [b"42"]),
                ("command", "SELECT 1"),
                ("ready", "I"),
            ])
        self.run_for_each_server([], check)

    def test_explicit_date_and_int8_oids_with_null_parameter(self):
        def check(conn):
            for label, query, expected_rows in (
                (
                    "cast",
                    "SELECT $1::date, $2::bigint",
                    [("date", 1082), ("int8", 20)],
                ),
                (
                    "bare",
                    "SELECT $1, $2",
                    [("?column?", 1082), ("?column?", 20)],
                ),
            ):
                with self.subTest(query=label):
                    statement = f"explicit_{label}"
                    portal = f"explicit_{label}_portal"
                    conn.parse(statement, query, [1082, 20])
                    conn.describe("S", statement)
                    conn.bind(
                        portal,
                        statement,
                        [struct.pack("!i", 2), None],
                        [1, 1],
                    )
                    conn.describe("P", portal)
                    conn.execute(portal)
                    conn.sync()
                    self.assertEqual(read_events(conn), [
                        ("parse",),
                        ("parameters", [1082, 20]),
                        ("row_description", expected_rows),
                        ("bind",),
                        ("row_description", expected_rows),
                        ("data", [b"2000-01-03", None]),
                        ("command", "SELECT 1"),
                        ("ready", "I"),
                    ])
        self.run_for_each_server([], check)

    def test_comparison_infers_parameter_and_preserves_projection_metadata(self):
        def check(conn):
            res = conn.query(
                "INSERT INTO prepared_meta VALUES "
                "(5, '2000-01-01', 1, 'alpha')"
            )
            self.assertEqual(res.errors, [], res.errors)
            conn.parse(
                "cmp_stmt",
                "SELECT id, label FROM prepared_meta WHERE id = $1",
            )
            conn.describe("S", "cmp_stmt")
            conn.bind(
                "cmp_portal",
                "cmp_stmt",
                [struct.pack("!i", 5)],
                [1],
            )
            conn.describe("P", "cmp_portal")
            conn.execute("cmp_portal")
            conn.sync()
            self.assertEqual(read_events(conn), [
                ("parse",),
                ("parameters", [23]),
                ("row_description", [("id", 23), ("label", 25)]),
                ("bind",),
                ("row_description", [("id", 23), ("label", 25)]),
                ("data", [b"5", b"alpha"]),
                ("command", "SELECT 1"),
                ("ready", "I"),
            ])
        self.run_for_each_server(
            ["CREATE TABLE prepared_meta (id integer PRIMARY KEY, "
             "d date, n bigint, label text)"],
            check,
        )

    def test_describe_select_metadata_does_not_execute(self):
        def check(conn):
            conn.parse("select_one", "SELECT 1")
            conn.describe("S", "select_one")
            conn.bind("select_one_portal", "select_one")
            conn.describe("P", "select_one_portal")
            conn.sync()
            self.assertEqual(read_events(conn), [
                ("parse",),
                ("parameters", []),
                ("row_description", [("?column?", 23)]),
                ("bind",),
                ("row_description", [("?column?", 23)]),
                ("ready", "I"),
            ])

            conn.parse("select_param", "SELECT $1", [23])
            conn.describe("S", "select_param")
            conn.bind(
                "select_param_portal",
                "select_param",
                [struct.pack("!i", 7)],
                [1],
            )
            conn.describe("P", "select_param_portal")
            conn.sync()
            self.assertEqual(read_events(conn), [
                ("parse",),
                ("parameters", [23]),
                ("row_description", [("?column?", 23)]),
                ("bind",),
                ("row_description", [("?column?", 23)]),
                ("ready", "I"),
            ])

            # Describe(S) of a statement that would fail at Execute if run with 0.
            conn.parse("divide_stmt", "SELECT 1 / $1", [23])
            conn.describe("S", "divide_stmt")
            conn.sync()
            self.assertEqual(read_events(conn), [
                ("parse",),
                ("parameters", [23]),
                ("row_description", [("?column?", 23)]),
                ("ready", "I"),
            ])

            conn.parse("divide_portal_stmt", "SELECT 1 / $1", [23])
            conn.describe("S", "divide_portal_stmt")
            conn.bind(
                "divide_portal",
                "divide_portal_stmt",
                [struct.pack("!i", 1)],
                [1],
            )
            conn.describe("P", "divide_portal")
            conn.sync()
            self.assertEqual(read_events(conn), [
                ("parse",),
                ("parameters", [23]),
                ("row_description", [("?column?", 23)]),
                ("bind",),
                ("row_description", [("?column?", 23)]),
                ("ready", "I"),
            ])
        self.run_for_each_server([], check)

    def test_update_and_delete_returning_metadata(self):
        def check(conn):
            res = conn.query(
                "INSERT INTO prepared_meta VALUES "
                "(5, '2000-01-01', 1, 'alpha')"
            )
            self.assertEqual(res.errors, [], res.errors)

            conn.parse(
                "upd_stmt",
                "UPDATE prepared_meta SET label = $1 "
                "WHERE id = $2 RETURNING id, label",
            )
            conn.describe("S", "upd_stmt")
            conn.bind(
                "upd_portal",
                "upd_stmt",
                [b"beta", struct.pack("!i", 5)],
                [1, 1],
            )
            conn.describe("P", "upd_portal")
            conn.execute("upd_portal")
            conn.sync()
            self.assertEqual(read_events(conn), [
                ("parse",),
                ("parameters", [25, 23]),
                ("row_description", [("id", 23), ("label", 25)]),
                ("bind",),
                ("row_description", [("id", 23), ("label", 25)]),
                ("data", [b"5", b"beta"]),
                ("command", "UPDATE 1"),
                ("ready", "I"),
            ])

            conn.parse(
                "del_stmt",
                "DELETE FROM prepared_meta WHERE id = $1 RETURNING id, label",
            )
            conn.describe("S", "del_stmt")
            conn.bind(
                "del_portal",
                "del_stmt",
                [struct.pack("!i", 5)],
                [1],
            )
            conn.describe("P", "del_portal")
            conn.execute("del_portal")
            conn.sync()
            self.assertEqual(read_events(conn), [
                ("parse",),
                ("parameters", [23]),
                ("row_description", [("id", 23), ("label", 25)]),
                ("bind",),
                ("row_description", [("id", 23), ("label", 25)]),
                ("data", [b"5", b"beta"]),
                ("command", "DELETE 1"),
                ("ready", "I"),
            ])

            res = conn.query("SELECT count(*) FROM prepared_meta")
            self.assertEqual(res.errors, [])
            self.assertEqual(res.tags, ["SELECT 1"])
            self.assertEqual(res.rows, [[b"0"]])
            self.assertEqual(res.statuses, ["I"])
        self.run_for_each_server(
            ["CREATE TABLE prepared_meta (id integer PRIMARY KEY, "
             "d date, n bigint, label text)"],
            check,
        )


if __name__ == "__main__":
    unittest.main()
