import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import preflight_gate as pg  # noqa: E402


def make_gate(dups=()):
    return (pg.Gate().add("identity", pg.identity_matches())
            .add("spacing", pg.spacing_ok(60))
            .add("lint", pg.text_lint(pg.DEFAULT_RULES))
            .add("dup", pg.not_duplicate(lambda c: c["text"] in dups)))


GOOD = {"expected_account": "@Acme", "observed_account": "acme", "last_action_ts": 0,
        "now_ts": 61 * 60, "text": "Fresh post, no links."}


class PreflightTests(unittest.TestCase):
    def test_all_pass(self):
        r = make_gate().run(dict(GOOD))
        self.assertEqual(r.verdict, "PASS")
        self.assertEqual(r.reasons, [])

    def test_identity_mismatch_holds(self):
        r = make_gate().run(dict(GOOD, observed_account="personal"))
        self.assertEqual(r.verdict, "HOLD")
        self.assertIn("identity", r.reasons[0])

    def test_identity_not_read_holds(self):
        ctx = dict(GOOD)
        del ctx["observed_account"]
        self.assertEqual(make_gate().run(ctx).verdict, "HOLD")

    def test_spacing_too_close_holds(self):
        r = make_gate().run(dict(GOOD, now_ts=32 * 60))
        self.assertEqual(r.verdict, "HOLD")
        self.assertIn("32 min", r.reasons[0])

    def test_unknown_last_action_holds(self):
        r = make_gate().run(dict(GOOD, last_action_ts=None))
        self.assertEqual(r.verdict, "HOLD")

    def test_lint_fails_on_link(self):
        r = make_gate().run(dict(GOOD, text="see https://example.com"))
        self.assertEqual(r.verdict, "HOLD")
        self.assertIn("no-url-in-body", r.reasons[0])

    def test_duplicate_holds(self):
        r = make_gate(dups={"Fresh post, no links."}).run(dict(GOOD))
        self.assertEqual(r.verdict, "HOLD")

    def test_raising_check_fails_closed(self):
        g = pg.Gate().add("boom", lambda c: 1 / 0)
        r = g.run({})
        self.assertEqual(r.verdict, "HOLD")
        self.assertIn("ZeroDivisionError", r.reasons[0])

    def test_empty_gate_is_not_a_pass(self):
        self.assertEqual(pg.Gate().run({}).verdict, "HOLD")

    def test_multiple_reasons_collected(self):
        r = make_gate().run(dict(GOOD, observed_account="x", now_ts=10))
        self.assertEqual(len(r.reasons), 2)
        self.assertIn("VERDICT: HOLD", r.report())


if __name__ == "__main__":
    unittest.main()
