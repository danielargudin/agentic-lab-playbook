import contextlib
import io
import json
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import repo_manifest as rm  # noqa: E402


def run(argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        rc = rm.main(argv)
    return rc, out.getvalue(), err.getvalue()


class ManifestTests(unittest.TestCase):
    def test_committed_manifest_matches_the_repository(self):
        rc, out, _ = run([ROOT, "--check", os.path.join(ROOT, "REPO-MANIFEST.json")])
        self.assertEqual(rc, 0, out)

    def test_inventory_is_complete(self):
        m = rm.build(ROOT)
        self.assertEqual(len(m["adrs"]), 10)
        self.assertEqual(len(m["skills"]), 12)
        self.assertEqual(len(m["features"]), 10)
        self.assertEqual(len(m["tools"]), 12)
        self.assertTrue(all(c["status"] != "UNLABELLED" for c in m["claims"]), "a claim row has no status label")
        self.assertIn("A1", [c["id"] for c in m["claims"]])
        self.assertTrue(all(os.path.exists(os.path.join(ROOT, *e["path"].split("/"))) for e in m["adrs"] + m["skills"]))

    def test_check_fails_when_stale(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "m.json")
            self.assertEqual(run([ROOT, "--write", path])[0], 0)
            with open(path, encoding="utf-8") as f:
                data = json.load(f)
            data["adrs"] = data["adrs"][:-1]
            with open(path, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2)
            self.assertEqual(run([ROOT, "--check", path])[0], 1)

    def test_bad_input_is_exit_2(self):
        self.assertEqual(run([os.path.join(ROOT, "no-such-dir")])[0], 2)
        self.assertEqual(run([ROOT, "--check", os.path.join(ROOT, "no-such-file.json")])[0], 2)
        for flag in ("--check", "--write"):         # an unset shell variable: nothing would be compared
            for value in ("", "  "):
                self.assertEqual(run([ROOT, flag, value])[0], 2, (flag, value))

    def test_empty_directory_gives_an_empty_inventory_not_a_crash(self):
        with tempfile.TemporaryDirectory() as d:
            m = rm.build(d)
            self.assertEqual((m["adrs"], m["skills"], m["features"], m["tools"], m["claims"]), ([], [], [], [], []))
            self.assertIsNone(m["version"])

    def test_unlabelled_claim_is_flagged(self):
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, "CLAIMS-AND-EVIDENCE.md"), "w", encoding="utf-8") as f:
                f.write("| # | Claim | Evidence | Status |\n|---|---|---|---|\n| A1 | x | y | fine |\n")
            self.assertEqual(rm.build(d)["claims"][0]["status"], "UNLABELLED")


if __name__ == "__main__":
    unittest.main()
