import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
import io

TOOLS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools")
sys.path.insert(0, TOOLS)
import commit_email_check as cec  # noqa: E402

AT = chr(64)  # keeps email-shaped literals out of the tracked tree
GOOD = "1+someone" + AT + "users.noreply.github.com"
BAD = "person" + AT + "mail.invalid"
THIS_PYTHON = 'exec "%s" "$@"' % sys.executable.replace("\\", "/")
STORE_HINT = 'echo "Python was not found; run without arguments to install it"; exit 49'   # like the Windows placeholder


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

    def program(self, *args):
        """(exit code, True if it said that the addresses are ok)."""
        out = io.StringIO()
        with redirect_stdout(out), redirect_stderr(out):
            code = cec.main(list(args))
        return code, "emails ok" in out.getvalue()

    def test_a_folder_inside_another_repository_is_not_checked(self):
        """git looks upwards: it answered for the repository around the folder, and the check said ok."""
        self.commit("a")
        inside = os.path.join(self.r, "projects", "download")
        os.makedirs(inside)
        self.assertEqual(self.program(inside), (2, False))
        self.assertEqual(self.program(self.r), (0, True))
        self.assertEqual(self.program(os.path.join(inside, "..", "..")), (0, True))      # the same folder, spelled another way

    def test_a_worktree_and_a_bare_repository_are_checked(self):
        self.commit("a")
        tree, bare = os.path.join(self.r, "tree"), os.path.join(self.r, "bare.git")
        git(self.r, "worktree", "add", "-q", tree, "-b", "other")
        git(self.r, "clone", "-q", "--bare", self.r, bare)
        self.assertEqual([self.program(tree), self.program(bare)], [(0, True)] * 2)
        os.makedirs(os.path.join(bare, "inside"))
        self.assertEqual(self.program(os.path.join(bare, "inside")), (2, False))

    def test_a_range_without_a_commit_is_not_a_pass(self):
        self.commit("a")
        self.assertEqual(self.program(self.r, "--rev", "HEAD..HEAD"), (2, False))
        self.commit("b")
        self.assertEqual(self.program(self.r, "--rev", "HEAD~1..HEAD"), (0, True))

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
        said = io.StringIO()                 # the message goes to stderr; a passing run must not show it
        with redirect_stderr(said):
            self.assertEqual(cec.main([os.path.join(self.r, "nope")]), 2)
        self.assertIn("commit_email_check:", said.getvalue())


