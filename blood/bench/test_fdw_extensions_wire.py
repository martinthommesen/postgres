#!/usr/bin/env python3
"""Wire-level SQL/MED, extension, and procedural language tests."""

from contextlib import ExitStack
import os
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_copy_transactions import PgConn, available_servers, blood_server, env_bins


@unittest.skipUnless(
    env_bins("BLOOD_DIFF_INITDB", "BLOOD_DIFF_PG_CTL")
    or os.environ.get("BLOOD_DIFF_BLOOD_BIN"),
    "set BLOOD_DIFF_INITDB/PG_CTL and/or BLOOD_DIFF_BLOOD_BIN to run wire tests",
)
class SqlMedLanguageWireTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.stack = ExitStack()
        cls.addClassCleanup(cls.stack.close)
        cls.servers = []
        for name, factory in available_servers():
            port = cls.stack.enter_context(factory())
            cls.servers.append((name, port))

    def test_foreign_ddl_catalogs_and_language_resolution(self):
        for name, port in self.servers:
            with self.subTest(server=name):
                conn = PgConn(port)
                try:
                    self.assertEqual(
                        conn.query("CREATE FOREIGN DATA WRAPPER wire_fdw OPTIONS (a '1')").errors,
                        [],
                    )
                    res = conn.query(
                        "SELECT fdwname, fdwowner, fdwhandler, fdwvalidator, fdwoptions "
                        "FROM pg_foreign_data_wrapper WHERE fdwname = 'wire_fdw'"
                    )
                    self.assertEqual(res.errors, [])
                    self.assertEqual(res.rows, [[b"wire_fdw", b"10", b"0", b"0", b"{a=1}"]])
                    self.assertEqual(
                        conn.query("CREATE SERVER wire_srv FOREIGN DATA WRAPPER wire_fdw OPTIONS (host 'localhost')").errors,
                        [],
                    )
                    res = conn.query(
                        "SELECT srvname, srvowner, srvoptions FROM pg_foreign_server WHERE srvname = 'wire_srv'"
                    )
                    self.assertEqual(res.rows, [[b"wire_srv", b"10", b"{host=localhost}"]])
                    self.assertEqual(
                        conn.query("CREATE USER MAPPING FOR CURRENT_USER SERVER wire_srv OPTIONS (user 'u')").errors,
                        [],
                    )
                    res = conn.query(
                        "SELECT u.umuser, s.srvname, u.umoptions FROM pg_user_mapping u "
                        "JOIN pg_foreign_server s ON s.oid = u.umserver"
                    )
                    self.assertEqual(res.rows, [[b"10", b"wire_srv", b"{user=u}"]])
                    self.assertEqual(
                        conn.query("CREATE FOREIGN TABLE wire_ft (id int NOT NULL, name text) SERVER wire_srv OPTIONS (filename 'x.csv')").errors,
                        [],
                    )
                    res = conn.query(
                        "SELECT c.relname, c.relkind, ft.ftoptions FROM pg_foreign_table ft "
                        "JOIN pg_class c ON c.oid = ft.ftrelid WHERE c.relname = 'wire_ft'"
                    )
                    self.assertEqual(res.rows, [[b"wire_ft", b"f", b"{filename=x.csv}"]])
                    res = conn.query("SELECT * FROM wire_ft")
                    self.assertEqual([e.get("C") for e in res.errors], ["55000"])
                    self.assertEqual(
                        conn.query("CREATE TRUSTED PROCEDURAL LANGUAGE wire_lang HANDLER plpgsql_call_handler INLINE plpgsql_inline_handler VALIDATOR plpgsql_validator").errors,
                        [],
                    )
                    res = conn.query(
                        "SELECT lanname, lanpltrusted, lanplcallfoid, laninline, lanvalidator "
                        "FROM pg_language WHERE lanname = 'wire_lang'"
                    )
                    self.assertEqual(res.rows, [[b"wire_lang", b"t", b"13191", b"13192", b"13193"]])
                    self.assertEqual(
                        conn.query("CREATE FUNCTION wire_lf() RETURNS int LANGUAGE wire_lang AS $$BEGIN RETURN 7; END;$$").errors,
                        [],
                    )
                    res = conn.query("SELECT wire_lf()")
                    self.assertEqual(res.rows, [[b"7"]])
                    self.assertEqual(conn.query("DO LANGUAGE wire_lang $$BEGIN PERFORM 1; END$$").errors, [])
                    self.assertEqual(conn.query("DROP FOREIGN TABLE wire_ft").errors, [])
                    self.assertEqual(conn.query("DROP USER MAPPING FOR CURRENT_USER SERVER wire_srv").errors, [])
                    self.assertEqual(conn.query("DROP SERVER wire_srv").errors, [])
                    self.assertEqual(conn.query("DROP FOREIGN DATA WRAPPER wire_fdw").errors, [])
                finally:
                    conn.close()


