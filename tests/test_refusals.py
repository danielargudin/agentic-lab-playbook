"""Runs every row of docs/REFUSALS.md: the program is started as a user would, in an empty temporary folder, and has
to end with the exit code and the text that the page states. The page and the list of cases here must match."""
import glob
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
import zipfile

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_commit_email_check as push  # noqa: E402  (the module, so that its tests are not collected twice)

POST = ["--rules", "rules.json", "--platform", "short", "--text-file", "draft.txt"]
RULES = {"banned_phrases": ["game-changer", "click the link"], "platforms": {"short": {"max_chars": 280, "max_hashtags": 2}}}
LINT = json.dumps([{"id": "L1", "pattern": "short fade", "message": "m", "lesson": "l", "incident": "2026-01-05"}])
DRAFT = "We put a ledger in front of the retry. #agents"
RETRO = ("# Retro\n\n## What happened\nA comment was posted twice.\n\n## Root cause\n%s\n\n## Fix\nThe key uses the normalised name.\n\n"
         "## Wider fix\n%s\n\n## Check that would have caught it\n%s\n")
CAUSE, CHECK = "The key used the raw spelling, so two spellings gave two keys.", "`tests/test_key.py` compares two spellings."
LEDGER = '{"id": "T-1", "status": "open"}\n'
CLOSE = '{"id": "%s", "ts": "2026-02-01T09:00:00Z", "status": "done", "by": "a", "note": "n", "flags": ""}\n'
READY = {"text": "hello", "expected_account": "acme", "observed_account": "acme", "now_ts": 10000, "last_action_ts": 1}


def put(name, data):
    os.makedirs(os.path.dirname(name) or ".", exist_ok=True)
    with open(name, "wb") as f:
        f.write(data if isinstance(data, bytes) else data.encode("utf-8"))


def tool(name, *args):
    folder = "tools" if os.path.exists(os.path.join(ROOT, "tools", name + ".py")) else "features/" + name
    p = subprocess.run([sys.executable, "-B", os.path.join(ROOT, folder, name + ".py")] + list(args), stdin=subprocess.DEVNULL,
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT, encoding="utf-8", errors="replace")
    return p.returncode, p.stdout


def sums(change=lambda: None, *more):
    put("d/a.txt", "one\n")
    assert tool("sha_verify", "create", "d", "--out", "d/SHA256SUMS")[0] == 0
    change()
    return tool("sha_verify", "check", "d/SHA256SUMS", *more)


def zipped(manifest=True, body="one\n", *more):
    with zipfile.ZipFile("b.zip", "w") as z:
        z.writestr("a.txt", body)
        if manifest:
            z.writestr("MANIFEST.json", json.dumps({"files": [{"path": "a.txt", "sha256": hashlib.sha256(b"one\n").hexdigest()}]}))
    return tool("verify_handoff", "b.zip", *more)


def retro(cause=CAUSE, check=CHECK, wider="Looked through every keyed store and found no other one."):
    put("retro.md", RETRO % (cause, wider, check))
    return tool("retro_gate", "retro.md")


def lint(text, path="page.md"):
    put("rules.json", LINT)
    put("page.md", text)
    return tool("lesson_lint", "rules.json", path)


def post(draft=DRAFT, rules=RULES, options=POST):
    put("rules.json", json.dumps(rules))
    put("draft.txt", draft)
    return tool("post_lint", *options)


def pages(text, *args):
    put("README.md", text)
    return tool("repo_check", *(args or (".",)))


def manifest(change=lambda: None, name="M.json"):
    put("tools/one.py", '"""One."""\n')
    assert tool("repo_manifest", ".", "--write", "M.json")[0] == 0
    change()
    return tool("repo_manifest", ".", "--check", name)


def panel(first, second):
    put("panel.json", json.dumps({
        "scale": [1, 5], "pass_overall": 4, "min_graders": 2, "disagree_spread": 2, "criteria": [{"name": "Accuracy"}],
        "grades": [{"grader": "a", "scores": {"Accuracy": first}}, {"grader": "b", "scores": {"Accuracy": second}}]}))
    return tool("rubric_panel", "panel.json")


def merge(closing, ledger=LEDGER, name="closing.jsonl"):
    put("ledger.jsonl", ledger)
    put("closing.jsonl", closing)
    return tool("closure_merge", "ledger.jsonl", name)


def comments(text):
    put("draft.txt", text)
    return tool("lessons_to_gate", "draft.txt")


def twice(rows=""):
    put("ledger.jsonl", rows)
    return tool("never_twice", "ledger.jsonl", "acme", "hello")


