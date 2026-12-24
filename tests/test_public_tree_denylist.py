"""Public-tree denylist: no private path, address, host, email or credential shape
may appear in any tracked file, file name or commit message.

The patterns live in tests/fixtures/public_tree_denylist.json together with strings each one must and
must not match, so a pattern that silently stopped working fails here. This is a pattern screen, not a
secret scanner: it cannot see names, prose, or secrets that do not look like the shapes listed.

A checkout can add its own rules without publishing them, see extra_spec().
"""
import hashlib
import json
import os
import re
import subprocess
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
FIXTURE = os.path.join(ROOT, "tests", "fixtures", "public_tree_denylist.json")
SKIP_DIRS = {".git", "__pycache__", ".pytest_cache"}


EXTRA_FILE = os.path.join(ROOT, "tests", "fixtures", "untracked_denylist_extra.json")   # git-ignored
EXTRA_ENV = "DENYLIST_EXTRA_JSON"


def is_checkout():
    """In a second git worktree, .git is a file."""
    return os.path.exists(os.path.join(ROOT, ".git"))


def extra_files():
    """EXTRA_FILE if it is there. If not, the one in each other git worktree of this repository that has it,
    because git does not copy ignored files. All of them count: a bare repository has no first folder."""
    if os.path.exists(EXTRA_FILE) or not is_checkout():
        return [EXTRA_FILE] if os.path.exists(EXTRA_FILE) else []
    try:
        out = subprocess.check_output(["git", "-c", "safe.directory=*", "worktree", "list", "--porcelain"], cwd=ROOT,
                                      stderr=subprocess.DEVNULL)
    except (OSError, subprocess.CalledProcessError):
        return []
    rel = os.path.relpath(EXTRA_FILE, ROOT)
    trees = [os.fsdecode(x[len(b"worktree "):]) for x in out.splitlines() if x.startswith(b"worktree ")]
    return [p for p in (os.path.join(t, rel) for t in trees) if os.path.exists(p)]


def load_public():
    with open(FIXTURE, encoding="utf-8") as f:
        return json.load(f)


def extra_spec():
    """Extra rules of this checkout, {"rules": [...], "name_sha256": [...]}, from the environment
    variable DENYLIST_EXTRA_JSON or from the git-ignored file
    tests/fixtures/untracked_denylist_extra.json (see extra_files). None if there are none. Broken input
    raises, without showing the content."""
    texts = [os.environ.get(EXTRA_ENV, "")]
    if not texts[0].strip():
        texts = []
        for path in extra_files():
            with open(path, encoding="utf-8") as f:
                texts.append(f.read())
    found = [parse_extra(t) for t in texts if t.strip()]
    if not found:
        return None
    return {key: [x for extra in found for x in extra[key]] for key in ("rules", "name_sha256")}


def parse_extra(text):
    try:
        extra = json.loads(text)
        ok = (isinstance(extra["rules"], list) and isinstance(extra["name_sha256"], list)
              and all(r["id"] and re.compile(pattern_of(r)) for r in extra["rules"])
              and all(re.match(r"[0-9a-f]{64}$", h) for h in extra["name_sha256"]))
    except (ValueError, KeyError, TypeError, re.error):
        ok = False
    if not ok:
        raise ValueError("the extra denylist rules are not usable (content not shown)") from None
    return extra


def load():
    """The public rules plus the extra ones. Extra rules are reported as extra-1, extra-2, ..."""
    spec, extra = load_public(), extra_spec()
    if extra:
        spec["rules"] += [dict(r, id="extra-%d" % n) for n, r in enumerate(extra["rules"], start=1)]
        spec["name_hashes"]["sha256"] += extra["name_sha256"]
    return spec


def pattern_of(rule):
    return rule["pattern"] if "pattern" in rule else "".join(rule["pattern_parts"])


def compiled(spec):
    return [(r["id"], re.compile(pattern_of(r)), r) for r in spec["rules"]]


