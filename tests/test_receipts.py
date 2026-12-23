"""Runs the receipts in docs/receipts/receipts.json again and compares exit code and full output.

The examples in docs/examples use made-up data. The receipts use real files: this repository, a real defect
of it, and published measurements. The two pages next to them may not list more than there is.
"""
import glob
import hashlib
import json
import os
import re
import shlex
import subprocess
import sys
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
HERE = os.path.join(ROOT, "docs", "receipts")
NONE = "not exercised here"


def read(*parts):
    with open(os.path.join(ROOT, *parts), encoding="utf-8") as f:
        return f.read()


def rows(page):
    """Table rows of a page as lists of cells, without header and ruler."""
    lines = [x for x in read("docs", "receipts", page).splitlines() if x.startswith("| ")]
    return [[c.strip() for c in x.strip("|").split(" | ")] for x in lines[1:]]


def rerun(receipt):
    """None if the command prints what the receipt says, else the difference."""
    p = subprocess.run([sys.executable, "-B"] + shlex.split(receipt["command"])[1:], cwd=ROOT, stdout=subprocess.PIPE,
                       stderr=subprocess.STDOUT, text=True, encoding="utf-8")
    got = (p.returncode, p.stdout.replace("\\", "/").splitlines())
    want = (receipt["exit"], receipt["output"])
    return None if got == want else "%s: receipt %r, now %r" % (receipt["command"], want, got)


def has_commit(sha):
    return subprocess.run(["git", "-C", ROOT, "cat-file", "-e", sha + "^{commit}"], stdout=subprocess.DEVNULL,
                          stderr=subprocess.DEVNULL).returncode == 0


class Receipts(unittest.TestCase):
    def setUp(self):
        self.receipts = json.loads(read("docs", "receipts", "receipts.json"))

    def test_every_receipt_prints_the_same_again(self):
        self.assertTrue(self.receipts)
        for r in self.receipts:
            with self.subTest(r["command"]):
                if "needs_commit" in r and not has_commit(r["needs_commit"]):
                    self.assertFalse(os.environ.get("CI"), "CI has the full history, so this receipt must run there")
                    continue                                    # a zip download or shallow clone has no history
                self.assertIsNone(rerun(r))

    def test_a_changed_receipt_is_noticed(self):
        r = next(x for x in self.receipts if "needs_commit" not in x)
        self.assertIsNotNone(rerun(dict(r, exit=1 - r["exit"])))
        self.assertIsNotNone(rerun(dict(r, output=r["output"][:-1])))
        self.assertIsNotNone(rerun(dict(r, output=[x.replace("OK", "ok") for x in r["output"]] + ["more"])))

    def test_the_page_lists_every_tool_and_no_receipt_that_is_missing(self):
        have = {}
        for r in self.receipts:
            have.setdefault(shlex.split(r["command"])[1].split("/")[-1], []).append("`%s`" % r["command"])
        page = {}
        for tool, command, *_ in rows("README.md"):
            page.setdefault(tool.strip("`"), []).append(command)
        for tool in (os.path.basename(p) for p in glob.glob(os.path.join(ROOT, "tools", "*.py"))):
            have.setdefault(tool, ["no receipt yet"])
        self.assertEqual(page, have)


class Skills(unittest.TestCase):
    def test_every_skill_has_a_work_receipt_or_says_that_it_has_none(self):
        """A receipt names the hash of the SKILL.md that was read: when the skill changes, the receipt no
        longer counts and the row has to change."""
        table = rows("SKILLS.md")
        names = sorted(os.path.basename(os.path.dirname(p)) for p in glob.glob(os.path.join(ROOT, "skills", "*", "SKILL.md")))
        self.assertEqual([r[0].strip("`") for r in table], names)
        for name, receipt, sha in ([r[0].strip("`")] + r[1:3] for r in table):
            if receipt == NONE:
                self.assertEqual(sha, "-", name)
                continue
            path = re.fullmatch(r"\[[^\]]+\]\(([^)]+)\)", receipt).group(1)
            self.assertIn("skills/%s/SKILL.md" % name, read("docs", "receipts", path))
            now = hashlib.sha256(read("skills", name, "SKILL.md").encode("utf-8")).hexdigest()
            self.assertEqual(sha.strip("`"), now[:16], "%s changed after its receipt" % name)


if __name__ == "__main__":
    unittest.main()
