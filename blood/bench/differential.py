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
import uuid


# Shared by both servers so SQL NULLs cannot be confused with empty fields
# (psql CSV output does not quote empty strings).
NULL_MARKER = f"BLOOD_DIFF_NULL_{uuid.uuid4().hex}"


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


def run_psql(psql, port, sql_file):
    # Keep stdout as bytes so byte-exact comparison is not weakened by text
    # decoding or universal-newline translation.
    return subprocess.run(psql_command(psql, port, sql_file), capture_output=True)


def decode(data):
    if isinstance(data, bytes):
        return data.decode("utf-8", errors="replace")
    return data


def outputs_match(c_result, b_result):
    return (
        c_result.returncode == 0
        and b_result.returncode == 0
        and c_result.stdout == b_result.stdout
    )


def mismatch_report(sql_file, c_result, b_result):
    lines = [f"MISMATCH {sql_file}\n"]
    if c_result.returncode != b_result.returncode:
        lines.append(
            f"exit codes: c={c_result.returncode} blood={b_result.returncode}\n"
        )
    if c_result.stderr or b_result.stderr:
        lines.append(f"c stderr: {decode(c_result.stderr)}\n")
        lines.append(f"blood stderr: {decode(b_result.stderr)}\n")
    c_out = decode(c_result.stdout)
    b_out = decode(b_result.stdout)
    lines.extend(
        difflib.unified_diff(
            c_out.splitlines(keepends=True),
            b_out.splitlines(keepends=True),
            fromfile="c_postgres",
            tofile="blood",
        )
    )
    if c_result.stdout != b_result.stdout and c_out == b_out:
        lines.append(f"c stdout bytes: {c_result.stdout!r}\n")
        lines.append(f"blood stdout bytes: {b_result.stdout!r}\n")
    return "".join(lines)


def psql_command(psql, port, sql_file):
    return [
        psql,
        "-h", "127.0.0.1",
        "-p", str(port),
        "-U", "postgres",
        "-d", "postgres",
        "-X", "-q",
        # CSV quotes embedded separators, quotes, and newlines; the explicit
        # null marker distinguishes NULLs from empty fields.
        "--csv",
        "-t",
        "-P", f"null={NULL_MARKER}",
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
            "-o", f"-p {pg_port} -h 127.0.0.1 -k {sock_dir} -c max_prepared_transactions=10",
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
        env["BLOOD_PG_MAX_PREPARED_TRANSACTIONS"] = "10"
        blood_log = open(tmp / "blood.log", "w")
        blood_proc = subprocess.Popen(
            [args.blood_bin], env=env, stdout=blood_log, stderr=subprocess.STDOUT
        )
        wait_port(blood_port)

        failures = 0
        for sql_file in files:
            c_result = run_psql(args.psql, pg_port, sql_file)
            b_result = run_psql(args.psql, blood_port, sql_file)
            if outputs_match(c_result, b_result):
                print(f"ok {sql_file}")
                continue
            failures += 1
            sys.stderr.write(mismatch_report(sql_file, c_result, b_result))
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
