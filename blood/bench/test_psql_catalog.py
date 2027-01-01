#!/usr/bin/env python3
"""psql system catalog compatibility tests for Blood and C postgresd."""

from contextlib import ExitStack
import os
from pathlib import Path
import shutil
import subprocess
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_copy_transactions import PgConn, blood_server, c_server, env_bins

SETUP = [
    "CREATE TABLE psql_parent (id integer PRIMARY KEY)",
    "CREATE TABLE psql_demo (id integer PRIMARY KEY, name text NOT NULL DEFAULT 'x', "
    "parent_id integer REFERENCES psql_parent(id), amount numeric(10,2) "
    "CHECK (amount > 0))",
    "CREATE INDEX psql_demo_name_idx ON psql_demo(name)",
    "CREATE VIEW psql_demo_view AS SELECT id, name FROM psql_demo",
    "COMMENT ON TABLE psql_demo IS 'demo table comment'",
    "COMMENT ON COLUMN psql_demo.id IS 'demo id comment'",
    "COMMENT ON VIEW psql_demo_view IS 'demo view comment'",
    "COMMENT ON INDEX psql_demo_name_idx IS 'demo index comment'",
    "COMMENT ON SCHEMA public IS 'demo schema comment'",
    "COMMENT ON ROLE postgres IS 'demo role comment'",
    "COMMENT ON DATABASE postgres IS 'demo database comment'",
]

DIRECT_QUERIES = [
    "SELECT current_database(), current_schema()",
    "SELECT relname FROM pg_catalog.pg_class WHERE relname = 'psql_demo'",
    "SELECT table_name FROM information_schema.tables "
    "WHERE table_schema = 'public' ORDER BY table_name",
    "SELECT column_name, data_type FROM information_schema.columns "
    "WHERE table_name = 'psql_demo' ORDER BY ordinal_position",
    "SELECT nspname FROM pg_namespace WHERE nspname = 'public'",
    "SELECT rolname FROM pg_roles WHERE rolname = 'postgres'",
    "SELECT datname FROM pg_database WHERE datname = 'postgres'",
    "SELECT pg_encoding_to_char(6), pg_size_pretty(10485760::bigint), format_type(23, -1), "
    "format_type(1700, 655366)",
]


def find_psql():
    configured = os.environ.get("BLOOD_DIFF_PSQL")
    if configured:
        return configured
    return shutil.which("psql")


