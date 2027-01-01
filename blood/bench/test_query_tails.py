#!/usr/bin/env python3
"""Compare ORDER BY, LIMIT/OFFSET and FETCH over both server protocols."""

import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_copy_transactions as harness
from test_extended_recovery import ExtendedIntegrationTestCase, field_shape, read_events


COLUMN1 = [("column1", 23, 4, -1, 0)]
COLUMNS_INT4 = [
    ("column1", 23, 4, -1, 0),
    ("column2", 23, 4, -1, 0),
]
NAMED_N = [("n", 23, 4, -1, 0)]

SUCCESS_CASES = [
    (
        "VALUES (3), (1), (2) ORDER BY (column1)",
        "SELECT 3",
        COLUMN1,
        [[b"1"], [b"2"], [b"3"]],
    ),
    (
        "VALUES (1, 10), (2, 5), (3, 7) ORDER BY column1 + column2",
        "SELECT 3",
        COLUMNS_INT4,
        [[b"2", b"5"], [b"3", b"7"], [b"1", b"10"]],
    ),
    (
        "VALUES (2), (1), (3) ORDER BY 1+0",
        "SELECT 3",
        COLUMN1,
        [[b"2"], [b"1"], [b"3"]],
    ),
    (
        "VALUES (1), (-2), (3) ORDER BY -column1",
        "SELECT 3",
        COLUMN1,
        [[b"3"], [b"1"], [b"-2"]],
    ),
    (
        "VALUES (-5), (2), (-1) ORDER BY abs(column1)",
        "SELECT 3",
        COLUMN1,
        [[b"-1"], [b"2"], [b"-5"]],
    ),
    (
        "VALUES (NULL, 1), (1, 2), (NULL, 3), (2, 4) "
        "ORDER BY column1 DESC NULLS LAST, column2 ASC NULLS FIRST",
        "SELECT 4",
        COLUMNS_INT4,
        [[b"2", b"4"], [b"1", b"2"], [None, b"1"], [None, b"3"]],
    ),
    (
        "VALUES (NULL, 1), (1, 2), (NULL, 3), (2, 4) "
        "ORDER BY column1 ASC NULLS FIRST, column2 DESC NULLS LAST",
        "SELECT 4",
        COLUMNS_INT4,
        [[None, b"3"], [None, b"1"], [b"1", b"2"], [b"2", b"4"]],
    ),
    (
        "VALUES (3), (1), (4), (2) ORDER BY column1 LIMIT 2 OFFSET 1",
        "SELECT 2",
        COLUMN1,
        [[b"2"], [b"3"]],
    ),
    (
        "VALUES (3), (1), (2) ORDER BY column1 "
        "OFFSET 1 ROWS FETCH FIRST 1 ROWS ONLY",
        "SELECT 1",
        COLUMN1,
        [[b"2"]],
    ),
    (
        "VALUES (3), (1), (4), (2) ORDER BY column1 "
        "OFFSET 1 ROWS FETCH NEXT 2 ROWS ONLY",
        "SELECT 2",
        COLUMN1,
        [[b"2"], [b"3"]],
    ),
    (
        "SELECT 2 AS n UNION SELECT 1 ORDER BY n",
        "SELECT 2",
        NAMED_N,
        [[b"1"], [b"2"]],
    ),
    (
        "SELECT 2 AS n UNION SELECT 1 ORDER BY 1 DESC",
        "SELECT 2",
        NAMED_N,
        [[b"2"], [b"1"]],
    ),
    (
        "VALUES (2), (1) ORDER BY column1 LIMIT ALL",
        "SELECT 2",
        COLUMN1,
        [[b"1"], [b"2"]],
    ),
    (
        "VALUES (2), (1) ORDER BY column1 LIMIT NULL",
        "SELECT 2",
        COLUMN1,
        [[b"1"], [b"2"]],
    ),
    (
        "VALUES (2), (1) ORDER BY column1 OFFSET NULL",
        "SELECT 2",
        COLUMN1,
        [[b"1"], [b"2"]],
    ),
    (
        "VALUES (2), (1) ORDER BY column1 LIMIT ALL OFFSET 1",
        "SELECT 1",
        COLUMN1,
        [[b"2"]],
    ),
]

ERROR_CASES = [
    ("SELECT 1 UNION SELECT 2 ORDER BY 1+0", "0A000"),
    ("VALUES (1) ORDER BY missing", "42703"),
    ("VALUES (1) LIMIT 1 garbage", "42601"),
    ("VALUES (1) LIMIT 1 LIMIT 2", "42601"),
    ("VALUES (1) LIMIT 'x'", "22P02"),
    ("VALUES (1) LIMIT 1 ORDER BY 1", "42601"),
    ("VALUES (1) ORDER BY", "42601"),
    ("VALUES (1) LIMIT", "42601"),
    ("VALUES (1) FETCH FIRST", "42601"),
    ("VALUES (1) OFFSET", "42601"),
    ("VALUES (1) ORDER BY 1 NULLS", "42601"),
    ("VALUES ((DEFAULT))", "42601"),
    ("VALUES (1 + DEFAULT)", "42601"),
    ("VALUES (1 + missing)", "42703"),
    ("VALUES (lower(missing))", "42703"),
    ("VALUES (absent.id = 1)", "42P01"),
    ("SELECT 1 UNION SELECT 2 LIMIT 'x'", "22P02"),
    ("SELECT 1 UNION SELECT 2 ORDER BY 1 garbage", "42601"),
]


@unittest.skipUnless(
    harness.env_bins("BLOOD_DIFF_INITDB", "BLOOD_DIFF_PG_CTL")
    or harness.env_bins("BLOOD_DIFF_BLOOD_BIN"),
    "set the BLOOD_DIFF server paths to run query tail tests",
)
class QueryTailsWireTests(ExtendedIntegrationTestCase):
    def test_simple_query_rows_and_parse_validation(self):
        def check(conn):
            for sql, tag, shape, rows in SUCCESS_CASES:
                with self.subTest(sql=sql):
                    res = conn.query(sql)
                    self.assertEqual(res.errors, [])
                    self.assertEqual(res.statuses, ["I"])
                    self.assertEqual(res.tags, [tag])
                    self.assertEqual([field_shape(f) for f in res.fields], [shape])
                    self.assertEqual(res.rows, rows)
                    conn.parse("", sql)
                    conn.describe("S", "")
                    conn.sync()
                    self.assertEqual(read_events(conn, field_shape=field_shape), [
                        ("parse",), ("parameters", []),
                        ("row_description", shape), ("ready", "I"),
                    ])
        self.run_for_each_server([], check)

    def test_errors_fail_at_parse_and_connection_recovers(self):
        def check(conn):
            for sql, code in ERROR_CASES:
                with self.subTest(sql=sql):
                    self.assert_single_error(conn.query(sql), code, "I")
                    conn.parse("", sql)
                    conn.sync()
                    self.assertEqual(read_events(conn), [("error", code), ("ready", "I")])
            self.assertEqual(conn.query("SELECT 1").rows, [[b"1"]])
        self.run_for_each_server([], check)


if __name__ == "__main__":
    unittest.main()
