import io
import contextlib
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools"))
import sha_verify as sv  # noqa: E402

EMPTY = "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"


class ShaVerifyTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = self.tmp.name
        self.put("a.txt", b"alpha")
        self.put("sub/b.txt", b"bravo")

    def put(self, rel, data):
        path = os.path.join(self.root, *rel.split("/"))
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as f:
            f.write(data)

    def test_known_hash(self):
        self.put("empty", b"")
        self.assertEqual(sv.sha256_file(os.path.join(self.root, "empty")), EMPTY)

    def test_create_is_sorted_and_forward_slashed(self):
        text = sv.create(self.root)
        paths = [line.split("  ", 1)[1] for line in text.splitlines()]
        self.assertEqual(paths, ["a.txt", "sub/b.txt"])

    def test_create_skips_sums_file_and_pycache(self):
        self.put("SHA256SUMS", b"x")
        self.put("__pycache__/m.pyc", b"x")
        self.assertNotIn("SHA256SUMS", sv.create(self.root))
        self.assertNotIn("pyc", sv.create(self.root))

    def test_roundtrip_passes(self):
        ok, res = sv.check(sv.create(self.root), self.root)
        self.assertTrue(ok)
        self.assertEqual({s for s, _ in res}, {"OK"})

    def test_tamper_detected(self):
        text = sv.create(self.root)
        self.put("a.txt", b"ALPHA")
        ok, res = sv.check(text, self.root)
        self.assertFalse(ok)
        self.assertIn(("FAILED", "a.txt"), res)

    def test_missing_detected(self):
        text = sv.create(self.root)
        os.remove(os.path.join(self.root, "a.txt"))
        ok, res = sv.check(text, self.root)
        self.assertFalse(ok)
        self.assertIn(("MISSING", "a.txt"), res)

    def test_strict_flags_extra_file(self):
        text = sv.create(self.root)
        self.put("new.txt", b"n")
        self.assertTrue(sv.check(text, self.root)[0])
        ok, res = sv.check(text, self.root, strict=True)
        self.assertFalse(ok)
        self.assertIn(("EXTRA", "new.txt"), res)

    def test_path_traversal_is_unsafe_and_not_opened(self):
        for rel in ("../secret.txt", "/etc/passwd", "C:/x.txt", "a/../../b"):
            ok, res = sv.check("%s  %s\n" % (EMPTY, rel), self.root)
            self.assertFalse(ok)
            self.assertEqual(res[0][0], "UNSAFE", rel)

    def test_empty_sums_file_fails(self):
        ok, res = sv.check("", self.root)
        self.assertFalse(ok)
        self.assertEqual(res[-1][0], "EMPTY")

    def test_malformed_line_fails(self):
        ok, res = sv.check("not a hash line\n", self.root)
        self.assertFalse(ok)
        self.assertEqual(res[0][0], "BADLINE")

    def test_binary_marker_and_comments_accepted(self):
        h = sv.sha256_file(os.path.join(self.root, "a.txt"))
        ok, _ = sv.check("# note\n%s *a.txt\n" % h, self.root)
        self.assertTrue(ok)

    def test_cli_create_then_check(self):
        out = os.path.join(self.root, "SHA256SUMS")
        buf = io.StringIO()
        with redirect_stdout(buf):
            self.assertEqual(sv.main(["create", self.root, "--out", out]), 0)
            self.assertEqual(sv.main(["check", out, "--strict"]), 0)
            with redirect_stderr(io.StringIO()):          # an unset shell variable must not pick a folder
                self.assertEqual(sv.main(["check", out, "--root", ""]), 2)
        self.assertIn("RESULT: PASS", buf.getvalue())
        self.put("a.txt", b"changed")
        buf = io.StringIO()
        with redirect_stdout(buf):
            self.assertEqual(sv.main(["check", out]), 1)
        self.assertIn("RESULT: FAIL", buf.getvalue())


class CreateNothingTests(unittest.TestCase):
    def test_create_on_missing_or_empty_folder_exit_2_and_writes_nothing(self):
        with tempfile.TemporaryDirectory() as d:
            out = os.path.join(d, "SHA256SUMS")
            for folder in (os.path.join(d, "no_such_dir"), d):
                said = io.StringIO()         # the message goes to stderr; a passing run must not show it
                with contextlib.redirect_stdout(io.StringIO()), redirect_stderr(said):
                    self.assertEqual(__import__('sha_verify').main(["create", folder, "--out", out]), 2, folder)
                self.assertIn("INPUT ERROR (nothing written)", said.getvalue(), folder)
                self.assertFalse(os.path.exists(out))


if __name__ == "__main__":
    unittest.main()