@unittest.skipUnless(
    os.environ.get("BLOOD_DIFF_BLOOD_BIN") and find_psql(),
    "set BLOOD_DIFF_BLOOD_BIN and BLOOD_DIFF_PSQL (or put psql on PATH) to run "
    "psql catalog compatibility tests",
)
class PsqlCatalogTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.psql_bin = find_psql()
        cls.stack = ExitStack()
        cls.addClassCleanup(cls.stack.close)
        cls.b_port = cls.stack.enter_context(blood_server())
        cls.c_port = None
        if env_bins("BLOOD_DIFF_INITDB", "BLOOD_DIFF_PG_CTL"):
            cls.c_port = cls.stack.enter_context(c_server())
        for port in [p for p in (cls.b_port, cls.c_port) if p]:
            conn = PgConn(port)
            try:
                for sql in SETUP:
                    res = conn.query(sql)
                    if res.errors:
                        raise RuntimeError(f"setup failed for {sql!r}: {res.errors}")
            finally:
                conn.close()

    def psql(self, port, command):
        proc = subprocess.run(
            [
                self.psql_bin,
                "-h", "127.0.0.1",
                "-p", str(port),
                "-U", "postgres",
                "-d", "postgres",
                "-X",
                "-c", command,
            ],
            capture_output=True,
            text=True,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(proc.stderr, "")
        return proc.stdout

    def test_psql_meta_commands_against_blood(self):
        cases = [
            ("\\dt", ["List of tables", "public", "psql_demo", "psql_parent", "table", "postgres"]),
            ("\\dv", ["List of views", "public", "psql_demo_view", "view", "postgres"]),
            ("\\di", ["List of indexes", "psql_demo_name_idx", "index", "psql_demo"]),
            ("\\dn", ["List of schemas", "public"]),
            ("\\du", ["List of roles", "postgres", "Superuser", "Create role", "Create DB", "Replication"]),
            ("\\l", ["List of databases", "postgres", "UTF8", "libc", "C"]),
        ]
        for command, expected in cases:
            with self.subTest(command=command):
                output = self.psql(self.b_port, command)
                for text in expected:
                    self.assertIn(text, output)

        describe = self.psql(self.b_port, "\\d psql_demo")
        for text in [
            'Table "public.psql_demo"',
            "integer",
            "text",
            "numeric(10,2)",
            "not null",
            "'x'::text",
            "psql_demo_name_idx",
            "PRIMARY KEY",
            "CHECK",
            "FOREIGN KEY",
            "REFERENCES psql_parent(id)",
        ]:
            self.assertIn(text, describe)
        view = self.psql(self.b_port, "\\d psql_demo_view")
        self.assertIn('View "public.psql_demo_view"', view)
        self.assertIn("integer", view)
        self.assertIn("text", view)

    def test_psql_detailed_descriptions(self):
        table = self.psql(self.b_port, "\\d+ psql_demo")
        for text in ["Description", "demo id comment", "not null", "PRIMARY KEY", "CHECK"]:
            self.assertIn(text, table)
        view = self.psql(self.b_port, "\\d+ psql_demo_view")
        self.assertIn('View "public.psql_demo_view"', view)
        self.assertIn("Description", view)
        table_list = self.psql(self.b_port, "\\dt+")
        for text in ["Access method", "psql_demo", "demo table comment"]:
            self.assertIn(text, table_list)
        view_list = self.psql(self.b_port, "\\dv+")
        self.assertIn("demo view comment", view_list)
        index_list = self.psql(self.b_port, "\\di+")
        self.assertIn("demo index comment", index_list)
        schema_list = self.psql(self.b_port, "\\dn+")
        self.assertIn("demo schema comment", schema_list)
        role_list = self.psql(self.b_port, "\\du+")
        self.assertIn("demo role comment", role_list)
        database_list = self.psql(self.b_port, "\\l+")
        self.assertIn("demo database comment", database_list)

    def test_psql_listings_match_c_postgres(self):
        if self.c_port is None:
            self.skipTest("set BLOOD_DIFF_INITDB/BLOOD_DIFF_PG_CTL to compare with C postgres")
        for command in ("\\dt", "\\dv", "\\dn", "\\du"):
            with self.subTest(command=command):
                self.assertEqual(
                    self.psql(self.b_port, command),
                    self.psql(self.c_port, command),
                )
        blood_indexes = self.psql(self.b_port, "\\di").splitlines()
        c_indexes = self.psql(self.c_port, "\\di").splitlines()
        # Blood names single-column primary key indexes <table>_<column>_key;
        # PostgreSQL names them <table>_pkey.
        def normalize(lines):
            normalized = []
            for line in lines:
                if "|" in line and not line.startswith(" Schema"):
                    parts = [part.strip() for part in line.split("|")]
                    if len(parts) == 5 and parts[2] == "index":
                        if parts[1].startswith("psql_demo_id_key"):
                            parts[1] = "psql_demo_pkey"
                        elif parts[1].startswith("psql_parent_id_key"):
                            parts[1] = "psql_parent_pkey"
                        normalized.append("|".join(parts))
                        continue
                normalized.append(line)
            return sorted(normalized)
        self.assertEqual(normalize(blood_indexes), normalize(c_indexes))

    def test_direct_catalog_queries_over_wire(self):
        conn = PgConn(self.b_port)
        try:
            res = conn.query("SELECT relname FROM pg_class WHERE relname = 'psql_demo'")
            self.assertEqual(res.errors, [])
            self.assertEqual(res.rows, [[b"psql_demo"]])

            res = conn.query(
                "SELECT table_name FROM information_schema.tables "
                "WHERE table_schema = 'public' ORDER BY table_name"
            )
            self.assertEqual(res.errors, [])
            self.assertEqual(
                res.rows,
                [[b"psql_demo"], [b"psql_demo_view"], [b"psql_parent"]],
            )

            res = conn.query("SELECT pg_get_viewdef('psql_demo_view')")
            self.assertEqual(res.errors, [])
            self.assertIn(b"SELECT", res.rows[0][0])

            res = conn.query("INSERT INTO pg_class VALUES (1)")
            self.assertEqual(len(res.errors), 1)
            self.assertEqual(res.errors[0].get("C"), "42501")

            res = conn.query("BEGIN")
            self.assertEqual(res.errors, [])
            res = conn.query("CREATE TABLE psql_tx_table (id integer)")
            self.assertEqual(res.errors, [])
            res = conn.query("SELECT relname FROM pg_class WHERE relname = 'psql_tx_table'")
            self.assertEqual(res.rows, [[b"psql_tx_table"]])
            res = conn.query("ROLLBACK")
            self.assertEqual(res.errors, [])
            res = conn.query("SELECT relname FROM pg_class WHERE relname = 'psql_tx_table'")
            self.assertEqual(res.rows, [])
        finally:
            conn.close()

        if self.c_port is not None:
            for sql in DIRECT_QUERIES:
                with self.subTest(sql=sql):
                    c_conn = PgConn(self.c_port)
                    b_conn = PgConn(self.b_port)
                    try:
                        c_res = c_conn.query(sql)
                        b_res = b_conn.query(sql)
                    finally:
                        c_conn.close()
                        b_conn.close()
                    self.assertEqual(c_res.errors, [], sql)
                    self.assertEqual(b_res.errors, [], sql)
                    self.assertEqual(b_res.rows, c_res.rows, sql)


if __name__ == "__main__":
    unittest.main()
