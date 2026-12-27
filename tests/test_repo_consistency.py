"""Repository-level checks: the counts the docs state, links that resolve, and a privacy screen.

These keep the README honest. If you add an ADR, skill, feature or tool, update the
docs and the numbers asserted here in the same change.
"""
import glob
import os
import re
import subprocess
import sys
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
SELF = os.path.abspath(__file__)


def tracked(*patterns):
    """Files in the working tree matching the globs; skips .git."""
    out = []
    for p in patterns:
        out += glob.glob(os.path.join(ROOT, p), recursive=True)
    return sorted(f for f in out if os.sep + ".git" + os.sep not in f)


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def text_files():
    exts = (".md", ".py", ".yml", ".txt", ".cff", ".csv")
    found = []
    for base, dirs, files in os.walk(ROOT):
        dirs[:] = [d for d in dirs if d not in (".git", "__pycache__")]
        found += [os.path.join(base, f) for f in files if f.endswith(exts)]
    return [f for f in found if os.path.abspath(f) != SELF]


class CountsMatchDocs(unittest.TestCase):
    def test_counts(self):
        adrs = tracked("docs/adr/[0-9][0-9][0-9][0-9]-*.md")
        skills = tracked("skills/*/SKILL.md")
        features = [d for d in glob.glob(os.path.join(ROOT, "features", "*")) if os.path.isdir(d)]
        tools = [f for f in tracked("tools/*.py")]
        self.assertEqual((len(adrs), len(skills), len(features), len(tools)), (10, 12, 10, 12))
        readme = read(os.path.join(ROOT, "README.md"))
        for needle in ("10 architecture decision records", "12 `SKILL.md` files",
                       "10 reference programs"):
            self.assertIn(needle, readme)

    def test_stated_test_totals_are_the_real_ones(self):
        """Counts the tests the documented command would run. The docs said 227 while 235 ran, and
        nothing noticed, because only ADRs, skills, features and tools were counted."""
        code = ("import unittest\n"
                "def ids(s):\n"
                "    for t in s:\n"
                "        if isinstance(t, unittest.TestSuite): yield from ids(t)\n"
                "        else: yield t.id()\n"
                "L = list(ids(unittest.defaultTestLoader.discover('tests')))\n"
                "print(len(L))")
        out = subprocess.run([sys.executable, "-B", "-c", code], cwd=ROOT, capture_output=True, text=True, check=True).stdout
        total = int(out)
        stated = {}                  # three digits: START-HERE also quotes one feature's own small run
        for name in ("README.md", "AGENTS.md", "CLAIMS-AND-EVIDENCE.md", os.path.join("docs", "START-HERE.md")):
            found = re.findall(r"Ran (\d{3,}) tests|the (\d+) tests run|checked by the tests: (\d+) tests|# (\d+) tests:|not the (\d+) total", read(os.path.join(ROOT, name)))
            stated[name] = sorted({int(n) for hit in found for n in hit if n})
        self.assertEqual(stated, {name: [total] for name in stated})
        newest = re.search(r"(?m)^- Tests: (\d+)", read(os.path.join(ROOT, "CHANGELOG.md")))
        self.assertEqual(int(newest.group(1)), total, "newest CHANGELOG test count")
        for path, n in re.findall(r"`python (features/\S+/test_\S+\.py)` \| `Ran (\d+) tests", read(os.path.join(ROOT, "docs", "START-HERE.md"))):
            self.assertEqual(int(n), len(re.findall(r"(?m)^    def test_", read(os.path.join(ROOT, path)))), path)

    def test_skill_frontmatter(self):
        for path in tracked("skills/*/SKILL.md"):
            head = read(path).split("---")
            self.assertGreaterEqual(len(head), 3, path)
            self.assertRegex(head[1], r"(?m)^name: \S+", path)
            self.assertRegex(head[1], r"(?m)^description: \S+", path)
            self.assertEqual(re.search(r"name: (\S+)", head[1]).group(1),
                             os.path.basename(os.path.dirname(path)), path)

    def test_adr_sections(self):
        for path in tracked("docs/adr/[0-9][0-9][0-9][0-9]-*.md"):
            body = read(path)
            for section in ("## Context", "## Decision", "## Consequences"):
                self.assertIn(section, body, "%s lacks %s" % (path, section))
            self.assertRegex(body, r"(?m)^Status: ", path)

    def test_every_feature_has_readme_and_test(self):
        for d in glob.glob(os.path.join(ROOT, "features", "*")):
            if os.path.isdir(d):
                name = os.path.basename(d)
                for f in ("README.md", name + ".py", "test_" + name + ".py"):
                    self.assertTrue(os.path.exists(os.path.join(d, f)), "%s/%s" % (name, f))

    def test_every_tool_is_documented_and_tested(self):
        index = read(os.path.join(ROOT, "tools", "README.md"))
        for path in tracked("tools/*.py"):
            name = os.path.basename(path)
            self.assertIn(name, index, "%s missing from tools/README.md" % name)
            self.assertTrue(os.path.exists(os.path.join(ROOT, "tests", "test_" + name)), "no tests/test_%s" % name)

    def test_docs_pages_exist(self):
        for rel in ("docs/START-HERE.md", "docs/ARCHITECTURE.md", "docs/FAQ.md", "docs/LIMITS.md",
                    "docs/examples/01-incident-to-gate.md", "docs/examples/02-closure-merge.md",
                    "docs/examples/03-publish-gate.md", "docs/releases/v0.3.0.md"):
            self.assertTrue(os.path.exists(os.path.join(ROOT, *rel.split("/"))), rel)


