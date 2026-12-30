#!/usr/bin/env python3
"""Run SQL corpus files against the Blood server and C PostgreSQL and diff output."""

import argparse
import difflib
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import tempfile
import time


def free_port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def wait_port(port, timeout=10.0):
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            with socket.create_connection(("127.0.0.1", port), 0.2):
                return
        except OSError:
            time.sleep(0.05)
    raise RuntimeError(f"server on port {port} did not start")


def run(cmd, **kwargs):
    return subprocess.run(cmd, text=True, capture_output=True, **kwargs)


def psql_command(psql, port, sql_file):
    return [
        psql,
        "-h", "127.0.0.1",
        "-p", str(port),
        "-U", "postgres",
        "-d", "postgres",
        "-X", "-A", "-t", "-q",
        "-v", "ON_ERROR_STOP=1",
        "-f", str(sql_file),
    ]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--blood-bin", required=True)
    parser.add_argument("--psql", required=True)
    parser.add_argument("--initdb", required=True)
    parser.add_argument("--pg-ctl", required=True)
    parser.add_argument("--corpus", action="append", default=[])
    args = parser.parse_args()

    corpus_dir = Path(__file__).resolve().parent / "corpus"
    files = [Path(item) for item in args.corpus]
    if not files:
        files = sorted(corpus_dir.glob("*.sql"))
    if not files:
        print("no differential corpus files found", file=sys.stderr)
        return 2

    tmp = Path(tempfile.mkdtemp(prefix="blood-pg-diff-"))
    sock_dir = Path(tempfile.mkdtemp(prefix="pgd-", dir="/tmp"))
    cdata = tmp / "cdata"
    blood_data = tmp / "blooddata"
    blood_proc = None
    pg_started = False
    try:
        pg_port = free_port()
        blood_port = free_port()
        init = run([args.initdb, "-D", str(cdata), "--no-locale", "-E", "UTF8", "-A", "trust", "-U", "postgres"])
        if init.returncode != 0:
            print(init.stderr, file=sys.stderr)
            return 1
        start = run([
            args.pg_ctl, "-D", str(cdata),
            "-o", f"-p {pg_port} -h 127.0.0.1 -k {sock_dir}",
            "-l", str(tmp / "pg.log"), "-w", "start",
        ])
        if start.returncode != 0:
            print(start.stderr, file=sys.stderr)
            return 1
        pg_started = True
        wait_port(pg_port)

        env = os.environ.copy()
        env["BLOOD_PG_PORT"] = str(blood_port)
        env["BLOOD_PG_DATA"] = str(blood_data)
        blood_log = open(tmp / "blood.log", "w")
        blood_proc = subprocess.Popen(
            [args.blood_bin], env=env, stdout=blood_log, stderr=subprocess.STDOUT
        )
        wait_port(blood_port)

        failures = 0
        for sql_file in files:
            c_result = run(psql_command(args.psql, pg_port, sql_file))
            b_result = run(psql_command(args.psql, blood_port, sql_file))
            if c_result.returncode == 0 and b_result.returncode == 0 and c_result.stdout == b_result.stdout:
                print(f"ok {sql_file}")
                continue
            failures += 1
            print(f"MISMATCH {sql_file}", file=sys.stderr)
            if c_result.returncode != b_result.returncode:
                print(
                    f"exit codes: c={c_result.returncode} blood={b_result.returncode}",
                    file=sys.stderr,
                )
            if c_result.stderr or b_result.stderr:
                print(f"c stderr: {c_result.stderr}", file=sys.stderr)
                print(f"blood stderr: {b_result.stderr}", file=sys.stderr)
            diff = difflib.unified_diff(
                c_result.stdout.splitlines(keepends=True),
                b_result.stdout.splitlines(keepends=True),
                fromfile="c_postgres",
                tofile="blood",
            )
            sys.stderr.writelines(diff)
        if failures:
            print(f"{failures} differential corpus file(s) failed", file=sys.stderr)
            if os.environ.get("BLOOD_DIFF_DEBUG"):
                print((tmp / "blood.log").read_text(errors="replace"), file=sys.stderr)
            return 1
        print(f"differential corpora matched C PostgreSQL: {len(files)} file(s)")
        return 0
    finally:
        if blood_proc is not None:
            blood_proc.terminate()
            try:
                blood_proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                blood_proc.kill()
        if pg_started:
            run([args.pg_ctl, "-D", str(cdata), "-m", "immediate", "stop"])
        shutil.rmtree(tmp, ignore_errors=True)
        shutil.rmtree(sock_dir, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
