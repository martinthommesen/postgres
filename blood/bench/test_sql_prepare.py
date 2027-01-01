#!/usr/bin/env python3
"""SQL PREPARE / EXECUTE / DEALLOCATE simple-query tests for C and Blood."""

import os
from pathlib import Path
import struct
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_copy_transactions as harness
from test_extended_recovery import (
    ExtendedConn,
    ExtendedIntegrationTestCase,
    field_shape,
    read_events,
)


INT4 = [("?column?", 23, 4, -1, 0)]
INT8 = [("?column?", 20, 8, -1, 0)]
TWO_INT8 = [
    ("?column?", 20, 8, -1, 0),
    ("?column?", 20, 8, -1, 0),
]
ID = [("id", 23, 4, -1, 0)]
ID_LABEL = [
    ("id", 23, 4, -1, 0),
    ("label", 25, -1, -1, 0),
]
ID_LABEL_NOTE = [
    ("id", 23, 4, -1, 0),
    ("label", 25, -1, -1, 0),
    ("note", 25, -1, -1, 0),
]
COUNT = [("count", 20, 8, -1, 0)]


@unittest.skipUnless(
    harness.env_bins("BLOOD_DIFF_INITDB", "BLOOD_DIFF_PG_CTL")
    or os.environ.get("BLOOD_DIFF_BLOOD_BIN"),
    "set BLOOD_DIFF_INITDB/PG_CTL and/or BLOOD_DIFF_BLOOD_BIN to run "
    "SQL PREPARE integration tests",
)
class SqlPrepareIntegrationTests(ExtendedIntegrationTestCase):
    def test_sql_utility_commands_submitted_by_extended_protocol(self):
        def check(conn):
            for query, shape, result in [
                ("PREPARE ins AS INSERT INTO p VALUES ($1) RETURNING id",
                 ("no_data",), [("command", "PREPARE")]),
                ("EXECUTE ins(42)", ("row_description", ID),
                 [("data", [b"42"]), ("command", "INSERT 0 1")]),
                ("DEALLOCATE ALL", ("no_data",), [("command", "DEALLOCATE ALL")]),
                ("EXECUTE ins(1)", ("no_data",), [("error", "26000")]),
            ]:
                with self.subTest(query=query):
                    conn.parse("", query)
                    conn.describe("S", "")
                    conn.bind("", "")
                    conn.describe("P", "")
                    conn.execute()
                    conn.sync()
                    self.assertEqual(read_events(conn, field_shape=field_shape), [
                        ("parse",), ("parameters", []), shape,
                        ("bind",), shape, *result, ("ready", "I"),
                    ])
            self.assert_count(conn, "p", 1)
        self.run_for_each_server(["CREATE TABLE p (id int)"], check)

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

    def assert_error(self, res, code, status="I"):
        self.assertEqual([e.get("C") for e in res.errors], [code], res.errors)
        self.assertEqual(res.statuses, [status])
        self.assertEqual(res.tags, [])
        self.assertEqual(res.fields, [])
        self.assertEqual(res.rows, [])

    def prepare(self, conn, sql):
        self.assert_command(conn.query(sql), "PREPARE")

    def execute(self, conn, sql, tag, shape, rows, status="I"):
        self.assert_result(conn.query(sql), tag, shape, rows, status)

    def test_repeated_execute_inferred_and_declared_parameters(self):
        def check(conn):
            self.prepare(conn, "PREPARE add_one AS SELECT $1 + 1")
            self.execute(conn, "EXECUTE add_one(5)", "SELECT 1", INT4, [[b"6"]])
            self.execute(conn, "EXECUTE add_one(NULL)", "SELECT 1", INT4, [[None]])
            self.execute(conn, "EXECUTE add_one(7)", "SELECT 1", INT4, [[b"8"]])

            self.prepare(conn, "PREPARE twice(int) AS SELECT $1 * 2")
            self.execute(conn, "EXECUTE twice(3)", "SELECT 1", INT4, [[b"6"]])
            self.execute(conn, "EXECUTE twice(NULL)", "SELECT 1", INT4, [[None]])
            self.execute(conn, "EXECUTE twice(4)", "SELECT 1", INT4, [[b"8"]])

            self.prepare(
                conn,
                "PREPARE calc(int, int) AS SELECT $1 * $2 + $1",
            )
            self.execute(conn, "EXECUTE calc(3, 4)", "SELECT 1", INT4, [[b"15"]])
            self.execute(conn, "EXECUTE calc(5, NULL)", "SELECT 1", INT4, [[None]])
            self.execute(
                conn,
                "EXECUTE calc(2 + 3, 4)",
                "SELECT 1",
                INT4,
                [[b"25"]],
            )
            self.execute(conn, "EXECUTE calc(2, 6)", "SELECT 1", INT4, [[b"14"]])
        self.run_for_each_server([], check)

    def test_bigint_null_metadata_and_cast_inference(self):
        def check(conn):
            self.prepare(conn, "PREPARE big(bigint) AS SELECT $1, $1 + 1")
            self.execute(
                conn,
                "EXECUTE big(NULL)",
                "SELECT 1",
                TWO_INT8,
                [[None, None]],
            )
            self.execute(
                conn,
                "EXECUTE big(7)",
                "SELECT 1",
                TWO_INT8,
                [[b"7", b"8"]],
            )
            self.execute(
                conn,
                "EXECUTE big(9000000000)",
                "SELECT 1",
                TWO_INT8,
                [[b"9000000000", b"9000000001"]],
            )

            self.prepare(conn, "PREPARE cast_big AS SELECT $1::bigint + 1")
            self.execute(
                conn,
                "EXECUTE cast_big(NULL)",
                "SELECT 1",
                INT8,
                [[None]],
            )
            self.execute(
                conn,
                "EXECUTE cast_big(7)",
                "SELECT 1",
                INT8,
                [[b"8"]],
            )
        self.run_for_each_server([], check)

    def test_errors_and_recovery(self):
        def check(conn):
            self.prepare(conn, "PREPARE ratio AS SELECT 10 / $1")
            self.assert_error(conn.query("EXECUTE ratio(0)"), "22012")
            self.execute(conn, "EXECUTE ratio(2)", "SELECT 1", INT4, [[b"5"]])

            res = conn.query("PREPARE ratio AS SELECT 20 / $1")
            self.assert_error(res, "42P05")
            self.execute(conn, "EXECUTE ratio(5)", "SELECT 1", INT4, [[b"2"]])

            self.assert_error(conn.query("EXECUTE missing"), "26000")
            self.assert_error(conn.query("DEALLOCATE missing"), "26000")

            self.assert_error(conn.query("PREPARE broken AS SELECT FROM"), "42601")
            self.assert_error(conn.query("EXECUTE broken"), "26000")
            self.prepare(conn, "PREPARE broken AS SELECT 1")
            self.execute(conn, "EXECUTE broken", "SELECT 1", INT4, [[b"1"]])

            self.prepare(conn, "PREPARE two(int, int) AS SELECT $1 + $2")
            self.assert_error(conn.query("EXECUTE two(1)"), "42601")
            self.assert_error(conn.query("EXECUTE two(1, 2, 3)"), "42601")
            self.execute(conn, "EXECUTE two(1, 2)", "SELECT 1", INT4, [[b"3"]])

            self.prepare(conn, "PREPARE only_int(int) AS SELECT $1")
            self.assert_error(conn.query("EXECUTE only_int('abc')"), "22P02")
            self.execute(
                conn,
                "EXECUTE only_int('7')",
                "SELECT 1",
                INT4,
                [[b"7"]],
            )
        self.run_for_each_server([], check)

    def test_transaction_rollback_and_aborted_transaction_recovery(self):
        def check(conn):
            self.prepare(
                conn,
                "PREPARE ins(int) AS INSERT INTO sql_prepare_tx VALUES ($1) "
                "RETURNING id",
            )
            self.execute(conn, "EXECUTE ins(1)", "INSERT 0 1", ID, [[b"1"]])
            self.prepare(conn, "PREPARE ratio AS SELECT 10 / $1")

            self.assert_command(conn.query("BEGIN"), "BEGIN", "T")
            self.execute(conn, "EXECUTE ins(2)", "INSERT 0 1", ID, [[b"2"]], "T")
            self.assert_command(
                conn.query("PREPARE in_tx AS SELECT count(*) FROM sql_prepare_tx"),
                "PREPARE",
                "T",
            )
            self.execute(
                conn,
                "EXECUTE in_tx",
                "SELECT 1",
                COUNT,
                [[b"2"]],
                "T",
            )
            self.assert_command(conn.query("ROLLBACK"), "ROLLBACK")
            self.execute(conn, "EXECUTE in_tx", "SELECT 1", COUNT, [[b"1"]])
            self.execute(conn, "EXECUTE ins(3)", "INSERT 0 1", ID, [[b"3"]])

            # DEALLOCATE is session state, not rolled back with the transaction.
            self.assert_command(conn.query("BEGIN"), "BEGIN", "T")
            self.assert_command(conn.query("DEALLOCATE in_tx"), "DEALLOCATE", "T")
            self.assert_command(conn.query("ROLLBACK"), "ROLLBACK")
            self.assert_error(conn.query("EXECUTE in_tx"), "26000")

            self.assert_command(conn.query("BEGIN"), "BEGIN", "T")
            self.assert_error(conn.query("EXECUTE ratio(0)"), "22012", "E")
            self.assert_error(conn.query("EXECUTE ins(9)"), "25P02", "E")
            self.assert_error(
                conn.query("PREPARE after_error AS SELECT 1"),
                "25P02",
                "E",
            )
            self.assert_error(conn.query("DEALLOCATE ratio"), "25P02", "E")
            self.assert_command(conn.query("ROLLBACK"), "ROLLBACK")
            self.execute(conn, "EXECUTE ratio(2)", "SELECT 1", INT4, [[b"5"]])
            self.assert_error(conn.query("EXECUTE after_error"), "26000")
            self.execute(
                conn,
                "SELECT count(*) FROM sql_prepare_tx",
                "SELECT 1",
                COUNT,
                [[b"2"]],
            )
        self.run_for_each_server(
            ["CREATE TABLE sql_prepare_tx (id integer PRIMARY KEY)"],
            check,
        )

    def test_dml_returning_tags_and_repeated_execution(self):
        def check(conn):
            self.prepare(
                conn,
                "PREPARE ins(int, text) AS INSERT INTO sql_prepare_dml "
                "VALUES ($1, $2) RETURNING id, label",
            )
            self.execute(
                conn,
                "EXECUTE ins(1, 'a')",
                "INSERT 0 1",
                ID_LABEL,
                [[b"1", b"a"]],
            )
            self.execute(
                conn,
                "EXECUTE ins(2, 'b')",
                "INSERT 0 1",
                ID_LABEL,
                [[b"2", b"b"]],
            )
            self.assert_error(conn.query("EXECUTE ins(1, 'dup')"), "23505")
            self.execute(
                conn,
                "EXECUTE ins(3, 'c')",
                "INSERT 0 1",
                ID_LABEL,
                [[b"3", b"c"]],
            )

            self.prepare(
                conn,
                "PREPARE ins_noret(int, text) AS INSERT INTO sql_prepare_dml "
                "VALUES ($1, $2)",
            )
            self.assert_command(
                conn.query("EXECUTE ins_noret(4, 'd')"),
                "INSERT 0 1",
            )

            self.prepare(
                conn,
                "PREPARE upd AS UPDATE sql_prepare_dml SET label = $1 "
                "WHERE id = $2 RETURNING id, label",
            )
            self.execute(
                conn,
                "EXECUTE upd('z', 1)",
                "UPDATE 1",
                ID_LABEL,
                [[b"1", b"z"]],
            )
            self.execute(
                conn,
                "EXECUTE upd('w', 99)",
                "UPDATE 0",
                ID_LABEL,
                [],
            )

            self.prepare(
                conn,
                "PREPARE del AS DELETE FROM sql_prepare_dml WHERE id = $1 "
                "RETURNING id, label",
            )
            self.execute(
                conn,
                "EXECUTE del(2)",
                "DELETE 1",
                ID_LABEL,
                [[b"2", b"b"]],
            )
            self.execute(conn, "EXECUTE del(2)", "DELETE 0", ID_LABEL, [])

            self.execute(
                conn,
                "SELECT id, label FROM sql_prepare_dml ORDER BY id",
                "SELECT 3",
                ID_LABEL,
                [[b"1", b"z"], [b"3", b"c"], [b"4", b"d"]],
            )
        self.run_for_each_server(
            [
                "CREATE TABLE sql_prepare_dml "
                "(id integer PRIMARY KEY, label text)"
            ],
            check,
        )

    def test_quoted_and_case_folded_names(self):
        def check(conn):
            self.prepare(conn, "PREPARE MixedCase AS SELECT 7")
            self.execute(conn, "EXECUTE mixedcase", "SELECT 1", INT4, [[b"7"]])
            self.execute(conn, "EXECUTE MIXEDCASE", "SELECT 1", INT4, [[b"7"]])
            self.assert_command(conn.query("DEALLOCATE MIXEDCASE"), "DEALLOCATE")

            self.prepare(conn, 'PREPARE "Mixed Name"(int) AS SELECT $1 * 2')
            self.execute(
                conn,
                'EXECUTE "Mixed Name"(21)',
                "SELECT 1",
                INT4,
                [[b"42"]],
            )
            self.assert_error(
                conn.query("EXECUTE Mixed Name(21)"),
                "42601",
            )
            self.assert_error(
                conn.query('EXECUTE "mixed name"(21)'),
                "26000",
            )
            self.assert_command(
                conn.query('DEALLOCATE "Mixed Name"'),
                "DEALLOCATE",
            )
            self.assert_error(conn.query('EXECUTE "Mixed Name"(1)'), "26000")

            self.prepare(conn, 'PREPARE "select" AS SELECT 99')
            self.execute(
                conn,
                'EXECUTE "select"',
                "SELECT 1",
                INT4,
                [[b"99"]],
            )
            self.assert_command(conn.query('DEALLOCATE "select"'), "DEALLOCATE")
        self.run_for_each_server([], check)

    def test_deallocate_prepare_and_all_variants(self):
        def check(conn):
            self.prepare(conn, "PREPARE a AS SELECT 1")
            self.prepare(conn, "PREPARE b AS SELECT 2")
            self.assert_command(
                conn.query("DEALLOCATE PREPARE a"),
                "DEALLOCATE",
            )
            self.assert_error(conn.query("EXECUTE a"), "26000")
            self.execute(conn, "EXECUTE b", "SELECT 1", INT4, [[b"2"]])

            self.assert_command(
                conn.query("DEALLOCATE PREPARE ALL"),
                "DEALLOCATE ALL",
            )
            self.assert_error(conn.query("EXECUTE b"), "26000")

            self.prepare(conn, "PREPARE c AS SELECT 3")
            self.assert_command(conn.query("DEALLOCATE ALL"), "DEALLOCATE ALL")
            self.assert_error(conn.query("EXECUTE c"), "26000")
            self.assert_command(conn.query("DEALLOCATE ALL"), "DEALLOCATE ALL")
            self.assert_command(
                conn.query("DEALLOCATE PREPARE ALL"),
                "DEALLOCATE ALL",
            )
        self.run_for_each_server([], check)

    def test_simple_query_batch_prepare_execute_deallocate(self):
        def check(conn):
            res = conn.query(
                "PREPARE batch_stmt AS SELECT 5; "
                "EXECUTE batch_stmt; "
                "DEALLOCATE batch_stmt; "
                "EXECUTE batch_stmt"
            )
            self.assertEqual([e.get("C") for e in res.errors], ["26000"], res.errors)
            self.assertEqual(res.statuses, ["I"])
            self.assertEqual(res.tags, ["PREPARE", "SELECT 1", "DEALLOCATE"])
            self.assertEqual(len(res.fields), 1, res.fields)
            self.assertEqual(field_shape(res.fields[0]), INT4)
            self.assertEqual(res.rows, [[b"5"]])
        self.run_for_each_server([], check)

    def test_same_session_shared_protocol_and_sql_prepared_names(self):
        def check(conn):
            conn.parse("proto_stmt", "SELECT $1 + 1")
            conn.sync()
            self.assertEqual(
                read_events(conn),
                [("parse",), ("ready", "I")],
            )
            self.execute(
                conn,
                "EXECUTE proto_stmt(5)",
                "SELECT 1",
                INT4,
                [[b"6"]],
            )
            self.execute(
                conn,
                "EXECUTE proto_stmt(NULL)",
                "SELECT 1",
                INT4,
                [[None]],
            )
            self.assert_error(
                conn.query("PREPARE proto_stmt AS SELECT 2"),
                "42P05",
            )
            conn.parse("proto_stmt", "SELECT 2")
            conn.sync()
            self.assertEqual(
                read_events(conn),
                [("error", "42P05"), ("ready", "I")],
            )

            conn.parse("proto_big", "SELECT $1, $1 + 1", [20])
            conn.sync()
            self.assertEqual(
                read_events(conn),
                [("parse",), ("ready", "I")],
            )
            self.execute(
                conn,
                "EXECUTE proto_big(NULL)",
                "SELECT 1",
                TWO_INT8,
                [[None, None]],
            )
            self.execute(
                conn,
                "EXECUTE proto_big(7)",
                "SELECT 1",
                TWO_INT8,
                [[b"7", b"8"]],
            )

            self.prepare(conn, "PREPARE sql_stmt(int) AS SELECT $1 * 3")
            conn.parse("sql_stmt", "SELECT 1")
            conn.sync()
            self.assertEqual(
                read_events(conn),
                [("error", "42P05"), ("ready", "I")],
            )

            conn.describe("S", "sql_stmt")
            conn.bind("sql_portal", "sql_stmt", [b"7"], [0])
            conn.describe("P", "sql_portal")
            conn.execute("sql_portal")
            conn.sync()
            self.assertEqual(
                read_events(conn, field_shape=field_shape),
                [
                    ("parameters", [23]),
                    ("row_description", INT4),
                    ("bind",),
                    ("row_description", INT4),
                    ("data", [b"21"]),
                    ("command", "SELECT 1"),
                    ("ready", "I"),
                ],
            )

            conn.bind(
                "sql_bin_portal",
                "sql_stmt",
                [struct.pack("!i", 8)],
                [1],
            )
            conn.execute("sql_bin_portal")
            conn.sync()
            self.assertEqual(
                read_events(conn),
                [
                    ("bind",),
                    ("data", [b"24"]),
                    ("command", "SELECT 1"),
                    ("ready", "I"),
                ],
            )

            self.assert_command(conn.query("DEALLOCATE proto_stmt"), "DEALLOCATE")
            conn.bind("gone_portal", "proto_stmt")
            conn.sync()
            self.assertEqual(
                read_events(conn),
                [("error", "26000"), ("ready", "I")],
            )

            self.assert_command(conn.query("DEALLOCATE ALL"), "DEALLOCATE ALL")
            conn.bind("gone_sql_portal", "sql_stmt")
            conn.sync()
            self.assertEqual(
                read_events(conn),
                [("error", "26000"), ("ready", "I")],
            )
        self.run_for_each_server([], check)

    def test_cross_session_isolation(self):
        def check(conn, port):
            other = ExtendedConn(port)
            try:
                self.prepare(conn, "PREPARE iso AS SELECT 42")
                self.execute(conn, "EXECUTE iso", "SELECT 1", INT4, [[b"42"]])

                self.assert_error(other.query("EXECUTE iso"), "26000")
                self.assert_error(other.query("DEALLOCATE iso"), "26000")
                self.prepare(other, "PREPARE iso AS SELECT 7")
                self.execute(other, "EXECUTE iso", "SELECT 1", INT4, [[b"7"]])
                self.execute(conn, "EXECUTE iso", "SELECT 1", INT4, [[b"42"]])

                self.assert_command(conn.query("DEALLOCATE ALL"), "DEALLOCATE ALL")
                self.assert_error(conn.query("EXECUTE iso"), "26000")
                self.execute(other, "EXECUTE iso", "SELECT 1", INT4, [[b"7"]])
            finally:
                other.close()
        self.run_for_each_server([], check, pass_port=True)

    def test_alter_invalidation_and_drop_relation(self):
        def check(conn):
            self.prepare(conn, "PREPARE star AS SELECT * FROM sql_prepare_alter")
            self.execute(
                conn,
                "EXECUTE star",
                "SELECT 1",
                ID_LABEL,
                [[b"1", b"x"]],
            )
            self.prepare(
                conn,
                "PREPARE id_stmt AS SELECT id FROM sql_prepare_alter",
            )
            self.execute(
                conn,
                "EXECUTE id_stmt",
                "SELECT 1",
                ID,
                [[b"1"]],
            )

            self.assert_command(
                conn.query(
                    "ALTER TABLE sql_prepare_alter ADD COLUMN note text"
                ),
                "ALTER TABLE",
            )
            self.assert_error(conn.query("EXECUTE star"), "0A000")
            self.assert_error(conn.query("EXECUTE star"), "0A000")
            self.execute(
                conn,
                "EXECUTE id_stmt",
                "SELECT 1",
                ID,
                [[b"1"]],
            )

            self.prepare(
                conn,
                "PREPARE returning_star AS UPDATE sql_prepare_alter "
                "SET label = 'y' WHERE id = 1 RETURNING *",
            )
            self.execute(
                conn,
                "EXECUTE returning_star",
                "UPDATE 1",
                ID_LABEL_NOTE,
                [[b"1", b"y", None]],
            )
            self.assert_command(
                conn.query(
                    "ALTER TABLE sql_prepare_alter DROP COLUMN label"
                ),
                "ALTER TABLE",
            )
            self.assert_error(conn.query("EXECUTE returning_star"), "42703")
            self.execute(
                conn,
                "EXECUTE id_stmt",
                "SELECT 1",
                ID,
                [[b"1"]],
            )

            self.prepare(
                conn,
                "PREPARE dropped AS SELECT id FROM sql_prepare_alter",
            )
            self.assert_command(
                conn.query("DROP TABLE sql_prepare_alter"),
                "DROP TABLE",
            )
            self.assert_error(conn.query("EXECUTE dropped"), "42P01")
            self.assert_error(conn.query("EXECUTE id_stmt"), "42P01")
        self.run_for_each_server(
            [
                "CREATE TABLE sql_prepare_alter (id integer, label text)",
                "INSERT INTO sql_prepare_alter VALUES (1, 'x')",
            ],
            check,
        )


if __name__ == "__main__":
    unittest.main()
