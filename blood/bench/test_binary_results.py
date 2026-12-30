#!/usr/bin/env python3
"""Optional extended-protocol binary result format tests for C and Blood."""

import os
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_copy_transactions as harness
from test_extended_recovery import ExtendedConn


COLUMNS = "i, b, by, t, f, n, d, tm, ts, iv, j, a"
COLUMN_NAMES = [
    "i", "b", "by", "t", "f", "n", "d", "tm", "ts", "iv", "j", "a",
]
TYPE_OIDS = [23, 16, 17, 25, 701, 1700, 1082, 1083, 1114, 1186, 3802, 1007]
ALL_TEXT = [0] * len(COLUMN_NAMES)
ALL_BINARY = [1] * len(COLUMN_NAMES)
MIXED_FORMATS = [0, 1, 0, 1, 0, 1, 0, 1, 0, 1, 0, 1]

SETUP = [
    "CREATE TABLE binary_results ("
    "i integer, b boolean, by bytea, t text, f double precision, "
    "n numeric, d date, tm time, ts timestamp, iv interval, "
    "j jsonb, a integer[])",
    "INSERT INTO binary_results VALUES ("
    "42, true, '\\x0001ff', 'héllo', 1.5, 1234.5678, "
    "'2024-03-15', '12:34:56.789', '2024-03-15 12:34:56.789', "
    "'1 year 2 months 3 days 04:05:06.789', "
    "'{\"b\": [true, null], \"a\": 1}', ARRAY[1, NULL, -3])",
    "INSERT INTO binary_results VALUES ("
    "-1, false, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL)",
    "INSERT INTO binary_results VALUES ("
    "NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL)",
]

# Exact C PostgreSQL text-format payloads for each projected column.
TEXT_ROWS = [
    [
        b"42",
        b"t",
        b"\\x0001ff",
        b"h\xc3\xa9llo",
        b"1.5",
        b"1234.5678",
        b"2024-03-15",
        b"12:34:56.789",
        b"2024-03-15 12:34:56.789",
        b"1 year 2 mons 3 days 04:05:06.789",
        b'{"a": 1, "b": [true, null]}',
        b"{1,NULL,-3}",
    ],
    [b"-1", b"f"] + [None] * (len(COLUMN_NAMES) - 2),
    [None] * len(COLUMN_NAMES),
]

# Exact C PostgreSQL binary-format payloads for each projected column.
BINARY_ROWS = [
    [
        b"\x00\x00\x00*",
        b"\x01",
        b"\x00\x01\xff",
        b"h\xc3\xa9llo",
        b"?\xf8\x00\x00\x00\x00\x00\x00",
        b"\x00\x02\x00\x00\x00\x00\x00\x04\x04\xd2\x16.",
        b"\x00\x00\x22\x88",
        b"\x00\x00\x00\n\x8b\xe6&\x08",
        b"\x00\x02\xb6\xb1\x01\x11&\x08",
        b"\x00\x00\x00\x03l\x97\xca\x88\x00\x00\x00\x03\x00\x00\x00\x0e",
        b'\x01{"a": 1, "b": [true, null]}',
        b"\x00\x00\x00\x01\x00\x00\x00\x01\x00\x00\x00\x17"
        b"\x00\x00\x00\x03\x00\x00\x00\x01"
        b"\x00\x00\x00\x04\x00\x00\x00\x01"
        b"\xff\xff\xff\xff"
        b"\x00\x00\x00\x04\xff\xff\xff\xfd",
    ],
    [b"\xff\xff\xff\xff", b"\x00"] + [None] * (len(COLUMN_NAMES) - 2),
    [None] * len(COLUMN_NAMES),
]


def mixed_rows(formats):
    return [
        [
            TEXT_ROWS[row][col] if formats[col] == 0 else BINARY_ROWS[row][col]
            for col in range(len(COLUMN_NAMES))
        ]
        for row in range(len(TEXT_ROWS))
    ]


@unittest.skipUnless(
    harness.env_bins("BLOOD_DIFF_INITDB", "BLOOD_DIFF_PG_CTL")
    or os.environ.get("BLOOD_DIFF_BLOOD_BIN"),
    "set BLOOD_DIFF_INITDB/PG_CTL and/or BLOOD_DIFF_BLOOD_BIN to run "
    "binary result format integration tests",
)
class BinaryResultIntegrationTests(unittest.TestCase):
    def run_for_each_server(self, check):
        for name, server in harness.available_servers():
            with self.subTest(server=name), server() as port:
                conn = ExtendedConn(port)
                try:
                    for sql in SETUP:
                        res = conn.query(sql)
                        self.assertEqual(res.errors, [], res.errors)
                    check(conn)
                finally:
                    conn.close()

    def fetch(self, conn, label, result_formats):
        statement = f"{label}_stmt"
        portal = f"{label}_portal"
        query = f"SELECT {COLUMNS} FROM binary_results"

        conn.parse(statement, query)
        conn.bind(portal, statement, result_formats=result_formats)
        conn.describe("P", portal)
        conn.execute(portal)
        conn.sync()
        result = conn.read()
        self.assertEqual(result.errors, [], result.errors)
        self.assertEqual(result.statuses, ["I"])
        self.assertEqual(result.tags, ["SELECT 3"])
        self.assertEqual(len(result.fields), 1)
        return result.fields[0], result.rows

    def assert_result(self, conn, label, result_formats, expected_formats,
                      expected_rows):
        fields, rows = self.fetch(conn, label, result_formats)
        self.assertEqual([f[0] for f in fields], COLUMN_NAMES)
        self.assertEqual([f[3] for f in fields], TYPE_OIDS)
        self.assertEqual([f[6] for f in fields], expected_formats)
        self.assertEqual(rows, expected_rows)

    def test_portal_describe_and_execute_text_default_formats(self):
        def check(conn):
            self.assert_result(conn, "text_default", (), ALL_TEXT, TEXT_ROWS)
        self.run_for_each_server(check)

    def test_portal_describe_and_execute_explicit_text_broadcast(self):
        def check(conn):
            self.assert_result(conn, "text_broadcast", (0,), ALL_TEXT, TEXT_ROWS)
        self.run_for_each_server(check)

    def test_portal_describe_and_execute_binary_broadcast(self):
        def check(conn):
            self.assert_result(
                conn, "binary_broadcast", (1,), ALL_BINARY, BINARY_ROWS
            )
        self.run_for_each_server(check)

    def test_portal_describe_and_execute_mixed_text_and_binary_formats(self):
        def check(conn):
            self.assert_result(
                conn,
                "mixed",
                tuple(MIXED_FORMATS),
                MIXED_FORMATS,
                mixed_rows(MIXED_FORMATS),
            )
        self.run_for_each_server(check)


if __name__ == "__main__":
    unittest.main()
