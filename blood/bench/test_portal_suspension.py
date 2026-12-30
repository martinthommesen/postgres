#!/usr/bin/env python3
"""Optional named-portal suspension tests for C and Blood postgresd."""

import os
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_copy_transactions as harness
from test_extended_recovery import ExtendedConn


SETUP = [
    "CREATE TABLE portal_rows (id integer)",
    "INSERT INTO portal_rows VALUES (1), (2), (3), (4), (5)",
]


class PortalConn(ExtendedConn):
    """ExtendedConn with ordered backend events and Close helpers."""

    def close_portal(self, portal):
        self._send(b"C", b"P" + portal.encode() + b"\x00")

    def close_statement(self, statement):
        self._send(b"C", b"S" + statement.encode() + b"\x00")

    def read_events(self):
        events = []
        while True:
            tag, payload = self._frame()
            if tag == b"D":
                events.append(("D", harness.parse_data_row(payload)))
            elif tag == b"C":
                events.append((
                    "C",
                    payload.rstrip(b"\x00").decode("utf-8", "replace"),
                ))
            elif tag == b"E":
                events.append(("E", harness.parse_error(payload)))
            elif tag == b"T":
                events.append(("T", harness.parse_row_description(payload)))
            elif tag == b"Z":
                events.append(("Z", payload[:1].decode("ascii")))
                return events
            else:
                events.append((tag.decode("ascii"), payload))


