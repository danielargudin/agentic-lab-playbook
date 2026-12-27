import contextlib
import io
import pathlib
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import handoff_bundle as hb  # noqa: E402


def write(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(data)


class HandoffBundleTests(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.root = d.name
        self.src = os.path.join(self.root, "src")
        write(os.path.join(self.src, "a.txt"), b"alpha")
        write(os.path.join(self.src, "sub", "b.txt"), b"bravo")

    def build(self, name="b1", **kw):
        return hb.build(self.src, os.path.join(self.root, name), name,
                        created="2026-01-01T00:00:00Z", **kw)

    def test_build_writes_all_metadata_files(self):
        m = self.build()
        out = os.path.join(self.root, "b1")
        for f in ("manifest.json", "hashes.tsv", "STATUS.md", "NEEDS-OWNER.md", "payload/a.txt", "payload/sub/b.txt"):
            self.assertTrue(os.path.exists(os.path.join(out, f)), f)
        self.assertEqual(m["sequence"], 1)
        self.assertEqual(len(m["files"]), 2)

    def test_verify_dir_passes_then_detects_tamper(self):
        self.build()
        out = os.path.join(self.root, "b1")
        self.assertEqual(hb.verify_dir(out), (True, []))
        write(os.path.join(out, "payload", "a.txt"), b"tampered")
        ok, problems = hb.verify_dir(out)
        self.assertFalse(ok)
        self.assertIn("hash mismatch: payload/a.txt", problems)

    def test_verify_detects_missing_file(self):
        self.build()
        out = os.path.join(self.root, "b1")
        os.remove(os.path.join(out, "payload", "sub", "b.txt"))
        self.assertIn("missing: payload/sub/b.txt", hb.verify_dir(out)[1])

    def test_cumulative_diff_and_parent_hash(self):
        self.build("b1")
        write(os.path.join(self.src, "a.txt"), b"alpha2")
        write(os.path.join(self.src, "c.txt"), b"new")
        os.remove(os.path.join(self.src, "sub", "b.txt"))
        m = self.build("b2", previous=os.path.join(self.root, "b1"))
        self.assertEqual(m["sequence"], 2)
        self.assertEqual(m["diff"], {"added": ["c.txt"], "changed": ["a.txt"], "removed": ["sub/b.txt"]})
        self.assertEqual(len(m["parent_manifest_sha256"]), 64)

    def test_refuses_to_overwrite_existing_bundle(self):
        self.build()
        with self.assertRaises(FileExistsError):
            self.build()

    def test_skeletons_are_flagged_until_filled(self):
        self.build()
        out = os.path.join(self.root, "b1")
        self.assertEqual(hb.unfilled(out), ["STATUS.md", "NEEDS-OWNER.md"])
        for f in ("STATUS.md", "NEEDS-OWNER.md"):
            write(os.path.join(out, f), b"# filled\n- nothing\n")
        self.assertEqual(hb.unfilled(out), [])

    def test_zip_verified_by_repo_verifier(self):
        zp = os.path.join(self.root, "b1.zip")
        self.build(zip_path=zp)
        ok, lines = hb.verify_zip(zp, check_all=True)
        self.assertTrue(ok, "\n".join(lines))

    def test_hashes_tsv_format(self):
        self.build()
        rows = pathlib.Path(os.path.join(self.root, "b1", "hashes.tsv")).read_text(encoding="utf-8").splitlines()
        self.assertEqual(len(rows), 2)
        self.assertEqual(len(rows[0].split("\t")[0]), 64)

    def test_a_bundle_without_a_file_is_not_a_pass(self):
        """A mistyped source folder gave a bundle of no files, and `verify` passed it."""
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            hb.main(["build", os.path.join(self.root, "no-such-folder"), os.path.join(self.root, "b0"), "--name", "b0"])
            code = hb.main(["verify", os.path.join(self.root, "b0")])
        self.assertEqual((code, "RESULT: PASS" in out.getvalue()), (1, False))

    def test_cli_verify(self):
        self.build()
        with contextlib.redirect_stdout(io.StringIO()):
            rc = hb.main(["verify", os.path.join(self.root, "b1")])
        self.assertEqual(rc, 0)

class UndecodableTests(unittest.TestCase):
    def test_wide_status_file_is_not_accepted(self):
        import tempfile
        for codec in ("utf-16", "utf-16-le", "utf-16-be", "utf-32"):
            with tempfile.TemporaryDirectory() as d:
                src, out = os.path.join(d, "src"), os.path.join(d, "out")
                os.makedirs(src)
                with open(os.path.join(src, "a.txt"), "w", encoding="utf-8") as f:
                    f.write("x")
                hb.build(src, out, "n")
                with open(os.path.join(out, "STATUS.md"), "wb") as f:
                    f.write("- TODO\n".encode(codec))
                ok, problems = hb.verify_dir(out)
                self.assertFalse(ok, codec)
                self.assertIn("STATUS.md", " ".join(problems))


if __name__ == "__main__":
    unittest.main()
