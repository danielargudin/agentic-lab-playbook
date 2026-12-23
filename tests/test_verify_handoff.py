import hashlib
import json
import os
import sys
import tempfile
import unittest
import zipfile
from contextlib import redirect_stdout, redirect_stderr
import io

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools"))
import verify_handoff as vh  # noqa: E402


def h(b):
    return hashlib.sha256(b).hexdigest()


FILES = {"a.txt": b"alpha", "sub/b.txt": b"bravo", "sub/c.bin": b"\x00\x01\x02"}


class VerifyHandoffTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def make(self, files, manifest=None, name="z.zip"):
        path = os.path.join(self.tmp.name, name)
        with zipfile.ZipFile(path, "w") as zf:
            for k, v in files.items():
                zf.writestr(k, v)
            for k, v in (manifest or {}).items():
                zf.writestr(k, v)
        return path

    def json_manifest(self, files=FILES, tamper=None):
        rows = [{"path": k, "sha256": h(v)} for k, v in files.items()]
        if tamper:
            for r in rows:
                if r["path"] == tamper:
                    r["sha256"] = h(b"wrong")
        return {"MANIFEST.json": json.dumps(rows)}

    def test_good_zip_json_manifest(self):
        z = self.make(FILES, self.json_manifest())
        ok, lines = vh.verify(z, vh.sha256_file(z), check_all=True)
        self.assertTrue(ok, lines)

    def test_zip_sha_mismatch(self):
        z = self.make(FILES, self.json_manifest())
        ok, lines = vh.verify(z, "0" * 64)
        self.assertFalse(ok)
        self.assertTrue(any("mismatch" in l for l in lines))

    def test_an_empty_expected_sha_is_not_skipped(self):
        """`--sha256 "$EXPECTED"` with EXPECTED unset must not mean: do not compare."""
        ok, lines = vh.verify(self.make(FILES, self.json_manifest()), "")
        self.assertFalse(ok, lines)
        self.assertTrue(any("mismatch" in l for l in lines), lines)

    def test_missing_manifest(self):
        z = self.make(FILES)
        ok, lines = vh.verify(z)
        self.assertFalse(ok)
        self.assertTrue(any("no manifest" in l for l in lines))

    def test_tampered_entry_detected(self):
        z = self.make(FILES, self.json_manifest(tamper="sub/b.txt"))
        ok, lines = vh.verify(z, check_all=True)
        self.assertFalse(ok)
        self.assertTrue(any("differ" in l and "sub/b.txt" in l for l in lines))

    def test_missing_entry_detected(self):
        files = dict(FILES)
        man = self.json_manifest(files)
        del files["a.txt"]
        z = self.make(files, man)
        ok, lines = vh.verify(z, check_all=True)
        self.assertFalse(ok)
        self.assertTrue(any("missing from zip" in l and "a.txt" in l for l in lines))

    def test_tsv_sha256sums_format_with_star_and_top_dir(self):
        # manifest paths carry a top-level directory the zip members also have
        files = {"pkg/x.txt": b"xx", "pkg/y.txt": b"yy"}
        tsv = "".join("%s *%s\n" % (h(v), k) for k, v in files.items())
        z = self.make(files, {"pkg/SHA256SUMS.tsv": tsv})
        ok, lines = vh.verify(z, check_all=True)
        self.assertTrue(ok, lines)

    def test_hashes_tsv_path_first_column_order(self):
        tsv = "path\tsha256\n" + "".join("%s\t%s\n" % (k, h(v)) for k, v in FILES.items())
        z = self.make(FILES, {"HASHES.tsv": tsv})
        ok, lines = vh.verify(z, check_all=True)
        self.assertTrue(ok, lines)

    def test_sample_smaller_than_entries_is_repeatable(self):
        files = {"f%02d.txt" % i: ("data%d" % i).encode() for i in range(30)}
        z = self.make(files, self.json_manifest(files))
        ok1, l1 = vh.verify(z, sample=5, seed=7)
        ok2, l2 = vh.verify(z, sample=5, seed=7)
        self.assertTrue(ok1)
        self.assertEqual(l1, l2)
        self.assertTrue(any("random sample of 5" in l for l in l1))

    def test_corrupt_zip_returns_exit_2(self):
        p = os.path.join(self.tmp.name, "bad.zip")
        with open(p, "wb") as f:
            f.write(b"this is not a zip")
        err = io.StringIO()
        with redirect_stderr(err):
            rc = vh.main([p])
        self.assertEqual(rc, 2)

    def test_cli_exit_codes_and_no_execution(self):
        # a member that would be harmful if run; it must only be read as bytes
        files = dict(FILES)
        files["evil.py"] = b"raise SystemExit('executed!')"
        z = self.make(files, self.json_manifest(files))
        out = io.StringIO()
        with redirect_stdout(out):
            rc = vh.main([z, "--sha256", vh.sha256_file(z), "--all"])
        self.assertEqual(rc, 0)
        self.assertIn("RESULT: PASS", out.getvalue())
        with redirect_stdout(io.StringIO()):
            self.assertEqual(vh.main([z, "--sha256", "f" * 64]), 1)

    def test_unsafe_member_name_warned(self):
        files = dict(FILES)
        z = self.make(files, self.json_manifest(files))
        with zipfile.ZipFile(z, "a") as zf:
            zf.writestr("../escape.txt", b"x")
        ok, lines = vh.verify(z, check_all=True)
        self.assertTrue(any(l.startswith("[WARN]") and "unsafe" in l for l in lines))

class UndecodableManifestTests(unittest.TestCase):
    def test_wide_manifest_beside_a_good_one_fails(self):
        import hashlib, tempfile, zipfile
        digest = hashlib.sha256(b"x").hexdigest()
        for codec in ("utf-16", "utf-16-le", "utf-16-be", "utf-32"):
            with tempfile.TemporaryDirectory() as d:
                z = os.path.join(d, "b.zip")
                with zipfile.ZipFile(z, "w") as f:
                    f.writestr("a.txt", "x")
                    f.writestr("HASHES.tsv", digest + "\ta.txt\n")
                    f.writestr("SHA256SUMS.tsv", ("0" * 64 + "\ta.txt\n").encode(codec))
                ok, lines = __import__("verify_handoff").verify(z)
                self.assertFalse(ok, (codec, lines))


if __name__ == "__main__":
    unittest.main()
