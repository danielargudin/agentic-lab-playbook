import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
import io

TOOLS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools")
sys.path.insert(0, TOOLS)
import commit_email_check as cec  # noqa: E402

AT = chr(64)  # keeps email-shaped literals out of the tracked tree
GOOD = "1+someone" + AT + "users.noreply.github.com"
BAD = "person" + AT + "mail.invalid"


def git(repo, *args, env=None):
    e = dict(os.environ, GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_SYSTEM=os.devnull)
    e.update(env or {})
    return subprocess.run(["git", "-C", repo, *args], check=True, capture_output=True, text=True, env=e).stdout.strip()


class Repo(unittest.TestCase):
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


class Tests(Repo):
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


class RealPush(Repo):
    """The program as CI starts it, and a real `git push` through the installed hook. The identity is
    set only in the temporary repository, and the remote is a folder next to it."""
    def setUp(self):
        super().setUp()
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.remote, self.path = os.path.join(t.name, "remote.git"), os.path.join(t.name, "path")
        git(self.r, "init", "-q", "--bare", self.remote)
        git(self.r, "config", "user.email", GOOD)
        for d in ("tools", "tests"):
            os.makedirs(os.path.join(self.r, d))
        shutil.copy(os.path.join(TOOLS, "commit_email_check.py"), os.path.join(self.r, "tools"))
        hooks = os.path.join(self.r, ".git", "hooks")
        os.makedirs(hooks, exist_ok=True)
        shutil.copy(os.path.join(TOOLS, "hooks", "pre-push"), hooks)            # as `cp` does, with the file mode
        os.mkdir(self.path)
        self.tree_screen(True)
        self.commit("a")

    def tree_screen(self, ok):
        """Stands in for this repository's tree screen, which the hook runs first."""
        with open(os.path.join(self.r, "tests", "test_public_tree_denylist.py"), "w") as f:
            f.write("import unittest\nclass T(unittest.TestCase):\n    def test(self): self.assertTrue(%s)\n" % ok)

    def push(self, python=True):
        """(exit code, output, was it pushed), with only this Python, or none, for the hook to find."""
        if python:
            with open(os.path.join(self.path, "python3"), "w", newline="\n") as f:
                f.write('#!/bin/sh\nexec "%s" "$@"\n' % sys.executable.replace("\\", "/"))
            os.chmod(os.path.join(self.path, "python3"), 0o755)
        others = [d for d in os.environ["PATH"].split(os.pathsep) if d and not any(
            os.path.lexists(os.path.join(d, n)) for n in ("python", "python3", "python.exe", "python3.exe"))]
        env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1", PATH=os.pathsep.join([self.path] + others))
        p = subprocess.run([shutil.which("git"), "-C", self.r, "push", self.remote, "HEAD:refs/heads/sent"], stdin=subprocess.DEVNULL,
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env=env)
        sent = subprocess.run(["git", "-C", self.remote, "rev-parse", "-q", "--verify", "refs/heads/sent"],
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0
        self.assertNotIn(BAD, p.stdout)
        return p.returncode, p.stdout, sent

    def program(self):
        p = subprocess.run([sys.executable, "-B", os.path.join(TOOLS, "commit_email_check.py"), self.r], stdout=subprocess.PIPE,
                           stderr=subprocess.STDOUT, text=True)
        self.assertNotIn(BAD, p.stdout)
        return p.returncode

    def test_the_program_exits_0_for_an_allowed_and_1_for_another_address(self):
        self.assertEqual(self.program(), 0)
        self.commit("b", author=BAD)
        self.assertEqual(self.program(), 1)

    def test_the_hook_lets_an_allowed_address_through(self):
        rc, out, sent = self.push()
        self.assertEqual((rc, sent), (0, True), out)
        self.assertIn("commit emails ok", out)                                  # the hook ran, not only git

    def test_the_hook_stops_another_address_before_anything_is_sent(self):
        for name, who in (("b", {"author": BAD}), ("c", {"committer": BAD})):
            self.commit(name, **who)
            rc, out, sent = self.push()
            self.assertEqual((rc, sent), (1, False), out)
            git(self.r, "update-ref", "HEAD", "HEAD^")

    def test_the_hook_stops_the_push_if_the_tree_screen_fails(self):
        self.tree_screen(False)
        rc, out, sent = self.push()
        self.assertIn("tree screen failed", out)
        self.assertEqual((rc, sent), (1, False), out)

    def test_the_hook_stops_the_push_if_it_finds_no_python(self):
        self.commit("b", author=BAD)
        rc, out, sent = self.push(python=False)
        self.assertIn("python not found", out)
        self.assertEqual((rc, sent), (1, False), "pushed without a check: " + out)


if __name__ == "__main__":
    unittest.main()
