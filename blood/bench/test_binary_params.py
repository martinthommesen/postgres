#!/usr/bin/env python3
"""Extended-protocol binary parameter decoding tests for C and Blood."""

import os
from pathlib import Path
import struct
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_copy_transactions as harness
from test_extended_recovery import ExtendedIntegrationTestCase


def run_extended(conn, query, param_types, params, param_formats, result_formats):
    conn.parse("", query, param_types)
    conn.bind("", "", params, param_formats, result_formats)
    conn.describe("P", "")
    conn.execute("")
    conn.sync()
    return conn.read()


def binary_float8(value):
    return struct.pack("!d", value)


def binary_float8_bits(bits):
    return struct.pack("!Q", bits)


def binary_numeric(ndigits, weight, sign, dscale, digits=()):
    payload = struct.pack("!hhHH", ndigits, weight, sign, dscale)
    for digit in digits:
        payload += struct.pack("!H", digit)
    return payload


@unittest.skipUnless(
    harness.env_bins("BLOOD_DIFF_INITDB", "BLOOD_DIFF_PG_CTL")
    or os.environ.get("BLOOD_DIFF_BLOOD_BIN"),
    "set BLOOD_DIFF_INITDB/PG_CTL and/or BLOOD_DIFF_BLOOD_BIN to run "
    "binary parameter decoding integration tests",
)
class BinaryParameterIntegrationTests(ExtendedIntegrationTestCase):
    def assert_single_error(self, res, code):
        self.assertEqual([e.get("C") for e in res.errors], [code], res.errors)
        self.assertEqual(res.tags, [])
        self.assertEqual(res.rows, [])

    def test_binary_float8_parameters_match_c_bytes(self):
        def check(conn):
            cases = [
                binary_float8(1.5),
                binary_float8(-2.25),
                binary_float8(0.0),
                binary_float8_bits(0x8000000000000000),
                binary_float8_bits(0x7ff8000000000000),
                binary_float8_bits(0x7ff8000000000042),
                binary_float8_bits(0x7ff0000000000000),
                binary_float8_bits(0xfff0000000000000),
            ]
            for raw in cases:
                res = run_extended(conn, "SELECT $1::float8", [701], [raw], [1], [1])
                self.assertEqual(res.errors, [], res.errors)
                self.assertEqual(res.tags, ["SELECT 1"])
                self.assertEqual(res.rows, [[raw]])

            res = run_extended(
                conn, "SELECT $1::float8", [701], [binary_float8(1.5)], [1], []
            )
            self.assertEqual(res.errors, [], res.errors)
            self.assertEqual(res.rows, [[b"1.5"]])

            res = run_extended(conn, "SELECT $1::float8", [701], [b"\x00" * 9], [1], [1])
            self.assert_single_error(res, "22P03")
            res = run_extended(conn, "SELECT $1::float8", [701], [b"\x00" * 7], [1], [1])
            self.assert_single_error(res, "08P01")

        self.run_for_each_server([], check)

    def test_text_float8_parameters_match_c_bytes(self):
        def check(conn):
            cases = [
                (b"1.5", binary_float8(1.5)),
                (b"  -2.25\t", binary_float8(-2.25)),
                (b"-0.0", binary_float8_bits(0x8000000000000000)),
                (b"1e2", binary_float8(100.0)),
                (b".5", binary_float8(0.5)),
                (b"1.", binary_float8(1.0)),
                (b"NaN", binary_float8_bits(0x7ff8000000000000)),
                (b"nan", binary_float8_bits(0x7ff8000000000000)),
                (b"+NaN", binary_float8_bits(0x7ff8000000000000)),
                (b"-NaN", binary_float8_bits(0xfff8000000000000)),
                (b"NaN(1)", binary_float8_bits(0x7ff8000000000001)),
                (b"NaN(0x10)", binary_float8_bits(0x7ff8000000000010)),
                (b"-NaN(1)", binary_float8_bits(0xfff8000000000001)),
                (b"Infinity", binary_float8_bits(0x7ff0000000000000)),
                (b"infinity", binary_float8_bits(0x7ff0000000000000)),
                (b"+inf", binary_float8_bits(0x7ff0000000000000)),
                (b"-Infinity", binary_float8_bits(0xfff0000000000000)),
                (b"-inf", binary_float8_bits(0xfff0000000000000)),
            ]
            for raw, expected in cases:
                res = run_extended(conn, "SELECT $1::float8", [701], [raw], [0], [1])
                self.assertEqual(res.errors, [], res.errors)
                self.assertEqual(res.tags, ["SELECT 1"])
                self.assertEqual(res.rows, [[expected]])

            for raw, code in [
                (b"", "22P02"),
                (b"abc", "22P02"),
                (b"1 2", "22P02"),
                (b"infinit", "22P02"),
                (b"1e309", "22003"),
                (b"-1e309", "22003"),
                (b"1e-400", "22003"),
            ]:
                res = run_extended(conn, "SELECT $1::float8", [701], [raw], [0], [1])
                self.assert_single_error(res, code)

        self.run_for_each_server([], check)

    def test_binary_numeric_special_parameters_match_c_bytes(self):
        def check(conn):
            nan = binary_numeric(0, 0, 0xc000, 0)
            inf = binary_numeric(0, 0, 0xd000, 0)
            ninf = binary_numeric(0, 0, 0xf000, 0)
            for raw, text in [(nan, b"NaN"), (inf, b"Infinity"), (ninf, b"-Infinity")]:
                res = run_extended(conn, "SELECT $1::numeric", [1700], [raw], [1], [1])
                self.assertEqual(res.errors, [], res.errors)
                self.assertEqual(res.tags, ["SELECT 1"])
                self.assertEqual(res.rows, [[nan if raw == nan else raw[:6] + b"\x00\x20"]])

                res = run_extended(conn, "SELECT $1::numeric", [1700], [raw], [1], [])
                self.assertEqual(res.errors, [], res.errors)
                self.assertEqual(res.rows, [[text]])

            # PostgreSQL ignores scale, weight and stored digits for specials
            # after validating the header and payload length.
            special_variants = [
                (binary_numeric(0, 0, 0xc000, 2), nan, b"NaN"),
                (binary_numeric(1, 0, 0xd000, 0, [1]), inf, b"Infinity"),
                (binary_numeric(0, 1025, 0xf000, 0), ninf, b"-Infinity"),
            ]
            for raw, canonical, text in special_variants:
                res = run_extended(conn, "SELECT $1::numeric", [1700], [raw], [1], [1])
                self.assertEqual(res.errors, [], res.errors)
                self.assertEqual(res.rows, [[nan if canonical == nan else canonical[:6] + b"\x00\x20"]])

                res = run_extended(conn, "SELECT $1::numeric", [1700], [raw], [1], [])
                self.assertEqual(res.errors, [], res.errors)
                self.assertEqual(res.rows, [[text]])

            finite = binary_numeric(2, 0, 0, 2, [123, 4500])
            res = run_extended(conn, "SELECT $1::numeric", [1700], [finite], [1], [1])
            self.assertEqual(res.errors, [], res.errors)
            self.assertEqual(res.rows, [[finite]])

            invalid = [
                binary_numeric(0, 0, 0x5000, 0),
                binary_numeric(0, 0, 0xc000, 0xffff),
                binary_numeric(0, 0, 0xc000, 0x4000),
                binary_numeric(1, 0, 0xd000, 0, [10000]),
                binary_numeric(1, 0, 0, 0, [10000]),
                binary_numeric(0, 0, 0xc000, 0) + b"\x00",
            ]
            for raw in invalid:
                res = run_extended(conn, "SELECT $1::numeric", [1700], [raw], [1], [1])
                self.assert_single_error(res, "22P03")

        self.run_for_each_server([], check)


if __name__ == "__main__":
    unittest.main()