@unittest.skipUnless(
    os.environ.get("BLOOD_DIFF_BLOOD_BIN"),
    "set BLOOD_DIFF_BLOOD_BIN to run built-in extension and FDW wire tests",
)
class BuiltinExtensionFdwWireTests(unittest.TestCase):
    def test_extensions_file_fdw_and_loopback_fdw(self):
        with tempfile.TemporaryDirectory() as td:
            csv_path = Path(td) / "wire.csv"
            csv_path.write_text("id,name\n1,Alice\n2,Bob\n")
            with blood_server() as port:
                conn = PgConn(port)
                try:
                    res = conn.query("CREATE EXTENSION pgcrypto")
                    self.assertEqual(res.errors, [])
                    res = conn.query("SELECT digest('abc', 'md5')")
                    self.assertEqual(res.errors, [])
                    self.assertEqual(res.rows, [[b"\\x900150983cd24fb0d6963f7d28e17f72"]])
                    res = conn.query("CREATE EXTENSION \"uuid-ossp\"")
                    self.assertEqual(res.errors, [])
                    res = conn.query("SELECT uuid_nil(), uuid_generate_v5(uuid_ns_dns(), 'example.com')")
                    self.assertEqual(res.errors, [])
                    self.assertEqual(
                        res.rows,
                        [[b"00000000-0000-0000-0000-000000000000", b"cfbff0d1-9375-5685-968c-48ce8b15ae17"]],
                    )
                    self.assertEqual(conn.query("CREATE EXTENSION file_fdw").errors, [])
                    self.assertEqual(
                        conn.query("CREATE SERVER wire_file FOREIGN DATA WRAPPER file_fdw").errors,
                        [],
                    )
                    self.assertEqual(
                        conn.query(
                            "CREATE FOREIGN TABLE wire_csv (id int, name text) SERVER wire_file "
                            f"OPTIONS (filename '{csv_path}', format 'csv', header 'true')"
                        ).errors,
                        [],
                    )
                    res = conn.query("SELECT id, name FROM wire_csv ORDER BY id")
                    self.assertEqual(res.errors, [])
                    self.assertEqual(res.rows, [[b"1", b"Alice"], [b"2", b"Bob"]])
                    res = conn.query("INSERT INTO wire_csv VALUES (3, 'x')")
                    self.assertEqual([e.get("C") for e in res.errors], ["0A000"])
                    self.assertEqual(conn.query("CREATE EXTENSION postgres_fdw").errors, [])
                    self.assertEqual(
                        conn.query("CREATE SERVER wire_pg FOREIGN DATA WRAPPER postgres_fdw").errors,
                        [],
                    )
                    self.assertEqual(conn.query("CREATE TABLE wire_local (id int, v text)").errors, [])
                    self.assertEqual(
                        conn.query("CREATE FOREIGN TABLE wire_pg_ft (id int, v text) SERVER wire_pg OPTIONS (schema_name 'public', table_name 'wire_local')").errors,
                        [],
                    )
                    self.assertEqual(conn.query("INSERT INTO wire_pg_ft VALUES (1, 'one')").errors, [])
                    res = conn.query("SELECT id, v FROM wire_local")
                    self.assertEqual(res.rows, [[b"1", b"one"]])
                    self.assertEqual(conn.query("UPDATE wire_pg_ft SET v = 'ONE' WHERE id = 1").errors, [])
                    res = conn.query("SELECT v FROM wire_local")
                    self.assertEqual(res.rows, [[b"ONE"]])
                finally:
                    conn.close()


if __name__ == "__main__":
    unittest.main()
