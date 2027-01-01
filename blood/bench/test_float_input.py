#!/usr/bin/env python3
"""Optional wire-level float8 text input parity test for C and Blood servers."""

from contextlib import ExitStack
from pathlib import Path
import struct
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_copy_transactions import c_server, blood_server, env_bins
from test_extended_recovery import ExtendedConn

CASES = [
    # Hexadecimal syntax, signs, fractions, and exponents.
    "0x1p2",
    "0x1.8p1",
    "-0x1.8p1",
    "+0x1P-2",
    "0X1P2",
    "0x1",
    "0x1.",
    "0x.8",
    "0x0001.8000p+1",
    "0x1p+2",
    "0x1p-2",
    "0x1e2",
    "0x1E2p1",
    "0x1.8P1",
    "0x1.8p01",
    " 0x1p2 ",
    "\t0x1p2\n",
    "0x0",
    "0x0p0",
    "-0x0p0",
    "+0x0",
    "-0x0p-999999",
    "0x0p999999",
    "0x1p1023",
    "0x1.fffffffffffffp1023",
    "0x1p-1022",
    "0x1p-1023",
    "0x1p-1074",
    "0x1.8p-1074",
    "0x1.8p-1075",
    "0x1.7ffffffffffffp-1075",
    "0x2p-1075",
    "0x3p-1075",
    "0x1.00000000000008p0",
    "0x1.0000000000000800000000000001p0",
    "0x1.00000000000018p0",
    "0xffffffffffffffffffffffffffffffffffffffffffffffffp-200",
    "0x123456789abcdef0123456789abcdefp-100",
    # Invalid hexadecimal forms.
    "0x",
    "0x.",
    "0xp1",
    "0x.p1",
    "0x1p",
    "0x1p+",
    "0x1p-",
    "0x1p2x",
    "0x1x",
    "0x1.2.3p1",
    "0x1..2p1",
    "0x1p2p3",
    "0x1p1.5",
    "0x1p 2",
    "0x 1p2",
    "0x1 p2",
    "0 x1p2",
    "+ 0x1p2",
    "- 0x1p2",
    "--0x1p2",
    "+-0x1p2",
    "0x1_0p0",
    "0x1.0_0p0",
    "0x+1p2",
    "0x-1p2",
    "0x1p2.0",
    "0x1p1e2",
    # Range and prefix handling.
    "0x1p1024",
    "-0x1p1024",
    "0x1.fffffffffffff8p1023",
    "0x1p-1075",
    "0x1p-1076",
    "-0x1p-1075",
    "0x1p1024x",
    " 0x1p1024x ",
    "-0x1p1024 x",
    "0x1p-1076x",
    "0x1p1024p",
    "1e309",
    "-1e309",
    "1e-400",
    "1e309x",
    "1e-400x",
    "1e309 x",
    "1e-400 x",
    "1e",
    "1e+",
    "1e-",
    "1e+x",
    "1_000",
    # NaN and infinity spellings and payloads.
    "NaN",
    "nan",
    "-NaN",
    "+NaN",
    "NAN",
    "-nan",
    "+nan",
    "NaN()",
    "NaN(_)",
    "NaN(1)",
    "-NaN(1)",
    "+NaN(1)",
    "NaN(-1)",
    "NaN(+1)",
    "NaN(1 )",
    "NaN( 1)",
    "NaN(0x-1)",
    "NaN(1+2)",
    "NaN(0X1)",
    "NaN(0x1)",
    "NaN(0x123456789abcdef)",
    "NaN(18446744073709551615)",
    "NaN(18446744073709551617)",
    "NaN(0x10000000000000001)",
    "NaN(0x1fffffffffffff)",
    "NaN(0x20000000000000)",
    "NaN(a1)",
    "NaN(1a)",
    "NaN(0x)",
    "NaN(0x0x1)",
    "NaN(1.2)",
    "NaN(1e2)",
    "NaN(1) ",
    " NaN(1) ",
    "NaN(0xA)",
    "NaN(0Xa)",
    "NaN(0xABCDEF)",
    "NaN(0Xabcdef)",
    "NaN(000000000000000000001)",
    "NaN(1\t2)",
    "NaN(\t1)",
    "NaN(0x1p2)",
    "NaN(1",
    "NaN)",
    "NaN(1)x",
    "NaN(1))",
    "NaN(1)(2)",
    "NaN (1)",
    "NaN(1_2)",
    "NaN(0x1_2)",
    "inf",
    "Inf",
    "INF",
    "infinity",
    "Infinity",
    "-Infinity",
    "+Infinity",
    "+inf",
    "-inf",
    " inf ",
    "infx",
    "infinityx",
    "inf(1)",
    "infinity(1)",
    "nan_1",
    # Decimal sanity.
    "",
    "   ",
    "+",
    "-",
    ".",
    "e1",
    "1",
    "-0",
    "-0.0",
    "1.5",
    "1e2",
    "1.25e-3",
    ".5",
    "5.",
    "+.5",
    "-.5e+2",
    "1.2x",
    "1.2 3",
    "1 2",
    "0e999999",
    "-0e-999999",
    "0.0e999999",
    "2.2250738585072014e-308",
    "4.9406564584124654e-324",
    "2.4703282292062327e-324",
    "2.4703282292062328e-324",
    "1.7976931348623157e308",
    "1.7976931348623159e308",
]


def probe(port, text):
    conn = ExtendedConn(port)
    try:
        conn.parse("", "SELECT $1::float8", [701])
        conn.bind("", "", [text.encode()], [0], [1])
        conn.describe("P", "")
        conn.execute("")
        conn.sync()
        result = conn.read()
    finally:
        conn.close()
    if result.errors:
        error = result.errors[0]
        return ("error", error.get("C"), error.get("M"))
    if not result.rows or result.rows[0][0] is None:
        return ("rows", result.rows)
    bits = struct.unpack("!Q", result.rows[0][0])[0]
    return ("bits", bits)


@unittest.skipUnless(
    env_bins("BLOOD_DIFF_INITDB", "BLOOD_DIFF_PG_CTL", "BLOOD_DIFF_BLOOD_BIN"),
    "set BLOOD_DIFF_INITDB/PG_CTL and BLOOD_DIFF_BLOOD_BIN to compare "
    "float8 input handling",
)
class FloatInputParityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.stack = ExitStack()
        cls.addClassCleanup(cls.stack.close)
        cls.c_port = cls.stack.enter_context(c_server())
        cls.b_port = cls.stack.enter_context(blood_server())

    def test_float8_text_input_matches_c_postgres(self):
        for text in CASES:
            with self.subTest(text=text):
                self.assertEqual(probe(self.b_port, text), probe(self.c_port, text))


if __name__ == "__main__":
    unittest.main()
