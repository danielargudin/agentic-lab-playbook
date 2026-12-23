import io
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stdout

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools"))
import retro_gate as rg  # noqa: E402

GOOD = """# Retro: duplicate comment

## What happened
A retry posted the same comment twice.

## Root cause
The ledger key used the raw account spelling, so "@Acme" and "acme" were different keys.

## Fix
Normalise the account before keying.

## Wider fix
Swept all keyed stores for raw-string keys; found one more, fixed.

## Check that would have caught it
`tests/test_keys.py` asserts both spellings collide; run with `python -m unittest`.
"""


def without(section):
    out, skip = [], False
    for line in GOOD.splitlines():
        if line.startswith("## "):
            skip = line[3:].strip() == section
        if not skip:
            out.append(line)
    return "\n".join(out)


class RetroGateTests(unittest.TestCase):
    def test_good_retro_passes(self):
        self.assertEqual(rg.check_retro(GOOD), [])

    def test_each_missing_section_fails(self):
        for s in rg.SECTIONS:
            reasons = rg.check_retro(without(s))
            self.assertTrue(any("missing section: ## " + s in r for r in reasons), s)

    def test_empty_section_fails(self):
        text = GOOD.replace("Normalise the account before keying.", "")
        self.assertTrue(any("empty section: ## Fix" in r for r in rg.check_retro(text)))

    def test_blame_root_cause_fails(self):
        text = GOOD.replace("The ledger key used the raw account spelling", "Human error: someone forgot")
        self.assertTrue(any("stops at a person" in r for r in rg.check_retro(text)))

    def test_remember_to_is_not_a_check(self):
        text = GOOD.replace("Normalise the account before keying.", "Remember to normalise.")
        # fix text may say that, but the root cause may not; check lives in its own section
        self.assertEqual(rg.check_retro(text), [])
        text = GOOD.replace("The ledger key used", "We should have noticed that the ledger key used")
        self.assertTrue(rg.check_retro(text))

    def test_a_repeated_heading_does_not_hide_the_first_section(self):
        text = GOOD.replace("The ledger key used the raw account spelling", "Human error: someone forgot")
        text += "\n## Root cause\nThe key was built from raw text.\n"
        self.assertTrue(any("stops at a person" in r for r in rg.check_retro(text)))
        self.assertEqual(rg.split_sections("## A\none\n## B\n\n## a\ntwo\n"), {"a": "one\ntwo", "b": ""})
        self.assertEqual(rg.check_retro(GOOD + "\n## Fix\n"), [])              # an empty repeat takes nothing away

    def test_wider_fix_na_fails(self):
        text = GOOD.replace("Swept all keyed stores for raw-string keys; found one more, fixed.", "n/a")
        self.assertTrue(any("wider fix" in r for r in rg.check_retro(text)))

    def test_check_without_backticks_fails(self):
        text = GOOD.replace("`tests/test_keys.py`", "a test").replace("`python -m unittest`", "unittest")
        self.assertTrue(any("backticked" in r for r in rg.check_retro(text)))

    def test_root_verifies_cited_path_exists(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertTrue(any("does not exist" in r for r in rg.check_retro(GOOD, d)))
            os.makedirs(os.path.join(d, "tests"))
            with open(os.path.join(d, "tests", "test_keys.py"), "w") as f:
                f.write("x")
            self.assertEqual(rg.check_retro(GOOD, d), [])

    def test_headings_case_insensitive(self):
        self.assertEqual(rg.check_retro(GOOD.replace("## Root cause", "## ROOT CAUSE")), [])

    def test_cli(self):
        with tempfile.TemporaryDirectory() as d:
            good, bad = os.path.join(d, "g.md"), os.path.join(d, "b.md")
            with open(good, "w", encoding="utf-8") as f:
                f.write(GOOD)
            with open(bad, "w", encoding="utf-8") as f:
                f.write("# nothing\n")
            buf = io.StringIO()
            with redirect_stdout(buf):
                self.assertEqual(rg.main([good]), 0)
                self.assertEqual(rg.main([good, bad]), 1)
            self.assertIn("RESULT: FAIL", buf.getvalue())


if __name__ == "__main__":
    unittest.main()
