#!/usr/bin/env python3
"""Authentication wire tests for Blood postgresd (cleartext, MD5, SCRAM-SHA-256)."""

import base64
import hashlib
import hmac
import os
from pathlib import Path
import socket
import struct
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_copy_transactions as harness
from test_wire_parity import error_fields, startup_frames, startup_payload


def connect(port):
    sock = socket.create_connection(("127.0.0.1", port), 5)
    sock.settimeout(5)
    return sock


def send_message(sock, tag, payload):
    sock.sendall(tag + struct.pack("!I", len(payload) + 4) + payload)


def recv_frame(sock, buf):
    while len(buf) < 5:
        chunk = sock.recv(65536)
        if not chunk:
            return None, buf
        buf.extend(chunk)
    tag = bytes(buf[:1])
    length = struct.unpack("!I", buf[1:5])[0]
    while len(buf) < 1 + length:
        chunk = sock.recv(65536)
        if not chunk:
            return None, buf
        buf.extend(chunk)
    payload = bytes(buf[5:1 + length])
    del buf[:1 + length]
    return (tag, payload), buf


def read_until_ready(sock, buf):
    frames = []
    while True:
        frame, buf = recv_frame(sock, buf)
        if frame is None:
            return frames, buf, True
        frames.append(frame)
        if frame[0] == b"Z":
            return frames, buf, False


def read_auth_frame(sock, buf):
    frame, buf = recv_frame(sock, buf)
    if frame is None:
        raise AssertionError("server closed during authentication")
    return frame, buf


def open_auth(port):
    sock = connect(port)
    buf = bytearray()
    sock.sendall(struct.pack("!I", len(startup_payload()) + 4) + startup_payload())
    frame, buf = read_auth_frame(sock, buf)
    return sock, buf, frame


def auth_code(frame):
    if frame[0] != b"R":
        raise AssertionError(frame)
    return struct.unpack("!I", frame[1][:4])[0]


def assert_auth_success(test, frames, closed):
    test.assertFalse(closed)
    test.assertEqual(len(frames), 18)
    test.assertEqual(frames[0][0], b"R")
    test.assertEqual(auth_code(frames[0]), 0)
    statuses = {}
    for tag, payload in frames[1:16]:
        test.assertEqual(tag, b"S")
        name, value = payload.split(b"\x00")[:2]
        statuses[name.decode()] = value.decode()
    test.assertEqual(len(statuses), 15)
    test.assertEqual(statuses.get("session_authorization"), "postgres")
    test.assertEqual(statuses.get("is_superuser"), "on")
    test.assertEqual(frames[16][0], b"K")
    test.assertEqual(frames[17], (b"Z", b"I"))


def assert_auth_failure(test, frames, closed, code, message):
    test.assertTrue(closed)
    test.assertEqual(len(frames), 1, frames)
    tag, payload = frames[0]
    test.assertEqual(tag, b"E")
    fields = error_fields(payload)
    test.assertEqual(fields.get("S"), "FATAL")
    test.assertEqual(fields.get("V"), "FATAL")
    test.assertEqual(fields.get("C"), code)
    test.assertEqual(fields.get("M"), message)


def scram_initial_response(mechanism, client_first):
    return mechanism.encode() + b"\x00" + struct.pack("!I", len(client_first)) + client_first.encode()


def scram_exchange(test, sock, buf, first, password, mechanism="SCRAM-SHA-256", channel_binding="biws"):
    test.assertEqual(first[0], b"R")
    test.assertEqual(auth_code(first), 10)
    mechanisms = [m.decode() for m in first[1][4:].split(b"\x00") if m]
    test.assertEqual(mechanisms, ["SCRAM-SHA-256"])
    if mechanism != "SCRAM-SHA-256":
        send_message(sock, b"p", mechanism.encode() + b"\x00" + struct.pack("!I", 0))
        frame, buf = read_auth_frame(sock, buf)
        return frame, buf
    nonce = base64.b64encode(os.urandom(18)).decode()
    client_first_bare = f"n=postgres,r={nonce}"
    client_first = "n,," + client_first_bare
    send_message(sock, b"p", scram_initial_response(mechanism, client_first))
    frame, buf = read_auth_frame(sock, buf)
    test.assertEqual(frame[0], b"R")
    test.assertEqual(auth_code(frame), 11)
    server_first = frame[1][4:].decode()
    attrs = dict(item.split("=", 1) for item in server_first.split(","))
    salted = hashlib.pbkdf2_hmac(
        "sha256", password.encode(), base64.b64decode(attrs["s"]), int(attrs["i"])
    )
    client_key = hmac.new(salted, b"Client Key", hashlib.sha256).digest()
    stored_key = hashlib.sha256(client_key).digest()
    client_final_without_proof = f"c={channel_binding},r={attrs['r']}"
    auth_message = f"{client_first_bare},{server_first},{client_final_without_proof}".encode()
    client_signature = hmac.new(stored_key, auth_message, hashlib.sha256).digest()
    proof = bytes(a ^ b for a, b in zip(client_key, client_signature))
    client_final = f"{client_final_without_proof},p={base64.b64encode(proof).decode()}"
    send_message(sock, b"p", client_final.encode())
    frame, buf = read_auth_frame(sock, buf)
    if frame[0] == b"E":
        return frame, buf
    test.assertEqual(frame[0], b"R")
    test.assertEqual(auth_code(frame), 12)
    server_key = hmac.new(salted, b"Server Key", hashlib.sha256).digest()
    expected_signature = hmac.new(server_key, auth_message, hashlib.sha256).digest()
    test.assertEqual(frame[1][4:].decode(), "v=" + base64.b64encode(expected_signature).decode())
    return None, buf


