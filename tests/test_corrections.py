"""Checks docs/CORRECTIONS.md: the rows are complete, their commits exist, and the corrected words stay gone.

    python tests/test_corrections.py

A correction that nothing holds comes undone: CONTRIBUTING.md was corrected on 2026-12-14 and the same wrong
command stayed in the pull request template until 2026-12-27. So each row from that day on names words that
may stand in no page but the corrections page and the changelog, or a file that has to stay away.
"""
import os
import re
import subprocess
import sys
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
PAGE = os.path.join(ROOT, "docs", "CORRECTIONS.md")
KEYS = ("id", "said", "true", "since", "corrected", "kept")
# id: the old words, as they stood. Lower case; the search ignores case and joins lines.
GONE_WORDS = {
    "verify-in-30-seconds": "verify in 30 seconds",
    "runs-in-1-minute": "check that it runs (1 minute)",
    "every-rule-an-incident": "every rule is tied to a dated incident",
    "pytest-in-template": "tests pass: `python -m pytest",
    "pytest-in-guides-faq": "how do i run the tests?** `python -m pytest",
    "each-rule-points-at-an-adr": "each pointing at the adr",
}
GONE_FILES = {"self-grade": "SCORECARD.md", "picture-with-numbers": os.path.join("assets", "hero.png")}
MAY_QUOTE = {os.path.join("docs", "CORRECTIONS.md"), "CHANGELOG.md", os.path.join("tests", "test_corrections.py")}
PAGES = (".md", ".txt", ".yml", ".cff")


def rows():
    with open(PAGE, encoding="utf-8") as f:
        found = [[c.strip() for c in x.strip().strip("|").split(" | ")] for x in f if x.startswith("| `")]
    return [dict(zip(KEYS, cells)) for cells in found if len(cells) == len(KEYS)]


def git(*args, out=False):
    p = subprocess.run(["git", "-C", ROOT] + list(args), stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    return p.stdout.decode("utf-8", "replace").strip() if out else p.returncode


def pages():
    for base, dirs, files in os.walk(ROOT):
        dirs[:] = [d for d in dirs if d not in (".git", "__pycache__")]
        for name in files:
            rel = os.path.relpath(os.path.join(base, name), ROOT)
            if name.endswith(PAGES) and rel not in MAY_QUOTE:
                with open(os.path.join(base, name), encoding="utf-8", errors="replace") as f:
                    yield rel, " ".join(f.read().lower().split())


def problems(listed=None, texts=None):
    """Every reason why the page does not hold; an empty list if it does."""
    listed = rows() if listed is None else listed
    bad = []
    if not listed:
        return ["no rows read"]
    ids = [r["id"].strip("`") for r in listed]
    for r, name in zip(listed, ids):
        if not all(r.values()):
            bad.append("%s: an empty cell" % name)
        if not re.search(r"\d{4}-\d{2}-\d{2}", r["corrected"]):
            bad.append("%s: no date of correction" % name)
        if "2026-12-27" <= (re.search(r"\d{4}-\d{2}-\d{2}", r["corrected"]) or [""])[0] and name not in GONE_WORDS and name not in GONE_FILES:
            bad.append("%s: nothing in this test keeps it corrected" % name)
    bad += ["%s is in the test and not on the page" % n for n in list(GONE_WORDS) + list(GONE_FILES) if n not in ids]
    texts = list(pages()) if texts is None else texts
    for name, words in GONE_WORDS.items():
        bad += ["%s: the old words are back in %s" % (name, rel) for rel, text in texts if words in text]
    bad += ["%s: %s is back" % (name, rel) for name, rel in GONE_FILES.items() if os.path.exists(os.path.join(ROOT, rel))]
    return bad


def missing_commits():
    with open(PAGE, encoding="utf-8") as f:
        named = sorted(set(re.findall(r"`([0-9a-f]{7,40})`", f.read())))
    return [c for c in named if git("merge-base", "--is-ancestor", c, "HEAD")], named


def no_history(ci_has_it=True):
    """True for a zip download, a shallow clone, and a copy in a folder of another repository: there git
    looks upwards and answers for that repository, whose history is not ours."""
    top = git("rev-parse", "--show-toplevel", out=True)
    ours = bool(top) and os.path.isdir(top) and os.path.samefile(top, ROOT)
    if ours and git("cat-file", "-e", "HEAD~1") == 0:
        return False
    if ci_has_it and os.environ.get("CI"):
        raise AssertionError("CI has the full history, so this check must run there")
    return True


class Corrections(unittest.TestCase):
    def test_the_page_holds(self):
        self.assertEqual(problems(), [])

    def test_every_table_row_is_read(self):
        """A row with a missing cell must not drop out unseen."""
        with open(PAGE, encoding="utf-8") as f:
            self.assertEqual(sum(x.startswith("|") for x in f) - 2, len(rows()))
        self.assertGreater(len(rows()), 5)

    def test_every_commit_named_is_in_the_history(self):
        if no_history():
            self.skipTest("no git history here")
        missing, named = missing_commits()
        self.assertGreater(len(named), 5)
        self.assertEqual(missing, [])

    def test_a_wrong_page_is_seen(self):
        good = rows()
        back = [("README.md", "## verify in 30 seconds")]
        for change, why in ((dict(good[0], true=""), "an empty cell"), (dict(good[0], corrected="soon"), "no date of correction"),
                            (dict(good[0], id="`new-row`", corrected="2026-12-28"), "nothing in this test keeps it corrected")):
            with self.subTest(why):
                self.assertTrue(any(why in p for p in problems([change] + good[1:], [])), why)
        self.assertIn("verify-in-30-seconds: the old words are back in README.md", problems(good, back))
        self.assertIn("self-grade is in the test and not on the page", problems([r for r in good if "self-grade" not in r["id"]], []))
        self.assertEqual(problems([], []), ["no rows read"])


def main():
    bad = problems()
    looked_up = not no_history(ci_has_it=False)
    if looked_up:
        bad += ["commit %s is not in the history of HEAD" % c for c in missing_commits()[0]]
    for line in bad:
        print("NOT HELD    " + line)
    print("RESULT: %s (%d rows%s)" % ("FAIL" if bad else "PASS", len(rows()),
                                      "" if looked_up else "; no git history here, so the commits were NOT looked up"))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
