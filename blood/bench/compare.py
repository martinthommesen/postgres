#!/usr/bin/env python3
"""Compare the Blood PostgreSQL subset with the C PostgreSQL server.

Requires a built Blood server binary and C PostgreSQL's initdb/pg_ctl/psql.
Run with the C libraries discoverable (for example DYLD_LIBRARY_PATH on macOS).
"""

import argparse
import os
from pathlib import Path
import shutil
import socket
import statistics
import subprocess
import sys
import tempfile
import time


def free_port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def run(cmd, **kwargs):
    result = subprocess.run(cmd, text=True, capture_output=True, **kwargs)
    if result.returncode != 0:
        print(f"command failed ({result.returncode}): {cmd}", file=sys.stderr)
        if result.stdout:
            print(result.stdout, file=sys.stderr)
        if result.stderr:
            print(result.stderr, file=sys.stderr)
        raise subprocess.CalledProcessError(result.returncode, cmd)
    return result


def wait_port(port, timeout=10.0):
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            with socket.create_connection(("127.0.0.1", port), 0.2):
                return
        except OSError:
            time.sleep(0.05)
    raise RuntimeError(f"server on port {port} did not start")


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


def timed_psql(psql, port, sql_file):
    start = time.perf_counter()
    run(psql_command(psql, port, sql_file))
    return (time.perf_counter() - start) * 1000.0


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--blood-bin", required=True)
    parser.add_argument("--psql", required=True)
    parser.add_argument("--initdb", required=True)
    parser.add_argument("--pg-ctl", required=True)
    parser.add_argument("--c-postgres-bin", default=None)
    parser.add_argument("--blood-sync", choices=("stable", "ordered"), default="stable")
    parser.add_argument("--rows", type=int, default=500)
    parser.add_argument("--lookup-rows", type=int, default=1000)
    parser.add_argument("--simple-queries", type=int, default=2000)
    parser.add_argument("--scan-queries", type=int, default=300)
    parser.add_argument("--lookup-queries", type=int, default=2000)
    parser.add_argument("--filter-queries", type=int, default=200)
    parser.add_argument("--join-queries", type=int, default=300)
    parser.add_argument("--order-queries", type=int, default=300)
    parser.add_argument("--expr-queries", type=int, default=200)
    parser.add_argument("--write-batches", type=int, default=20)
    parser.add_argument("--updates-per-batch", type=int, default=20)
    parser.add_argument("--repeats", type=int, default=3)
    args = parser.parse_args()
    if args.repeats < 1:
        parser.error("--repeats must be at least 1")

    tmp = Path(tempfile.mkdtemp(prefix="blood-pg-bench-"))
    # PostgreSQL Unix socket paths are limited to ~103 bytes; use a short dir.
    sock_dir = Path(tempfile.mkdtemp(prefix="pgb-", dir="/tmp"))
    blood_data = tmp / "blooddata"
    cdata = tmp / "cdata"
    blood_proc = None
    pg_started = False
    try:
        setup = tmp / "setup.sql"
        lines = [
            "CREATE TABLE bench (id integer PRIMARY KEY, v integer, label text);",
        ]
        values = ", ".join(f"({i}, {i * 3}, 'row-{i}')" for i in range(1, args.rows + 1))
        lines.append(f"INSERT INTO bench VALUES {values};")
        lines.append("CREATE TABLE lookup (id integer PRIMARY KEY, v integer);")
        values = ", ".join(f"({i}, {i * 2})" for i in range(1, args.lookup_rows + 1))
        lines.append(f"INSERT INTO lookup VALUES {values};")
        lines.append("CREATE INDEX idx_lookup_v ON lookup (v);")
        lines.append("CREATE TABLE write_bench (id integer PRIMARY KEY, v integer);")
        write_values = ", ".join(f"({i}, {i})" for i in range(1, 101))
        lines.append(f"INSERT INTO write_bench VALUES {write_values};")
        setup.write_text("\n".join(lines) + "\n")

        workloads = {}
        simple = tmp / "simple.sql"
        simple.write_text("SELECT 1;\n" * args.simple_queries)
        workloads["simple_select"] = simple
        scan = tmp / "scan.sql"
        scan.write_text("SELECT count(*), sum(v) FROM bench;\n" * args.scan_queries)
        workloads["table_scan_aggregate"] = scan
        lookup = tmp / "lookup.sql"
        lookup.write_text("".join(
            f"SELECT id FROM lookup WHERE v = {((i * 37) % args.lookup_rows) * 2 + 2};\n"
            for i in range(args.lookup_queries)
        ))
        workloads["indexed_lookup"] = lookup
        filtered = tmp / "filtered.sql"
        filtered.write_text(
            "SELECT count(*), min(v), max(v) FROM bench "
            "WHERE label LIKE 'row-1%' AND v BETWEEN 0 AND 1500;\n" * args.filter_queries
        )
        workloads["filtered_aggregate"] = filtered
        join_query = (
            "SELECT bench.id, lookup.v FROM bench JOIN lookup "
            "ON bench.id = lookup.id WHERE lookup.v > 100 "
            "ORDER BY bench.id LIMIT 50;\n"
        )
        join_file = tmp / "join.sql"
        join_file.write_text(join_query * args.join_queries)
        workloads["join_select"] = join_file
        order_file = tmp / "order.sql"
        order_file.write_text("SELECT id, v FROM bench ORDER BY v DESC, id LIMIT 20;\n" * args.order_queries)
        workloads["order_limit"] = order_file
        expression_file = tmp / "expression.sql"
        expression_file.write_text(
            "SELECT id, v * 2 + 1 AS doubled, "
            "CASE WHEN v > 500 THEN 'hi' ELSE 'lo' END AS band "
            "FROM bench WHERE id % 7 = 0 ORDER BY id;\n" * args.expr_queries
        )
        workloads["expression_filter"] = expression_file
        write_lines = []
        for batch in range(args.write_batches):
            write_lines.append("BEGIN;")
            for step in range(args.updates_per_batch):
                target = ((batch * args.updates_per_batch + step) % 100) + 1
                write_lines.append(f"UPDATE write_bench SET v = v + 1 WHERE id = {target};")
            write_lines.append("COMMIT;")
        write_file = tmp / "write.sql"
        write_file.write_text("\n".join(write_lines) + "\n")
        workloads["write_batch"] = write_file

        pg_port = free_port()
        blood_port = free_port()
        run([args.initdb, "-D", str(cdata), "--no-locale", "-E", "UTF8", "-A", "trust", "-U", "postgres"])
        run([
            args.pg_ctl, "-D", str(cdata),
            "-o", f"-p {pg_port} -h 127.0.0.1 -k {sock_dir}",
            "-l", str(tmp / "pg.log"), "-w", "start",
        ])
        pg_started = True
        wait_port(pg_port)

        env = os.environ.copy()
        env["BLOOD_PG_PORT"] = str(blood_port)
        env["BLOOD_PG_DATA"] = str(blood_data)
        if args.blood_sync == "ordered":
            env["BLOOD_PG_SYNC"] = "ordered"
        blood_log = open(tmp / "blood.log", "w")
        blood_proc = subprocess.Popen([args.blood_bin], env=env, stdout=blood_log, stderr=subprocess.STDOUT)
        wait_port(blood_port)

        run(psql_command(args.psql, pg_port, setup))
        run(psql_command(args.psql, blood_port, setup))
        # Warm both servers before measuring.
        warmup = tmp / "warmup.sql"
        warmup.write_text("SELECT 1;\n" * 50)
        timed_psql(args.psql, pg_port, warmup)
        timed_psql(args.psql, blood_port, warmup)

        results = {}
        for name, sql_file in workloads.items():
            blood_times = []
            pg_times = []
            for _ in range(args.repeats):
                blood_times.append(timed_psql(args.psql, blood_port, sql_file))
                pg_times.append(timed_psql(args.psql, pg_port, sql_file))
            results[name] = (statistics.median(blood_times), statistics.median(pg_times))

        print(f"{'workload':24} {'blood_ms':>10} {'c_pg_ms':>10} {'blood/c':>9}")
        for name, (blood_ms, pg_ms) in results.items():
            print(f"{name:24} {blood_ms:10.2f} {pg_ms:10.2f} {blood_ms / pg_ms:9.2f}x")
        blood_size = os.path.getsize(args.blood_bin)
        pg_bin = Path(args.c_postgres_bin) if args.c_postgres_bin else Path(args.initdb).parent / "postgres"
        print(f"blood binary bytes: {blood_size}")
        if pg_bin.exists():
            print(f"c postgres binary bytes: {os.path.getsize(pg_bin)}")
        return 0
    finally:
        if blood_proc is not None:
            blood_proc.terminate()
            try:
                blood_proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                blood_proc.kill()
        if pg_started:
            subprocess.run([args.pg_ctl, "-D", str(cdata), "-m", "immediate", "stop"],
                           text=True, capture_output=True)
        if os.environ.get("BLOOD_BENCH_DEBUG"):
            for log_name in ("pg.log", "blood.log"):
                log_path = tmp / log_name
                if log_path.exists():
                    print(f"--- {log_name} ---", file=sys.stderr)
                    print(log_path.read_text(errors="replace"), file=sys.stderr)
        shutil.rmtree(tmp, ignore_errors=True)
        shutil.rmtree(sock_dir, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
