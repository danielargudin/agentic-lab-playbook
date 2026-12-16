"""Runs the commands shown in docs/examples/*.md so the worked examples cannot rot.

Each test mirrors a numbered step in the matching example page. If you change a command in a
page, change it here, and the other way round.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
DATA = os.path.join(ROOT, "docs", "examples", "data")


def run(script, *args, cwd=ROOT):
    p = subprocess.run([sys.executable, os.path.join(ROOT, "tools", script)] + list(args), cwd=cwd,
                       capture_output=True, text=True, encoding="utf-8")
    return p.returncode, p.stdout


class Example1IncidentToGate(unittest.TestCase):
    def test_good_retro_passes_bad_fails(self):
        code, out = run("retro_gate.py", "docs/examples/data/ex1/retro-good.md", "--root", ".")
        self.assertEqual(code, 0, out)
        code, out = run("retro_gate.py", "docs/examples/data/ex1/retro-bad.md")
        self.assertEqual(code, 1)
        for needle in ("stops at a person", "wider fix is 'n/a'", "no backticked path"):
            self.assertIn(needle, out)

    def test_lint_catches_the_draft(self):
        code, out = run("lesson_lint.py", "tools/examples/lesson_rules.json", "docs/examples/data/ex1/workflow-draft.md")
        self.assertEqual(code, 1)
        self.assertIn("[L-001]", out)
        self.assertIn("[L-002]", out)


class Example1ResultCard(unittest.TestCase):
    """The card quotes exit codes and result lines; they must match what the tools print."""

    def test_card_matches_the_tools(self):
        with open(os.path.join(ROOT, "docs", "examples", "01-result-card.md"), encoding="utf-8") as f:
            card = f.read()
        code, out = run("retro_gate.py", "docs/examples/data/ex1/retro-good.md", "--root", ".")
        self.assertEqual((code, out.strip().splitlines()[-1]), (0, "RESULT: PASS"))
        code, out = run("retro_gate.py", "docs/examples/data/ex1/retro-bad.md")
        self.assertEqual((code, out.strip().splitlines()[-1]), (1, "RESULT: FAIL"))
        code, out = run("lesson_lint.py", "tools/examples/lesson_rules.json",
                        "docs/examples/data/ex1/workflow-draft.md", "--summary")
        self.assertEqual((code, out.strip().splitlines()[-1]), (1, "RESULT: FAIL (2 finding(s))"))
        self.assertIn("L-001: 1 hit(s)", out)
        self.assertIn("L-002: 1 hit(s)", out)
        for needle in ("RESULT: PASS", "RESULT: FAIL (2 finding(s))", "root cause stops at a person",
                       "wider fix is 'n/a'", "check section names no backticked path or command",
                       "retro_gate.py docs/examples/data/ex1/retro-good.md --root .",
                       "lesson_lint.py tools/examples/lesson_rules.json docs/examples/data/ex1/workflow-draft.md --summary"):
            self.assertIn(needle, card)


class Example2ClosureMerge(unittest.TestCase):
    def test_merge_flow(self):
        with tempfile.TemporaryDirectory() as d:
            for name in os.listdir(os.path.join(DATA, "ex2")):
                shutil.copy(os.path.join(DATA, "ex2", name), d)
            args = ["ledger.jsonl", "closures-agent-a.jsonl", "closures-agent-b.jsonl"]
            code, out = run("closure_merge.py", *args, "--dry-run", cwd=d)
            self.assertEqual(code, 1)  # T-03 would be reopened, T-09 does not exist
            self.assertIn("dry run", out)
            self.assertFalse(os.path.exists(os.path.join(d, "ledger.jsonl.bak-1")))
            code, out = run("closure_merge.py", *args, cwd=d)
            self.assertEqual(code, 1)
            self.assertTrue(os.path.exists(os.path.join(d, "ledger.jsonl.bak-1")))
            with open(os.path.join(d, "ledger.jsonl"), encoding="utf-8") as f:
                rows = {r["id"]: r for r in map(json.loads, f.read().splitlines())}
            self.assertEqual(rows["T-01"]["status"], "done")
            self.assertEqual(rows["T-02"]["status"], "review")   # done + flags
            self.assertEqual(rows["T-03"]["status"], "done")     # reopen refused
            self.assertEqual(rows["T-04"]["status"], "blocked")
            self.assertEqual(len(rows), 4)                       # T-09 not invented
            code, out = run("closure_merge.py", *args, cwd=d)    # second run changes nothing
            self.assertFalse(os.path.exists(os.path.join(d, "ledger.jsonl.bak-2")))


class Example3PublishGate(unittest.TestCase):
    def test_post_lint(self):
        rules = "tools/examples/post_rules.json"
        code, out = run("post_lint.py", "--rules", rules, "--platform", "short",
                        "--text-file", "docs/examples/data/ex3/draft-good.txt")
        self.assertEqual(code, 0, out)
        self.assertIn("receipt=", out)
        code, out = run("post_lint.py", "--rules", rules, "--platform", "short",
                        "--text-file", "docs/examples/data/ex3/draft-bad.txt")
        self.assertEqual(code, 1)
        self.assertIn("banned phrase", out)

    def test_panel_holds_on_disagreement(self):
        code, out = run("rubric_panel.py", "docs/examples/data/ex3/panel.json")
        self.assertEqual(code, 1)
        self.assertIn("Accuracy: graders differ by 3", out)

    def test_checksum_bundle(self):
        with tempfile.TemporaryDirectory() as d:
            bundle = os.path.join(d, "bundle")
            os.makedirs(bundle)
            for name in ("bundle-a.txt", "bundle-b.json"):
                shutil.copy(os.path.join(DATA, "ex3", name), bundle)
            code, _ = run("sha_verify.py", "create", bundle, "--out", os.path.join(bundle, "SHA256SUMS"))
            self.assertEqual(code, 0)
            code, out = run("sha_verify.py", "check", os.path.join(bundle, "SHA256SUMS"), "--strict")
            self.assertEqual((code, "RESULT: PASS" in out), (0, True))
            with open(os.path.join(bundle, "bundle-a.txt"), "ab") as f:
                f.write(b"edited")
            code, out = run("sha_verify.py", "check", os.path.join(bundle, "SHA256SUMS"))
            self.assertEqual(code, 1)
            self.assertIn("FAILED   bundle-a.txt", out)


class RepoChecksItself(unittest.TestCase):
    def test_repo_check_is_clean_on_this_repo(self):
        code, out = run("repo_check.py", ".",
                        "--claim", r"(\d+) architecture decision records=docs/adr/[0-9]*.md",
                        "--claim", r"(\d+) `SKILL\.md` files=skills/*/SKILL.md")
        self.assertEqual(code, 0, out)


if __name__ == "__main__":
    unittest.main()
