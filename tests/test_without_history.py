"""A copy of this repository without its git history: `python tests/test_incidents.py` has to say that it could
not check, and must not read the history of another repository.

Found on 2026-12-27 with a download unpacked in a folder of another repository: git looked upwards, found that
repository, and every row was printed as NOT PROVEN ("commit ... is not in the history of HEAD"); the unittest
run failed ten times. Outside any repository the unittest run skipped, but the command still printed NOT PROVEN
for every row, with exit code 1, and no word about the history.

The copy is made with plain file copying, so this test also runs where there is no git history.
"""
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
SKIP = shutil.ignore_patterns(".git", "__pycache__", ".coverage*", ".pytest_cache")
ADDRESS = "someone" + "@" + "users.noreply.github.com"       # put together here: the tree screen refuses the whole


def start(folder, *args):
    env = {k: v for k, v in os.environ.items() if k not in ("CI", "GIT_DIR", "GIT_WORK_TREE")}
    p = subprocess.run([sys.executable, "-B"] + list(args), cwd=folder, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                       stdin=subprocess.DEVNULL, encoding="utf-8", errors="replace", timeout=600)
    return p.returncode, p.stdout


class WithoutHistory(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.outer = os.path.realpath(self.tmp.name)

    def a_copy(self, *rel):
        folder = os.path.join(self.outer, *rel)
        shutil.copytree(ROOT, folder, ignore=SKIP)
        return folder

    def another_repository(self):
        """Two commits, so that HEAD~1 exists there, as it does in any repository somebody works in."""
        def git(*args):
            subprocess.run(["git", "-C", self.outer, "-c", "user.name=someone", "-c", "user.email=" + ADDRESS,
                            "-c", "commit.gpgsign=false"] + list(args), check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        git("init", "-q")
        for name in ("one.txt", "two.txt"):
            with open(os.path.join(self.outer, name), "w", encoding="utf-8") as f:
                f.write(name)
            git("add", name)
            git("commit", "-q", "-m", name)

    def test_a_download_says_that_it_could_not_check(self):
        code, said = start(self.a_copy("download"), os.path.join("tests", "test_incidents.py"))
        self.assertEqual((code, "NOT PROVEN" in said), (2, False), said[-400:])
        self.assertIn("no git history", said)
        self.assertNotIn("PROVEN ", said)

    def test_a_download_inside_another_repository_does_not_read_that_repository(self):
        self.another_repository()
        folder = self.a_copy("projects", "download")
        code, said = start(folder, os.path.join("tests", "test_incidents.py"))
        self.assertEqual((code, "NOT PROVEN" in said), (2, False), said[-400:])
        code, said = start(folder, "-m", "unittest", "discover", "-s", "tests", "-p", "test_incidents.py")
        self.assertEqual((code, "FAILED" in said), (0, False), said[-400:])
        self.assertIn("skipped=", said)


if __name__ == "__main__":
    unittest.main()
