#!/usr/bin/env python3
"""Wire-level RETURNING tests for C and Blood postgresd."""

import os
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_copy_transactions as harness
from test_extended_recovery import (
    ExtendedIntegrationTestCase,
    field_shape,
    read_events,
)


SETUP = [
    "CREATE TABLE returning_wire ("
    "id integer PRIMARY KEY, v text, n integer DEFAULT 7)",
]

# name, type OID, type size, type modifier, format
RETURNING_SHAPE = [
    ("id", 23, 4, -1, 0),
    ("label", 25, -1, -1, 0),
    ("n", 23, 4, -1, 0),
]
STAR_SHAPE = [
    ("id", 23, 4, -1, 0),
    ("v", 25, -1, -1, 0),
    ("n", 23, 4, -1, 0),
]
ID_V_SHAPE = [
    ("id", 23, 4, -1, 0),
    ("v", 25, -1, -1, 0),
]


@unittest.skipUnless(
    harness.env_bins("BLOOD_DIFF_INITDB", "BLOOD_DIFF_PG_CTL")
    or os.environ.get("BLOOD_DIFF_BLOOD_BIN"),
    "set BLOOD_DIFF_INITDB/PG_CTL and/or BLOOD_DIFF_BLOOD_BIN to run "
    "RETURNING wire integration tests",
)
class ReturningWireIntegrationTests(ExtendedIntegrationTestCase):
    def begin(self, conn):
        res = conn.query("BEGIN")
        self.assertEqual(res.errors, [], res.errors)
        self.assertEqual(res.tags, ["BEGIN"])
        self.assertEqual(res.statuses, ["T"])

    def commit(self, conn):
        res = conn.query("COMMIT")
        self.assertEqual(res.errors, [], res.errors)
        self.assertEqual(res.tags, ["COMMIT"])
        self.assertEqual(res.statuses, ["I"])

    def prepare_portal(self, conn, statement, portal, sql, shape, describe=True):
        conn.parse(statement, sql)
        conn.bind(portal, statement)
        if describe:
            conn.describe("P", portal)
        conn.sync()
        expected = [("parse",), ("bind",)]
        if describe:
            expected.append(("row_description", shape))
        expected.append(("ready", "T"))
        self.assertEqual(read_events(conn, field_shape=field_shape), expected)

    def test_simple_query_returning_row_descriptions_and_tags(self):
        def check(conn):
            cases = [
                (
                    "INSERT INTO returning_wire (id, v) VALUES (1, 'a') "
                    "RETURNING id, v AS label, n",
                    "INSERT 0 1",
                    RETURNING_SHAPE,
                    [[b"1", b"a", b"7"]],
                ),
                (
                    "UPDATE returning_wire SET v = 'b', n = n + 1 "
                    "WHERE id = 1 RETURNING id, v AS label, n",
                    "UPDATE 1",
                    RETURNING_SHAPE,
                    [[b"1", b"b", b"8"]],
                ),
                (
                    "DELETE FROM returning_wire WHERE id = 1 "
                    "RETURNING id, v AS label, n",
                    "DELETE 1",
                    RETURNING_SHAPE,
                    [[b"1", b"b", b"8"]],
                ),
                (
                    "INSERT INTO returning_wire (id, v) VALUES (2, 'dup') "
                    "RETURNING *",
                    "INSERT 0 1",
                    STAR_SHAPE,
                    [[b"2", b"dup", b"7"]],
                ),
                # Empty RETURNING still sends a RowDescription and a zero tag.
                (
                    "UPDATE returning_wire SET v = 'x' WHERE id = 999 "
                    "RETURNING id, v AS label, n",
                    "UPDATE 0",
                    RETURNING_SHAPE,
                    [],
                ),
                (
                    "DELETE FROM returning_wire WHERE id = 999 "
                    "RETURNING id, v AS label, n",
                    "DELETE 0",
                    RETURNING_SHAPE,
                    [],
                ),
                (
                    "INSERT INTO returning_wire (id, v) VALUES (2, 'dup') "
                    "ON CONFLICT DO NOTHING RETURNING id, v AS label, n",
                    "INSERT 0 0",
                    RETURNING_SHAPE,
                    [],
                ),
            ]
            for sql, tag, shape, rows in cases:
                with self.subTest(sql=sql):
                    res = conn.query(sql)
                    self.assertEqual(res.errors, [], res.errors)
                    self.assertEqual(res.statuses, ["I"])
                    self.assertEqual(res.tags, [tag])
                    self.assertEqual(len(res.fields), 1)
                    self.assertEqual(field_shape(res.fields[0]), shape)
                    self.assertEqual(res.rows, rows)
        self.run_for_each_server(SETUP, check)

    def test_extended_suspended_insert_returning_completion_tags(self):
        def check(conn):
            self.begin(conn)
            self.prepare_portal(
                conn,
                "ins_stmt",
                "ins_portal",
                "INSERT INTO returning_wire (id, v) VALUES "
                "(10, 'a'), (11, 'b'), (12, 'c'), (13, 'd') "
                "RETURNING id, v",
                ID_V_SHAPE,
            )

            conn.execute("ins_portal", 2)
            conn.sync()
            self.assertEqual(read_events(conn, field_shape=field_shape), [
                ("data", [b"10", b"a"]),
                ("data", [b"11", b"b"]),
                ("suspended",),
                ("ready", "T"),
            ])

            conn.execute("ins_portal", 2)
            conn.sync()
            self.assertEqual(read_events(conn, field_shape=field_shape), [
                ("data", [b"12", b"c"]),
                ("data", [b"13", b"d"]),
                ("suspended",),
                ("ready", "T"),
            ])

            # At the exact boundary the portal stays suspended; the next
            # Execute completes it with zero rows returned by that call.
            conn.execute("ins_portal", 0)
            conn.sync()
            self.assertEqual(read_events(conn, field_shape=field_shape), [
                ("command", "INSERT 0 0"),
                ("ready", "T"),
            ])

            # Repeated Execute at the end stays a zero-row completion.
            conn.execute("ins_portal", 2)
            conn.sync()
            self.assertEqual(read_events(conn, field_shape=field_shape), [
                ("command", "INSERT 0 0"),
                ("ready", "T"),
            ])
            conn.execute("ins_portal", 0)
            conn.sync()
            self.assertEqual(read_events(conn, field_shape=field_shape), [
                ("command", "INSERT 0 0"),
                ("ready", "T"),
            ])

            # The completion tag counts rows returned by the final Execute,
            # not the total rows inserted by the portal.
            self.prepare_portal(
                conn,
                "ins_short_stmt",
                "ins_short_portal",
                "INSERT INTO returning_wire (id, v) VALUES "
                "(20, 'e'), (21, 'f'), (22, 'g') RETURNING id, v",
                ID_V_SHAPE,
                describe=False,
            )
            conn.execute("ins_short_portal", 2)
            conn.sync()
            self.assertEqual(read_events(conn, field_shape=field_shape), [
                ("data", [b"20", b"e"]),
                ("data", [b"21", b"f"]),
                ("suspended",),
                ("ready", "T"),
            ])
            conn.execute("ins_short_portal", 2)
            conn.sync()
            self.assertEqual(read_events(conn, field_shape=field_shape), [
                ("data", [b"22", b"g"]),
                ("command", "INSERT 0 1"),
                ("ready", "T"),
            ])
            conn.execute("ins_short_portal", 2)
            conn.sync()
            self.assertEqual(read_events(conn, field_shape=field_shape), [
                ("command", "INSERT 0 0"),
                ("ready", "T"),
            ])

            self.commit(conn)
            self.assert_count(conn, "returning_wire", 7)
        self.run_for_each_server(SETUP, check)

    def test_extended_suspended_update_returning_completion_tags(self):
        def check(conn):
            res = conn.query(
                "INSERT INTO returning_wire (id, v) VALUES "
                "(10, 'a'), (11, 'b'), (12, 'c')"
            )
            self.assertEqual(res.errors, [], res.errors)
            self.assertEqual(res.tags, ["INSERT 0 3"])

            self.begin(conn)
            self.prepare_portal(
                conn,
                "upd_stmt",
                "upd_portal",
                "UPDATE returning_wire SET v = 'u' WHERE id >= 10 "
                "RETURNING id, v",
                ID_V_SHAPE,
            )

            seen = []
            conn.execute("upd_portal", 1)
            conn.sync()
            events = read_events(conn, field_shape=field_shape)
            self.assertEqual(
                [event[0] for event in events],
                ["data", "suspended", "ready"],
            )
            self.assertEqual(events[-1], ("ready", "T"))
            seen.extend(event[1] for event in events if event[0] == "data")

            # Tag counts only the two rows returned by this final Execute.
            conn.execute("upd_portal", 0)
            conn.sync()
            events = read_events(conn, field_shape=field_shape)
            self.assertEqual(
                [event[0] for event in events],
                ["data", "data", "command", "ready"],
            )
            self.assertEqual(events[-2], ("command", "UPDATE 2"))
            self.assertEqual(events[-1], ("ready", "T"))
            seen.extend(event[1] for event in events if event[0] == "data")
            self.assertEqual(
                sorted(seen),
                [[b"10", b"u"], [b"11", b"u"], [b"12", b"u"]],
            )

            conn.execute("upd_portal", 0)
            conn.sync()
            self.assertEqual(read_events(conn, field_shape=field_shape), [
                ("command", "UPDATE 0"),
                ("ready", "T"),
            ])

            self.commit(conn)
            self.assert_count(conn, "returning_wire", 3)
        self.run_for_each_server(SETUP, check)

    def test_extended_suspended_delete_returning_completion_tags(self):
        def check(conn):
            res = conn.query(
                "INSERT INTO returning_wire (id, v) VALUES "
                "(20, 'a'), (21, 'b'), (22, 'c')"
            )
            self.assertEqual(res.errors, [], res.errors)
            self.assertEqual(res.tags, ["INSERT 0 3"])

            self.begin(conn)
            self.prepare_portal(
                conn,
                "del_stmt",
                "del_portal",
                "DELETE FROM returning_wire WHERE id >= 20 "
                "RETURNING id, v",
                ID_V_SHAPE,
            )

            seen = []
            for _ in range(3):
                conn.execute("del_portal", 1)
                conn.sync()
                events = read_events(conn, field_shape=field_shape)
                self.assertEqual(
                    [event[0] for event in events],
                    ["data", "suspended", "ready"],
                )
                self.assertEqual(events[-1], ("ready", "T"))
                seen.extend(
                    event[1] for event in events if event[0] == "data"
                )

            # The third Execute hit the exact boundary without completing.
            conn.execute("del_portal", 0)
            conn.sync()
            self.assertEqual(read_events(conn, field_shape=field_shape), [
                ("command", "DELETE 0"),
                ("ready", "T"),
            ])
            conn.execute("del_portal", 0)
            conn.sync()
            self.assertEqual(read_events(conn, field_shape=field_shape), [
                ("command", "DELETE 0"),
                ("ready", "T"),
            ])
            self.assertEqual(
                sorted(seen),
                [[b"20", b"a"], [b"21", b"b"], [b"22", b"c"]],
            )

            self.commit(conn)
            self.assert_count(conn, "returning_wire", 0)
        self.run_for_each_server(SETUP, check)

    def test_extended_empty_returning_completion_tags(self):
        def check(conn):
            res = conn.query(
                "INSERT INTO returning_wire (id, v) VALUES (1, 'seed')"
            )
            self.assertEqual(res.errors, [], res.errors)

            self.begin(conn)
            cases = [
                (
                    "empty_ins",
                    "INSERT INTO returning_wire (id, v) VALUES (1, 'dup') "
                    "ON CONFLICT DO NOTHING RETURNING id, v AS label, n",
                    "INSERT 0 0",
                ),
                (
                    "empty_upd",
                    "UPDATE returning_wire SET v = 'x' WHERE id = 999 "
                    "RETURNING id, v AS label, n",
                    "UPDATE 0",
                ),
                (
                    "empty_del",
                    "DELETE FROM returning_wire WHERE id = 999 "
                    "RETURNING id, v AS label, n",
                    "DELETE 0",
                ),
            ]
            for label, sql, tag in cases:
                with self.subTest(statement=label):
                    statement = f"{label}_stmt"
                    portal = f"{label}_portal"
                    self.prepare_portal(
                        conn,
                        statement,
                        portal,
                        sql,
                        RETURNING_SHAPE,
                    )
                    for max_rows in (2, 2, 0):
                        conn.execute(portal, max_rows)
                        conn.sync()
                        self.assertEqual(read_events(conn, field_shape=field_shape), [
                            ("command", tag),
                            ("ready", "T"),
                        ])

            self.commit(conn)
            self.assert_count(conn, "returning_wire", 1)
        self.run_for_each_server(SETUP, check)

    def test_invalid_bind_result_formats_count_prevents_insert_returning_mutation(self):
        def check(conn):
            # Too many result formats on INSERT ... RETURNING fails at Bind;
            # a pipelined Execute is skipped and the row is not inserted.
            conn.parse(
                "bad_stmt",
                "INSERT INTO returning_wire (id, v) VALUES (30, 'bad') "
                "RETURNING id, v",
            )
            conn.bind(
                "bad_portal",
                "bad_stmt",
                result_formats=[0, 0, 0],
            )
            conn.execute("bad_portal")
            conn.sync()
            self.assertEqual(read_events(conn, field_shape=field_shape), [
                ("parse",),
                ("error", "08P01"),
                ("ready", "I"),
            ])
            self.assert_count(conn, "returning_wire", 0)

            conn.parse(
                "bad_one_stmt",
                "INSERT INTO returning_wire (id, v) VALUES (31, 'bad') "
                "RETURNING id",
            )
            conn.bind(
                "bad_one_portal",
                "bad_one_stmt",
                result_formats=[0, 0],
            )
            conn.sync()
            self.assertEqual(read_events(conn, field_shape=field_shape), [
                ("parse",),
                ("error", "08P01"),
                ("ready", "I"),
            ])
            self.assert_count(conn, "returning_wire", 0)

            # One format is broadcast to every result column and is valid.
            conn.parse(
                "ok_stmt",
                "INSERT INTO returning_wire (id, v) VALUES (32, 'ok') "
                "RETURNING id, v",
            )
            conn.bind("ok_portal", "ok_stmt", result_formats=[0])
            conn.execute("ok_portal")
            conn.sync()
            self.assertEqual(read_events(conn, field_shape=field_shape), [
                ("parse",),
                ("bind",),
                ("data", [b"32", b"ok"]),
                ("command", "INSERT 0 1"),
                ("ready", "I"),
            ])
            self.assert_count(conn, "returning_wire", 1)

            # The same invalid Bind inside an explicit transaction aborts the
            # transaction and still prevents the mutation after rollback.
            self.begin(conn)
            conn.parse(
                "bad_tx_stmt",
                "INSERT INTO returning_wire (id, v) VALUES (33, 'bad') "
                "RETURNING id, v",
            )
            conn.bind(
                "bad_tx_portal",
                "bad_tx_stmt",
                result_formats=[0, 0, 0],
            )
            conn.execute("bad_tx_portal")
            conn.sync()
            self.assertEqual(read_events(conn, field_shape=field_shape), [
                ("parse",),
                ("error", "08P01"),
                ("ready", "E"),
            ])
            res = conn.query("SELECT count(*) FROM returning_wire")
            self.assertEqual([e.get("C") for e in res.errors], ["25P02"], res.errors)
            self.assertEqual(res.statuses, ["E"])
            self.assertEqual(res.tags, [])

            res = conn.query("ROLLBACK")
            self.assertEqual(res.errors, [], res.errors)
            self.assertEqual(res.tags, ["ROLLBACK"])
            self.assertEqual(res.statuses, ["I"])
            self.assert_count(conn, "returning_wire", 1)

            res = conn.query("SELECT id FROM returning_wire ORDER BY id")
            self.assertEqual(res.errors, [], res.errors)
            self.assertEqual(res.rows, [[b"32"]])
            self.assertEqual(res.statuses, ["I"])
        self.run_for_each_server(SETUP, check)


if __name__ == "__main__":
    unittest.main()