class LinksResolve(unittest.TestCase):
    def test_relative_markdown_links(self):
        broken = []
        for path in text_files():
            if not path.endswith(".md"):
                continue
            for m in re.finditer(r"\]\(([^)#\s]+)(?:#[^)]*)?\)", read(path)):
                url = m.group(1)
                if url.startswith(("http://", "https://", "mailto:")):
                    continue
                target = os.path.normpath(os.path.join(os.path.dirname(path), url))
                if not os.path.exists(target):
                    broken.append("%s -> %s" % (os.path.relpath(path, ROOT), url))
        self.assertEqual(broken, [])


    def test_links_to_a_heading_lead_to_a_heading(self):
        """CLAIMS and the FAQ named README sections that were gone. A link with an anchor can be checked, plain words cannot."""
        def anchors(path):
            heads = re.findall(r"(?m)^#{1,6} +(.+?)\s*$", re.sub(r"(?ms)^```.*?^```", "", read(path)))
            return {re.sub(r"[^\w\- ]", "", re.sub(r"\]\([^)]*\)", "", h).lower()).replace(" ", "-") for h in heads}
        broken, seen = [], 0
        for path in text_files():
            if path.endswith(".md"):
                for url, name in re.findall(r"\]\(([^)#\s]*)#([^)\s]+)\)", read(path)):
                    target = os.path.normpath(os.path.join(os.path.dirname(path), url)) if url else path
                    if not url.startswith("http") and target.endswith(".md") and os.path.exists(target):
                        seen += 1
                        if name not in anchors(target):
                            broken.append("%s -> %s#%s" % (os.path.relpath(path, ROOT), url, name))
        self.assertGreater(seen, 5)
        self.assertEqual(broken, [])


class PrivacyScreen(unittest.TestCase):
    """A pattern screen, not a guarantee. Patterns are built in pieces so this file does not match itself."""

    PATTERNS = {
        "private LAN address": r"\b192\.168\.\d+\.\d+\b|\b10\.\d+\.\d+\.\d+\b",
        "UNC path": r"\\\\[A-Za-z][\w.-]*\\[\w$]+",
        "windows user path": r"[A-Za-z]:\\Users\\",
        "token-like string": r"\bsk-[A-Za-z0-9]{20,}|\bghp_[A-Za-z0-9]{20,}|BEGIN [A-Z ]*PRIVATE KEY",
    }

    def test_no_private_markers(self):
        hits = []
        for path in text_files():
            body = read(path)
            for name, pat in self.PATTERNS.items():
                for m in re.finditer(pat, body, re.I):
                    line = body.count("\n", 0, m.start()) + 1
                    hits.append("%s:%d [%s]" % (os.path.relpath(path, ROOT), line, name))
        self.assertEqual(hits, [])

    def test_only_noreply_commit_emails(self):
        if not os.path.exists(os.path.join(ROOT, ".git")):             # a file in a second git worktree
            self.skipTest("not a git checkout")
        try:
            log = subprocess.check_output(["git", "log", "--format=%H %ae %ce"], cwd=ROOT,
                                          stderr=subprocess.DEVNULL).decode("utf-8", "replace")
        except (OSError, subprocess.CalledProcessError):
            self.skipTest("git unavailable")
        allowed = {"noreply@rafikiaos.com", "noreply@github.com"}
        # GitHub's own private-address form: <id>+<login>@users.noreply.github.com
        stray = set()
        for row in log.splitlines():
            parts = row.split()
            if len(parts) < 3:
                continue
            stray |= {e for e in parts[1:] if e not in allowed
                      and not re.fullmatch(r"\d+\+[A-Za-z0-9-]+@users\.noreply\.github\.com", e)}
        self.assertEqual(stray, set())


if __name__ == "__main__":
    unittest.main()
