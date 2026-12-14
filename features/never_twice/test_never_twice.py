import contextlib
import io
import pathlib
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import never_twice as nt  # noqa: E402


class NeverTwiceTests(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.ledger = nt.Ledger(os.path.join(d.name, "ledger.jsonl"), clock=lambda: 1000.0)

    def test_first_action_is_clear(self):
        self.assertTrue(self.ledger.check("@acme", "hello").allowed)

    def test_duplicate_after_done_is_refused(self):
        a = self.ledger.record_intent("@acme", "Hello world")
        self.ledger.resolve(a, "done", permalink="https://example.com/p/1")
        with self.assertRaises(nt.DuplicateAction):
            self.ledger.record_intent("@acme", "Hello world")

    def test_key_drift_same_account_different_spellings(self):
        a = self.ledger.record_intent("@Acme.Studio", "Launch day")
        self.ledger.resolve(a, "done")
        for spelling in ("acme_studio", "Acme Studio", "ACME-STUDIO"):
            self.assertFalse(self.ledger.check(spelling, "launch   DAY").allowed, spelling)

    def test_other_account_same_text_is_allowed(self):
        a = self.ledger.record_intent("acme", "same text")
        self.ledger.resolve(a, "done")
        self.assertTrue(self.ledger.check("other", "same text").allowed)

    def test_permalink_match_alone_is_duplicate(self):
        a = self.ledger.record_intent("acme", "one", permalink="https://www.example.com/p/9/?x=1")
        self.ledger.resolve(a, "done")
        d = self.ledger.check("acme2", "different", permalink="example.com/p/9")
        self.assertFalse(d.allowed)

    def test_unresolved_intent_blocks_retry_until_reconciled(self):
        a = self.ledger.record_intent("acme", "post me")
        d = self.ledger.check("acme", "post me")
        self.assertFalse(d.allowed)
        self.assertIn("RECONCILE", d.reason)
        self.ledger.resolve(a, "unknown", note="no response")
        self.assertIn("RECONCILE", self.ledger.check("acme", "post me").reason)
        self.assertEqual(len(self.ledger.open_items()), 1)

    def test_reconcile_not_live_allows_retry(self):
        a = self.ledger.record_intent("acme", "post me")
        self.ledger.resolve(a, "unknown")
        self.ledger.reconcile(a, observed_live=False)
        self.assertTrue(self.ledger.check("acme", "post me").allowed)
        self.assertEqual(self.ledger.open_items(), [])

    def test_reconcile_live_becomes_duplicate(self):
        a = self.ledger.record_intent("acme", "post me")
        self.ledger.reconcile(a, observed_live=True)
        d = self.ledger.check("acme", "post me")
        self.assertFalse(d.allowed)
        self.assertIn("DUPLICATE", d.reason)

    def test_log_is_append_only(self):
        a = self.ledger.record_intent("acme", "x")
        before = pathlib.Path(self.ledger.path).read_text(encoding="utf-8")
        self.ledger.resolve(a, "done")
        after = pathlib.Path(self.ledger.path).read_text(encoding="utf-8")
        self.assertTrue(after.startswith(before))
        self.assertEqual(len(after.splitlines()), 2)

    def test_bad_status_and_unknown_id(self):
        with self.assertRaises(ValueError):
            self.ledger.resolve("A0001", "maybe")
        with self.assertRaises(KeyError):
            self.ledger.resolve("A9999", "done")

    def test_cli(self):
        with contextlib.redirect_stdout(io.StringIO()):
            rc = nt.main([self.ledger.path, "acme", "text"])
        self.assertEqual(rc, 0)


if __name__ == "__main__":
    unittest.main()
