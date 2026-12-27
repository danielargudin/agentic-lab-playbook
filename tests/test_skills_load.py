"""The skills in a clean clone: a structure check that needs no program and no sign-in, and docs/receipts/skill-load.json,
the list that Claude Code itself printed, which holds only for the files it was made from.

The structure check is not a load. It follows the published format: one folder per skill, a SKILL.md that starts with a
`---` block of simple `key: value` lines, a `name` equal to the folder, a `description`, and a text below."""
import hashlib
import json
import os
import re
import subprocess
import tempfile
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))


def faults(folder, text):
    """Why this SKILL.md would not be read as the skill `folder`; an empty list if nothing was found."""
    block = re.match(r"---\n(.*?)\n---\n(.*)", text, re.S)
    if not block:
        return ["does not start with a --- block"]
    found, keys = [], {}
    for line in block.group(1).split("\n"):
        pair = re.fullmatch(r"([a-z][a-z-]*): (\S.*)", line)
        if not pair:
            found.append("not a simple key: value line: " + line)
        elif ": " in pair.group(2) or " #" in pair.group(2) or pair.group(2)[0] in "[]{}&*!|>'\"%@`,?-":
            found.append("the value of %s needs quotes in YAML" % pair.group(1))
        elif pair.group(1) in keys:
            found.append("%s is given twice" % pair.group(1))
        else:
            keys[pair.group(1)] = pair.group(2)
    if keys.get("name") != folder:
        found.append("name is not the folder name")
    if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", folder) or len(folder) > 64:
        found.append("the name may have small letters, digits and single hyphens, at most 64")
    if not 1 <= len(keys.get("description", "")) <= 1024:
        found.append("description is missing or longer than 1024 characters")
    if not block.group(2).strip():
        found.append("no text below the block")
    return found


class CleanClone(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not os.path.exists(os.path.join(ROOT, ".git")):
            if os.environ.get("CI"):
                raise AssertionError("CI has a repository, so this check must run there")
            raise unittest.SkipTest("no git repository here")
        cls.tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.tmp.cleanup)
        clone = os.path.join(cls.tmp.name, "clone")
        subprocess.run(["git", "clone", "-q", ROOT, clone], check=True, stderr=subprocess.DEVNULL)
        cls.skills = {}
        for name in sorted(os.listdir(os.path.join(clone, "skills"))):
            with open(os.path.join(clone, "skills", name, "SKILL.md"), "rb") as f:
                cls.skills[name] = f.read()

    def test_every_skill_in_a_clean_clone_has_the_published_structure(self):
        self.assertEqual(len(self.skills), 12)
        self.assertEqual({n: faults(n, raw.decode("utf-8")) for n, raw in self.skills.items()}, {n: [] for n in self.skills})

    def test_the_receipt_is_about_these_files(self):
        """Changed a skill? Then run docs/receipts/skill_load_check.py again with --out."""
        with open(os.path.join(ROOT, "docs", "receipts", "skill-load.json"), encoding="utf-8") as f:
            receipt = json.load(f)
        self.assertEqual(receipt["skills"], {n: hashlib.sha256(raw).hexdigest()[:16] for n, raw in self.skills.items()})
        self.assertIs(receipt["signed_in"], False)
        self.assertEqual(receipt["listed"], {"clone as it is": [], "copied to .claude/skills": list(self.skills),
                                             "--plugin-dir": list(self.skills)})


class TheCheckItself(unittest.TestCase):
    def test_a_broken_skill_file_is_noticed(self):
        good = "---\nname: a-b\ndescription: Does x. Use when y.\n---\n\n# Text\n"
        self.assertEqual(faults("a-b", good), [])
        for bad in (good[4:], good.replace("a-b", "ab"), good.replace("description", "descripton"), good.replace("Does x.", "Does: x."),
                    good.replace("# Text\n", ""), good.replace("Does", "[Does"), good.replace("Does x", "x" * 1025),
                    good.replace("name: a-b", "name: a-b\nname: a-b"), good.replace("name: a-b", "name:\n  a-b")):
            self.assertTrue(faults("a-b", bad), bad[:80])
        self.assertTrue(faults("A_b", good.replace("a-b", "A_b")))


if __name__ == "__main__":
    unittest.main()
