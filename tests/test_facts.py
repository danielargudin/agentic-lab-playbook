"""The facts line of the README is counted by docs/facts.py, never typed. These tests hold that.

The README of 2026-12-22 said 227 tests while 235 ran, and a later page gave a split of the tests that did not add
up. Both were typed by hand. Here: the committed block has to equal a fresh count, a block that states another
number fails, and a count that could not be made is exit 2, never a pass.
"""
import contextlib
import io
import os
import re
import sys
import tempfile
import unittest
from unittest import mock

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.join(ROOT, "docs"))
import facts  # noqa: E402

FIXED = {"tests": 41, "tests_in_tests": 30, "tests_in_features": 11, "coverage_floor": 90, "coverage": 95,
         "systems": {"Linux": ["3.9", "3.10"], "Windows": ["3.12"]}, "version": "1.2.3", "released": "2026-01-31",
         "unreleased_sections": 1, "required_imports": [], "optional_imports": [],
         "inside": {"adrs": 1, "skills": 2, "features": 3, "tools": 4, "incidents": 5, "refused": 6, "accepted": 7}}


def run(argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = facts.main(argv)
    return code, out.getvalue() + err.getvalue()


def write(folder, rel, text):
    path = os.path.join(folder, *rel.split("/"))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


class TheCommittedBlock(unittest.TestCase):
    def test_the_readme_states_what_a_fresh_count_gives(self):
        code, said = run(["--check"])
        self.assertEqual(code, 0, said)
        self.assertIn("RESULT: PASS", said)

    def test_the_sections_stand_in_the_order_of_the_sibling_projects(self):
        """The facts line, then the command, then the limits, and only then the method."""
        with open(os.path.join(ROOT, "README.md"), encoding="utf-8") as f:
            text = f.read()
        heads = [x.split(":")[0] for x in re.findall(r"(?m)^## (.+)$", text)]
        self.assertEqual(heads, ["Try it", "What it does not do, and what was never tested", "How it works", "What is inside",
                                 "Check it yourself", "Mistakes and corrections", "How this is made", "Related projects", "Licence"])
        self.assertLess(text.index(facts.START), text.index("\n## Try it"))


class TheOutputShown(unittest.TestCase):
    def test_the_readme_shows_one_line_for_every_incident_row(self):
        """The first command of the README prints one line per row of docs/INCIDENTS.md. The lines shown are those of
        Windows, where one row is skipped. A row added to the page and not to the README fails here."""
        sys.path.insert(0, os.path.join(ROOT, "tests"))
        import test_incidents
        with open(os.path.join(ROOT, "README.md"), encoding="utf-8") as f:
            text = f.read()
        shown = text.split("$ python tests/test_incidents.py\n", 1)[1].split("```", 1)[0].splitlines()
        expected = ["SKIPPED     %s (only on Linux)" % r["id"] if r["id"] in test_incidents.LINUX_ONLY else "PROVEN      " + r["id"]
                    for r in test_incidents.rows()]
        self.assertEqual(shown, expected)


class CheckAndWrite(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = self.tmp.name
        patch = mock.patch.object(facts, "build", return_value=FIXED)
        patch.start()
        self.addCleanup(patch.stop)
        self.block = facts.render(FIXED)

    def readme(self, text):
        write(self.root, "README.md", text)

    def test_an_equal_block_passes(self):
        self.readme("# x\n\n" + self.block + "\n\nmore\n")
        self.assertEqual(run(["--root", self.root, "--check"])[0], 0)

    def test_another_number_in_the_block_fails(self):
        self.readme("# x\n\n" + self.block.replace(": 41 tests", ": 40 tests") + "\n")
        code, said = run(["--root", self.root, "--check"])
        self.assertEqual(code, 1, said)
        self.assertIn("RESULT: FAIL", said)
        self.assertNotIn("RESULT: PASS", said)

    def test_a_readme_without_the_block_is_exit_2_not_a_pass(self):
        for text in ("# x\n", "# x\n" + facts.START + "\n", "# x\n" + facts.END + "\n" + facts.START + "\n",
                     self.block + "\n" + self.block + "\n"):
            self.readme(text)
            for flag in ("--check", "--write"):
                code, said = run(["--root", self.root, flag])
                self.assertEqual(code, 2, (flag, text[:40]))
                self.assertNotIn("RESULT: PASS", said)

    def test_a_missing_readme_or_root_is_exit_2(self):
        self.assertEqual(run(["--root", self.root, "--check"])[0], 2)
        for value in ("", "  ", os.path.join(self.root, "no-such-folder")):     # an unset shell variable
            self.assertEqual(run(["--root", value, "--check"])[0], 2, value)

    def test_write_replaces_the_block_and_nothing_else(self):
        self.readme("# x\n\nabove\n\n" + facts.START + "\nold text\n" + facts.END + "\n\nbelow\n")
        self.assertEqual(run(["--root", self.root, "--write"])[0], 0)
        with open(os.path.join(self.root, "README.md"), encoding="utf-8") as f:
            self.assertEqual(f.read(), "# x\n\nabove\n\n" + self.block + "\n\nbelow\n")
        self.assertEqual(run(["--root", self.root, "--check"])[0], 0)

    def test_every_counted_value_is_in_the_block(self):
        for value in (": 41 tests", "measures 95% line", "fails under 90%", "Linux (Python 3.9, 3.10) and Windows (Python 3.12)",
                      "1.2.3 on 2026-01-31", "after it, not released: 1;", "no dependencies, Python 3.9 or newer",
                      "(30 in `tests/`, 11 in `features/`)", "1 architecture decision records", "2 `SKILL.md` files",
                      "3 reference programs", "4 command-line tools", "5 faults of the code listed",
                      "6 refused and 7 accepted cases"):
            self.assertIn(value, self.block)

    def test_an_import_from_outside_is_named_in_the_block(self):
        block = facts.render(dict(FIXED, required_imports=["tools/a.py: requests"], optional_imports=["tests/t.py: yaml"]))
        self.assertIn("needs packages from outside the standard library (tools/a.py: requests)", block)
        self.assertIn("used only if installed: yaml in tests/t.py", block)
        self.assertNotIn("no dependencies", block)


class TheSources(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = self.tmp.name

    def test_the_real_workflow_file_is_read_whole(self):
        floor, systems = facts.workflow(ROOT)
        with open(os.path.join(ROOT, ".github", "workflows", "tests.yml"), encoding="utf-8") as f:
            text = f.read()
        self.assertEqual(sum(len(v) for v in systems.values()), text.count("- {os:"))
        self.assertIn("--fail-under=%d" % floor, text)

    def test_the_coverage_is_the_one_given_or_the_one_that_the_readme_states(self):
        write(self.root, "README.md", "# x\n\nCI measures 12% line\n\n" + facts.render(FIXED) + "\n")
        self.assertEqual(facts.stated_coverage(self.root), 95)
        with mock.patch.multiple(facts, tests=lambda r: (1, 1, 0), workflow=lambda r: (90, {}), release=lambda r: ("1", "2", 0),
                                 other_imports=lambda r: ([], []), inside=lambda r: {}):
            self.assertEqual([facts.build(self.root)["coverage"], facts.build(self.root, 94)["coverage"]], [95, 94])
        write(self.root, "README.md", "# x\n")
        with self.assertRaises(facts.CannotCount):
            facts.stated_coverage(self.root)

    def test_two_coverage_floors_or_no_matrix_cannot_be_counted(self):
        for text in ("run: coverage report --fail-under=90\n",
                     '- {os: ubuntu-latest, python: "3.12"}\n--fail-under=90\n--fail-under=80\n'):
            write(self.root, ".github/workflows/tests.yml", text)
            with self.assertRaises(facts.CannotCount):
                facts.workflow(self.root)

    def test_changelog_and_citation_have_to_agree(self):
        write(self.root, "CHANGELOG.md", "# Changelog\n\n## Unreleased - 2026-02-01\n- x\n\n## 1.2.3 - 2026-01-31\n- y\n")
        write(self.root, "CITATION.cff", "version: 1.2.3\n")
        self.assertEqual(facts.release(self.root), ("1.2.3", "2026-01-31", 1))
        write(self.root, "CITATION.cff", "version: 1.2.2\n")
        with self.assertRaises(facts.CannotCount):
            facts.release(self.root)
        write(self.root, "CHANGELOG.md", "# Changelog\n\n## Unreleased\n- x\n")
        with self.assertRaises(facts.CannotCount):
            facts.release(self.root)

    def test_imports_from_outside_are_found_and_optional_ones_told_apart(self):
        write(self.root, "tools/a.py", "import os, json\nimport requests\nfrom b import thing\nfrom . import c\n")
        write(self.root, "tools/b.py", "thing = 1\n")
        write(self.root, "tests/test_a.py", "import a\ntry:\n    import yaml\nexcept ImportError:\n    yaml = None\n"
                                           "try:\n    import numpy\nexcept ValueError:\n    pass\n")
        self.assertEqual(facts.other_imports(self.root), (["tests/test_a.py: numpy", "tools/a.py: requests"],
                                                          ["tests/test_a.py: yaml"]))

    def test_this_repository_needs_nothing_from_outside(self):
        self.assertEqual(facts.other_imports(ROOT)[0], [])

    def test_a_test_file_that_does_not_load_is_not_counted_as_one_test(self):
        write(self.root, "tests/test_ok.py", "import unittest\nclass T(unittest.TestCase):\n    def test_a(self): pass\n")
        self.assertEqual(facts.tests(self.root), (1, 1, 0))
        write(self.root, "tests/test_broken.py", "import no_such_module_anywhere\n")
        with self.assertRaises(facts.CannotCount):
            facts.tests(self.root)

    def test_no_tests_at_all_cannot_be_counted(self):
        os.makedirs(os.path.join(self.root, "tests"))
        with self.assertRaises(facts.CannotCount):
            facts.tests(self.root)

    def inventory(self, without=None):
        for rel in ("docs/adr/0001-a.md", "skills/a/SKILL.md", "features/a/a.py", "tools/a.py"):
            if not rel.startswith(without or "-"):
                write(self.root, rel, "x\n")
        write(self.root, "docs/INCIDENTS.md", "| Id |\n|---|\n" + ("" if without == "docs/INCIDENTS.md" else "| `one` | x |\n"))
        write(self.root, "docs/REFUSALS.md", "| Guard | Case | Exit | It prints |\n|---|---|---|---|\n" + (
            "" if without == "docs/REFUSALS.md" else "| `a.py` | good | 0 | `PASS` |\n| `a.py` | bad | 1 | `x` |\n"))

    def test_a_missing_folder_or_an_empty_table_is_not_a_count_of_zero(self):
        """Without docs/adr the script wrote "0 architecture decision records", and --check passed that."""
        for without in ("docs/adr", "skills", "features", "tools", "docs/INCIDENTS.md", "docs/REFUSALS.md"):
            with self.subTest(without), tempfile.TemporaryDirectory() as self.root:
                self.inventory(without)
                with self.assertRaises(facts.CannotCount):
                    facts.inside(self.root)
        with tempfile.TemporaryDirectory() as self.root:
            self.inventory()
            self.assertEqual(set(facts.inside(self.root).values()), {1})

    def test_rows_of_the_refusal_table_are_split_by_exit_code(self):
        self.inventory()
        write(self.root, "docs/REFUSALS.md", "| Guard | Case | Exit | It prints |\n|---|---|---|---|\n"
                                           "| `a.py` | good | 0 | `PASS` |\n| `a.py` | bad | 1 | `x` |\n| `a.py` | worse | 2 | `y` |\n")
        write(self.root, "docs/INCIDENTS.md", "| Id |\n|---|\n| `one` | x |\n")
        got = facts.inside(self.root)
        self.assertEqual((got["refused"], got["accepted"], got["incidents"]), (2, 1, 1))


if __name__ == "__main__":
    unittest.main()
