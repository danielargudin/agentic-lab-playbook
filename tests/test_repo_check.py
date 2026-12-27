import io
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stdout

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools"))
import repo_check as rc  # noqa: E402


class RepoCheckTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = self.tmp.name

    def put(self, rel, text):
        path = os.path.join(self.root, *rel.split("/"))
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)

    def kinds(self, **kw):
        return [(os.path.relpath(p, self.root) if os.path.isabs(p) else p, n, c) for p, n, c, _ in rc.run(self.root, **kw)]

    def test_clean_repo(self):
        self.put("README.md", "# hi\nsee [guide](docs/g.md#top) and [web](https://example.com)\n")
        self.put("docs/g.md", "guide\n")
        self.assertEqual(rc.run(self.root), [])

    def test_broken_link_found_with_line(self):
        self.put("README.md", "ok\n[x](missing.md)\n")
        self.assertEqual(self.kinds(), [("README.md", 2, "links")])

    def test_links_in_code_fences_and_images_ignored(self):
        self.put("README.md", "```\n[x](nope.md)\n```\n![img](nope.png)\n")
        self.assertEqual(rc.run(self.root), [])

    def test_anchor_only_and_mailto_ignored(self):
        self.put("README.md", "[a](#sec) [m](mailto:a@b.c)\n")
        self.assertEqual(rc.run(self.root), [])

    def test_builtin_deny_patterns(self):
        bad = {"a.md": "host " + "192." + "168.1.20 here", "b.md": "path C:\\" + "Users\\someone\\x",
               "c.md": "share \\\\fileserver\\media", "d.md": "key ghp_" + "a" * 24,
               "e.md": "-----BEGIN RSA PRIVATE " + "KEY-----", "f.md": "172." + "20.0.5"}
        for k, v in bad.items():
            self.put(k, v + "\n")
        hit = {p for p, _, _ in self.kinds()}
        self.assertEqual(hit, set(bad))

    def test_public_ip_and_normal_text_not_flagged(self):
        self.put("a.md", "docs at 8.8.8.8 and version 10.2 and 1.2.3\n")
        self.assertEqual(rc.run(self.root), [])

    def test_custom_deny(self):
        self.put("a.md", "contact Project-Falcon team\n")
        self.assertEqual(self.kinds(deny=[r"project-falcon"]), [("a.md", 1, "deny")])

    def test_claims_match_and_mismatch(self):
        for i in range(3):
            self.put("docs/adr/000%d-x.md" % i, "adr\n")
        self.put("README.md", "We keep 3 decision records.\n")
        self.assertEqual(rc.run(self.root, claims=[r"(\d+) decision records=docs/adr/*.md"]), [])
        self.put("README.md", "We keep 4 decision records.\n")
        self.assertEqual(self.kinds(claims=[r"(\d+) decision records=docs/adr/*.md"]), [("README.md", 1, "claims")])

    def test_unused_claim_is_a_finding(self):
        self.put("README.md", "nothing here\n")
        self.assertEqual(len(rc.run(self.root, claims=[r"(\d+) widgets=*.md"])), 1)
        self.assertEqual(rc.run(self.root, claims=[r"(\d+) widgets=*.md"], allow_unused=True), [])

    def test_malformed_claim_reported(self):
        self.assertEqual(len(rc.run(self.root, claims=["nogroup"])), 1)

    def test_skip_and_git_dir_ignored(self):
        self.put(".git/x.md", "192." + "168.0.1\n")
        self.put("a.md", "[x](gone.md)\n")
        self.assertEqual(rc.run(self.root, skip=["links"]), [])

    def test_cli_exit_codes(self):
        self.put("a.md", "fine\n")
        buf = io.StringIO()
        with redirect_stdout(buf):
            self.assertEqual(rc.main([self.root]), 0)
            self.put("b.md", "[x](gone.md)\n")
            self.assertEqual(rc.main([self.root]), 1)
        self.assertIn("b.md:1 [links]", buf.getvalue())

    def test_deny_file_skips_itself(self):
        self.put("deny.txt", "# patterns\nsecret-word\n")
        self.put("a.md", "has secret-word\n")
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = rc.main([self.root, "--deny-file", os.path.join(self.root, "deny.txt")])
        self.assertEqual(code, 1)
        self.assertNotIn("deny.txt:", buf.getvalue())