@unittest.skipUnless(
    harness.env_bins("BLOOD_DIFF_INITDB", "BLOOD_DIFF_PG_CTL")
    or os.environ.get("BLOOD_DIFF_BLOOD_BIN"),
    "set BLOOD_DIFF_INITDB/PG_CTL and/or BLOOD_DIFF_BLOOD_BIN to run portal suspension integration tests",
)
class PortalSuspensionIntegrationTests(unittest.TestCase):
    def run_for_each_server(self, check):
        for name, server in harness.available_servers():
            with self.subTest(server=name), server() as port:
                conn = PortalConn(port)
                try:
                    for sql in SETUP:
                        res = conn.query(sql)
                        self.assertEqual(res.errors, [], res.errors)
                    check(conn)
                finally:
                    conn.close()

    def begin_named_portal(self, conn, statement="begin_stmt", portal="begin_portal"):
        conn.parse(statement, "BEGIN")
        conn.bind(portal, statement)
        conn.execute(portal, 0)
        conn.sync()
        self.assertEqual(
            conn.read_events(),
            [("1", b""), ("2", b""), ("C", "BEGIN"), ("Z", "T")],
        )

    def prepare_portal(
        self, conn, statement, portal, sql, param_types=(), params=()
    ):
        conn.parse(statement, sql, param_types)
        conn.bind(portal, statement, params)
        conn.sync()
        self.assertEqual(
            conn.read_events(),
            [("1", b""), ("2", b""), ("Z", "T")],
        )

    def assert_page(self, conn, rows, terminator, status="T"):
        self.assertEqual(
            conn.read_events(),
            [("D", row) for row in rows] + [terminator, ("Z", status)],
        )

    def test_named_portal_pages_rows_without_gaps_or_duplicates(self):
        def check(conn):
            self.begin_named_portal(conn)
            self.prepare_portal(
                conn,
                "page_stmt",
                "page_portal",
                "SELECT id FROM portal_rows WHERE id >= $1 ORDER BY id",
                [23],
                [b"1"],
            )

            conn.execute("page_portal", 2)
            conn.sync()
            self.assert_page(conn, [[b"1"], [b"2"]], ("s", b""))

            conn.execute("page_portal", 2)
            conn.sync()
            self.assert_page(conn, [[b"3"], [b"4"]], ("s", b""))

            conn.execute("page_portal", 2)
            conn.sync()
            self.assert_page(conn, [[b"5"]], ("C", "SELECT 1"))
        self.run_for_each_server(check)

    def test_idle_sync_expires_suspended_portal(self):
        def check(conn):
            conn.parse("page", "SELECT id FROM portal_rows ORDER BY id")
            conn.bind("p", "page")
            conn.execute("p", 1)
            conn.sync()
            self.assertEqual(conn.read_events(), [
                ("1", b""), ("2", b""), ("D", [b"1"]), ("s", b""), ("Z", "I"),
            ])
            conn.execute("p", 1)
            conn.sync()
            events = conn.read_events()
            self.assertEqual([event[0] for event in events], ["E", "Z"])
            self.assertEqual(events[0][1]["C"], "34000")
            self.assertEqual(events[1], ("Z", "I"))
        self.run_for_each_server(check)

    def test_exact_boundary_stays_suspended_then_completes_with_zero(self):
        def check(conn):
            self.begin_named_portal(conn)
            self.prepare_portal(
                conn,
                "boundary_stmt",
                "boundary_portal",
                "SELECT id FROM portal_rows WHERE id <= 4 ORDER BY id",
            )

            conn.execute("boundary_portal", 2)
            conn.sync()
            self.assert_page(conn, [[b"1"], [b"2"]], ("s", b""))

            conn.execute("boundary_portal", 2)
            conn.sync()
            self.assert_page(conn, [[b"3"], [b"4"]], ("s", b""))

            conn.execute("boundary_portal", 2)
            conn.sync()
            self.assert_page(conn, [], ("C", "SELECT 0"))
        self.run_for_each_server(check)

    def test_select_completion_count_tracks_rows_returned_by_execute(self):
        def check(conn):
            self.begin_named_portal(conn)
            self.prepare_portal(
                conn,
                "resume_stmt",
                "resume_portal",
                "SELECT id FROM portal_rows ORDER BY id",
            )

            conn.execute("resume_portal", 2)
            conn.sync()
            self.assert_page(conn, [[b"1"], [b"2"]], ("s", b""))

            conn.execute("resume_portal", 0)
            conn.sync()
            self.assert_page(
                conn, [[b"3"], [b"4"], [b"5"]], ("C", "SELECT 3")
            )

            self.prepare_portal(
                conn,
                "full_stmt",
                "full_portal",
                "SELECT id FROM portal_rows ORDER BY id",
            )
            conn.execute("full_portal", 0)
            conn.sync()
            self.assert_page(
                conn,
                [[b"1"], [b"2"], [b"3"], [b"4"], [b"5"]],
                ("C", "SELECT 5"),
            )
        self.run_for_each_server(check)

    def test_close_suspended_portal_removes_it_and_keeps_connection_usable(self):
        def check(conn):
            self.begin_named_portal(conn)
            self.prepare_portal(
                conn,
                "close_stmt",
                "close_portal",
                "SELECT id FROM portal_rows ORDER BY id",
            )

            conn.execute("close_portal", 2)
            conn.sync()
            self.assert_page(conn, [[b"1"], [b"2"]], ("s", b""))

            conn.close_portal("close_portal")
            conn.close_statement("close_stmt")
            conn.sync()
            self.assertEqual(
                conn.read_events(),
                [("3", b""), ("3", b""), ("Z", "T")],
            )

            conn.execute("close_portal", 2)
            conn.sync()
            events = conn.read_events()
            self.assertEqual([event[0] for event in events], ["E", "Z"])
            self.assertEqual(events[0][1].get("C"), "34000")
            self.assertEqual(events[1], ("Z", "E"))

            res = conn.query("ROLLBACK")
            self.assertEqual(res.errors, [])
            self.assertEqual(res.tags, ["ROLLBACK"])
            self.assertEqual(res.statuses, ["I"])
            res = conn.query("SELECT count(*) FROM portal_rows")
            self.assertEqual(res.errors, [])
            self.assertEqual(res.tags, ["SELECT 1"])
            self.assertEqual(res.rows, [[b"5"]])
            self.assertEqual(res.statuses, ["I"])
        self.run_for_each_server(check)


if __name__ == "__main__":
    unittest.main()
