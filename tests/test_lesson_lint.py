import io
import json
import os
import pathlib
import sys
import tempfile
import unittest
from contextlib import redirect_stdout

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
import lesson_lint as ll  # noqa: E402

EXAMPLE = os.path.join(HERE, "..", "tools", "examples", "lesson_rules.json")


class LessonLintTests(unittest.TestCase):
    def setUp(self):
        self.rules = ll.load_rules(EXAMPLE)

    def scan(self, text, name="doc.md"):
        return ll.scan_text(name, text, self.rules)

    def test_clean_text(self):
        self.assertEqual(self.scan("Use a 2 s fade.\nAll good.\n"), [])

    def test_hit_has_line_and_id(self):
        self.assertEqual(self.scan("ok\nadd a short fade at the end\n")[0][:2], (2, "L-001"))

    def test_lookahead_rule(self):
        self.assertEqual(self.scan("This is ready to ship.\n")[0][1], "L-002")
        self.assertEqual(self.scan("Ready to ship once the lyrics gate passes.\n"), [])

    def test_files_glob_limits_rule(self):
        self.assertEqual(self.scan("short fade", name="script.py"), [])

    def test_suppression_same_line_and_line_above(self):
        self.assertEqual(self.scan("short fade  lint-ignore: L-001 quoting the banned phrase\n"), [])
        self.assertEqual(self.scan("lint-ignore: L-001 quoting it\nshort fade\n"), [])

    def test_suppression_without_reason_is_a_finding(self):
        out = self.scan("short fade lint-ignore: L-001\n")
        self.assertIn("SUPPRESS", [f[1] for f in out])
        self.assertIn("L-001", [f[1] for f in out])

    def test_suppression_of_unknown_rule_is_a_finding(self):
        self.assertEqual(self.scan("x lint-ignore: L-999 because\n")[0][1], "SUPPRESS")

    def test_rule_validation(self):
        with tempfile.TemporaryDirectory() as d:
            def write(obj):
                p = os.path.join(d, "r.json")
                with open(p, "w", encoding="utf-8") as f:
                    json.dump(obj, f)
                return p
            for bad in ([], {}, [{"id": "X-1", "pattern": "a"}],
                        [{"id": "X-1", "pattern": "(", "message": "m", "lesson": "l", "incident": "i"}]):
                with self.assertRaises(ll.RuleError):
                    ll.load_rules(write(bad))
            good = {"id": "X-1", "pattern": "a", "message": "m", "lesson": "l", "incident": "i"}
            with self.assertRaises(ll.RuleError):
                ll.load_rules(write([good, dict(good)]))

    def test_cli_scans_directory_and_summarises(self):
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, "a.md"), "w", encoding="utf-8") as f:
                f.write("short fade here\n")
            with open(os.path.join(d, "bin.dat"), "wb") as f:
                f.write(b"\xff\xfe\x00\x01")
            buf = io.StringIO()
            with redirect_stdout(buf):
                code = ll.main([EXAMPLE, d, "--summary"])
        self.assertEqual(code, 1)
        out = buf.getvalue()
        self.assertIn("[L-001]", out)
        self.assertIn("L-002: 0 hit(s)  <- dead rule?", out)

    def test_cli_bad_rules_exit_2(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            self.assertEqual(ll.main([os.path.join(HERE, "nope.json"), "."]), 2)

class NothingScannedTests(unittest.TestCase):
    """A run that looked at nothing must not say PASS."""

    def run_cli(self, *paths):
        with redirect_stdout(io.StringIO()) as buf:
            code = ll.main([EXAMPLE] + list(paths))
        return code, buf.getvalue()

    def test_missing_path_exit_2(self):
        with tempfile.TemporaryDirectory() as d:
            code, out = self.run_cli(os.path.join(d, "no_dir"))
            self.assertEqual(code, 2, out)
            self.assertNotIn("PASS", out)
            pathlib.Path(d, "a.md").write_text("fine\n", encoding="utf-8")
            self.assertEqual(self.run_cli(d, os.path.join(d, "typo.md"))[0], 2)

    def test_empty_folder_and_unreadable_named_file_exit_2(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(self.run_cli(d)[0], 2)
            p = pathlib.Path(d, "bin.md")
            p.write_bytes(b"\xff\xfe\x00\x01")
            self.assertEqual(self.run_cli(str(p))[0], 2)

    def test_a_folder_with_only_a_blank_page_exits_2(self):
        for blank in (b"", b" \r\n\t\n", b"\xef\xbb\xbf"):
            with self.subTest(blank=blank), tempfile.TemporaryDirectory() as d:
                pathlib.Path(d, "a.md").write_bytes(blank)
                code, out = self.run_cli(d)
                self.assertEqual((code, "PASS" in out.replace("nothing passed", "")), (2, False), out)
                pathlib.Path(d, "b.md").write_text("fine\n", encoding="utf-8")
                self.assertEqual(self.run_cli(d)[0], 0)             # a blank page beside a real one is no fault

class UndecodableTests(unittest.TestCase):
    run_cli = NothingScannedTests.run_cli

    def test_wide_text_in_a_folder_exit_2_and_is_named(self):
        for codec in ("utf-16", "utf-16-le", "utf-16-be", "utf-32"):
            with tempfile.TemporaryDirectory() as d:
                pathlib.Path(d, "ok.md").write_bytes(b"fine\n")
                pathlib.Path(d, "wide.md").write_bytes("short fade here\n".encode(codec))
                code, out = self.run_cli(d)
                self.assertEqual(code, 2, (codec, out))
                self.assertIn("wide.md", out)

    def test_windows_1252_is_checked_not_skipped(self):
        with tempfile.TemporaryDirectory() as d:
            pathlib.Path(d, "ok.md").write_bytes(b"fine\n")
            pathlib.Path(d, "old.md").write_bytes("caf\u00e9: short fade\n".encode("cp1252"))
            code, out = self.run_cli(d)
            self.assertEqual(code, 1, out)
            self.assertIn("old.md", out)


if __name__ == "__main__":
    unittest.main()
