import contextlib
import io
import pathlib
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lessons_to_gate as lg  # noqa: E402


class LessonsToGateTests(unittest.TestCase):
    def test_single_line_comments_pass(self):
        self.assertEqual(lg.run_lints("one\n---\ntwo\n---\n\nthree\n"), [])

    def test_multi_line_comment_fails_with_line_number(self):
        f = lg.run_lints("ok\n---\nline a\nline b\n")
        self.assertEqual(len(f), 1)
        self.assertEqual((f[0].lesson_id, f[0].line), ("L-001", 3))

    def test_blank_lines_inside_block_do_not_hide_a_split(self):
        f = lg.run_lints("line a\n\nline b\n")
        self.assertEqual(len(f), 1)

    def test_empty_draft_passes(self):
        self.assertEqual(lg.run_lints(""), [])

    def test_cli_an_empty_draft_is_not_a_pass(self):
        with tempfile.TemporaryDirectory() as folder:
            draft = os.path.join(folder, "draft.txt")
            with open(draft, "w", encoding="utf-8") as f:
                f.write(" \n")
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                code = lg.main([draft])
        self.assertEqual((code, "RESULT: PASS" in out.getvalue()), (2, False))

    def test_coverage_lists_prose_only_lessons(self):
        md = pathlib.Path(os.path.join(HERE, "example_lessons.md")).read_text(encoding="utf-8")
        gated, prose = lg.coverage(md)
        self.assertEqual(gated, ["L-001"])
        self.assertEqual(prose, ["L-002"])

    def test_example_bad_draft_file_fails_via_cli(self):
        with contextlib.redirect_stdout(io.StringIO()):
            rc = lg.main([os.path.join(HERE, "example_draft_bad.txt")])
        self.assertEqual(rc, 1)

    def test_register_new_rule(self):
        @lg.lesson("L-TEST", "no shouting")
        def no_shout(text):
            return [lg.Finding("L-TEST", 1, "caps")] if text.isupper() else []
        try:
            self.assertEqual(len(lg.run_lints("HELLO", only={"L-TEST"})), 1)
        finally:
            del lg.REGISTRY["L-TEST"]

class UndecodableTests(unittest.TestCase):
    def test_wide_draft_exit_2(self):
        import tempfile
        for codec in ("utf-16", "utf-16-le", "utf-16-be", "utf-32"):
            with tempfile.TemporaryDirectory() as d:
                p = os.path.join(d, "draft.txt")
                with open(p, "wb") as f:
                    f.write("line one\nline two\n".encode(codec))
                with contextlib.redirect_stdout(io.StringIO()):
                    self.assertEqual(lg.main([p]), 2, codec)


if __name__ == "__main__":
    unittest.main()
