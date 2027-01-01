#!/usr/bin/env python3
"""Optional RowDescription metadata comparison for math projections in C and Blood."""

from contextlib import ExitStack
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_copy_transactions import PgConn, blood_server, c_server, env_bins

MATH_COLUMNS = (
    "round(i), round(i,0), trunc(i), ceil(i), floor(i), sign(i), mod(i,2), "
    "round(n), round(n,0), trunc(n), ceil(n), floor(n), sign(n), mod(n,2)"
)

QUERIES = [
    f"SELECT {MATH_COLUMNS} FROM math_items ORDER BY id",
    f"SELECT {MATH_COLUMNS} FROM math_items WHERE false",
    f"SELECT {MATH_COLUMNS} FROM math_empty",
    f"SELECT {MATH_COLUMNS} FROM math_items WHERE n IS NULL",
]

SETUP = [
    "CREATE TABLE math_items (id integer, i integer, n numeric)",
    "CREATE TABLE math_empty (id integer, i integer, n numeric)",
    "INSERT INTO math_items VALUES (1, 2, '1.25'), (2, -3, '-2.50'), "
    "(3, NULL, NULL)",
]


@unittest.skipUnless(
    env_bins("BLOOD_DIFF_INITDB", "BLOOD_DIFF_PG_CTL", "BLOOD_DIFF_BLOOD_BIN"),
    "set BLOOD_DIFF_INITDB/PG_CTL and BLOOD_DIFF_BLOOD_BIN to compare "
    "RowDescription metadata",
)
class MathMetadataTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.stack = ExitStack()
        cls.addClassCleanup(cls.stack.close)
        cls.c_port = cls.stack.enter_context(c_server())
        cls.b_port = cls.stack.enter_context(blood_server())
        for port in (cls.c_port, cls.b_port):
            conn = PgConn(port)
            try:
                for sql in SETUP:
                    res = conn.query(sql)
                    if res.errors:
                        raise RuntimeError(f"setup failed for {sql!r}: {res.errors}")
            finally:
                conn.close()

    def metadata(self, port, sql):
        conn = PgConn(port)
        try:
            res = conn.query(sql)
        finally:
            conn.close()
        self.assertEqual(res.errors, [], sql)
        self.assertEqual(len(res.fields), 1, sql)
        # name, type OID, type size, type modifier
        return [(f[0], f[3], f[4], f[5]) for f in res.fields[0]]

    def test_math_row_description_matches_c_postgres(self):
        for sql in QUERIES:
            with self.subTest(sql=sql):
                c_fields = self.metadata(self.c_port, sql)
                b_fields = self.metadata(self.b_port, sql)
                self.assertEqual(b_fields, c_fields)


if __name__ == "__main__":
    unittest.main()
