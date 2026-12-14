import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools"))
import token_estimate as t  # noqa: E402


class TokenEstimateTests(unittest.TestCase):
    def test_empty(self):
        self.assertEqual(t.estimate("  "), (0, 0))

    def test_english_range(self):
        lo, hi = t.estimate("The quick brown fox jumps over the lazy dog.")
        self.assertTrue(8 <= lo <= hi <= 14)

    def test_code_widens(self):
        lo, hi = t.estimate("{a:[1,2,3]};{b:(x)=>y;}" * 5)
        self.assertGreater(hi, lo)

    def test_help_does_not_count_the_flag_as_text(self):
        import contextlib
        import io
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = t.main(["token_estimate.py", "--help"])
        self.assertEqual(rc, 0)
        self.assertIn("usage:", buf.getvalue())
        self.assertNotIn("tokens (approximation", buf.getvalue())


if __name__ == "__main__":
    unittest.main()
