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

class BypassTests(unittest.TestCase):
    def banned(self, text):
        return any("banned" in r for r in pl.lint(text, "short", RULES))

    def test_banned_phrase_with_line_break_invisible_or_full_width(self):
        self.assertTrue(self.banned(OK + " We have guaranteed\nresults."))
        self.assertTrue(self.banned(OK + " A game-\u200bchanger."))
        self.assertTrue(self.banned(OK + " A game-\u00adchan\ufe0fger."))
        self.assertTrue(self.banned(OK + " A \uff47ame-changer."))
        self.assertTrue(self.banned(OK + " guaranteed\u3164results"))
        self.assertTrue(self.banned(OK + " guaran\u3164teed results"))

    def test_placeholder_split_by_invisible_character(self):
        self.assertTrue(any("placeholder" in r for r in pl.lint(OK + " TO\u200bDO", "short", RULES)))

    def test_misspelt_or_wrong_setting_is_a_rules_error(self):
        for bad in ({"platforms": {"p": {"max_char": 280}}},
                    {"banned_phrase": ["x"], "platforms": {"p": {}}},
                    {"platforms": {"p": {"max_chars": "280"}}},
                    {"banned_phrases": "x", "platforms": {"p": {}}}):
            with self.assertRaises(pl.RulesError, msg=repr(bad)):
                pl.lint("hello", "p", bad)
        self.assertEqual(pl.lint("hello", "p", {"_note": "n", "platforms": {"p": {"_why": "n"}}}), [])

    def test_non_latin_hashtags_counted(self):
        self.assertEqual(pl.hashtags("\u00e9t\u00e9 #\u00e9t\u00e9 #\u65e5\u672c \uff03ops #12"),
                         ["\u00e9t\u00e9", "\u65e5\u672c", "ops"])
        self.assertTrue(any("over maximum" in r for r in pl.lint(OK + " #\u00e9t\u00e9 #\u65e5\u672c", "short", RULES)))


class HashtagUrlTests(unittest.TestCase):
    def test_hashtags_starting_with_www_are_still_counted(self):
        self.assertEqual(pl.hashtags("#www.a #www.b \uff03www.c"), ["www", "www", "www"])
        self.assertEqual(pl.hashtags("see www.example.com/#top"), [])
        self.assertTrue(any("over maximum" in r for r in pl.lint(("word " * 50) + "#a #b #c #d #e #www.f", "long", RULES)))


class ReviewTests(unittest.TestCase):
    def reasons(self, text, platform="short"):
        return pl.lint(text, platform, RULES)

    def test_link_behind_a_hash_is_still_a_link_in_the_body(self):
        self.assertTrue(any("URL" in r for r in self.reasons("Read the full story here today #www.example.com/buy")))

    def test_hashtags_glued_to_a_link_are_counted_and_fragments_are_not(self):
        self.assertEqual(pl.hashtags("https://x.y,#a,#b,#c"), ["a", "b", "c"])
        self.assertEqual(pl.hashtags("(see www.x.y);#d https://x.y/page#top"), ["d"])

    def test_banned_phrase_does_not_match_across_paragraphs(self):
        self.assertEqual(self.reasons("Nothing here is guaranteed.\n\nguaranteed\n \nresults vary by person. #ops"), [])
        self.assertTrue(any("banned" in r for r in self.reasons("We have guaranteed\r\nresults for you. #ops")))

    def test_spanish_todo_is_a_word_not_a_placeholder(self):
        self.assertEqual(self.reasons("Todo el equipo trabajo hoy, con todo el detalle. #ops"), [])
        for bad in ("TODO add the number", "todo: add the number", "price tbd: soon"):
            self.assertTrue(any("placeholder" in r for r in self.reasons(OK + " " + bad)), bad)


class UndecodableTests(unittest.TestCase):
    def test_wide_draft_does_not_pass(self):
        text = "We have guaranteed results for you today, friends. #ops"
        for codec in ("utf-16", "utf-16-le", "utf-16-be", "utf-32"):
            with tempfile.TemporaryDirectory() as d:
                rp, tp = os.path.join(d, "r.json"), os.path.join(d, "t.txt")
                with open(rp, "w", encoding="utf-8") as f:
                    json.dump(RULES, f)
                with open(tp, "wb") as f:
                    f.write(text.encode(codec))
                with redirect_stdout(io.StringIO()):
                    self.assertEqual(pl.main(["--rules", rp, "--platform", "short", "--text-file", tp]), 2, codec)
        self.assertTrue(pl.lint("a\x00 b\x00 c\x00 longer than twenty characters", "short", RULES))


class BadInputCliTests(unittest.TestCase):
    run_cli = CliTests.run_cli

    def test_missing_or_non_utf8_text_file_exit_2(self):
        with tempfile.TemporaryDirectory() as d:
            rp = os.path.join(d, "r.json")
            with open(rp, "w", encoding="utf-8") as f:
                json.dump(RULES, f)
            bad = os.path.join(d, "bad.txt")
            with open(bad, "wb") as f:
                f.write(b"\xff\xfe\x00")
            for path in (os.path.join(d, "no.txt"), bad):
                with redirect_stdout(io.StringIO()):
                    code = pl.main(["--rules", rp, "--platform", "short", "--text-file", path])
                self.assertEqual(code, 2, path)

    def test_empty_text_file_value_does_not_read_standard_input_instead(self):
        with tempfile.TemporaryDirectory() as d:
            rp = os.path.join(d, "r.json")
            with open(rp, "w", encoding="utf-8") as f:
                json.dump(RULES, f)
            old, sys.stdin = sys.stdin, io.StringIO(OK)
            try:
                with redirect_stdout(io.StringIO()) as out:
                    code = pl.main(["--rules", rp, "--platform", "short", "--text-file", ""])
            finally:
                sys.stdin = old
            self.assertEqual(code, 2, out.getvalue())

    def test_misspelt_setting_exit_2(self):
        self.assertEqual(self.run_cli(OK, rules='{"platforms": {"short": {"max_char": 1}}}')[0], 2)


if __name__ == "__main__":
    unittest.main()
