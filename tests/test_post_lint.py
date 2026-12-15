import io
import json
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stdout

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
import post_lint as pl  # noqa: E402

with open(os.path.join(HERE, "..", "tools", "examples", "post_rules.json"), encoding="utf-8") as _f:
    RULES = json.load(_f)

OK = "A calm, specific note about how we fixed a bug in our queue. #ops"


class PostLintTests(unittest.TestCase):
    def test_pass(self):
        self.assertEqual(pl.lint(OK, "short", RULES), [])

    def test_unknown_platform_fails_closed(self):
        self.assertIn("unknown platform", pl.lint(OK, "nowhere", RULES)[0])

    def test_empty_fails(self):
        self.assertEqual(pl.lint("   \n", "short", RULES), ["text is empty"])

    def test_length_limits(self):
        self.assertTrue(any("under minimum" in r for r in pl.lint("too short", "short", RULES)))
        self.assertTrue(any("over maximum" in r for r in pl.lint("x" * 281, "short", RULES)))

    def test_hashtag_counts_and_dedupe(self):
        self.assertTrue(any("over maximum" in r for r in pl.lint(OK + " #a #b", "short", RULES)))
        self.assertTrue(any("duplicate" in r for r in pl.lint(OK + " #Ops", "short", RULES)))
        long_ok = ("word " * 50) + "#a #b"
        self.assertTrue(any("under minimum 3" in r for r in pl.lint(long_ok, "long", RULES)))

    def test_hashtag_regex_ignores_numbers_and_entities(self):
        self.assertEqual(pl.hashtags("issue #12 and &#39; and #real"), ["real"])

    def test_banned_phrase_case_insensitive(self):
        self.assertTrue(any("banned" in r for r in pl.lint(OK + " This is a GAME-CHANGER.", "short", RULES)))

    def test_url_rule_depends_on_platform(self):
        text = OK + " https://example.com/x"
        self.assertTrue(any("URL" in r for r in pl.lint(text, "short", RULES)))
        ok_long = ("word " * 50) + "https://example.com #a #b #c"
        self.assertEqual(pl.lint(ok_long, "long", RULES), [])

    def test_placeholders_caught(self):
        for bad in ("TODO fix", "[VERIFY] number", "hello {{name}}", "Lorem ipsum dolor"):
            self.assertTrue(any("placeholder" in r for r in pl.lint(OK + " " + bad, "short", RULES)), bad)

    def test_required_phrase(self):
        rules = {"platforms": {"p": {"required_phrases": ["Affiliate link"]}}}
        self.assertTrue(pl.lint("hello world", "p", rules))
        self.assertEqual(pl.lint("hello (affiliate link)", "p", rules), [])

    def test_receipt_changes_with_one_character(self):
        self.assertNotEqual(pl.receipt("short", OK), pl.receipt("short", OK + "."))
        self.assertEqual(len(pl.receipt("short", OK)), 12)


class CliTests(unittest.TestCase):
    def run_cli(self, text, platform="short", rules=None):
        with tempfile.TemporaryDirectory() as d:
            rp = os.path.join(d, "r.json")
            with open(rp, "w", encoding="utf-8") as f:
                f.write(rules if rules is not None else json.dumps(RULES))
            tp = os.path.join(d, "t.txt")
            with open(tp, "w", encoding="utf-8") as f:
                f.write(text)
            buf = io.StringIO()
            with redirect_stdout(buf):
                code = pl.main(["--rules", rp, "--platform", platform, "--text-file", tp])
        return code, buf.getvalue()

    def test_pass_prints_receipt(self):
        code, out = self.run_cli(OK)
        self.assertEqual(code, 0)
        self.assertRegex(out, r"RESULT: PASS receipt=[0-9a-f]{12}")

    def test_fail_prints_every_reason(self):
        code, out = self.run_cli("TODO #a #b #c")
        self.assertEqual(code, 1)
        self.assertGreaterEqual(out.count("  - "), 3)

    def test_bad_rules_exit_2(self):
        self.assertEqual(self.run_cli(OK, rules="{not json")[0], 2)
        self.assertEqual(self.run_cli(OK, rules="{}")[0], 2)


if __name__ == "__main__":
    unittest.main()