@unittest.skipUnless(
    os.environ.get("BLOOD_DIFF_BLOOD_BIN"),
    "set BLOOD_DIFF_BLOOD_BIN to run Blood authentication wire tests",
)
class AuthenticationWireTests(unittest.TestCase):
    def test_cleartext_password_success_and_failure(self):
        with harness.blood_server(extra_env={"BLOOD_PG_PASSWORD": "secret", "BLOOD_PG_AUTH": "password"}) as port:
            sock, buf, first = open_auth(port)
            try:
                self.assertEqual(first[0], b"R")
                self.assertEqual(auth_code(first), 3)
                send_message(sock, b"p", b"secret\x00")
                frames, buf, closed = read_until_ready(sock, buf)
                assert_auth_success(self, frames, closed)
            finally:
                sock.close()

            sock, buf, first = open_auth(port)
            try:
                self.assertEqual(auth_code(first), 3)
                send_message(sock, b"p", b"wrong\x00")
                frames, buf, closed = read_until_ready(sock, buf)
                assert_auth_failure(self, frames, closed, "28P01", 'password authentication failed for user "postgres"')
            finally:
                sock.close()

    def test_md5_password_success_and_failure(self):
        with harness.blood_server(extra_env={"BLOOD_PG_PASSWORD": "secret", "BLOOD_PG_AUTH": "md5"}) as port:
            sock, buf, first = open_auth(port)
            try:
                self.assertEqual(first[0], b"R")
                self.assertEqual(auth_code(first), 5)
                salt = first[1][4:8]
                self.assertEqual(len(salt), 4)
                inner = hashlib.md5(b"secretpostgres").hexdigest().encode()
                outer = b"md5" + hashlib.md5(inner + salt).hexdigest().encode()
                send_message(sock, b"p", outer + b"\x00")
                frames, buf, closed = read_until_ready(sock, buf)
                assert_auth_success(self, frames, closed)
            finally:
                sock.close()

            sock, buf, first = open_auth(port)
            try:
                self.assertEqual(auth_code(first), 5)
                salt = first[1][4:8]
                inner = hashlib.md5(b"wrongpostgres").hexdigest().encode()
                outer = b"md5" + hashlib.md5(inner + salt).hexdigest().encode()
                send_message(sock, b"p", outer + b"\x00")
                frames, buf, closed = read_until_ready(sock, buf)
                assert_auth_failure(self, frames, closed, "28P01", 'password authentication failed for user "postgres"')
            finally:
                sock.close()

    def test_scram_sha256_success_and_failure_modes(self):
        with harness.blood_server(extra_env={"BLOOD_PG_PASSWORD": "secret"}) as port:
            sock, buf, first = open_auth(port)
            try:
                failure, buf = scram_exchange(self, sock, buf, first, "secret")
                self.assertIsNone(failure)
                frames, buf, closed = read_until_ready(sock, buf)
                assert_auth_success(self, frames, closed)
            finally:
                sock.close()

            sock, buf, first = open_auth(port)
            try:
                failure, buf = scram_exchange(self, sock, buf, first, "wrong")
                self.assertIsNotNone(failure)
                self.assertIsNone(recv_frame(sock, buf)[0])
                assert_auth_failure(self, [failure], True, "28P01", 'password authentication failed for user "postgres"')
            finally:
                sock.close()

            sock, buf, first = open_auth(port)
            try:
                failure, buf = scram_exchange(self, sock, buf, first, "secret", mechanism="SCRAM-SHA-1")
                self.assertIsNotNone(failure)
                self.assertIsNone(recv_frame(sock, buf)[0])
                assert_auth_failure(
                    self, [failure], True, "08P01", "client selected an invalid SASL authentication mechanism"
                )
            finally:
                sock.close()

            sock, buf, first = open_auth(port)
            try:
                failure, buf = scram_exchange(self, sock, buf, first, "secret", channel_binding="eSws")
                self.assertIsNotNone(failure)
                self.assertIsNone(recv_frame(sock, buf)[0])
                assert_auth_failure(self, [failure], True, "28P01", 'password authentication failed for user "postgres"')
            finally:
                sock.close()

    def test_terminate_during_authentication_closes_cleanly(self):
        with harness.blood_server(extra_env={"BLOOD_PG_PASSWORD": "secret", "BLOOD_PG_AUTH": "password"}) as port:
            sock, buf, first = open_auth(port)
            try:
                self.assertEqual(auth_code(first), 3)
                send_message(sock, b"X", b"")
                frame, buf = recv_frame(sock, buf)
                self.assertIsNone(frame)
            finally:
                sock.close()


if __name__ == "__main__":
    unittest.main()
