#!/usr/bin/env python3
"""TLS wire tests for Blood postgresd.

Blood's std TLS implementation is TLS 1.3 only, so a TLS 1.3 handshake is
verified with Node's OpenSSL client and a TLS 1.2-only client is verified to be
rejected with a protocol_version alert (documenting the current blocker).
"""

import json
import os
from pathlib import Path
import shutil
import socket
import struct
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_copy_transactions as harness
from test_wire_parity import read_raw, startup_frames, startup_payload


NODE_CLIENT = r"""
const net = require('net');
const tls = require('tls');
const port = parseInt(process.argv[2], 10);
const minVersion = process.argv[3];
const maxVersion = process.argv[4];
const sock = net.connect(port, '127.0.0.1', () => {
  sock.write(Buffer.from([0, 0, 0, 8, 4, 210, 22, 47]));
});
sock.once('data', (d) => {
  if (d[0] !== 0x53) {
    console.error('NO_SSL_ACCEPT');
    process.exit(2);
  }
  const t = tls.connect({ socket: sock, rejectUnauthorized: false, minVersion, maxVersion, servername: 'localhost' }, () => {
    const params = Buffer.from('user\x00postgres\x00database\x00postgres\x00application_name\x00tlsprobe\x00\x00', 'binary');
    const hdr = Buffer.alloc(8);
    hdr.writeUInt32BE(params.length + 8, 0);
    hdr.writeUInt32BE(196608, 4);
    t.write(Buffer.concat([hdr, params]));
  });
  let stage = 0;
  let pending = Buffer.alloc(0);
  const tags = [];
  t.on('data', (chunk) => {
    pending = Buffer.concat([pending, chunk]);
    while (pending.length >= 5) {
      const tag = String.fromCharCode(pending[0]);
      const len = pending.readUInt32BE(1);
      if (pending.length < 1 + len) break;
      pending = pending.subarray(1 + len);
      if (stage === 0) {
        if (tag === 'Z') {
          stage = 1;
          const q = Buffer.from('SELECT 1\x00', 'binary');
          const qh = Buffer.alloc(5);
          qh[0] = 0x51;
          qh.writeUInt32BE(q.length + 4, 1);
          t.write(Buffer.concat([qh, q]));
        }
      } else {
        tags.push(tag);
        if (tag === 'Z') {
          console.log(JSON.stringify({ protocol: t.getProtocol(), tags }));
          process.exit(0);
        }
      }
    }
  });
  t.on('error', (e) => {
    console.error('TLSERR ' + e.message);
    process.exit(3);
  });
});
sock.on('error', (e) => {
  console.error('SOCKERR ' + e.message);
  process.exit(4);
});
setTimeout(() => {
  console.error('TIMEOUT');
  process.exit(5);
}, 8000);
"""


def make_certificate(directory):
    openssl = shutil.which("openssl")
    cert = directory / "cert.pem"
    key = directory / "key.pem"
    result = subprocess.run(
        [
            openssl, "req", "-x509", "-newkey", "ed25519",
            "-keyout", str(key), "-out", str(cert), "-days", "1", "-nodes",
            "-subj", "/CN=localhost",
            "-addext", "subjectAltName=DNS:localhost",
            "-addext", "basicConstraints=critical,CA:FALSE",
            "-addext", "keyUsage=critical,digitalSignature",
            "-addext", "extendedKeyUsage=serverAuth",
        ],
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        raise unittest.SkipTest("openssl cannot generate an Ed25519 test certificate: " + result.stderr)
    return cert, key


def run_node(script, port, min_version, max_version):
    node = shutil.which("node")
    return subprocess.run(
        [node, str(script), str(port), min_version, max_version],
        capture_output=True,
        text=True,
        timeout=15,
    )


@unittest.skipUnless(
    os.environ.get("BLOOD_DIFF_BLOOD_BIN")
    and shutil.which("openssl")
    and shutil.which("node"),
    "set BLOOD_DIFF_BLOOD_BIN and install openssl and node to run TLS wire tests",
)
class TlsWireTests(unittest.TestCase):
    def test_ssl_request_falls_back_to_plaintext_without_certificate(self):
        with harness.blood_server() as port:
            sock = socket.create_connection(("127.0.0.1", port), 5)
            sock.settimeout(5)
            try:
                sock.sendall(struct.pack("!II", 8, (1234 << 16) | 5679))
                self.assertEqual(sock.recv(1), b"N")
                sock.sendall(struct.pack("!I", len(startup_payload()) + 4) + startup_payload())
                buf = bytearray()
                frames = []
                while True:
                    while len(buf) < 5:
                        buf.extend(sock.recv(65536))
                    tag = bytes(buf[:1])
                    length = struct.unpack("!I", buf[1:5])[0]
                    while len(buf) < 1 + length:
                        buf.extend(sock.recv(65536))
                    frames.append((tag, bytes(buf[5:1 + length])))
                    del buf[:1 + length]
                    if tag == b"Z":
                        break
                self.assertEqual(frames[-1], (b"Z", b"I"))
            finally:
                sock.close()

    def test_tls13_handshake_and_tls12_rejection(self):
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            cert, key = make_certificate(td)
            script = td / "tls_client.js"
            script.write_text(NODE_CLIENT)
            extra = {
                "BLOOD_PG_SSL_CERT": str(cert),
                "BLOOD_PG_SSL_KEY": str(key),
            }
            with harness.blood_server(extra_env=extra) as port:
                tls13 = run_node(script, port, "TLSv1.3", "TLSv1.3")
                self.assertEqual(tls13.returncode, 0, tls13.stderr + tls13.stdout)
                result = json.loads(tls13.stdout.strip().splitlines()[-1])
                self.assertEqual(result["protocol"], "TLSv1.3")
                self.assertEqual(result["tags"], ["T", "D", "C", "Z"])

                tls12 = run_node(script, port, "TLSv1.2", "TLSv1.2")
                self.assertNotEqual(tls12.returncode, 0)
                combined = (tls12.stderr + tls12.stdout).lower()
                self.assertIn("protocol version", combined)


if __name__ == "__main__":
    unittest.main()
