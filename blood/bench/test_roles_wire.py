#!/usr/bin/env python3
"""Wire-level role, privilege, and row-level security tests."""

from contextlib import ExitStack
import os
import socket
import struct
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_copy_transactions import PgConn, available_servers, env_bins, parse_error


class UserConn(PgConn):
    def __init__(self, port, user):
        self.sock = socket.create_connection(("127.0.0.1", port), 10)
        self.buf = bytearray()
        self.statuses = {}
        self.startup_errors = []
        params = b"user\x00" + user.encode() + b"\x00database\x00postgres\x00\x00"
        self.sock.sendall(struct.pack("!II", len(params) + 8, 196608) + params)
        while True:
            try:
                tag, payload = self._frame()
            except EOFError:
                break
            if tag == b"S":
                end = payload.index(0)
                key = payload[:end].decode("utf-8", "replace")
                value = payload[end + 1:].rstrip(b"\x00").decode("utf-8", "replace")
                self.statuses[key] = value
            elif tag == b"E":
                self.startup_errors.append(parse_error(payload))
            elif tag == b"Z":
                break


@unittest.skipUnless(
    env_bins("BLOOD_DIFF_INITDB", "BLOOD_DIFF_PG_CTL")
    or os.environ.get("BLOOD_DIFF_BLOOD_BIN"),
    "set BLOOD_DIFF_INITDB/PG_CTL and/or BLOOD_DIFF_BLOOD_BIN to run role wire tests",
)
class RolesPrivilegesWireTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.stack = ExitStack()
        cls.addClassCleanup(cls.stack.close)
        cls.servers = []
        for name, factory in available_servers():
            port = cls.stack.enter_context(factory())
            cls.servers.append((name, port))

    def test_role_lifecycle_catalog_and_session_context(self):
        for name, port in self.servers:
            with self.subTest(server=name):
                conn = PgConn(port)
                try:
                    self.assertEqual(conn.query("CREATE ROLE wire_alpha LOGIN").errors, [])
                    self.assertEqual(conn.query("CREATE ROLE wire_beta NOLOGIN").errors, [])
                    self.assertEqual(conn.query("GRANT wire_beta TO wire_alpha").errors, [])
                    res = conn.query(
                        "SELECT r.rolname, m.rolname, a.admin_option, a.inherit_option, a.set_option "
                        "FROM pg_auth_members a JOIN pg_roles r ON r.oid = a.roleid "
                        "JOIN pg_roles m ON m.oid = a.member "
                        "WHERE r.rolname = 'wire_beta' AND m.rolname = 'wire_alpha'"
                    )
                    self.assertEqual(res.errors, [])
                    self.assertEqual(
                        res.rows,
                        [[b"wire_beta", b"wire_alpha", b"f", b"t", b"t"]],
                    )
                    res = conn.query("SET ROLE wire_alpha")
                    self.assertEqual(res.errors, [])
                    res = conn.query("SELECT current_user, session_user, user")
                    self.assertEqual(res.errors, [])
                    self.assertEqual(res.rows, [[b"wire_alpha", b"postgres", b"wire_alpha"]])
                    res = conn.query("RESET ROLE")
                    self.assertEqual(res.errors, [])
                    res = conn.query("SELECT current_user, session_user")
                    self.assertEqual(res.rows, [[b"postgres", b"postgres"]])
                    res = conn.query("SET SESSION AUTHORIZATION wire_alpha")
                    self.assertEqual(res.errors, [])
                    res = conn.query("SELECT current_user, session_user")
                    self.assertEqual(res.rows, [[b"wire_alpha", b"wire_alpha"]])
                    res = conn.query("SET SESSION AUTHORIZATION DEFAULT")
                    self.assertEqual(res.errors, [])
                    res = conn.query("SELECT current_user, session_user")
                    self.assertEqual(res.rows, [[b"postgres", b"postgres"]])
                finally:
                    conn.close()

    def test_privilege_enforcement_and_grant_option(self):
        for name, port in self.servers:
            with self.subTest(server=name):
                conn = PgConn(port)
                try:
                    self.assertEqual(conn.query("CREATE ROLE wire_p_a LOGIN").errors, [])
                    self.assertEqual(conn.query("CREATE ROLE wire_p_b LOGIN").errors, [])
                    self.assertEqual(conn.query("CREATE TABLE wire_p_t (id int PRIMARY KEY, v text)").errors, [])
                    self.assertEqual(conn.query("INSERT INTO wire_p_t VALUES (1, 'one')").errors, [])
                    self.assertEqual(
                        conn.query("GRANT SELECT, INSERT ON wire_p_t TO wire_p_a WITH GRANT OPTION").errors,
                        [],
                    )
                    self.assertEqual(conn.query("SET ROLE wire_p_a").errors, [])
                    res = conn.query("SELECT id, v FROM wire_p_t")
                    self.assertEqual(res.errors, [])
                    self.assertEqual(res.rows, [[b"1", b"one"]])
                    self.assertEqual(conn.query("RESET ROLE").errors, [])
                    self.assertEqual(conn.query("SET ROLE wire_p_b").errors, [])
                    res = conn.query("SELECT id, v FROM wire_p_t")
                    self.assertEqual(len(res.errors), 1)
                    self.assertEqual(res.errors[0].get("C"), "42501")
                    res = conn.query("INSERT INTO wire_p_t VALUES (2, 'two')")
                    self.assertEqual(len(res.errors), 1)
                    self.assertEqual(res.errors[0].get("C"), "42501")
                    self.assertEqual(conn.query("RESET ROLE").errors, [])
                    self.assertEqual(conn.query("SET ROLE wire_p_a").errors, [])
                    self.assertEqual(conn.query("GRANT SELECT ON wire_p_t TO wire_p_b").errors, [])
                    self.assertEqual(conn.query("RESET ROLE").errors, [])
                    self.assertEqual(conn.query("SET ROLE wire_p_b").errors, [])
                    res = conn.query("SELECT id, v FROM wire_p_t")
                    self.assertEqual(res.errors, [])
                    self.assertEqual(res.rows, [[b"1", b"one"]])
                    self.assertEqual(conn.query("RESET ROLE").errors, [])
                    res = conn.query(
                        "SELECT has_table_privilege('wire_p_b', 'wire_p_t', 'SELECT'), "
                        "has_schema_privilege('wire_p_b', 'public', 'CREATE'), "
                        "has_database_privilege('wire_p_b', 'postgres', 'CONNECT')"
                    )
                    self.assertEqual(res.errors, [])
                    self.assertEqual(res.rows, [[b"t", b"f", b"t"]])
                    self.assertEqual(conn.query("SET ROLE wire_p_a").errors, [])
                    self.assertEqual(conn.query("REVOKE SELECT ON wire_p_t FROM wire_p_b").errors, [])
                    self.assertEqual(conn.query("RESET ROLE").errors, [])
                    res = conn.query("SELECT has_table_privilege('wire_p_b', 'wire_p_t', 'SELECT')")
                    self.assertEqual(res.rows, [[b"f"]])
                    self.assertEqual(conn.query("REVOKE SELECT, INSERT ON wire_p_t FROM wire_p_a CASCADE").errors, [])
                    res = conn.query("SELECT has_table_privilege('wire_p_a', 'wire_p_t', 'SELECT')")
                    self.assertEqual(res.rows, [[b"f"]])
                finally:
                    conn.close()

    def test_row_level_security_wire(self):
        for name, port in self.servers:
            with self.subTest(server=name):
                conn = PgConn(port)
                try:
                    self.assertEqual(conn.query("CREATE ROLE wire_rls_a LOGIN").errors, [])
                    self.assertEqual(conn.query("CREATE ROLE wire_rls_b LOGIN").errors, [])
                    self.assertEqual(conn.query("CREATE TABLE wire_rls_t (id int PRIMARY KEY, owner_name text)").errors, [])
                    self.assertEqual(
                        conn.query("INSERT INTO wire_rls_t VALUES (1, 'wire_rls_a'), (2, 'wire_rls_b')").errors,
                        [],
                    )
                    self.assertEqual(conn.query("GRANT SELECT, INSERT, UPDATE, DELETE ON wire_rls_t TO wire_rls_a, wire_rls_b").errors, [])
                    self.assertEqual(conn.query("ALTER TABLE wire_rls_t ENABLE ROW LEVEL SECURITY").errors, [])
                    self.assertEqual(
                        conn.query(
                            "CREATE POLICY wire_pol ON wire_rls_t FOR ALL TO wire_rls_a "
                            "USING (owner_name = current_user) WITH CHECK (owner_name = current_user)"
                        ).errors,
                        [],
                    )
                    res = conn.query(
                        "SELECT tablename, policyname, permissive, roles, cmd FROM pg_policies "
                        "WHERE tablename = 'wire_rls_t'"
                    )
                    self.assertEqual(res.errors, [])
                    self.assertEqual(res.rows, [[b"wire_rls_t", b"wire_pol", b"PERMISSIVE", b"{wire_rls_a}", b"ALL"]])
                    res = conn.query("SET ROLE wire_rls_a")
                    self.assertEqual(res.errors, [])
                    res = conn.query("SELECT id FROM wire_rls_t ORDER BY id")
                    self.assertEqual(res.errors, [])
                    self.assertEqual(res.rows, [[b"1"]])
                    res = conn.query("INSERT INTO wire_rls_t VALUES (3, 'wire_rls_b')")
                    self.assertEqual(len(res.errors), 1)
                    self.assertEqual(res.errors[0].get("C"), "42501")
                    res = conn.query("RESET ROLE")
                    self.assertEqual(res.errors, [])
                    res = conn.query("SET ROLE wire_rls_b")
                    self.assertEqual(res.errors, [])
                    res = conn.query("SELECT id FROM wire_rls_t")
                    self.assertEqual(res.errors, [])
                    self.assertEqual(res.rows, [])
                    res = conn.query("RESET ROLE")
                    self.assertEqual(res.errors, [])
                    res = conn.query("SELECT id FROM wire_rls_t ORDER BY id")
                    self.assertEqual(res.rows, [[b"1"], [b"2"]])
                finally:
                    conn.close()

    def test_role_login_startup_and_transaction_rollback(self):
        for name, port in self.servers:
            with self.subTest(server=name):
                conn = PgConn(port)
                try:
                    self.assertEqual(conn.query("CREATE ROLE wire_login LOGIN").errors, [])
                    self.assertEqual(conn.query("CREATE ROLE wire_nologin NOLOGIN").errors, [])
                finally:
                    conn.close()
                user_conn = UserConn(port, "wire_login")
                try:
                    self.assertEqual(user_conn.startup_errors, [])
                    self.assertEqual(user_conn.statuses.get("is_superuser"), "off")
                    self.assertEqual(user_conn.statuses.get("session_authorization"), "wire_login")
                    res = user_conn.query("SELECT current_user, session_user")
                    self.assertEqual(res.errors, [])
                    self.assertEqual(res.rows, [[b"wire_login", b"wire_login"]])
                finally:
                    user_conn.close()
                denied = UserConn(port, "wire_nologin")
                try:
                    self.assertTrue(denied.startup_errors)
                    self.assertEqual(denied.startup_errors[0].get("C"), "28000")
                finally:
                    denied.close()
                missing = UserConn(port, "wire_missing_role")
                try:
                    self.assertTrue(missing.startup_errors)
                    self.assertEqual(missing.startup_errors[0].get("C"), "28000")
                finally:
                    missing.close()
                conn = PgConn(port)
                try:
                    self.assertEqual(conn.query("BEGIN").errors, [])
                    self.assertEqual(conn.query("CREATE ROLE wire_tx_role LOGIN").errors, [])
                    self.assertEqual(conn.query("SET ROLE wire_login").errors, [])
                    self.assertEqual(conn.query("ROLLBACK").errors, [])
                    res = conn.query("SELECT current_user")
                    self.assertEqual(res.rows, [[b"postgres"]])
                    res = conn.query("SELECT count(*) FROM pg_roles WHERE rolname = 'wire_tx_role'")
                    self.assertEqual(res.rows, [[b"0"]])
                finally:
                    conn.close()


if __name__ == "__main__":
    unittest.main()