def tree_files(spec):
    """Tracked files when this is a git checkout, otherwise every file under the root; minus the fixture."""
    excluded = {os.path.normpath(p) for p in spec["scan_exclude"]}
    rels = None
    if is_checkout():
        try:
            out = subprocess.check_output(["git", "-c", "safe.directory=*", "ls-files", "-z"], cwd=ROOT,
                                          stderr=subprocess.DEVNULL)
            rels = [p for p in out.decode("utf-8").split("\0") if p]
        except (OSError, subprocess.CalledProcessError):
            rels = None
    if rels is None:
        rels = []
        for base, dirs, files in os.walk(ROOT):
            dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
            rels += [os.path.relpath(os.path.join(base, f), ROOT) for f in files]
    return sorted(p for p in rels if os.path.normpath(p) not in excluded and os.path.isfile(os.path.join(ROOT, p)))


def read_text(rel):
    with open(os.path.join(ROOT, rel), "rb") as f:
        data = f.read()
    if b"\0" in data:
        return None  # binary (for example the hero image)
    return data.decode("utf-8", "replace")


def findings_in(text, label, rules, spec):
    out = []
    for rid, rx, rule in rules:
        allowed = set(spec.get(rule.get("allowlist_key", ""), []))
        for m in rx.finditer(text):
            if m.group(0) in allowed:
                continue
            line = text.count("\n", 0, m.start()) + 1
            out.append("%s:%d [%s]" % (label, line, rid))
    return out


TOKEN = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]*")


def name_findings(text, label, spec):
    """Word-like tokens whose lowercase SHA-256 is on the list of private machine and user names."""
    banned = set(spec["name_hashes"]["sha256"])
    out = []
    for m in TOKEN.finditer(text):
        for tok in {m.group(0), m.group(0).split("-")[0], m.group(0).split("_")[0]}:
            if hashlib.sha256(tok.lower().encode("utf-8")).hexdigest() in banned:
                out.append("%s:%d [private-name-hash]" % (label, text.count(chr(10), 0, m.start()) + 1))
                break
    return out


class DenylistRulesWork(unittest.TestCase):
    """Each rule must catch its own examples and leave its non-examples alone."""

    def test_fixture_shape(self):
        spec = load_public()
        ids = [r["id"] for r in spec["rules"]]
        self.assertEqual(len(ids), len(set(ids)), "duplicate rule id")
        self.assertEqual(spec["scan_exclude"], ["tests/fixtures/public_tree_denylist.json"])
        for r in spec["rules"]:
            self.assertTrue(("pattern" in r) != ("pattern_parts" in r), r["id"])
            self.assertTrue(r.get("why"), r["id"])
            self.assertTrue(r.get("must_match") or r.get("must_match_parts"), r["id"] + " has no positive example")
            self.assertTrue(r.get("must_not_match"), r["id"] + " has no negative example")

    def test_examples(self):
        spec = load_public()
        for rid, rx, rule in compiled(spec):
            positives = list(rule.get("must_match", [])) + ["".join(p) for p in rule.get("must_match_parts", [])]
            positives = [s.replace("{}", "") for s in positives]
            for s in positives:
                self.assertTrue(rx.search(s), "%s should match %r" % (rid, s))
            for s in (x.replace("{}", "") for x in rule["must_not_match"]):
                self.assertIsNone(rx.search(s), "%s should not match %r" % (rid, s))

    def test_public_fixture_holds_only_generic_rules(self):
        spec = load_public()
        self.assertEqual([r["id"] for r in spec["rules"] if "pattern" not in r], [])
        example = hashlib.sha256(spec["name_hashes"]["example_token"].lower().encode("utf-8")).hexdigest()
        self.assertEqual(spec["name_hashes"]["sha256"], [example])
        ignored = open(os.path.join(ROOT, ".gitignore"), encoding="utf-8")
        with ignored:
            self.assertIn("/tests/fixtures/untracked_*", ignored.read().split())

    def test_extra_rules_work_and_stay_quiet(self):
        """Uses the extra rules' own examples; a failure names the rule number only."""
        extra = extra_spec()
        if extra is None:
            self.skipTest("no extra rules supplied (%s)" % EXTRA_ENV)
        for n, r in enumerate(extra["rules"], start=1):
            rx = re.compile(pattern_of(r))
            yes = list(r.get("must_match", [])) + ["".join(p) for p in r.get("must_match_parts", [])]
            self.assertTrue(yes and all(rx.search(x) for x in yes), "extra-%d misses an example" % n)
            self.assertTrue(not any(rx.search(x) for x in r.get("must_not_match", [])), "extra-%d is too wide" % n)

    def test_extra_rules_from_the_environment(self):
        old = os.environ.get(EXTRA_ENV)
        try:
            os.environ[EXTRA_ENV] = json.dumps({"rules": [{"id": "x", "pattern": "zz" + "top"}], "name_sha256": []})
            spec = load()
            self.assertEqual(findings_in("a zz" + "top b", "f", compiled(spec), spec), ["f:1 [extra-1]"])
            os.environ[EXTRA_ENV] = '{"rules": "wrong shape"}'
            with self.assertRaises(ValueError) as e:
                load()
            self.assertNotIn("wrong shape", str(e.exception))
        finally:
            os.environ.pop(EXTRA_ENV, None)
            if old is not None:
                os.environ[EXTRA_ENV] = old

    def test_name_hash_mechanism(self):
        spec = load()
        example = spec["name_hashes"]["example_token"]
        self.assertEqual(name_findings("see " + example + " here", "x", spec), ["x:1 [private-name-hash]"])
        self.assertEqual(name_findings("see " + example.lower() + "-2 here", "x", spec), ["x:1 [private-name-hash]"])
        self.assertEqual(name_findings("nothing private here", "x", spec), [])
        for h in spec["name_hashes"]["sha256"]:
            self.assertRegex(h, r"^[0-9a-f]{64}$")

    def test_allowlist_is_noreply_only(self):
        for e in load()["email_allowlist"]:
            self.assertTrue(e.startswith("noreply@") or e == "a@b.c", e)

    def test_scan_would_catch_a_planted_leak(self):
        spec = load()
        rules = compiled(spec)
        leaked = "see C:\\" + "Users\\someone\\notes and 192." + "168.0.9 and some" + "one" + "@" + "example.com\n"
        found = findings_in(leaked, "planted", rules, spec)
        self.assertEqual(sorted(f.split("[")[1] for f in found),
                         ["email-address]", "private-ipv4]", "windows-private-drive-path]"])


