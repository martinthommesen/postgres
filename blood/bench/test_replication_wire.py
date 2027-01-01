#!/usr/bin/env python3
"""Blood-only wire tests for replication slots and pgoutput streaming options."""

import os
from pathlib import Path
import socket
import struct
import sys
import time
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_copy_transactions as harness


class ReplicationConn:
    """Minimal replication-mode client for simple replication commands and CopyBoth."""

    def __init__(self, port):
        self.sock = socket.create_connection(("127.0.0.1", port), 10)
        self.sock.settimeout(10)
        self.buf = bytearray()
        params = (
            b"user\x00postgres\x00database\x00postgres\x00"
            b"replication\x00database\x00\x00"
        )
        self.sock.sendall(struct.pack("!II", len(params) + 8, 196608) + params)
        while True:
            tag, _ = self._frame()
            if tag == b"Z":
                break

    def close(self):
        try:
            self._send(b"X", b"")
        except OSError:
            pass
        self.sock.close()

    def _send(self, tag, payload):
        self.sock.sendall(tag + struct.pack("!I", len(payload) + 4) + payload)

    def _frame(self):
        while len(self.buf) < 5:
            chunk = self.sock.recv(65536)
            if not chunk:
                raise EOFError("server closed connection")
            self.buf.extend(chunk)
        tag = bytes(self.buf[:1])
        length = struct.unpack("!I", self.buf[1:5])[0]
        while len(self.buf) < 1 + length:
            chunk = self.sock.recv(65536)
            if not chunk:
                raise EOFError("server closed connection")
            self.buf.extend(chunk)
        payload = bytes(self.buf[5:1 + length])
        del self.buf[:1 + length]
        return tag, payload

    def query(self, sql):
        self._send(b"Q", sql.encode() + b"\x00")
        frames = []
        while True:
            tag, payload = self._frame()
            frames.append((tag, payload))
            if tag == b"Z" or tag == b"W":
                return frames

    def read_until(self, predicate, timeout=5.0):
        frames = []
        deadline = time.monotonic() + timeout
        old_timeout = self.sock.gettimeout()
        self.sock.settimeout(0.2)
        try:
            while time.monotonic() < deadline:
                try:
                    tag, payload = self._frame()
                except socket.timeout:
                    continue
                frames.append((tag, payload))
                if predicate(frames):
                    return frames
        finally:
            self.sock.settimeout(old_timeout)
        raise AssertionError(f"timed out waiting for replication frames: {frames!r}")

    def read_available(self, duration=0.3):
        frames = []
        deadline = time.monotonic() + duration
        old_timeout = self.sock.gettimeout()
        self.sock.settimeout(0.05)
        try:
            while time.monotonic() < deadline:
                try:
                    frames.append(self._frame())
                except socket.timeout:
                    continue
        finally:
            self.sock.settimeout(old_timeout)
        return frames

    def send_copy_data(self, payload):
        self._send(b"d", payload)

    def send_copy_done(self):
        self._send(b"c", b"")


def first_error(frames):
    for tag, payload in frames:
        if tag == b"E":
            return harness.parse_error(payload)
    return None


def xlog_messages(frames):
    messages = []
    for tag, payload in frames:
        if tag == b"d" and payload and payload[0] == ord("w"):
            wal_start = struct.unpack("!Q", payload[1:9])[0]
            wal_end = struct.unpack("!Q", payload[9:17])[0]
            messages.append((wal_start, wal_end, payload[25:]))
    return messages


def parse_tuple(data, at):
    count = struct.unpack("!H", data[at:at + 2])[0]
    at += 2
    values = []
    for _ in range(count):
        marker = chr(data[at])
        at += 1
        if marker == "n":
            values.append(None)
        elif marker in ("t", "b"):
            length = struct.unpack("!I", data[at:at + 4])[0]
            at += 4
            values.append(data[at:at + length])
            at += length
        else:
            raise AssertionError(f"unexpected tuple marker {marker!r}")
    return values, at


