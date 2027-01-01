#!/usr/bin/env python3
"""Optional MVCC, row/table/advisory locking, isolation, and savepoint wire tests."""

import os
import sys
import threading
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_copy_transactions as harness
from test_extended_recovery import ExtendedConn, read_events


def error_codes(result):
    return [error.get("C") for error in result.errors]


def wait_for_thread(thread, timeout=5.0):
    thread.join(timeout)
    return not thread.is_alive()


@unittest.skipUnless(
    harness.env_bins("BLOOD_DIFF_INITDB", "BLOOD_DIFF_PG_CTL")
    or os.environ.get("BLOOD_DIFF_BLOOD_BIN"),
    "set BLOOD_DIFF_INITDB/PG_CTL and/or BLOOD_DIFF_BLOOD_BIN to run MVCC wire tests",
)
class MvccLockingIntegrationTests(unittest.TestCase):
    def run_for_each_server(self, check):
        for name, server in harness.available_servers():
            with self.subTest(server=name), server() as port:
                first = harness.PgConn(port)
                second = harness.PgConn(port)
                try:
                    check(first, second)
                finally:
                    first.close()
                    second.close()

    def seed_table(self, conn):
        result = conn.query("CREATE TABLE lock_t (id int PRIMARY KEY, v int)")
        self.assertEqual(error_codes(result), [])
        result = conn.query("INSERT INTO lock_t VALUES (1, 10), (2, 20)")
        self.assertEqual(error_codes(result), [])
        self.assertEqual(result.tags, ["INSERT 0 2"])

    def test_row_locks_nowait_skip_locked_and_blocking_release(self):
        def check(first, second):
            self.seed_table(first)
            first.query("BEGIN")
            locked = first.query("SELECT id FROM lock_t WHERE id = 1 FOR UPDATE")
            self.assertEqual(error_codes(locked), [])
            self.assertEqual(locked.rows, [[b"1"]])

            second.query("BEGIN")
            nowait = second.query("SELECT id FROM lock_t WHERE id = 1 FOR UPDATE NOWAIT")
            self.assertEqual(error_codes(nowait), ["55P03"])
            self.assertEqual(nowait.statuses, ["E"])
            second.query("ROLLBACK")

            second.query("BEGIN")
            skipped = second.query("SELECT id FROM lock_t ORDER BY id FOR UPDATE SKIP LOCKED")
            self.assertEqual(error_codes(skipped), [])
            self.assertEqual(skipped.rows, [[b"2"]])
            second.query("COMMIT")

            second.query("BEGIN")
            skipped_limit = second.query("SELECT id FROM lock_t ORDER BY id FOR UPDATE SKIP LOCKED LIMIT 1")
            self.assertEqual(error_codes(skipped_limit), [])
            self.assertEqual(skipped_limit.rows, [[b"2"]])
            second.query("COMMIT")

            second.query("BEGIN")
            result = {}
            def waiter():
                result["rows"] = second.query("SELECT id FROM lock_t WHERE id = 1 FOR UPDATE")
            thread = threading.Thread(target=waiter)
            thread.start()
            time.sleep(0.25)
            self.assertTrue(thread.is_alive(), "second FOR UPDATE should wait for the first transaction")
            first.query("COMMIT")
            self.assertTrue(wait_for_thread(thread))
            self.assertEqual(error_codes(result["rows"]), [])
            self.assertEqual(result["rows"].rows, [[b"1"]])
            self.assertEqual(result["rows"].statuses, ["T"])
            second.query("COMMIT")

        self.run_for_each_server(check)

    def test_extended_protocol_blocking_lock_wait_preserves_pipeline(self):
        def check(first, second):
            self.seed_table(first)
            first.query("BEGIN")
            locked = first.query("SELECT id FROM lock_t WHERE id = 1 FOR UPDATE")
            self.assertEqual(error_codes(locked), [])

            ext = ExtendedConn(second.sock.getpeername()[1])
            try:
                result = {}
                def waiter():
                    ext.parse("wait_stmt", "SELECT id FROM lock_t WHERE id = $1 FOR UPDATE", [23])
                    ext.bind("wait_portal", "wait_stmt", [b"1"])
                    ext.execute("wait_portal")
                    ext.parse("tail_stmt", "SELECT 42")
                    ext.bind("tail_portal", "tail_stmt")
                    ext.execute("tail_portal")
                    ext.sync()
                    result["events"] = read_events(ext, until_ready=True)
                thread = threading.Thread(target=waiter)
                thread.start()
                time.sleep(0.3)
                self.assertTrue(thread.is_alive(), "extended Execute should block on the row lock")
                first.query("COMMIT")
                self.assertTrue(wait_for_thread(thread))
                events = result["events"]
                data = [event[1] for event in events if event[0] == "data"]
                commands = [event[1] for event in events if event[0] == "command"]
                ready = [event[1] for event in events if event[0] == "ready"]
                self.assertEqual(data, [[b"1"], [b"42"]], events)
                self.assertEqual(commands, ["SELECT 1", "SELECT 1"], events)
                self.assertEqual(ready, ["I"], events)
                self.assertEqual([event for event in events if event[0] == "error"], [], events)
            finally:
                ext.close()

        self.run_for_each_server(check)

    def test_extended_protocol_deadlock_aborts_with_40P01(self):
        def check(first, second):
            self.seed_table(first)
            one = ExtendedConn(first.sock.getpeername()[1])
            two = ExtendedConn(second.sock.getpeername()[1])
            try:
                self.assertEqual(error_codes(one.query("BEGIN")), [])
                self.assertEqual(error_codes(two.query("BEGIN")), [])
                one.parse("lock_one", "SELECT id FROM lock_t WHERE id = $1 FOR UPDATE", [23])
                one.bind("p_one", "lock_one", [b"1"])
                one.execute("p_one")
                one.sync()
                self.assertEqual(read_events(one, until_ready=True), [
                    ("parse",), ("bind",), ("data", [b"1"]), ("command", "SELECT 1"), ("ready", "T"),
                ])
                two.parse("lock_two", "SELECT id FROM lock_t WHERE id = $1 FOR UPDATE", [23])
                two.bind("p_two", "lock_two", [b"2"])
                two.execute("p_two")
                two.sync()
                self.assertEqual(read_events(two, until_ready=True), [
                    ("parse",), ("bind",), ("data", [b"2"]), ("command", "SELECT 1"), ("ready", "T"),
                ])

                results = {}
                def wait_one():
                    one.parse("wait_one_stmt", "SELECT id FROM lock_t WHERE id = $1 FOR UPDATE", [23])
                    one.bind("wait_one_portal", "wait_one_stmt", [b"2"])
                    one.execute("wait_one_portal")
                    one.sync()
                    results["one"] = read_events(one, until_ready=True)
                def wait_two():
                    two.parse("wait_two_stmt", "SELECT id FROM lock_t WHERE id = $1 FOR UPDATE", [23])
                    two.bind("wait_two_portal", "wait_two_stmt", [b"1"])
                    two.execute("wait_two_portal")
                    two.sync()
                    results["two"] = read_events(two, until_ready=True)

                thread_one = threading.Thread(target=wait_one)
                thread_two = threading.Thread(target=wait_two)
                thread_one.start()
                time.sleep(0.15)
                thread_two.start()
                self.assertTrue(wait_for_thread(thread_one))
                self.assertTrue(wait_for_thread(thread_two))
                codes = []
                for events in results.values():
                    codes.extend(event[1] for event in events if event[0] == "error")
                self.assertEqual(codes.count("40P01"), 1, results)
                one.query("ROLLBACK")
                two.query("ROLLBACK")
                self.assertEqual(one.query("SELECT id FROM lock_t WHERE id = 1 FOR UPDATE NOWAIT").errors, [])
            finally:
                one.close()
                two.close()

        self.run_for_each_server(check)


    def test_prepared_transaction_retains_locks_across_sessions(self):
        if not os.environ.get("BLOOD_DIFF_BLOOD_BIN"):
            self.skipTest("prepared transaction persistence is a Blood server test")
        with harness.blood_server() as port:
            first = harness.PgConn(port)
            second = harness.PgConn(port)
            try:
                self.seed_table(first)
                first.query("BEGIN")
                self.assertEqual(error_codes(first.query("INSERT INTO lock_t VALUES (3, 30)")), [])
                self.assertEqual(error_codes(first.query("SELECT id FROM lock_t WHERE id = 1 FOR UPDATE")), [])
                prepared = first.query("PREPARE TRANSACTION 'g_lock'")
                self.assertEqual(error_codes(prepared), [])
                self.assertEqual(prepared.tags, ["PREPARE TRANSACTION"])
                self.assertEqual(prepared.statuses, ["I"])

                second.query("BEGIN")
                blocked = second.query("SELECT id FROM lock_t WHERE id = 1 FOR UPDATE NOWAIT")
                self.assertEqual(error_codes(blocked), ["55P03"])
                second.query("ROLLBACK")

                committed = second.query("COMMIT PREPARED 'g_lock'")
                self.assertEqual(error_codes(committed), [])
                self.assertEqual(committed.tags, ["COMMIT PREPARED"])
                self.assertEqual(committed.statuses, ["I"])
                rows = second.query("SELECT id FROM lock_t ORDER BY id")
                self.assertEqual(rows.rows, [[b"1"], [b"2"], [b"3"]])

                first.query("BEGIN")
                self.assertEqual(error_codes(first.query("SELECT id FROM lock_t WHERE id = 2 FOR UPDATE")), [])
                self.assertEqual(error_codes(first.query("PREPARE TRANSACTION 'g_rb'")), [])
                rolled = second.query("ROLLBACK PREPARED 'g_rb'")
                self.assertEqual(error_codes(rolled), [])
                self.assertEqual(rolled.tags, ["ROLLBACK PREPARED"])
                second.query("BEGIN")
                free = second.query("SELECT id FROM lock_t WHERE id = 2 FOR UPDATE NOWAIT")
                self.assertEqual(error_codes(free), [])
                second.query("ROLLBACK")
                missing = second.query("COMMIT PREPARED 'g_rb'")
                self.assertEqual(error_codes(missing), ["42704"])
            finally:
                first.close()
                second.close()

    def test_join_locking_clauses_and_restrictions(self):
        def check(first, second):
            self.seed_table(first)
            self.assertEqual(error_codes(first.query("CREATE TABLE lock_b (id int PRIMARY KEY, a_id int)")), [])
            self.assertEqual(error_codes(first.query("INSERT INTO lock_b VALUES (10, 1), (20, 2)")), [])
            for sql, code in [
                ("SELECT count(*) FROM lock_t FOR UPDATE", "0A000"),
                ("SELECT DISTINCT v FROM lock_t FOR NO KEY UPDATE", "0A000"),
                ("SELECT v FROM lock_t GROUP BY v FOR SHARE", "0A000"),
                ("SELECT row_number() OVER () FROM lock_t FOR UPDATE", "0A000"),
                ("SELECT id FROM lock_t UNION SELECT id FROM lock_b FOR UPDATE", "0A000"),
                ("SELECT * FROM (SELECT count(*) AS c FROM lock_t) s FOR UPDATE", "0A000"),
                ("SELECT a.id FROM lock_t a LEFT JOIN lock_b b ON a.id = b.a_id FOR UPDATE", "0A000"),
                ("SELECT a.id FROM lock_t a LEFT JOIN lock_b b ON a.id = b.a_id FOR SHARE OF b", "0A000"),
                ("SELECT a.id FROM lock_t a JOIN lock_b b ON a.id = b.a_id FOR UPDATE OF nope", "42P01"),
                ("SELECT * FROM generate_series(1, 2) g FOR UPDATE OF g", "0A000"),
                ("WITH c AS (SELECT * FROM lock_t) SELECT * FROM c FOR UPDATE OF c", "0A000"),
            ]:
                res = first.query(sql)
                self.assertEqual(error_codes(res), [code], sql)

            first.query("BEGIN")
            locked = first.query("SELECT a.id, b.id FROM lock_t a JOIN lock_b b ON a.id = b.a_id ORDER BY a.id FOR UPDATE OF a")
            self.assertEqual(error_codes(locked), [])
            second.query("BEGIN")
            blocked = second.query("SELECT id FROM lock_t WHERE id = 1 FOR UPDATE NOWAIT")
            self.assertEqual(error_codes(blocked), ["55P03"])
            second.query("ROLLBACK")
            second.query("BEGIN")
            free = second.query("SELECT id FROM lock_b WHERE id = 10 FOR UPDATE NOWAIT")
            self.assertEqual(error_codes(free), [])
            second.query("ROLLBACK")
            first.query("ROLLBACK")

            first.query("BEGIN")
            derived = first.query("SELECT * FROM (SELECT * FROM lock_t) s FOR UPDATE")
            self.assertEqual(error_codes(derived), [])
            second.query("BEGIN")
            derived_blocked = second.query("SELECT id FROM lock_t WHERE id = 1 FOR UPDATE NOWAIT")
            self.assertEqual(error_codes(derived_blocked), ["55P03"])
            second.query("ROLLBACK")
            first.query("ROLLBACK")

        self.run_for_each_server(check)


    def test_update_waits_for_for_share_lock(self):
        def check(first, second):
            self.seed_table(first)
            first.query("BEGIN")
            shared = first.query("SELECT v FROM lock_t WHERE id = 1 FOR SHARE")
            self.assertEqual(error_codes(shared), [])
            result = {}
            def waiter():
                result["update"] = second.query("UPDATE lock_t SET v = 11 WHERE id = 1")
            thread = threading.Thread(target=waiter)
            thread.start()
            time.sleep(0.25)
            self.assertTrue(thread.is_alive(), "UPDATE should wait for a conflicting FOR SHARE lock")
            first.query("COMMIT")
            self.assertTrue(wait_for_thread(thread))
            self.assertEqual(error_codes(result["update"]), [])
            self.assertEqual(result["update"].tags, ["UPDATE 1"])
            rows = second.query("SELECT v FROM lock_t WHERE id = 1")
            self.assertEqual(rows.rows, [[b"11"]])

        self.run_for_each_server(check)

    def test_deadlock_aborts_one_transaction(self):
        def check(first, second):
            self.seed_table(first)
            first.query("BEGIN")
            second.query("BEGIN")
            self.assertEqual(error_codes(first.query("SELECT id FROM lock_t WHERE id = 1 FOR UPDATE")), [])
            self.assertEqual(error_codes(second.query("SELECT id FROM lock_t WHERE id = 2 FOR UPDATE")), [])
            results = {}
            def first_wait():
                results["first"] = first.query("SELECT id FROM lock_t WHERE id = 2 FOR UPDATE")
            def second_wait():
                results["second"] = second.query("SELECT id FROM lock_t WHERE id = 1 FOR UPDATE")
            thread_one = threading.Thread(target=first_wait)
            thread_two = threading.Thread(target=second_wait)
            thread_one.start()
            time.sleep(0.1)
            thread_two.start()
            self.assertTrue(wait_for_thread(thread_one))
            self.assertTrue(wait_for_thread(thread_two))
            codes = error_codes(results["first"]) + error_codes(results["second"])
            self.assertEqual(codes.count("40P01"), 1, codes)
            first.query("ROLLBACK")
            second.query("ROLLBACK")

        self.run_for_each_server(check)

    def test_isolation_levels_and_savepoint_recovery(self):
        def check(first, second):
            self.seed_table(first)
            first.query("BEGIN ISOLATION LEVEL REPEATABLE READ")
            shown = first.query("SHOW transaction_isolation")
            self.assertEqual(shown.rows, [[b"repeatable read"]])
            before = first.query("SELECT v FROM lock_t WHERE id = 1")
            self.assertEqual(before.rows, [[b"10"]])
            self.assertEqual(error_codes(second.query("UPDATE lock_t SET v = 12 WHERE id = 1")), [])
            after = first.query("SELECT v FROM lock_t WHERE id = 1")
            self.assertEqual(after.rows, [[b"10"]])
            conflict = first.query("UPDATE lock_t SET v = 13 WHERE id = 1")
            self.assertEqual(error_codes(conflict), ["40001"])
            self.assertEqual(conflict.statuses, ["E"])
            first.query("ROLLBACK")

            first.query("BEGIN")
            self.assertEqual(error_codes(first.query("INSERT INTO lock_t VALUES (3, 30)")), [])
            self.assertEqual(error_codes(first.query("SAVEPOINT s1")), [])
            self.assertEqual(error_codes(first.query("INSERT INTO lock_t VALUES (4, 40)")), [])
            self.assertEqual(error_codes(first.query("ROLLBACK TO SAVEPOINT s1")), [])
            rows = first.query("SELECT id FROM lock_t ORDER BY id")
            self.assertEqual(rows.rows, [[b"1"], [b"2"], [b"3"]])
            self.assertEqual(error_codes(first.query("SAVEPOINT s2")), [])
            self.assertEqual(error_codes(first.query("SELECT * FROM missing_savepoint_table")), ["42P01"])
            self.assertEqual(first.query("SELECT id FROM lock_t").statuses, ["E"])
            recovered = first.query("ROLLBACK TO SAVEPOINT s2")
            self.assertEqual(error_codes(recovered), [])
            self.assertEqual(recovered.statuses, ["T"])
            self.assertEqual(error_codes(first.query("RELEASE SAVEPOINT s2")), [])
            self.assertEqual(error_codes(first.query("COMMIT")), [])
            rows = second.query("SELECT id FROM lock_t ORDER BY id")
            self.assertEqual(rows.rows, [[b"1"], [b"2"], [b"3"]])

            first.query("BEGIN")
            self.assertEqual(error_codes(first.query("CREATE TABLE sp_base (id int)")), [])
            self.assertEqual(error_codes(first.query("SAVEPOINT ddl_s")), [])
            self.assertEqual(error_codes(first.query("CREATE TABLE sp_gone (id int)")), [])
            self.assertEqual(error_codes(first.query("ROLLBACK TO SAVEPOINT ddl_s")), [])
            self.assertEqual(error_codes(first.query("SELECT * FROM sp_base")), [])
            gone = first.query("SELECT * FROM sp_gone")
            self.assertEqual(error_codes(gone), ["42P01"])
            self.assertEqual(error_codes(first.query("ROLLBACK TO SAVEPOINT ddl_s")), [])
            self.assertEqual(error_codes(first.query("COMMIT")), [])
            self.assertEqual(error_codes(second.query("SELECT * FROM sp_base")), [])
            self.assertEqual(error_codes(second.query("SELECT * FROM sp_gone")), ["42P01"])

        self.run_for_each_server(check)

    def test_autocommit_reads_refresh_after_committed_writes_and_ddl(self):
        def check(first, second):
            self.seed_table(first)
            self.assertEqual(second.query("SELECT v FROM lock_t WHERE id = 1").rows, [[b"10"]])
            self.assertEqual(error_codes(first.query("UPDATE lock_t SET v = 15 WHERE id = 1")), [])
            self.assertEqual(second.query("SELECT v FROM lock_t WHERE id = 1").rows, [[b"15"]])
            self.assertEqual(error_codes(first.query("CREATE TABLE fresh_table (x int)")), [])
            self.assertEqual(error_codes(second.query("SELECT x FROM fresh_table")), [])
            self.assertEqual(error_codes(second.query("INSERT INTO fresh_table VALUES (7)")), [])
            self.assertEqual(second.query("SELECT x FROM fresh_table").rows, [[b"7"]])

        self.run_for_each_server(check)

    def test_lock_table_and_advisory_locks(self):
        def check(first, second):
            self.seed_table(first)
            outside = first.query("LOCK TABLE lock_t IN ACCESS EXCLUSIVE MODE")
            self.assertEqual(error_codes(outside), ["25P01"])
            first.query("BEGIN")
            locked = first.query("LOCK TABLE lock_t IN ACCESS EXCLUSIVE MODE")
            self.assertEqual(error_codes(locked), [])
            self.assertEqual(locked.tags, ["LOCK TABLE"])
            result = {}
            def reader():
                result["rows"] = second.query("SELECT v FROM lock_t WHERE id = 1")
            thread = threading.Thread(target=reader)
            thread.start()
            time.sleep(0.25)
            self.assertTrue(thread.is_alive(), "SELECT should wait for ACCESS EXCLUSIVE table lock")
            first.query("COMMIT")
            self.assertTrue(wait_for_thread(thread))
            self.assertEqual(result["rows"].rows, [[b"10"]])

            first.query("BEGIN")
            first.query("LOCK TABLE lock_t IN ACCESS EXCLUSIVE MODE")
            second.query("BEGIN")
            nowait = second.query("LOCK TABLE lock_t IN ACCESS SHARE MODE NOWAIT")
            self.assertEqual(error_codes(nowait), ["55P03"])
            second.query("ROLLBACK")
            first.query("ROLLBACK")

            self.assertEqual(error_codes(first.query("SELECT pg_advisory_lock(42)")), [])
            busy = second.query("SELECT pg_try_advisory_lock(42)")
            self.assertEqual(busy.rows, [[b"f"]])
            released = first.query("SELECT pg_advisory_unlock(42)")
            self.assertEqual(released.rows, [[b"t"]])
            acquired = second.query("SELECT pg_try_advisory_lock(42)")
            self.assertEqual(acquired.rows, [[b"t"]])
            self.assertEqual(second.query("SELECT pg_advisory_unlock(42)").rows, [[b"t"]])

            first.query("BEGIN")
            self.assertEqual(error_codes(first.query("SELECT pg_advisory_xact_lock(44)")), [])
            self.assertEqual(second.query("SELECT pg_try_advisory_lock(44)").rows, [[b"f"]])
            first.query("COMMIT")
            self.assertEqual(second.query("SELECT pg_try_advisory_lock(44)").rows, [[b"t"]])
            self.assertEqual(second.query("SELECT pg_advisory_unlock(44)").rows, [[b"t"]])

        self.run_for_each_server(check)


if __name__ == "__main__":
    unittest.main()
