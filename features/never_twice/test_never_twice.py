import contextlib
import io
import pathlib
import os
import sys
import tempfile
import time
import unittest
from unittest import mock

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

    def test_cli_a_ledger_that_does_not_exist_is_not_clear(self):
        """A mistyped path answered "PASS clear" for an action that the real ledger holds."""
        self.ledger.resolve(self.ledger.record_intent("acme", "text"), nt.DONE)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = nt.main([self.ledger.path + "x", "acme", "text"])
        self.assertEqual((code, "PASS" in out.getvalue()), (2, False))

    def test_cli_an_empty_account_or_text_is_not_clear(self):
        """An unset shell variable gives an empty value, which no entry matches."""
        self.ledger.resolve(self.ledger.record_intent("acme", "text"), nt.DONE)
        for account, text in (("", "text"), ("acme", " ")):
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                code = nt.main([self.ledger.path, account, text])
            self.assertEqual((code, "PASS" in out.getvalue()), (2, False))

    def test_cli(self):
        pathlib.Path(self.ledger.path).touch()                      # the first use starts with an empty file
        with contextlib.redirect_stdout(io.StringIO()):
            rc = nt.main([self.ledger.path, "acme", "text"])
        self.assertEqual(rc, 0)


RACE_CHILD = r"""
import os, sys, time
sys.path.insert(0, sys.argv[1])
import never_twice as nt
start = float(sys.argv[3])
while time.time() < start:
    pass
try:
    nt.Ledger(sys.argv[2]).record_intent("@acme", "same post text")
    print("WON")
except nt.DuplicateAction:
    print("REFUSED")
"""


class ConcurrencyAndCrashTests(unittest.TestCase):
    """Real processes on one machine; the lock is a file, not a distributed lock."""

    def test_parallel_processes_record_one_intent_only(self):
        import subprocess
        import time
        here = os.path.dirname(os.path.abspath(__file__))
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "ledger.jsonl")
            start = time.time() + 2.0
            procs = [subprocess.Popen([sys.executable, "-c", RACE_CHILD, here, path, repr(start)],
                                      stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
                     for _ in range(6)]
            outs = []
            for p in procs:
                out, err = p.communicate(timeout=60)
                self.assertEqual(p.returncode, 0, err)
                outs.append(out.strip())
            self.assertEqual(outs.count("WON"), 1, outs)
            rows = [l for l in pathlib.Path(path).read_text(encoding="utf-8").splitlines() if l.strip()]
            self.assertEqual(len(rows), 1)
            self.assertFalse(os.path.exists(path + ".guard"))

    def test_torn_last_line_holds_instead_of_passing(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "ledger.jsonl")
            led = nt.Ledger(path, clock=lambda: 1000.0)
            led.record_intent("@acme", "first")
            with open(path, "a", encoding="utf-8") as f:
                f.write('{"account": "acme", "hash": "ab')  # a crash mid-write: no newline, invalid JSON
            decision = led.check("@acme", "something else entirely")
            self.assertFalse(decision.allowed)
            self.assertIn("partial", decision.reason)
            with self.assertRaises(nt.DuplicateAction):
                led.record_intent("@acme", "something else entirely")

    def test_corrupt_middle_line_is_an_error_not_a_pass(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "ledger.jsonl")
            pathlib.Path(path).write_text("not json\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                nt.Ledger(path).check("@acme", "x")

    def test_intent_without_resolution_survives_a_new_process(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "ledger.jsonl")
            nt.Ledger(path).record_intent("@acme", "crash after intent")
            again = nt.Ledger(path).check("@acme", "crash after intent")  # a fresh object: nothing in memory
            self.assertFalse(again.allowed)
            self.assertIn("RECONCILE", again.reason)

class StaleGuardRaceTests(unittest.TestCase):
    """B sees a stale guard; A replaces it before B removes it. B must leave A's guard alone."""

    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.obj = nt.Ledger(os.path.join(d.name, "l.jsonl"), sleep=lambda s: None)
        self.guard = self.obj.guard

    def put_guard(self, age):
        with open(self.guard, "w", encoding="ascii") as f:
            f.write("contender-a")
        then = time.time() - age
        os.utime(self.guard, (then, then))

    def test_fresh_guard_survives_a_contender_that_saw_the_old_one(self):
        self.put_guard(3600)
        real, seen = os.path.getmtime, []

        def getmtime(path):
            value = real(path)
            if path == self.guard and not seen:
                seen.append(1)
                self.put_guard(0)  # A takes over between B's look and B's remove
            return value

        entered = False
        with mock.patch("os.path.getmtime", getmtime):
            try:
                with self.obj._guarded():
                    entered = True
            except (TimeoutError):
                pass
        self.assertTrue(seen)
        self.assertFalse(entered, "B entered although A holds a fresh guard")
        self.assertTrue(os.path.exists(self.guard))

    def test_release_leaves_another_holders_guard(self):
        with self.obj._guarded():
            with contextlib.suppress(OSError):  # Windows refuses to remove an open file
                os.remove(self.guard)
            self.put_guard(0)
        self.assertTrue(os.path.exists(self.guard))

    def test_abandoned_guard_is_still_broken(self):
        self.put_guard(3600)
        with self.obj._guarded():
            pass
        self.assertFalse(os.path.exists(self.guard))
        self.assertFalse(os.path.exists(self.guard + ".takeover"))


if __name__ == "__main__":
    unittest.main()