@unittest.skipUnless(
    os.environ.get("BLOOD_DIFF_BLOOD_BIN"),
    "set BLOOD_DIFF_BLOOD_BIN to run Blood replication wire tests",
)
class ReplicationWireTests(unittest.TestCase):
    def test_slot_streaming_options_and_slot_advance(self):
        with harness.blood_server() as port:
            normal = harness.PgConn(port)
            repl = None
            try:
                self.assertEqual(normal.query("CREATE TABLE wire_t (id integer PRIMARY KEY, v text)").errors, [])
                self.assertEqual(normal.query("CREATE PUBLICATION pub_wire FOR TABLE wire_t").errors, [])
                repl = ReplicationConn(port)
                identify = repl.query("IDENTIFY_SYSTEM")
                self.assertEqual([tag for tag, _ in identify], [b"T", b"D", b"C", b"Z"])
                created = repl.query("CREATE_REPLICATION_SLOT wire_slot LOGICAL pgoutput")
                self.assertEqual([tag for tag, _ in created], [b"T", b"D", b"C", b"Z"])
                slot_row = harness.parse_data_row(created[1][1])
                self.assertEqual(slot_row[0], b"wire_slot")
                self.assertEqual(slot_row[3], b"pgoutput")

                self.assertEqual(normal.query("INSERT INTO wire_t VALUES (1, 'a')").errors, [])
                self.assertEqual(normal.query("BEGIN").errors, [])
                self.assertEqual(normal.query("INSERT INTO wire_t VALUES (2, 'b')").errors, [])
                self.assertEqual(normal.query("INSERT INTO wire_t VALUES (3, 'c')").errors, [])
                self.assertEqual(normal.query("COMMIT").errors, [])

                started = repl.query(
                    "START_REPLICATION SLOT wire_slot LOGICAL 0/0 "
                    "(proto_version '2', publication_names 'pub_wire', streaming 'on')"
                )
                self.assertEqual(started[-1][0], b"W")
                frames = repl.read_until(
                    lambda fs: any(msg[2][:1] == b"c" for msg in xlog_messages(fs))
                )
                messages = xlog_messages(frames)
                self.assertEqual(
                    [msg[2][:1] for msg in messages],
                    [b"B", b"R", b"I", b"C", b"S", b"R", b"I", b"R", b"I", b"E", b"c"],
                )
                # Autocommit INSERT has no streaming xid; explicit tx changes carry one.
                autocommit = messages[2][2]
                self.assertEqual(autocommit[5:6], b"N")
                self.assertEqual(parse_tuple(autocommit, 6)[0], [b"1", b"a"])
                streaming_insert = messages[6][2]
                self.assertEqual(streaming_insert[9:10], b"N")
                xid = struct.unpack("!I", streaming_insert[1:5])[0]
                self.assertNotEqual(xid, 0)
                self.assertEqual(struct.unpack("!I", messages[8][2][1:5])[0], xid)
                self.assertEqual(parse_tuple(streaming_insert, 10)[0], [b"2", b"b"])
                second_streaming = messages[8][2]
                self.assertEqual(struct.unpack("!I", second_streaming[1:5])[0], xid)
                self.assertEqual(parse_tuple(second_streaming, 10)[0], [b"3", b"c"])
                self.assertEqual(messages[9][2], b"E")
                self.assertEqual(messages[10][2][:1], b"c")
                self.assertEqual(struct.unpack("!I", messages[10][2][1:5])[0], xid)

                max_end = max(msg[1] for msg in messages)
                repl.send_copy_data(
                    b"r" + struct.pack("!QQQQB", max_end, max_end, max_end, 0, 0)
                )
                repl.send_copy_done()
                ended = repl.read_until(lambda fs: any(tag == b"Z" for tag, _ in fs))
                self.assertIn(b"C", [tag for tag, _ in ended])

                # The slot was advanced by the standby status update, so restarting
                # from 0/0 must not resend the already flushed transactions, but a
                # later commit must still arrive.
                self.assertEqual(normal.query("INSERT INTO wire_t VALUES (4, 'd')").errors, [])
                restarted = repl.query(
                    "START_REPLICATION SLOT wire_slot LOGICAL 0/0 "
                    "(proto_version '1', publication_names 'pub_wire')"
                )
                self.assertEqual(restarted[-1][0], b"W")
                new_frames = repl.read_until(
                    lambda fs: any(msg[2][:1] == b"C" for msg in xlog_messages(fs))
                )
                new_messages = xlog_messages(new_frames)
                self.assertEqual([msg[2][:1] for msg in new_messages], [b"B", b"R", b"I", b"C"])
                self.assertEqual(parse_tuple(new_messages[2][2], 6)[0], [b"4", b"d"])
                self.assertEqual(xlog_messages(repl.read_available(0.2)), [])
                repl.send_copy_done()
                repl.read_until(lambda fs: any(tag == b"Z" for tag, _ in fs))

                invalid = repl.query(
                    "START_REPLICATION SLOT wire_slot LOGICAL 0/0 "
                    "(proto_version '5', publication_names 'pub_wire')"
                )
                self.assertNotIn(b"W", [tag for tag, _ in invalid])
                error = first_error(invalid)
                self.assertIsNotNone(error)
                self.assertEqual(error.get("C"), "22023")
                self.assertEqual(invalid[-1][0], b"Z")

                missing = repl.query(
                    "START_REPLICATION SLOT wire_slot LOGICAL 0/0 (proto_version '2')"
                )
                self.assertNotIn(b"W", [tag for tag, _ in missing])
                self.assertEqual(first_error(missing).get("C"), "22023")
                self.assertEqual(missing[-1][0], b"Z")

                missing_pub = repl.query(
                    "START_REPLICATION SLOT wire_slot LOGICAL 0/0 "
                    "(proto_version '1', publication_names 'no_such_pub')"
                )
                self.assertNotIn(b"W", [tag for tag, _ in missing_pub])
                self.assertEqual(first_error(missing_pub).get("C"), "42704")
                self.assertEqual(missing_pub[-1][0], b"Z")

                physical = repl.query("CREATE_REPLICATION_SLOT phys_slot PHYSICAL")
                self.assertEqual([tag for tag, _ in physical], [b"T", b"D", b"C", b"Z"])
                wrong_slot = repl.query(
                    "START_REPLICATION SLOT phys_slot LOGICAL 0/0 "
                    "(proto_version '1', publication_names 'pub_wire')"
                )
                self.assertNotIn(b"W", [tag for tag, _ in wrong_slot])
                self.assertEqual(first_error(wrong_slot).get("C"), "55000")
                self.assertEqual(wrong_slot[-1][0], b"Z")
            finally:
                if repl is not None:
                    repl.close()
                normal.close()

    def test_binary_option_uses_type_send_formats_on_wire(self):
        with harness.blood_server() as port:
            normal = harness.PgConn(port)
            repl = None
            try:
                self.assertEqual(
                    normal.query(
                        "CREATE TABLE wire_bin (id integer PRIMARY KEY, flag boolean, score double precision)"
                    ).errors,
                    [],
                )
                self.assertEqual(normal.query("CREATE PUBLICATION pub_bin FOR TABLE wire_bin").errors, [])
                repl = ReplicationConn(port)
                created = repl.query("CREATE_REPLICATION_SLOT bin_slot LOGICAL pgoutput")
                self.assertEqual([tag for tag, _ in created], [b"T", b"D", b"C", b"Z"])
                self.assertEqual(normal.query("INSERT INTO wire_bin VALUES (1, true, 1.5)").errors, [])

                started = repl.query(
                    "START_REPLICATION SLOT bin_slot LOGICAL 0/0 "
                    "(proto_version '1', publication_names 'pub_bin', binary 'true')"
                )
                self.assertEqual(started[-1][0], b"W")
                frames = repl.read_until(
                    lambda fs: any(msg[2][:1] == b"C" for msg in xlog_messages(fs))
                )
                messages = xlog_messages(frames)
                self.assertEqual([msg[2][:1] for msg in messages], [b"B", b"R", b"I", b"C"])
                data = messages[2][2]
                self.assertEqual(data[0:1], b"I")
                self.assertEqual(data[5:6], b"N")
                count = struct.unpack("!H", data[6:8])[0]
                self.assertEqual(count, 3)
                at = 8
                values = []
                for _ in range(count):
                    self.assertEqual(data[at:at + 1], b"b")
                    length = struct.unpack("!I", data[at + 1:at + 5])[0]
                    values.append(data[at + 5:at + 5 + length])
                    at += 5 + length
                self.assertEqual(values, [struct.pack("!i", 1), b"\x01", struct.pack("!d", 1.5)])
                self.assertEqual(at, len(data))

                repl.send_copy_done()
                repl.read_until(lambda fs: any(tag == b"Z" for tag, _ in fs))
            finally:
                if repl is not None:
                    repl.close()
                normal.close()


