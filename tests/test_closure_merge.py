import copy
import contextlib
import io
import json
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stdout

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools"))
import closure_merge as cm  # noqa: E402


def rows():
    return [{"id": "A-1", "status": "open"}, {"id": "A-2", "status": "open"}, {"id": "A-3", "status": "done"}]


class ApplyTests(unittest.TestCase):
    def test_done_closure_applies(self):
        r = rows()
        out = cm.apply(r, [{"id": "A-1", "ts": "1", "status": "done", "by": "agent-b"}])
        self.assertEqual(out["applied"], ["A-1"])
        self.assertEqual(r[0]["status"], "done")
        self.assertEqual(r[0]["closed_by"], "agent-b")

    def test_idempotent(self):
        r = rows()
        c = [{"id": "A-1", "ts": "1", "status": "done"}]
        cm.apply(r, c)
        snap = copy.deepcopy(r)
        out = cm.apply(r, c)
        self.assertEqual(out["skipped"], ["A-1"])
        self.assertEqual(r, snap)

    def test_flags_turn_done_into_review(self):
        r = rows()
        cm.apply(r, [{"id": "A-1", "ts": "1", "status": "done", "flags": "count unverified"}])
        self.assertEqual(r[0]["status"], "review")

    def test_ts_order_wins_not_file_order(self):
        r = rows()
        cm.apply(r, [{"id": "A-1", "ts": "2", "status": "blocked"}, {"id": "A-1", "ts": "1", "status": "in_progress"}])
        self.assertEqual(r[0]["status"], "blocked")

    def test_unknown_id_is_reported_not_created(self):
        r = rows()
        out = cm.apply(r, [{"id": "Z-9", "ts": "1", "status": "done"}])
        self.assertEqual(out["unknown"], ["Z-9"])
        self.assertEqual(len(r), 3)

    def test_cannot_reopen_done_without_flag(self):
        r = rows()
        out = cm.apply(r, [{"id": "A-3", "ts": "1", "status": "open"}])
        self.assertEqual(len(out["rejected"]), 1)
        self.assertEqual(r[2]["status"], "done")
        out = cm.apply(r, [{"id": "A-3", "ts": "2", "status": "open", "reopen": True}])
        self.assertEqual(out["applied"], ["A-3"])
        self.assertEqual(r[2]["status"], "open")

    def test_bad_status_rejected(self):
        r = rows()
        out = cm.apply(r, [{"id": "A-1", "ts": "1", "status": "finished-ish"}])
        self.assertEqual(r[0]["status"], "open")
        self.assertEqual(len(out["rejected"]), 1)


class CliTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.ledger = os.path.join(self.tmp.name, "ledger.jsonl")
        self.clos = os.path.join(self.tmp.name, "closures-b.jsonl")
        self.write(self.ledger, rows())
        self.write(self.clos, [{"id": "A-1", "ts": "1", "status": "done"}])

    def write(self, path, items):
        with open(path, "w", encoding="utf-8") as f:
            for i in items:
                f.write(json.dumps(i) + "\n")

    def run_cli(self, *args):
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = cm.main(list(args))
        return code, buf.getvalue()

    def test_merge_writes_backup_and_is_rerunnable(self):
        code, out = self.run_cli(self.ledger, self.clos)
        self.assertEqual(code, 0, out)
        self.assertTrue(os.path.exists(self.ledger + ".bak-1"))
        merged = cm.load_jsonl(self.ledger)
        self.assertEqual(len(merged), 3)
        self.assertEqual(merged[0]["status"], "done")
        code, out = self.run_cli(self.ledger, self.clos)
        self.assertEqual(code, 0)
        self.assertFalse(os.path.exists(self.ledger + ".bak-2"))

    def test_dry_run_writes_nothing(self):
        with open(self.ledger, "rb") as f:
            before = f.read()
        code, out = self.run_cli(self.ledger, self.clos, "--dry-run")
        with open(self.ledger, "rb") as f:
            self.assertEqual(f.read(), before)
        self.assertIn("dry run", out)

    def test_unknown_id_makes_exit_1(self):
        self.write(self.clos, [{"id": "Q-1", "ts": "1", "status": "done"}])
        code, _ = self.run_cli(self.ledger, self.clos)
        self.assertEqual(code, 1)

    def test_duplicate_ledger_ids_fail(self):
        self.write(self.ledger, [{"id": "A-1", "status": "open"}, {"id": "A-1", "status": "open"}])
        code, out = self.run_cli(self.ledger, self.clos)
        self.assertEqual(code, 1)

    def test_malformed_closure_line_raises(self):
        with open(self.clos, "w", encoding="utf-8") as f:
            f.write("{not json}\n")
        with self.assertRaises(ValueError):
            self.run_cli(self.ledger, self.clos)


class EmptyInputTests(unittest.TestCase):
    def test_empty_or_missing_file_exit_2(self):
        with tempfile.TemporaryDirectory() as d:
            ledger, empty, closures = (os.path.join(d, n) for n in ("l.jsonl", "empty.jsonl", "c.jsonl"))
            for path, text in ((ledger, '{"id": "A", "status": "open"}\n'), (empty, ""),
                               (closures, '{"id": "A", "status": "done"}\n')):
                with open(path, "w", encoding="utf-8") as f:
                    f.write(text)
            for args in ([ledger, empty], [ledger, closures, empty], [empty, closures],
                         [ledger, os.path.join(d, "no.jsonl")]):
                with contextlib.redirect_stdout(io.StringIO()):
                    self.assertEqual(__import__('closure_merge').main(args), 2, args)
            with open(ledger, encoding="utf-8") as f:
                self.assertIn('"open"', f.read())


if __name__ == "__main__":
    unittest.main()