def intent():
    """The row that the ledger itself writes before an action."""
    code = "import sys; sys.path.insert(0, sys.argv[1]); import never_twice as n; n.Ledger('l.jsonl').record_intent('acme', 'hello')"
    subprocess.run([sys.executable, "-B", "-c", code, os.path.join(ROOT, "features", "never_twice")], check=True)
    with open("l.jsonl", encoding="utf-8") as f:
        return f.read()


def lane(command, owner):
    assert tool("lane_lock", "lane.lock", "acquire", "--owner", "a")[0] == 0
    return tool("lane_lock", "lane.lock", command, "--owner", owner)


def preflight(**context):
    put("context.json", json.dumps(dict(READY, **context)))
    return tool("preflight_gate", "context.json")


def bundle(change=lambda: None):
    put("src/a.txt", "one\n")
    code, out = tool("handoff_bundle", "build", "src", "out", "--name", "b")
    assert code == 0, out
    change()
    return tool("handoff_bundle", "verify", "out")


def roster(change=lambda: None, command="check", target="live/agents", *more):
    source = os.path.join(ROOT, "features", "agent_roster", "example")
    code, out = tool("agent_roster", "--source", source, "install", "--target", "live/agents", "--apply")
    assert code == 0, out
    change()
    return tool("agent_roster", "--source", source, command, "--target", target, *more)