if __name__ == "__main__":
    unittest.main()


def parse_relation(data):
    assert data[0:1] == b"R", data[:1]
    relid = struct.unpack("!I", data[1:5])[0]
    at = 5
    end = data.index(0, at)
    namespace = data[at:end].decode()
    at = end + 1
    end = data.index(0, at)
    name = data[at:end].decode()
    at = end + 1
    replident = chr(data[at])
    at += 1
    count = struct.unpack("!H", data[at:at + 2])[0]
    at += 2
    columns = []
    for _ in range(count):
        flags = data[at]
        at += 1
        end = data.index(0, at)
        cname = data[at:end].decode()
        at = end + 1
        typ = struct.unpack("!I", data[at:at + 4])[0]
        at += 4
        at += 4
        columns.append((cname, flags, typ))
    return relid, namespace, name, replident, columns


def message_parts(data, streaming):
    if streaming:
        xid = struct.unpack("!I", data[1:5])[0]
        flags = data[5]
        at = 14
    else:
        xid = 0
        flags = data[1]
        at = 10
    end = data.index(0, at)
    prefix = data[at:end].decode()
    at = end + 1
    length = struct.unpack("!I", data[at:at + 4])[0]
    content = data[at + 4:at + 4 + length]
    return xid, flags, prefix, content


