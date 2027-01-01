#!/usr/bin/env python3
"""Optional RowDescription metadata comparison for C and Blood postgresd."""

from contextlib import ExitStack
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_copy_transactions import PgConn, blood_server, c_server, env_bins

QUERIES = [
    # Grouped arithmetic and aggregates.
    "SELECT count(*) + 1 FROM meta_items",
    "SELECT sum(v) + 1 FROM meta_items",
    "SELECT count(*)::text FROM meta_items",
    "SELECT avg(v) * 2 FROM meta_items",
    "SELECT k + 1 FROM meta_items GROUP BY k",
    "SELECT sum(k) FROM meta_items GROUP BY k",
    "SELECT bool_and(b) FROM meta_items",
    "SELECT k AS key_alias, k + 1 AS next_k, sum(v) AS total_v, "
    "count(*)::text AS label FROM meta_items GROUP BY k",
    # Empty joins (inner: no rows, left: null-extended aggregates).
    "SELECT m.k + 1, count(*) + 1, sum(e.v), avg(e.v) * 2, bool_and(e.b) "
    "FROM meta_items m JOIN meta_empty e ON m.id = e.id GROUP BY m.k",
    "SELECT m.k + 1 AS next_k, count(e.id) + 1 AS n "
    "FROM meta_items m LEFT JOIN meta_empty e ON m.id = e.id GROUP BY m.k",
    "SELECT m.k + 1 AS next_k, sum(e.v) AS total_v, bool_and(e.b) AS all_true "
    "FROM meta_items m LEFT JOIN meta_empty e ON m.id = e.id GROUP BY m.k",
    # All-NULL results over filtered, empty, and null-containing inputs.
    "SELECT sum(v) + 1, avg(v) * 2, bool_and(b), sum(k), count(*)::text "
    "FROM meta_items WHERE false",
    "SELECT sum(v), avg(v), bool_and(b), sum(k) FROM meta_empty",
    "SELECT b, sum(v) + 1, avg(v) * 2, bool_and(b) "
    "FROM meta_items WHERE v IS NULL GROUP BY b",
    # Full-text search types and functions.
    "SELECT 'a:1 b:2'::tsvector",
    "SELECT 'a & b'::tsquery",
    "SELECT to_tsvector('english', 'The quick brown fox')",
    "SELECT to_tsquery('english', 'fox & dog')",
    "SELECT plainto_tsquery('english', 'The fat rats')",
    "SELECT phraseto_tsquery('english', 'fat the rat')",
    "SELECT websearch_to_tsquery('english', 'fat rat -cat')",
    "SELECT setweight('a:1'::tsvector, 'A')",
    "SELECT strip('a:1'::tsvector)",
    "SELECT length('a b'::tsvector)",
    "SELECT numnode('a & b'::tsquery)",
    "SELECT querytree('a & b'::tsquery)",
    "SELECT ts_rank('a:1'::tsvector, 'a'::tsquery)",
    "SELECT ts_rank_cd('a:1'::tsvector, 'a'::tsquery)",
    "SELECT ts_headline('english', 'The quick brown fox', to_tsquery('english', 'fox'))",
    "SELECT tsvector_to_array('b a'::tsvector)",
    "SELECT array_to_tsvector(ARRAY['b', 'a'])",
    "SELECT json_to_tsvector('simple', '{\"a\": \"b\"}', '[\"string\"]')",
    "SELECT 'a:1'::tsvector || 'b:2'::tsvector",
    "SELECT 'a'::tsquery && 'b'::tsquery",
    "SELECT 'a'::tsquery @> 'a & b'::tsquery",
    "SELECT 'a'::tsvector @@ 'a'::tsquery",
    "SELECT get_current_ts_config()",
    "SELECT 'english'::regconfig",
]

SETUP = [
    "CREATE TABLE meta_items (id integer, k bigint, v integer, b boolean)",
    "CREATE TABLE meta_empty (id integer, k bigint, v integer, b boolean)",
    "INSERT INTO meta_items VALUES (1, 10, 2, true), (2, 10, NULL, NULL), "
    "(3, 20, 4, false)",
]


@unittest.skipUnless(
    env_bins("BLOOD_DIFF_INITDB", "BLOOD_DIFF_PG_CTL", "BLOOD_DIFF_BLOOD_BIN"),
    "set BLOOD_DIFF_INITDB/PG_CTL and BLOOD_DIFF_BLOOD_BIN to compare "
    "RowDescription metadata",
)
class ResultMetadataTests(unittest.TestCase):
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

    def test_row_description_matches_c_postgres(self):
        for sql in QUERIES:
            with self.subTest(sql=sql):
                c_fields = self.metadata(self.c_port, sql)
                b_fields = self.metadata(self.b_port, sql)
                self.assertEqual(b_fields, c_fields)

    def test_extended_describe_metadata_matches_c_postgres(self):
        from test_extended_recovery import ExtendedConn, field_shape, read_events

        queries = [
            "SELECT to_tsvector('english', 'The quick brown fox')",
            "SELECT to_tsquery('english', 'fox & dog')",
            "SELECT ts_rank('a:1'::tsvector, 'a'::tsquery)",
            "SELECT ts_headline('english', 'The quick brown fox', "
            "to_tsquery('english', 'fox'))",
            "SELECT tsvector_to_array('b a'::tsvector)",
            "SELECT 'a'::tsvector || 'b'::tsvector",
            "SELECT 'a'::tsquery && 'b'::tsquery",
            "SELECT 'a'::tsquery <-> 'b'::tsquery",
            "SELECT 'a'::tsquery @> 'a & b'::tsquery",
            "SELECT 'a'::tsvector @@ 'a'::tsquery",
            "SELECT 'a'::tsvector @@@ 'a'::tsquery",
            "SELECT 'a:1'::tsvector < 'a:2'::tsvector",
            "SELECT get_current_ts_config()",
        ]

        def describe(port):
            conn = ExtendedConn(port)
            try:
                results = []
                for index, sql in enumerate(queries):
                    statement = f"fts_meta_{index}"
                    conn.parse(statement, sql)
                    conn.describe("S", statement)
                    conn.sync()
                    results.append(read_events(conn, field_shape=field_shape))
                return results
            finally:
                conn.close()

        self.assertEqual(describe(self.b_port), describe(self.c_port))


if __name__ == "__main__":
    unittest.main()