CASES = {
    "sha_verify.py": {
        "nothing changed": sums,
        "a listed file changed": lambda: sums(lambda: put("d/a.txt", "two\n")),
        "a listed file missing": lambda: sums(lambda: os.remove("d/a.txt")),
        "a path that leads out of the folder": lambda: sums(lambda: put("d/SHA256SUMS", "0" * 64 + "  ../a.txt\n")),
        "an empty hash list": lambda: sums(lambda: put("d/SHA256SUMS", "")),
        "an empty value for `--root`": lambda: sums(lambda: None, "--root", ""),
    },
    "verify_handoff.py": {
        "a zip that matches its manifest": zipped,
        "a file that differs from the manifest": lambda: zipped(True, "two\n"),
        "a zip without a manifest": lambda: zipped(False),
        "another hash than the one expected": lambda: zipped(True, "one\n", "--sha256", "0" * 64),
        "an empty value for `--sha256`": lambda: zipped(True, "one\n", "--sha256", ""),
        "a file that is not a zip": lambda: (put("b.zip", "x"), tool("verify_handoff", "b.zip"))[1],
    },
    "retro_gate.py": {
        "a cause, a fix and a check that is named": retro,
        "a root cause that blames a person": lambda: retro(cause="Human error."),
        "a check that names no file or command": lambda: retro(check="More attention."),
        "a wider fix of \"n/a\"": lambda: retro(wider="n/a"),
        "a retro that does not exist": lambda: tool("retro_gate", "gone.md"),
    },
    "lesson_lint.py": {
        "a page without the banned wording": lambda: lint("a fade of two seconds\n"),
        "a page with the banned wording": lambda: lint("a short fade\n"),
        "a path that does not exist": lambda: lint("x\n", "gone.md"),
        "a page saved as UTF-16, which no pattern can match": lambda: lint("a short fade\n".encode("utf-16")),
        "a folder with only an empty page": lambda: (os.mkdir("d"), put("d/a.md", ""), lint("x\n", "d"))[2],
    },
    "post_lint.py": {
        "a draft within the rules": post,
        "a banned phrase": lambda: post("This is a game-changer. #agents"),
        "a banned phrase split by a line break": lambda: post("Now click\nthe link. #agents"),
        "a platform that is not in the rules": lambda: post(options=["--rules", "rules.json", "--platform", "long", "--text-file", "draft.txt"]),
        "an empty draft": lambda: post(" \n"),
        "a misspelt setting in the rules": lambda: post(rules={"platforms": {"short": {"max_char": 10}}}),
        "an empty value for `--text-file`": lambda: post(options=POST[:-1] + [""]),
    },
    "repo_check.py": {
        "a link that resolves": lambda: pages("[me](README.md)\n"),
        "a link to a file that is not there": lambda: pages("[x](gone.md)\n"),
        "a private network address in a page": lambda: pages("see 192." + "168.0.9\n"),
        "a folder that does not exist": lambda: pages("x\n", "gone"),
        "a folder with only an empty page": lambda: pages(""),
        "an empty value for `--deny-file`": lambda: pages("x\n", ".", "--deny-file", ""),
    },
    "repo_manifest.py": {
        "an inventory that is up to date": manifest,
        "a tool added after the inventory was written": lambda: manifest(lambda: put("tools/two.py", '"""Two."""\n')),
        "an inventory that does not exist": lambda: manifest(name="gone.json"),
        "an empty value for `--check`": lambda: manifest(name=""),
    },
    "rubric_panel.py": {
        "two graders who agree": lambda: panel(5, 4),
        "a score that nobody read": lambda: panel(5, None),
        "graders who are far apart": lambda: panel(5, 2),
        "a panel file that is not JSON": lambda: (put("panel.json", "x"), tool("rubric_panel", "panel.json"))[1],
        "a panel file that does not exist": lambda: tool("rubric_panel", "gone.json"),
    },
    "closure_merge.py": {
        "a closing line for a known id": lambda: merge(CLOSE % "T-1"),
        "a closing line for an unknown id": lambda: merge(CLOSE % "T-9"),
        "a ledger with the same id twice": lambda: merge(CLOSE % "T-1", LEDGER * 2),
        "a closing file that does not exist": lambda: merge("", name="gone.jsonl"),
    },
    "lessons_to_gate.py": {
        "one comment per block": lambda: comments("First.\n---\nSecond.\n"),
        "a comment that runs over two lines": lambda: comments("First\nand more.\n"),
        "a draft that does not exist": lambda: tool("lessons_to_gate", "gone.txt"),
        "an empty draft": lambda: comments(" \n"),
    },
    "never_twice.py": {
        "an action that is not in the ledger": twice,
        "an action that was started and has no outcome yet": lambda: twice(intent()),
        "a ledger whose last line is cut off": lambda: twice(intent()[:-9]),
        "a ledger that does not exist": lambda: tool("never_twice", "gone.jsonl", "acme", "hello"),
        "an empty value for the account": lambda: (put("ledger.jsonl", ""), tool("never_twice", "ledger.jsonl", "", "hello"))[1],
    },
    "lane_lock.py": {
        "a lane that is free": lambda: tool("lane_lock", "lane.lock", "acquire", "--owner", "a"),
        "a lane that somebody else holds": lambda: lane("acquire", "b"),
        "a release by somebody who does not hold it": lambda: lane("release", "b"),
    },
    "preflight_gate.py": {
        "the right account, enough time since the last post, clean text": preflight,
        "another account than the intended one": lambda: preflight(observed_account="other"),
        "an account that was not read": lambda: preflight(observed_account=None),
        "too soon after the last post": lambda: preflight(last_action_ts=9999),
        "a link in the text": lambda: preflight(text="see https://example.com"),
        "no text": lambda: preflight(text=""),
        "a context file that does not exist": lambda: tool("preflight_gate", "gone.json"),
    },
    "handoff_bundle.py": {
        "a bundle as it was built": bundle,
        "a file changed after it was built": lambda: bundle(lambda: put(next(
            p for p in glob.glob("out/**/a.txt", recursive=True)), "two\n")),
        "a bundle built from a folder that does not exist": lambda: (
            tool("handoff_bundle", "build", "gone", "out", "--name", "b"), tool("handoff_bundle", "verify", "out"))[1],
    },
    "agent_roster.py": {
        "installed roles that match the source": roster,
        "an installed role changed by hand": lambda: roster(lambda: put("live/agents/writer.md", "mine\n")),
        "an install over a role changed by hand": lambda: roster(
            lambda: put("live/agents/writer.md", "mine\n"), "install", "live/agents", "--apply"),
        "a folder that does not exist": lambda: roster(target="gone"),
        "an empty value for `--target`": lambda: roster(lambda: None, "install", "", "--apply"),
        "a source without a role": lambda: (put("s/roster.tsv", "role\tuse_when\ttriggers\treviewer\n"), os.makedirs("s/roles"), os.mkdir("live"),
                                            tool("agent_roster", "--source", "s", "check", "--target", "live"))[3],
    },
}
HOOK = {
    "commit_email_check.py": {
        "an address that is allowed": lambda t: t.program(),
        "a commit with another address": lambda t: (t.commit("b", author=push.BAD), t.program())[1],
        "a folder that is not a repository": lambda t: tool("commit_email_check", t.path),
        "a folder inside another repository": lambda t: (put(os.path.join(t.r, "in", "x"), ""), tool("commit_email_check", os.path.join(t.r, "in")))[1],
        "a range without a commit": lambda t: tool("commit_email_check", t.r, "--rev", "HEAD..HEAD"),
    },
    "hooks/pre-push": {
        "a commit with an address that is allowed": lambda t: t.pushed(),
        "a commit with another address": lambda t: (t.commit("b", author=push.BAD), t.pushed())[1],
        "a tag made with another address": lambda t: t.pushed_tag(),
        "a tree screen that fails": lambda t: (t.tree_screen(False), t.pushed())[1],
        "no Python on the machine": lambda t: t.pushed(python=False),
    },
}