class PublicTreeIsClean(unittest.TestCase):
    def test_no_denylisted_content_in_any_tracked_file(self):
        spec = load()
        rules = compiled(spec)
        files = tree_files(spec)
        self.assertGreater(len(files), 50, "scan saw suspiciously few files")
        hits, scanned = [], 0
        for rel in files:
            hits += findings_in(rel, "path:" + rel, rules, spec)  # file names too
            hits += name_findings(rel, "path:" + rel, spec)
            text = read_text(rel)
            if text is None:
                continue
            scanned += 1
            hits += findings_in(text, rel, rules, spec)
            hits += name_findings(text, rel, spec)
        self.assertGreater(scanned, 50)
        self.assertEqual(hits, [])

    def test_no_denylisted_content_in_commit_messages_or_authors(self):
        if not is_checkout():
            self.skipTest("not a git checkout")
        try:
            log = subprocess.check_output(["git", "-c", "safe.directory=*", "log", "--all", "--format=%an%n%cn%n%s%n%b"],
                                          cwd=ROOT, stderr=subprocess.DEVNULL).decode("utf-8", "replace")
        except (OSError, subprocess.CalledProcessError):
            self.skipTest("git unavailable")
        spec = load()
        self.assertEqual(findings_in(log, "git-log", compiled(spec), spec) + name_findings(log, "git-log", spec), [])

    def test_no_denylisted_content_in_tag_names_or_messages(self):
        """A tag that is pushed publishes its name and its message; `git log` shows neither."""
        if not is_checkout():
            self.skipTest("not a git checkout")
        try:
            tags = subprocess.check_output(["git", "-c", "safe.directory=*", "for-each-ref", "refs/tags",
                                            "--format=%(refname:short)%0a%(taggername)%0a%(contents)"],
                                           cwd=ROOT, stderr=subprocess.DEVNULL).decode("utf-8", "replace")
        except (OSError, subprocess.CalledProcessError):
            self.skipTest("git unavailable")
        spec = load()
        self.assertEqual(findings_in(tags, "git-tag", compiled(spec), spec) + name_findings(tags, "git-tag", spec), [])


if __name__ == "__main__":
    unittest.main()