@unittest.skipUnless(
    os.environ.get("BLOOD_DIFF_BLOOD_BIN"),
    "set BLOOD_DIFF_BLOOD_BIN to run Blood replication wire tests",
)
class ReplicationFollowupWireTests(unittest.TestCase):
    def test_sql_logical_messages_and_message_layout_on_wire(self):
        with harness.blood_server() as port:
            normal = harness.PgConn(port)
            repl = None
            try:
                self.assertEqual(normal.query("CREATE TABLE wire_msg (id integer PRIMARY KEY)").errors, [])
                self.assertEqual(normal.query("CREATE PUBLICATION pub_msg FOR TABLE wire_msg").errors, [])
                repl = ReplicationConn(port)
                created = repl.query("CREATE_REPLICATION_SLOT msg_slot LOGICAL pgoutput")
                self.assertEqual([tag for tag, _ in created], [b"T", b"D", b"C", b"Z"])
                self.assertEqual(normal.query("BEGIN").errors, [])
                self.assertEqual(
                    normal.query("SELECT pg_logical_emit_message(true, 'wire', 'hello')").errors, []
                )
                self.assertEqual(normal.query("INSERT INTO wire_msg VALUES (1)").errors, [])
                self.assertEqual(normal.query("COMMIT").errors, [])
                started = repl.query(
                    "START_REPLICATION SLOT msg_slot LOGICAL 0/0 "
                    "(proto_version '1', publication_names 'pub_msg', messages 'true')"
                )
                self.assertEqual(started[-1][0], b"W")
                frames = repl.read_until(
                    lambda fs: any(msg[2][:1] == b"C" for msg in xlog_messages(fs))
                )
                messages = [msg[2] for msg in xlog_messages(frames)]
                self.assertEqual([m[:1] for m in messages], [b"B", b"M", b"R", b"I", b"C"])
                xid, flags, prefix, content = message_parts(messages[1], False)
                self.assertEqual(xid, 0)
                self.assertEqual(flags, 1)
                self.assertEqual(prefix, "wire")
                self.assertEqual(content, b"hello")
                self.assertEqual(normal.query("SELECT pg_logical_emit_message(false, 'note', 'xy')").errors, [])
                nontx_frames = repl.read_until(
                    lambda fs: any(msg[2][:1] == b"M" for msg in xlog_messages(fs))
                )
                nontx = [msg[2] for msg in xlog_messages(nontx_frames) if msg[2][:1] == b"M"][-1]
                xid, flags, prefix, content = message_parts(nontx, False)
                self.assertEqual(xid, 0)
                self.assertEqual(flags, 0)
                self.assertEqual(prefix, "note")
                self.assertEqual(content, b"xy")
                repl.send_copy_done()
                repl.read_until(lambda fs: any(tag == b"Z" for tag, _ in fs))
            finally:
                if repl is not None:
                    repl.close()
                normal.close()

    def test_replica_identity_generated_columns_cte_and_cascade_on_wire(self):
        with harness.blood_server() as port:
            normal = harness.PgConn(port)
            repl = None
            try:
                ddl = [
                    "CREATE TABLE wire_full (id integer PRIMARY KEY, v text)",
                    "ALTER TABLE wire_full REPLICA IDENTITY FULL",
                    "CREATE TABLE wire_idx (id integer PRIMARY KEY, code text NOT NULL, v text)",
                    "CREATE UNIQUE INDEX wire_idx_code ON wire_idx (code)",
                    "ALTER TABLE wire_idx REPLICA IDENTITY USING INDEX wire_idx_code",
                    "CREATE TABLE wire_gen (id integer PRIMARY KEY, a integer, b integer GENERATED ALWAYS AS (a * 2) STORED)",
                    "CREATE TABLE wire_cte (id integer PRIMARY KEY, v text)",
                    "CREATE TABLE wire_parent (id integer PRIMARY KEY)",
                    "CREATE TABLE wire_child (id integer PRIMARY KEY, pid integer REFERENCES wire_parent(id) ON DELETE CASCADE)",
                    "CREATE PUBLICATION pub_ri FOR TABLE wire_full, wire_idx, wire_gen, wire_cte, wire_parent, wire_child",
                ]
                for sql in ddl:
                    self.assertEqual(normal.query(sql).errors, [], sql)
                repl = ReplicationConn(port)
                created = repl.query("CREATE_REPLICATION_SLOT ri_slot LOGICAL pgoutput")
                self.assertEqual([tag for tag, _ in created], [b"T", b"D", b"C", b"Z"])
                statements = [
                    "INSERT INTO wire_full VALUES (1, 'a')",
                    "INSERT INTO wire_idx VALUES (1, 'c1', 'x')",
                    "INSERT INTO wire_gen (id, a) VALUES (1, 5)",
                    "WITH src AS (SELECT 1 AS id, 'cte' AS v) INSERT INTO wire_cte SELECT id, v FROM src",
                    "INSERT INTO wire_parent VALUES (1)",
                    "INSERT INTO wire_child VALUES (10, 1)",
                    "UPDATE wire_full SET v = 'b' WHERE id = 1",
                    "UPDATE wire_idx SET code = 'c2' WHERE id = 1",
                    "DELETE FROM wire_full WHERE id = 1",
                    "DELETE FROM wire_parent WHERE id = 1",
                ]
                for sql in statements:
                    self.assertEqual(normal.query(sql).errors, [], sql)
                started = repl.query(
                    "START_REPLICATION SLOT ri_slot LOGICAL 0/0 "
                    "(proto_version '1', publication_names 'pub_ri')"
                )
                self.assertEqual(started[-1][0], b"W")
                frames = repl.read_until(
                    lambda fs: sum(1 for msg in xlog_messages(fs) if msg[2][:1] == b"C") >= 10
                )
                messages = [msg[2] for msg in xlog_messages(frames)]
                relations = {}
                for data in messages:
                    if data[:1] == b"R":
                        relid, ns, name, replident, columns = parse_relation(data)
                        self.assertEqual(ns, "public")
                        relations[relid] = (name, replident, columns)
                names = {info[0]: relid for relid, info in relations.items()}
                full_relid = names["wire_full"]
                full_name, full_replident, full_columns = relations[full_relid]
                self.assertEqual(full_replident, "f")
                self.assertEqual([c[1] for c in full_columns], [1, 1])
                idx_relid = names["wire_idx"]
                _, idx_replident, idx_columns = relations[idx_relid]
                self.assertEqual(idx_replident, "i")
                self.assertEqual([c[1] for c in idx_columns], [0, 1, 0])
                gen_relid = names["wire_gen"]
                _, gen_replident, gen_columns = relations[gen_relid]
                self.assertEqual(gen_replident, "d")
                self.assertEqual([c[0] for c in gen_columns], ["id", "a"])

                full_update = [m for m in messages if m[:1] == b"U" and struct.unpack("!I", m[1:5])[0] == full_relid]
                self.assertEqual(len(full_update), 1)
                data = full_update[0]
                self.assertEqual(data[5:6], b"O")
                old_values, after_old = parse_tuple(data, 6)
                self.assertEqual(old_values, [b"1", b"a"])
                self.assertEqual(data[after_old:after_old + 1], b"N")
                new_values, _ = parse_tuple(data, after_old + 1)
                self.assertEqual(new_values, [b"1", b"b"])

                idx_update = [m for m in messages if m[:1] == b"U" and struct.unpack("!I", m[1:5])[0] == idx_relid]
                self.assertEqual(len(idx_update), 1)
                data = idx_update[0]
                self.assertEqual(data[5:6], b"K")
                old_values, after_old = parse_tuple(data, 6)
                self.assertEqual(old_values, [None, b"c1", None])
                self.assertEqual(data[after_old:after_old + 1], b"N")
                new_values, _ = parse_tuple(data, after_old + 1)
                self.assertEqual(new_values, [b"1", b"c2", b"x"])

                deletes = [m for m in messages if m[:1] == b"D"]
                self.assertEqual(len(deletes), 3)
                full_delete = [m for m in deletes if m[5:6] == b"O"][0]
                values, _ = parse_tuple(full_delete, 6)
                self.assertEqual(values, [b"1", b"b"])
                parent_relid = names["wire_parent"]
                child_relid = names["wire_child"]
                parent_delete = [
                    m for m in deletes
                    if m[5:6] == b"K" and struct.unpack("!I", m[1:5])[0] == parent_relid
                ]
                child_delete = [
                    m for m in deletes
                    if m[5:6] == b"K" and struct.unpack("!I", m[1:5])[0] == child_relid
                ]
                self.assertEqual(len(parent_delete), 1)
                self.assertEqual(len(child_delete), 1)
                values, _ = parse_tuple(parent_delete[0], 6)
                self.assertEqual(values, [b"1"])
                values, _ = parse_tuple(child_delete[0], 6)
                self.assertEqual(values, [b"10", None])

                gen_insert = [m for m in messages if m[:1] == b"I" and struct.unpack("!I", m[1:5])[0] == gen_relid]
                self.assertEqual(len(gen_insert), 1)
                values, _ = parse_tuple(gen_insert[0], 6)
                self.assertEqual(values, [b"1", b"5"])

                cte_relid = names["wire_cte"]
                cte_insert = [m for m in messages if m[:1] == b"I" and struct.unpack("!I", m[1:5])[0] == cte_relid]
                self.assertEqual(len(cte_insert), 1)
                values, _ = parse_tuple(cte_insert[0], 6)
                self.assertEqual(values, [b"1", b"cte"])
                repl.send_copy_done()
                repl.read_until(lambda fs: any(tag == b"Z" for tag, _ in fs))
            finally:
                if repl is not None:
                    repl.close()
                normal.close()

    def test_test_decoding_plugin_and_streaming_abort_on_wire(self):
        with harness.blood_server() as port:
            normal = harness.PgConn(port)
            repl = None
            try:
                self.assertEqual(normal.query("CREATE TABLE wire_td (id integer PRIMARY KEY)").errors, [])
                self.assertEqual(normal.query("CREATE PUBLICATION pub_td FOR TABLE wire_td").errors, [])
                repl = ReplicationConn(port)
                created = repl.query("CREATE_REPLICATION_SLOT td_slot LOGICAL test_decoding")
                self.assertEqual([tag for tag, _ in created], [b"T", b"D", b"C", b"Z"])
                row = harness.parse_data_row(created[1][1])
                self.assertEqual(row[3], b"test_decoding")
                self.assertEqual(normal.query("INSERT INTO wire_td VALUES (1)").errors, [])
                started = repl.query("START_REPLICATION SLOT td_slot LOGICAL 0/0")
                self.assertEqual(started[-1][0], b"W")
                frames = repl.read_until(
                    lambda fs: any(b"INSERT" in msg[2] for msg in xlog_messages(fs))
                    and any(msg[2].startswith(b"COMMIT ") for msg in xlog_messages(fs))
                )
                lines = [msg[2] for msg in xlog_messages(frames)]
                self.assertTrue(any(line.startswith(b"BEGIN ") for line in lines))
                self.assertTrue(any(line.startswith(b"table public.wire_td: INSERT: (1)") for line in lines))
                self.assertTrue(any(line.startswith(b"COMMIT ") for line in lines))
                repl.send_copy_done()
                repl.read_until(lambda fs: any(tag == b"Z" for tag, _ in fs))

                unknown = repl.query("CREATE_REPLICATION_SLOT bad_slot LOGICAL missing_plugin")
                self.assertNotIn(b"W", [tag for tag, _ in unknown])
                error = first_error(unknown)
                self.assertEqual(error.get("C"), "58P01")
                self.assertEqual(unknown[-1][0], b"Z")

                self.assertEqual(normal.query("BEGIN").errors, [])
                self.assertEqual(normal.query("INSERT INTO wire_td VALUES (2)").errors, [])
                self.assertEqual(normal.query("INSERT INTO wire_td VALUES (3)").errors, [])
                self.assertEqual(normal.query("ROLLBACK").errors, [])
                aborted = repl.query(
                    "START_REPLICATION SLOT ab_slot LOGICAL 0/0 "
                    "(proto_version '2', publication_names 'pub_td', streaming 'on')"
                )
                self.assertNotIn(b"W", [tag for tag, _ in aborted])
                self.assertEqual(first_error(aborted).get("C"), "42704")
                created_ab = repl.query("CREATE_REPLICATION_SLOT ab_slot LOGICAL pgoutput")
                self.assertEqual([tag for tag, _ in created_ab], [b"T", b"D", b"C", b"Z"])
                self.assertEqual(normal.query("BEGIN").errors, [])
                self.assertEqual(normal.query("INSERT INTO wire_td VALUES (4)").errors, [])
                self.assertEqual(normal.query("INSERT INTO wire_td VALUES (5)").errors, [])
                self.assertEqual(normal.query("ROLLBACK").errors, [])
                started_ab = repl.query(
                    "START_REPLICATION SLOT ab_slot LOGICAL 0/0 "
                    "(proto_version '2', publication_names 'pub_td', streaming 'on')"
                )
                self.assertEqual(started_ab[-1][0], b"W")
                abort_frames = repl.read_until(
                    lambda fs: any(msg[2][:1] == b"A" for msg in xlog_messages(fs))
                )
                abort_messages = [msg[2] for msg in xlog_messages(abort_frames)]
                self.assertEqual([m[:1] for m in abort_messages], [b"S", b"R", b"I", b"R", b"I", b"E", b"A"])
                abort_data = abort_messages[-1]
                self.assertEqual(len(abort_data), 9)
                stream_xid = struct.unpack("!I", abort_messages[0][1:5])[0]
                self.assertEqual(struct.unpack("!I", abort_data[1:5])[0], stream_xid)
                self.assertEqual(struct.unpack("!I", abort_data[5:9])[0], stream_xid)
                repl.send_copy_done()
                repl.read_until(lambda fs: any(tag == b"Z" for tag, _ in fs))
            finally:
                if repl is not None:
                    repl.close()
                normal.close()
