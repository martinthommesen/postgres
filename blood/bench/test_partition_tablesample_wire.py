#!/usr/bin/env python3
"""Wire-protocol tests for partitioning, inheritance, TABLESAMPLE and checkpoints."""

import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import differential
import test_copy_transactions as harness


def start_blood(data_dir, port):
    env = os.environ.copy()
    env["BLOOD_PG_PORT"] = str(port)
    env["BLOOD_PG_DATA"] = str(data_dir)
    log_path = Path(data_dir).parent / f"blood-{port}.log"
    log = open(log_path, "w")
    proc = subprocess.Popen(
        [os.environ["BLOOD_DIFF_BLOOD_BIN"]],
        env=env, stdout=log, stderr=subprocess.STDOUT,
    )
    try:
        differential.wait_port(port)
    except RuntimeError:
        proc.terminate()
        log.close()
        raise RuntimeError(log_path.read_text(errors="replace"))
    return proc, log


@unittest.skipUnless(
    os.environ.get("BLOOD_DIFF_BLOOD_BIN"),
    "set BLOOD_DIFF_BLOOD_BIN to run partition wire tests",
)
class PartitionTablesampleWireTests(unittest.TestCase):
    def test_partition_tablesample_and_checkpoint_restart(self):
        with tempfile.TemporaryDirectory() as td:
            data = Path(td) / "blooddata"
            port = differential.free_port()
            proc, log = start_blood(data, port)
            try:
                conn = harness.PgConn(port)
                try:
                    statements = [
                        "CREATE TABLE wire_ck (a int, b text) PARTITION BY RANGE (a)",
                        "CREATE TABLE wire_ck1 PARTITION OF wire_ck FOR VALUES FROM (1) TO (10)",
                        "CREATE TABLE wire_ckd PARTITION OF wire_ck DEFAULT",
                        "INSERT INTO wire_ck VALUES (2, 'two'), (12, 'twelve')",
                        "CREATE TABLE wire_inh (a int)",
                        "CREATE TABLE wire_inhc (b text) INHERITS (wire_inh)",
                        "INSERT INTO wire_inh VALUES (1)",
                        "INSERT INTO wire_inhc VALUES (2, 'c')",
                    ]
                    for sql in statements:
                        res = conn.query(sql)
                        self.assertEqual(res.errors, [], res.errors)
                    res = conn.query("SELECT tableoid::regclass, a FROM wire_ck ORDER BY a")
                    self.assertEqual(res.errors, [], res.errors)
                    self.assertEqual(res.rows, [[b"wire_ck1", b"2"], [b"wire_ckd", b"12"]])
                    res = conn.query(
                        "SELECT a FROM wire_ck TABLESAMPLE BERNOULLI (100) REPEATABLE (0) ORDER BY a"
                    )
                    self.assertEqual(res.errors, [], res.errors)
                    self.assertEqual(res.rows, [[b"2"], [b"12"]])
                    res = conn.query(
                        "SELECT a FROM wire_ck TABLESAMPLE BERNOULLI (50) REPEATABLE (0) ORDER BY a"
                    )
                    self.assertEqual(res.errors, [], res.errors)
                    res = conn.query("SELECT * FROM wire_ck TABLESAMPLE SYSTEM (101)")
                    self.assertEqual([e.get("C") for e in res.errors], ["22023"])
                    res = conn.query("CHECKPOINT")
                    self.assertEqual(res.errors, [], res.errors)
                finally:
                    conn.close()
            finally:
                proc.terminate()
                try:
                    proc.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait()
                log.close()

            port2 = differential.free_port()
            proc2, log2 = start_blood(data, port2)
            try:
                conn = harness.PgConn(port2)
                try:
                    res = conn.query("SELECT tableoid::regclass, a FROM wire_ck ORDER BY a")
                    self.assertEqual(res.errors, [], res.errors)
                    self.assertEqual(res.rows, [[b"wire_ck1", b"2"], [b"wire_ckd", b"12"]])
                    res = conn.query(
                        "SELECT pg_get_expr(relpartbound, oid) FROM pg_class WHERE relname IN ('wire_ck1', 'wire_ckd') ORDER BY relname"
                    )
                    self.assertEqual(res.errors, [], res.errors)
                    self.assertEqual(res.rows, [[b"FOR VALUES FROM (1) TO (10)"], [b"DEFAULT"]])
                    res = conn.query("SELECT tableoid::regclass, a FROM wire_inh ORDER BY a")
                    self.assertEqual(res.errors, [], res.errors)
                    self.assertEqual(res.rows, [[b"wire_inh", b"1"], [b"wire_inhc", b"2"]])
                finally:
                    conn.close()
            finally:
                proc2.terminate()
                try:
                    proc2.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    proc2.kill()
                    proc2.wait()
                log2.close()


if __name__ == "__main__":
    unittest.main()
