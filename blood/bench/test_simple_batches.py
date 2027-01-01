#!/usr/bin/env python3
"""Optional multi-statement simple query batch tests for C and Blood postgresd."""

import os
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_copy_transactions as harness


@unittest.skipUnless(
    harness.env_bins("BLOOD_DIFF_INITDB", "BLOOD_DIFF_PG_CTL")
    or os.environ.get("BLOOD_DIFF_BLOOD_BIN"),
    "set BLOOD_DIFF_INITDB/PG_CTL and/or BLOOD_DIFF_BLOOD_BIN to run simple batch integration tests",
)
class SimpleBatchIntegrationTests(unittest.TestCase):
    def run_for_each_server(self, check):
        for name, server in harness.available_servers():
            with self.subTest(server=name), server() as port:
                conn = harness.PgConn(port)
                try:
                    setup = conn.query("CREATE TABLE batch_tx (id integer)")
                    self.assertEqual(setup.errors, [])
                    self.assertEqual(setup.statuses, ["I"])
                    check(conn)
                finally:
                    conn.close()

    def assert_count(self, conn, count):
        res = conn.query("SELECT count(*) FROM batch_tx")
        self.assertEqual(res.errors, [])
        self.assertEqual(res.tags, ["SELECT 1"])
        self.assertEqual(res.rows, [[str(count).encode()]])
        self.assertEqual(res.statuses, ["I"])

    def test_semicolons_inside_strings_do_not_split_statements(self):
        def check(conn):
            res = conn.query(
                "INSERT INTO batch_tx VALUES (1); "
                "SELECT 'a;b' AS s; "
                "SELECT ';' AS t"
            )
            self.assertEqual(res.errors, [])
            self.assertEqual(res.tags, ["INSERT 0 1", "SELECT 1", "SELECT 1"])
            self.assertEqual(
                [[f[0] for f in fields] for fields in res.fields],
                [["s"], ["t"]],
            )
            self.assertEqual(res.rows, [[b"a;b"], [b";"]])
            self.assertEqual(res.statuses, ["I"])
            self.assert_count(conn, 1)
        self.run_for_each_server(check)

    def test_multiple_result_sets_then_single_ready(self):
        def check(conn):
            res = conn.query(
                "SELECT 1 AS a; "
                "INSERT INTO batch_tx VALUES (10); "
                "SELECT 2 AS b"
            )
            self.assertEqual(res.errors, [])
            # Two RowDescription frames, three CommandComplete frames, and one
            # ReadyForQuery status for the whole batch.
            self.assertEqual(
                [[f[0] for f in fields] for fields in res.fields],
                [["a"], ["b"]],
            )
            self.assertEqual(res.rows, [[b"1"], [b"2"]])
            self.assertEqual(res.tags, ["SELECT 1", "INSERT 0 1", "SELECT 1"])
            self.assertEqual(res.statuses, ["I"])
            self.assert_count(conn, 1)
        self.run_for_each_server(check)

    def test_empty_statements(self):
        def check(conn):
            res = conn.query(";;;")
            self.assertEqual(res.errors, [])
            self.assertEqual(res.tags, [])
            self.assertEqual(res.fields, [])
            self.assertEqual(res.rows, [])
            self.assertEqual(res.statuses, ["I"])

            res = conn.query("SELECT 1 AS a;; ; SELECT 2 AS b;")
            self.assertEqual(res.errors, [])
            self.assertEqual(res.tags, ["SELECT 1", "SELECT 1"])
            self.assertEqual(
                [[f[0] for f in fields] for fields in res.fields],
                [["a"], ["b"]],
            )
            self.assertEqual(res.rows, [[b"1"], [b"2"]])
            self.assertEqual(res.statuses, ["I"])
        self.run_for_each_server(check)

    def test_implicit_batch_error_rolls_back_and_skips_following(self):
        def check(conn):
            res = conn.query(
                "INSERT INTO batch_tx VALUES (1); "
                "INSERT INTO batch_tx VALUES (2); "
                "SELECT 'not-an-int'::integer; "
                "INSERT INTO batch_tx VALUES (3); "
                "SELECT 4 AS after_error"
            )
            self.assertEqual([e.get("C") for e in res.errors], ["22P02"], res.errors)
            self.assertEqual(res.tags, ["INSERT 0 1", "INSERT 0 1"])
            self.assertEqual(res.fields, [])
            self.assertEqual(res.rows, [])
            self.assertEqual(res.statuses, ["I"])
            self.assert_count(conn, 0)
        self.run_for_each_server(check)

    def test_explicit_transaction_error_reports_e_until_rollback(self):
        def check(conn):
            res = conn.query(
                "BEGIN; "
                "INSERT INTO batch_tx VALUES (1); "
                "SELECT 'not-an-int'::integer; "
                "SELECT 2 AS after_error"
            )
            self.assertEqual([e.get("C") for e in res.errors], ["22P02"], res.errors)
            self.assertEqual(res.tags, ["BEGIN", "INSERT 0 1"])
            self.assertEqual(res.fields, [])
            self.assertEqual(res.rows, [])
            self.assertEqual(res.statuses, ["E"])

            res = conn.query("SELECT count(*) FROM batch_tx")
            self.assertEqual([e.get("C") for e in res.errors], ["25P02"], res.errors)
            self.assertEqual(res.statuses, ["E"])

            res = conn.query("ROLLBACK")
            self.assertEqual(res.errors, [])
            self.assertEqual(res.tags, ["ROLLBACK"])
            self.assertEqual(res.statuses, ["I"])
            self.assert_count(conn, 0)
        self.run_for_each_server(check)

    def test_explicit_rollback_and_commit_in_batch_change_behavior(self):
        def check(conn):
            res = conn.query(
                "BEGIN; "
                "INSERT INTO batch_tx VALUES (1); "
                "ROLLBACK; "
                "INSERT INTO batch_tx VALUES (2)"
            )
            self.assertEqual(res.errors, [])
            self.assertEqual(
                res.tags,
                ["BEGIN", "INSERT 0 1", "ROLLBACK", "INSERT 0 1"],
            )
            self.assertEqual(res.statuses, ["I"])
            self.assert_count(conn, 1)

            res = conn.query(
                "BEGIN; "
                "INSERT INTO batch_tx VALUES (3); "
                "COMMIT; "
                "SELECT 'not-an-int'::integer; "
                "INSERT INTO batch_tx VALUES (4)"
            )
            self.assertEqual([e.get("C") for e in res.errors], ["22P02"], res.errors)
            self.assertEqual(res.tags, ["BEGIN", "INSERT 0 1", "COMMIT"])
            self.assertEqual(res.fields, [])
            self.assertEqual(res.rows, [])
            self.assertEqual(res.statuses, ["I"])
            self.assert_count(conn, 2)
        self.run_for_each_server(check)

    def test_copy_pauses_then_resumes_implicit_batch(self):
        def check(conn):
            first = conn.query(
                "INSERT INTO batch_tx VALUES (1); COPY batch_tx FROM STDIN; "
                "COPY batch_tx TO STDOUT; SELECT id FROM batch_tx ORDER BY id"
            )
            self.assertTrue(first.copy_in)
            self.assertEqual(first.tags, ["INSERT 0 1"])
            self.assertEqual(first.statuses, [])
            conn.copy_data(b"2\n3\n")
            result = conn.copy_done()
            self.assertEqual(result.tags, ["COPY 2", "COPY 3", "SELECT 3"])
            self.assertEqual(result.rows, [[b"1"], [b"2"], [b"3"]])
            self.assertEqual(result.statuses, ["I"])
            self.assert_count(conn, 3)
        self.run_for_each_server(check)

    def test_copy_failure_aborts_preceding_writes(self):
        def check(conn):
            first = conn.query(
                "INSERT INTO batch_tx VALUES (1); COPY batch_tx FROM STDIN; SELECT 3"
            )
            self.assertTrue(first.copy_in)
            conn.copy_data(b"2\nbad\n")
            result = conn.copy_done()
            self.assertEqual([e["C"] for e in result.errors], ["22P02"])
            self.assertEqual(result.tags, [])
            self.assertEqual(result.statuses, ["I"])
            self.assert_count(conn, 0)
        self.run_for_each_server(check)


if __name__ == "__main__":
    unittest.main()
