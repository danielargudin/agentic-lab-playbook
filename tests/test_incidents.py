"""Checks docs/INCIDENTS.md: for each row the fix commit is in the history, and today's test fails with the old file.

    python tests/test_incidents.py            # every row; prints PROVEN, SKIPPED or NOT PROVEN

Exit codes: 0 every row proven, 1 a row is not, 2 no git history here, so nothing could be checked.

For one row it copies the tracked files to a temporary folder and runs the named test there (it has to pass), then puts
back the file as it was just before the fix commit, with its old file mode, and runs the test again. It has to fail with
an AssertionError that holds the text in the last column (" ... " separates parts that all have to be there). Any other error, or a test that did not run, is not proof.
"""
import glob
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
PAGE = os.path.join(ROOT, "docs", "INCIDENTS.md")
KEYS = ("id", "what", "commit", "file", "test", "says")      # "what" starts with the day of the fix commit
LINUX_ONLY = {"hook-not-executable"}        # git for Windows runs a hook whatever its file mode
ONLY = {"hook-not-executable": "mode", "hook-without-python": "text"}   # one commit fixed both; on Linux the first hides the second
TRIES = {"same-intent-twice": 5}            # a race between processes: seen once in five runs is enough


def rows():
    with open(PAGE, encoding="utf-8") as f:
        found = [[c.strip() for c in x.strip().strip("|").split(" | ")] for x in f if x.startswith("| `")]
    return [dict(zip(KEYS, (c.strip("`") for c in cells))) for cells in found if len(cells) == len(KEYS)]


def git(*args):
    p = subprocess.run(["git", "-C", ROOT] + list(args), stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    return p.returncode, p.stdout


def run(folder, test):
    """(result, message): result is "passed", "failed" (an assertion) or "did not run"."""
    here = [os.path.join(folder, "tests")] + glob.glob(os.path.join(folder, "features", "*"))
    p = subprocess.run([sys.executable, "-B", "-m", "unittest", test], cwd=folder, stdout=subprocess.PIPE, timeout=300,
                       stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, encoding="utf-8", errors="replace",
                       env=dict(os.environ, PYTHONPATH=os.pathsep.join(here), NO_COLOR="1"))
    if not re.search(r"(?m)^Ran 1 test in ", p.stdout) or "skipped=" in p.stdout:
        return "did not run", p.stdout[-300:]
    said = re.findall(r"(?m)^AssertionError: (.*)", p.stdout)
    if p.returncode == 0:
        return "passed", ""
    if said and re.search(r"(?m)^FAIL: ", p.stdout) and not re.search(r"(?m)^ERROR: ", p.stdout):
        return "failed", said[-1]
    return "did not run", p.stdout[-300:]


def problem(row):
    """None if the row is proven, else the reason why not."""
    commit, name = row["commit"], row["file"]
    if not row["says"].strip():
        return "no expected message"
    if git("merge-base", "--is-ancestor", commit, "HEAD")[0]:
        return "commit %s is not in the history of HEAD" % commit
    if not row["what"].startswith("Fixed %s. " % git("log", "-1", "--format=%cs", commit)[1].decode().strip()):
        return "the row does not start with the day of commit %s" % commit
    if git("diff", "--quiet", commit + "^", commit, "--", name)[0] != 1:
        return "commit %s did not change %s" % (commit, name)
    code, old = git("show", "%s^:%s" % (commit, name))
    if code:
        return "%s did not exist before %s" % (name, commit)
    mode = git("ls-tree", commit + "^", "--", name)[1].split()[0]
    with tempfile.TemporaryDirectory() as folder:
        for path in git("ls-files", "-z")[1].decode("utf-8").split("\0"):
            if path and os.path.isfile(os.path.join(ROOT, path)):
                os.makedirs(os.path.dirname(os.path.join(folder, path)), exist_ok=True)
                shutil.copy(os.path.join(ROOT, path), os.path.join(folder, path))
        result, said = run(folder, row["test"])
        if result != "passed":
            return "with today's file the test %s: %s" % (result, said)
        if ONLY.get(row["id"]) != "mode":
            with open(os.path.join(folder, name), "wb") as f:       # keeps the file mode
                f.write(old)
        if ONLY.get(row["id"]) != "text":
            os.chmod(os.path.join(folder, name), int(mode[-3:].decode(), 8))
        for _ in range(TRIES.get(row["id"], 1)):
            result, said = run(folder, row["test"])
            if result != "passed":
                break
    if result != "failed":
        return "with the old file the test %s: %s" % (result, said)
    return None if all(part in said for part in row["says"].split(" ... ")) else "the test failed for another reason: " + said


def main():
    if no_history(ci_has_it=False):
        print("COULD NOT CHECK: no git history here. This is a download, a shallow clone, or a copy that lies in a folder\n"
              "of another repository. Clone the repository and run this again:\n"
              "    git clone https://github.com/danielargudin/agentic-lab-playbook.git")
        return 2
    bad, listed = 0, rows()
    for row in listed:
        if row["id"] in LINUX_ONLY and os.name == "nt":
            print("SKIPPED     %s (only on Linux)" % row["id"])
            continue
        why = problem(row)
        bad += why is not None
        print("%-11s %s%s" % ("NOT PROVEN" if why else "PROVEN", row["id"], ": " + why if why else ""), flush=True)
    return 1 if bad or not listed else 0


def no_history(ci_has_it=True):
    """True for a zip download, a shallow clone, and a copy in a folder of another repository: there git
    looks upwards and answers for that repository, whose history is not ours."""
    code, top = git("rev-parse", "--show-toplevel")
    top = top.decode("utf-8", "replace").strip()
    ours = code == 0 and os.path.isdir(top) and os.path.samefile(top, ROOT)
    if ours and git("cat-file", "-e", "HEAD~1")[0] == 0:
        return False
    if ci_has_it and os.environ.get("CI"):
        raise AssertionError("CI has the full history, so this check must run there")
    return True


class Incidents(unittest.TestCase):
    def setUp(self):
        if no_history():
            self.skipTest("no git history here")

    def test_every_row_is_in_the_history_and_its_test_fails_with_the_old_file(self):
        self.assertGreater(len(rows()), 3)
        for row in rows():
            with self.subTest(row["id"]):
                if not (row["id"] in LINUX_ONLY and os.name == "nt"):
                    self.assertIsNone(problem(row))

    def test_every_table_row_is_read(self):
        """A row with a missing cell must not drop out unseen."""
        with open(PAGE, encoding="utf-8") as f:
            self.assertEqual(sum(x.startswith("|") for x in f) - 2, len(rows()))

    def test_a_wrong_row_is_not_proven(self):
        good = next(r for r in rows() if r["id"] == "cut-off-lock-line")
        for change, why in (({"says": "no such text"}, "another reason"), ({"says": " "}, "no expected message"),
                            ({"test": good["test"] + "_gone"}, "did not run"),
                            ({"test": "test_lane_lock.LaneLockTests.test_free_then_active_then_released"}, "old file the test passed"),
                            ({"commit": "0" * 40}, "not in the history"), ({"what": "Fixed 2026-01-01. x"}, "the day of commit"), ({"file": "SECURITY.md"}, "did not change")):
            with self.subTest(why):
                self.assertIn(why, str(problem(dict(good, **change))))


if __name__ == "__main__":
    sys.exit(main())