class NothingCheckedTests(unittest.TestCase):
    """A run that looked at nothing must not say PASS."""

    def run_cli(self, *args):
        with redirect_stdout(io.StringIO()) as buf:
            code = rc.main(list(args))
        return code, buf.getvalue()

    def test_missing_root_exit_2(self):
        with tempfile.TemporaryDirectory() as d:
            code, out = self.run_cli(os.path.join(d, "no_dir"))
            self.assertEqual(code, 2, out)
            self.assertNotIn("PASS", out)

    def test_empty_root_file_root_missing_deny_file_and_all_skipped_exit_2(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(self.run_cli(d)[0], 2)
            p = os.path.join(d, "a.md")
            with open(p, "w", encoding="utf-8") as f:
                f.write("fine\n")
            self.assertEqual(self.run_cli(p)[0], 2)
            self.assertEqual(self.run_cli(d, "--deny-file", os.path.join(d, "no.txt"))[0], 2)
            self.assertEqual(self.run_cli(d, "--skip", "links", "--skip", "deny", "--skip", "claims")[0], 2)

    def test_a_folder_with_only_a_blank_page_exits_2(self):
        for blank in (b"", b" \r\n\t\n", b"\xef\xbb\xbf"):
            with self.subTest(blank=blank), tempfile.TemporaryDirectory() as d:
                with open(os.path.join(d, "a.md"), "wb") as f:
                    f.write(blank)
                self.assertEqual(self.run_cli(d)[0], 2)
                with open(os.path.join(d, "b.txt"), "w", encoding="utf-8") as f:
                    f.write("fine\n")
                self.assertEqual(self.run_cli(d)[0], 0)             # a blank page beside a real one is no fault
                self.assertEqual(self.run_cli(d, "--skip", "deny")[0], 2)      # links are looked for in Markdown only

    def test_an_empty_deny_file_value_exits_2(self):
        """`--deny-file "$FILE"` with FILE unset must not mean: no deny list."""
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, "a.md"), "w", encoding="utf-8") as f:
                f.write("fine\n")
            code, out = self.run_cli(d, "--deny-file", "")
            self.assertEqual(code, 2, out)
            self.assertNotIn("PASS", out)


class NoCheckLeftTests(unittest.TestCase):
    run_cli = NothingCheckedTests.run_cli

    def test_links_and_deny_skipped_without_a_claim_exit_2(self):
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, "a.md"), "w", encoding="utf-8") as f:
                f.write("3 pages\n")
            code, out = self.run_cli(d, "--skip", "links", "--skip", "deny")
            self.assertEqual(code, 2, out)
            self.assertEqual(self.run_cli(d, "--skip", "links", "--skip", "deny", "--claim", r"(\d+) pages=*.md")[0], 1)

class UndecodableTests(unittest.TestCase):
    """UTF-16 or UTF-32 text matches no link or pattern, so it must not pass."""
    run_cli = NothingCheckedTests.run_cli
    BAD = "[x](gone.md) host " + "192." + "168.1.20\n"

    def put(self, d, name, data):
        with open(os.path.join(d, name), "wb") as f:
            f.write(data)

    def test_alone_and_next_to_a_good_file_exit_2_and_is_named(self):
        for codec in ("utf-16", "utf-16-le", "utf-16-be", "utf-32"):
            for good in (False, True):
                with tempfile.TemporaryDirectory() as d:
                    self.put(d, "wide.md", self.BAD.encode(codec))
                    if good:
                        self.put(d, "ok.md", b"fine\n")
                    code, out = self.run_cli(d)
                    self.assertEqual(code, 2, (codec, good, out))
                    self.assertIn("wide.md", out)

    def test_windows_1252_is_still_checked(self):
        with tempfile.TemporaryDirectory() as d:
            self.put(d, "a.md", "caf\u00e9 \u2013 fine\n".encode("cp1252"))
            self.assertEqual(self.run_cli(d)[0], 0)
            self.put(d, "a.md", "caf\u00e9 [x](gone.md)\n".encode("cp1252"))
            self.assertEqual(self.run_cli(d)[0], 1)


if __name__ == "__main__":
    unittest.main()
