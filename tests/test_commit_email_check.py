import os
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
import io

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools"))
import commit_email_check as cec  # noqa: E402

AT = chr(64)  # keeps email-shaped literals out of the tracked tree
GOOD = "1+someone" + AT + "users.noreply.github.com"
BAD = "person" + AT + "mail.invalid"


def git(repo, *args, env=None):
    e = dict(os.environ, GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_SYSTEM=os.devnull)
    e.update(env or {})
    return subprocess.run(["git", "-C", repo, *args], check=True, capture_output=True, text=True, env=e).stdout.strip()


class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.r = self.tmp.name
        git(self.r, "init", "-q", "-b", "main")

    def commit(self, name, author=GOOD, committer=GOOD):
        with open(os.path.join(self.r, name), "w") as f:
            f.write(name)
        git(self.r, "add", name)
        env = {"GIT_AUTHOR_NAME": "A", "GIT_AUTHOR_EMAIL": author, "GIT_COMMITTER_NAME": "A", "GIT_COMMITTER_EMAIL": committer}
        git(self.r, "commit", "-q", "-m", name, env=env)
        return git(self.r, "rev-parse", "HEAD")

    def test_clean(self):
        self.commit("a")
        self.assertEqual(cec.scan(self.r), [])

    def test_bad_author_and_committer_reported_without_email(self):
        sha = self.commit("a", author=BAD, committer=BAD)
        self.assertEqual(cec.scan(self.r), [(sha[:7], "author"), (sha[:7], "committer")])

    def test_allow_file_exact_address(self):
        self.commit("a", author=BAD)
        self.assertEqual(cec.scan(self.r, extra={BAD}), [])
        self.assertEqual(cec.load_allow(os.path.join(self.r, "missing")), set())

    def test_noreply_lookalike_rejected(self):
        self.assertFalse(cec.allowed("x" + AT + "users.noreply.github.com.evil.invalid", set()))
        self.assertFalse(cec.allowed("x" + AT + "evil.invalid", set()))
        self.assertTrue(cec.allowed("12+X" + AT + "Users.Noreply.GitHub.com", set()))

    def test_this_repository_accepts_github_web_merges_but_no_lookalike(self):
        """A merge made on github.com has GitHub's own address as committer. Pull request checks do not
        see that commit, so a missing entry only shows on main, after the merge."""
        root = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
        extra = cec.load_allow(os.path.join(root, ".commit-email-allow"))
        github = "noreply" + AT + "github.com"
        self.commit("a", committer=github)
        self.assertEqual(cec.scan(self.r, extra=extra), [])
        for bad in (github + ".example.org", "x" + github, "noreply" + AT + "x.github.com", "someone" + AT + "github.com", BAD):
            self.assertFalse(cec.allowed(bad, extra), bad)

    def test_tagger(self):
        self.commit("a")
        git(self.r, "tag", "-a", "v1", "-m", "t", env={"GIT_COMMITTER_NAME": "A", "GIT_COMMITTER_EMAIL": BAD})
        self.assertEqual(cec.scan(self.r), [("v1", "tagger")])

    def test_history_beyond_head_branches_scanned(self):
        self.commit("a")
        git(self.r, "checkout", "-q", "-b", "side")
        self.commit("b", committer=BAD)
        git(self.r, "checkout", "-q", "main")
        self.assertEqual([r for _, r in cec.scan(self.r)], ["committer"])

    def test_commit_on_no_local_branch_is_scanned(self):
        """CI checks out a pull request as a detached HEAD, without a local branch."""
        self.commit("a")
        git(self.r, "checkout", "-q", "--detach")
        sha = self.commit("b", author=BAD)
        self.assertEqual(cec.scan(self.r), [(sha[:7], "author")])

    def test_pre_push_revs(self):
        z = "0" * 40
        self.assertEqual(cec.pre_push_revs(["refs/heads/m abc refs/heads/m " + z]), ["abc"])
        self.assertEqual(cec.pre_push_revs(["refs/heads/m abc refs/heads/m def"]), ["abc", "^def"])
        self.assertEqual(cec.pre_push_revs(["(delete) " + z + " refs/heads/m def"]), [])

    def test_main_exit_codes(self):
        self.commit("a")
        with redirect_stdout(io.StringIO()) as out:
            self.assertEqual(cec.main([self.r]), 0)
            self.commit("b", author=BAD)
            self.assertEqual(cec.main([self.r]), 1)
            self.assertNotIn(BAD, out.getvalue())
        self.assertEqual(cec.main([os.path.join(self.r, "nope")]), 2)


if __name__ == "__main__":
    unittest.main()