class PushRepo(Repo):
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

    def put(self, name, script):
        with open(os.path.join(self.path, name), "w", newline="\n") as f:
            f.write("#!/bin/sh\n" + script + "\n")
        os.chmod(os.path.join(self.path, name), 0o755)

    def push(self, python=True, to="HEAD:refs/heads/sent", repo=None):
        """(exit code, output, was it pushed), with only this Python, or what put() left, for the hook to find."""
        if python:
            self.put("python3", THIS_PYTHON)
        others = [d for d in os.environ["PATH"].split(os.pathsep) if d and not any(
            os.path.lexists(os.path.join(d, n)) for n in ("python", "python3", "python.exe", "python3.exe"))]
        env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1", PATH=os.pathsep.join([self.path] + others))
        p = subprocess.run([shutil.which("git"), "-C", repo or self.r, "push", self.remote, to], stdin=subprocess.DEVNULL,
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env=env)
        sent = subprocess.run(["git", "-C", self.remote, "rev-parse", "-q", "--verify", "refs/heads/sent"],
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0
        self.assertNotIn(BAD, p.stdout)
        return p.returncode, p.stdout, sent


class RealPush(PushRepo):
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

    def test_a_python3_that_only_prints_a_hint_is_passed_over(self):
        self.put("python3", STORE_HINT)
        self.put("python", THIS_PYTHON)
        rc, out, sent = self.push(python=False)
        self.assertIn("commit emails ok", out)
        self.assertEqual((rc, sent), (0, True), out)

    def test_behind_such_a_python3_another_address_is_still_stopped(self):
        self.commit("b", author=BAD)
        self.put("python3", STORE_HINT)
        for python, why in ((THIS_PYTHON, "is not a GitHub noreply address"), (STORE_HINT, "python not found")):
            self.put("python", python)
            rc, out, sent = self.push(python=False)
            self.assertIn(why, out)
            self.assertEqual((rc, sent), (1, False), out)

    def test_a_hint_that_reports_success_is_not_taken_for_python(self):
        self.commit("b", author=BAD)
        quiet = STORE_HINT.replace("exit 49", "exit 0")
        for python3, python, why in ((quiet, None, "python not found"), (STORE_HINT, quiet, "python not found"),
                                     (quiet, THIS_PYTHON, "is not a GitHub noreply address")):
            with self.subTest(python3=python3, python=python):
                self.put("python3", python3)
                if python:
                    self.put("python", python)
                rc, out, sent = self.push(python=False)
                self.assertEqual((rc, sent), (1, False), "pushed without a check: " + out)
                self.assertIn(why, out)

    def test_the_message_names_what_to_redo(self):
        """A tag is made again; rewriting commits would not change it."""
        def said():
            with redirect_stdout(io.StringIO()) as out:
                self.assertEqual(cec.main([self.r]), 1)
            text = out.getvalue()
            self.assertNotIn(BAD, text)
            return "rewrite those commits" in text, "make those tags again" in text

        git(self.r, "tag", "-a", "bad", "-m", "x", env={"GIT_COMMITTER_NAME": "A", "GIT_COMMITTER_EMAIL": BAD})
        self.assertEqual(said(), (False, True), "tag only")
        self.commit("b", author=BAD)
        self.assertEqual(said(), (True, True), "tag and commit")
        git(self.r, "tag", "-d", "bad")
        self.assertEqual(said(), (True, False), "commit only")

    def test_the_hook_checks_the_tagger_of_a_pushed_tag(self):
        for name, who in (("good", GOOD), ("bad", BAD)):
            git(self.r, "tag", "-a", name, "-m", "x", env={"GIT_COMMITTER_NAME": "A", "GIT_COMMITTER_EMAIL": who})
            rc, out, _ = self.push(to="refs/tags/" + name)
            self.assertEqual(rc, int(who == BAD), out)
        self.assertIn("tagger email is not a GitHub noreply address", out)
        self.assertEqual(git(self.remote, "tag").split(), ["good"])

    def somebody_else_pushes(self):
        """A commit on the remote branch that this repository does not have."""
        self.assertEqual(self.push()[0], 0)
        who = {"GIT_AUTHOR_NAME": "A", "GIT_AUTHOR_EMAIL": GOOD, "GIT_COMMITTER_NAME": "A", "GIT_COMMITTER_EMAIL": GOOD}
        theirs = git(self.remote, "commit-tree", "-p", "sent", "-m", "theirs", "sent^{tree}", env=who)
        git(self.remote, "update-ref", "refs/heads/sent", theirs)
        return theirs

    def test_if_somebody_else_pushed_first_git_says_so(self):
        theirs = self.somebody_else_pushes()
        self.commit("b")
        rc, out, _ = self.push()
        self.assertIn("commit emails ok", out)
        self.assertIn("fetch first", out)
        self.assertEqual((rc, git(self.remote, "rev-parse", "sent")), (1, theirs), out)

    def test_if_somebody_else_pushed_first_the_whole_history_is_checked(self):
        """Also with a forced push, which would go through."""
        theirs = self.somebody_else_pushes()
        self.commit("b", author=BAD)
        self.commit("c")
        for to in ("HEAD:refs/heads/sent", "+HEAD:refs/heads/sent"):
            rc, out, _ = self.push(to=to)
            self.assertIn("is not a GitHub noreply address", out)
            self.assertEqual((rc, git(self.remote, "rev-parse", "sent")), (1, theirs), out)


class PushFromAWorktree(PushRepo):
    """The real tree screen on a copy of this repository, pushed from a second git worktree. There `.git`
    is a file that holds a local path, and files that git ignores exist only in the first folder."""
    def setUp(self):
        super().setUp()
        self.first = os.path.join(self.path, "first")
        shutil.copytree(os.path.join(TOOLS, ".."), self.first, ignore=shutil.ignore_patterns(".git", "__pycache__", "untracked_*"))
        env = {"GIT_CONFIG_COUNT": "1", "GIT_CONFIG_KEY_0": "core.autocrlf", "GIT_CONFIG_VALUE_0": "false"}
        git(self.first, "init", "-q", "-b", "main")
        git(self.first, "config", "user.email", GOOD)
        git(self.first, "config", "user.name", "A")
        git(self.first, "add", "-A", env=env)
        git(self.first, "commit", "-q", "-m", "all", env=env)
        shutil.copy(os.path.join(TOOLS, "hooks", "pre-push"), os.path.join(self.first, ".git", "hooks"))
        self.second = os.path.join(self.path, "second")
        git(self.first, "worktree", "add", "-q", "-b", "side", self.second, env=env)

    def change(self, text, message):
        with open(os.path.join(self.second, "README.md"), "a", encoding="utf-8") as f:
            f.write(text + "\n")
        git(self.second, "commit", "-q", "-a", "-m", message)
        return self.push(repo=self.second)

    def test_a_clean_worktree_can_be_pushed(self):
        rc, out, sent = self.change("one more line", "x")
        self.assertIn("commit emails ok", out)
        self.assertEqual((rc, sent), (0, True), out)

    def test_a_leak_in_a_file_is_stopped(self):
        rc, out, sent = self.change("see 192." + "168.0.9", "x")
        self.assertIn("README.md", out)
        self.assertIn("[private-ipv4]", out)
        self.assertEqual((rc, sent), (1, False), out)

    def test_a_leak_in_a_commit_message_is_stopped(self):
        rc, out, sent = self.change("x", "see 192." + "168.0.9")
        self.assertIn("git-log:", out)
        self.assertEqual((rc, sent), (1, False), out)

    def test_the_extra_rules_of_the_first_folder_hold_in_a_worktree_too(self):
        with open(os.path.join(self.first, "tests", "fixtures", "untracked_denylist_extra.json"), "w") as f:
            json.dump({"rules": [{"id": "x", "pattern": "zz" + "top"}], "name_sha256": []}, f)
        rc, out, sent = self.change("the zz" + "top file", "x")
        self.assertIn("[extra-1]", out)
        self.assertEqual((rc, sent), (1, False), out)

    def test_the_extra_rules_hold_in_every_worktree_of_a_bare_repository(self):
        """A bare repository has no first folder: the rules lie in one worktree and count in the others."""
        bare, one, two = (os.path.join(self.path, n) for n in ("bare.git", "one", "two"))
        env = {"GIT_CONFIG_COUNT": "1", "GIT_CONFIG_KEY_0": "core.autocrlf", "GIT_CONFIG_VALUE_0": "false"}
        git(self.first, "clone", "-q", "--bare", self.first, bare, env=env)
        git(bare, "config", "user.email", GOOD)
        git(bare, "config", "user.name", "A")
        for tree in (one, two):
            git(bare, "worktree", "add", "-q", "-b", os.path.basename(tree), tree, "main", env=env)
        shutil.copy(os.path.join(TOOLS, "hooks", "pre-push"), os.path.join(bare, "hooks"))
        with open(os.path.join(one, "tests", "fixtures", "untracked_denylist_extra.json"), "w") as f:
            json.dump({"rules": [{"id": "x", "pattern": "zz" + "top"}], "name_sha256": []}, f)
        for tree in (one, two):
            with self.subTest(worktree=os.path.basename(tree)):
                with open(os.path.join(tree, "README.md"), "a", encoding="utf-8") as f:
                    f.write("the zz" + "top file\n")
                git(tree, "commit", "-q", "-a", "-m", "x")
                rc, out, sent = self.push(repo=tree)
                self.assertEqual((rc, sent), (1, False), out)
                self.assertIn("[extra-1]", out)

    def test_a_leak_in_the_text_or_name_of_a_tag_is_stopped(self):
        """A tag that is pushed publishes its name and its message."""
        for name, message in (("v9", "see 192." + "168.0.9"), ("host-192." + "168.0.9", "x")):
            with self.subTest(tag=name):
                git(self.second, "tag", "-a", "-m", message, name)
                rc, out, _ = self.push(repo=self.second, to="refs/tags/" + name)
                sent = subprocess.run(["git", "-C", self.remote, "rev-parse", "-q", "--verify", "refs/tags/" + name],
                                      stdout=subprocess.DEVNULL).returncode == 0
                git(self.second, "tag", "-d", name)
                self.assertEqual((rc, sent), (1, False), out)
                self.assertIn("git-tag", out)

    def test_another_address_is_stopped(self):
        git(self.second, "commit", "-q", "--allow-empty", "-m", "x", env={"GIT_AUTHOR_EMAIL": BAD})
        rc, out, sent = self.push(repo=self.second)
        self.assertIn("is not a GitHub noreply address", out)
        self.assertEqual((rc, sent), (1, False), out)


if __name__ == "__main__":
    unittest.main()