# The README says that no check ends with exit code 0 when nothing was checked. One such case for each guard.
NOTHING = {
    "sha_verify.py": "an empty hash list", "verify_handoff.py": "a zip without a manifest",
    "retro_gate.py": "a retro that does not exist", "lesson_lint.py": "a path that does not exist",
    "post_lint.py": "an empty draft", "repo_check.py": "a folder that does not exist",
    "repo_manifest.py": "an inventory that does not exist", "rubric_panel.py": "a panel file that does not exist",
    "closure_merge.py": "a closing file that does not exist", "lessons_to_gate.py": "an empty draft",
    "never_twice.py": "a ledger that does not exist", "preflight_gate.py": "a context file that does not exist",
    "handoff_bundle.py": "a bundle built from a folder that does not exist", "agent_roster.py": "a folder that does not exist",
    "commit_email_check.py": "a folder inside another repository", "hooks/pre-push": "no Python on the machine",
}
TAKES_NO_INPUT = {"lane_lock.py"}       # it takes or gives back a lane; a lock file that is not there means free


def rows():
    """Guard, case, exit code, text."""
    with open(os.path.join(ROOT, "docs", "REFUSALS.md"), encoding="utf-8") as f:
        return [(g, c, int(n), text) for g, c, n, text in re.findall(r"(?m)^\| `([^`]+)` \| (.+?) \| (\d) \| `([^`]+)` \|$", f.read())]


class Refusals(unittest.TestCase):
    def test_the_page_and_the_cases_are_the_same_list(self):
        self.assertEqual([r[:2] for r in rows()], [(g, c) for group in (CASES, HOOK) for g in group for c in group[g]])
        with open(os.path.join(ROOT, "docs", "REFUSALS.md"), encoding="utf-8") as f:
            self.assertEqual(sum(x.startswith("|") for x in f) - 2, len(rows()))

    def test_every_guard_lets_one_good_case_through_and_refuses_the_others(self):
        for guard in dict(CASES, **HOOK):
            codes = [r[2] for r in rows() if r[0] == guard]
            self.assertEqual(codes[0], 0, guard)
            self.assertTrue(len(codes) > 1 and 0 not in codes[1:], guard)

    def test_every_guard_has_a_case_with_nothing_to_check_and_refuses_it(self):
        codes = {r[:2]: r[2] for r in rows()}
        self.assertEqual({r[0] for r in rows()}, set(NOTHING) | TAKES_NO_INPUT)
        self.assertEqual([c for c in NOTHING.items() if not codes.get(c)], [])      # not on the page, or exit code 0

    def test_every_tool_is_in_the_table_or_named_as_no_guard(self):
        with open(os.path.join(ROOT, "docs", "REFUSALS.md"), encoding="utf-8") as f:
            no_guard = re.search(r"(?m)^Not in the table: (.*)", f.read()).group(1)
        there = {os.path.basename(p) for p in glob.glob(os.path.join(ROOT, "tools", "*.py"))}
        there |= {os.path.basename(os.path.dirname(p)) + ".py" for p in glob.glob(os.path.join(ROOT, "features", "*", ""))}
        listed = {r[0] for r in rows()} - {"hooks/pre-push"}
        self.assertEqual(there - listed, set(re.findall(r"`(\w+\.py)`", no_guard)))

    def test_every_case(self):
        before = os.getcwd()
        for guard, case, code, text in rows():
            if guard in CASES:
                with self.subTest(guard=guard, case=case), tempfile.TemporaryDirectory() as folder:
                    os.chdir(folder)
                    try:
                        got, out = CASES[guard][case]()
                    finally:
                        os.chdir(before)
                    check(self, code, text, got, out)
                    self.assertNotIn("Traceback", out)


def check(test, code, text, got, out):
    test.assertEqual(got, code, out)
    test.assertIn(text, out)
    if code:
        test.assertNotRegex(out, r"RESULT: PASS|commit emails ok")


class Repository(push.PushRepo):
    """The two that need a git repository: the check as a program, and the hook through a real `git push`."""
    def program(self):
        return tool("commit_email_check", self.r)

    def pushed(self, **how):
        code, out, sent = self.push(**how)
        self.assertEqual(sent, code == 0, out)          # refused means that nothing arrived
        return code, out

    def pushed_tag(self):
        push.git(self.r, "tag", "-a", "v1", "-m", "x", env={"GIT_COMMITTER_NAME": "A", "GIT_COMMITTER_EMAIL": push.BAD})
        code, out, _ = self.push(to="refs/tags/v1")
        self.assertEqual(push.git(self.remote, "tag"), "", out)
        return code, out


def add(guard, case, code, text):
    def test(self):
        check(self, code, text, *HOOK[guard][case](self))
    name = "test_" + re.sub(r"\W+", "_", guard + " " + case)
    test.__name__ = name
    setattr(Repository, name, test)


for row in rows():
    if row[0] in HOOK and row[1] in HOOK[row[0]]:
        add(*row)


if __name__ == "__main__":
    unittest.main()
