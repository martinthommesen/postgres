#!/usr/bin/env python3
"""Tests for the differential PostgreSQL harness."""

import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import differential


def result(returncode=0, stdout=b"", stderr=b""):
    return subprocess.CompletedProcess(["psql"], returncode, stdout, stderr)


def env_bins(*names):
    return all(os.environ.get(name) for name in names)


class PsqlCommandTests(unittest.TestCase):
    def test_csv_with_explicit_null_marker(self):
        cmd = differential.psql_command("psql", 1234, Path("corpus.sql"))
        self.assertIn("--csv", cmd)
        self.assertIn("-t", cmd)
        self.assertNotIn("-A", cmd)
        self.assertEqual(cmd[cmd.index("-P") + 1], f"null={differential.NULL_MARKER}")
        self.assertEqual(cmd[cmd.index("-v") + 1], "ON_ERROR_STOP=1")
        self.assertEqual(cmd[cmd.index("-f") + 1], "corpus.sql")


class OutputComparisonTests(unittest.TestCase):
    def test_exact_match_and_exit_status(self):
        self.assertTrue(differential.outputs_match(result(stdout=b"a\n"), result(stdout=b"a\n")))
        self.assertFalse(differential.outputs_match(result(stdout=b""), result(1, b"")))
        self.assertFalse(differential.outputs_match(result(1, b""), result(1, b"")))

    def test_distinguishes_null_empty_zero_rows_and_escaping(self):
        marker = differential.NULL_MARKER.encode()
        self.assertFalse(
            differential.outputs_match(result(stdout=marker + b",\n"), result(stdout=b",\n"))
        )
        self.assertFalse(differential.outputs_match(result(stdout=b""), result(stdout=b",\n")))
        self.assertFalse(
            differential.outputs_match(result(stdout=b'"a,b"\n'), result(stdout=b'"a;b"\n'))
        )
        self.assertFalse(
            differential.outputs_match(
                result(stdout=b'"line1\nline2"\n'), result(stdout=b'"line1\r\nline2"\n')
            )
        )
        self.assertFalse(
            differential.outputs_match(result(stdout=b"\xff\n"), result(stdout=b"\xfe\n"))
        )


class MismatchReportTests(unittest.TestCase):
    def test_reports_exit_codes_stderr_and_diff(self):
        report = differential.mismatch_report(
            "case.sql",
            result(1, b'"a,b"\n', b"c error\n"),
            result(3, b'"a;b"\n', b"blood error\n"),
        )
        self.assertIn("MISMATCH case.sql", report)
        self.assertIn("exit codes: c=1 blood=3", report)
        self.assertIn("c stderr: c error", report)
        self.assertIn("blood stderr: blood error", report)
        self.assertIn("--- c_postgres", report)
        self.assertIn('-"a,b"', report)
        self.assertIn('+"a;b"', report)

    def test_reports_byte_difference_when_decoded_text_matches(self):
        report = differential.mismatch_report(
            "bytes.sql", result(stdout=b"\xff\n"), result(stdout=b"\xfe\n")
        )
        self.assertIn("MISMATCH bytes.sql", report)
        self.assertIn("c stdout bytes:", report)
        self.assertIn("blood stdout bytes:", report)


@unittest.skipUnless(
    env_bins("BLOOD_DIFF_PSQL", "BLOOD_DIFF_INITDB", "BLOOD_DIFF_PG_CTL"),
    "set BLOOD_DIFF_PSQL/INITDB/PG_CTL to run C baseline integration test",
)
class CBaselineIntegrationTests(unittest.TestCase):
    def test_actual_psql_stdout_distinguishes_null_empty_and_zero_rows(self):
        psql = os.environ["BLOOD_DIFF_PSQL"]
        initdb = os.environ["BLOOD_DIFF_INITDB"]
        pg_ctl = os.environ["BLOOD_DIFF_PG_CTL"]
        outputs = {}
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            port = differential.free_port()
            sock_dir = Path(tempfile.mkdtemp(prefix="pgt-", dir="/tmp"))
            cdata = td / "cdata"
            started = False
            try:
                init = differential.run([
                    initdb, "-D", str(cdata), "--no-locale", "-E", "UTF8",
                    "-A", "trust", "-U", "postgres",
                ])
                self.assertEqual(init.returncode, 0, init.stderr)
                start = differential.run([
                    pg_ctl, "-D", str(cdata),
                    "-o", f"-p {port} -h 127.0.0.1 -k {sock_dir}",
                    "-l", str(td / "pg.log"), "-w", "start",
                ])
                self.assertEqual(start.returncode, 0, start.stderr)
                started = True
                differential.wait_port(port)
                queries = {
                    "null_empty": "SELECT NULL::text, ''::text;\n",
                    "empty_empty": "SELECT ''::text, ''::text;\n",
                    "zero_rows": "SELECT ''::text WHERE false;\n",
                }
                for name, sql in queries.items():
                    sql_file = td / f"{name}.sql"
                    sql_file.write_text(sql)
                    res = differential.run_psql(psql, port, sql_file)
                    self.assertEqual(res.returncode, 0, res.stderr)
                    outputs[name] = res.stdout
            finally:
                if started:
                    differential.run([pg_ctl, "-D", str(cdata), "-m", "immediate", "stop"])
                shutil.rmtree(sock_dir, ignore_errors=True)
        marker = differential.NULL_MARKER.encode()
        self.assertEqual(outputs["null_empty"], marker + b",\n")
        self.assertEqual(outputs["empty_empty"], b",\n")
        self.assertEqual(outputs["zero_rows"], b"")
        self.assertNotEqual(outputs["null_empty"], outputs["empty_empty"])


@unittest.skipUnless(
    env_bins(
        "BLOOD_DIFF_BLOOD_BIN", "BLOOD_DIFF_PSQL",
        "BLOOD_DIFF_INITDB", "BLOOD_DIFF_PG_CTL",
    ),
    "set BLOOD_DIFF_* binary variables to run integration test",
)
class IntegrationTests(unittest.TestCase):
    def test_edge_cases_match_across_servers(self):
        sql = """\
SELECT NULL::text AS n, ''::text AS e, 'a,b' AS comma, 'a|b' AS pipe,
       'line1
line2' AS nl, 'a"b' AS quote;
CREATE TABLE diff_edge (x text);
INSERT INTO diff_edge VALUES (NULL), (''), ('a,b'), ('line1
line2');
SELECT x FROM diff_edge ORDER BY x NULLS LAST;
SELECT x FROM diff_edge WHERE false;
SELECT x FROM diff_edge WHERE x = '';
SELECT x FROM diff_edge WHERE x IS NULL;
"""
        with tempfile.TemporaryDirectory() as td:
            corpus = Path(td) / "edge.sql"
            corpus.write_text(sql)
            proc = subprocess.run(
                [
                    sys.executable,
                    str(Path(__file__).resolve().parent / "differential.py"),
                    "--blood-bin", os.environ["BLOOD_DIFF_BLOOD_BIN"],
                    "--psql", os.environ["BLOOD_DIFF_PSQL"],
                    "--initdb", os.environ["BLOOD_DIFF_INITDB"],
                    "--pg-ctl", os.environ["BLOOD_DIFF_PG_CTL"],
                    "--corpus", str(corpus),
                ],
                text=True,
                capture_output=True,
            )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn(f"ok {corpus}", proc.stdout)


if __name__ == "__main__":
    unittest.main()
