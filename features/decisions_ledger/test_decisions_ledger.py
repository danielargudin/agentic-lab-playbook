import contextlib
import io
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import decisions_ledger as dl  # noqa: E402


class DecisionsLedgerTests(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.led = dl.DecisionsLedger(os.path.join(d.name, "decisions.jsonl"))

    def test_add_assigns_ids_and_keeps_answer_verbatim(self):
        a = self.led.add("Should posts include a link in the body?", "No. Link goes in the first comment only.", "2026-01-02")
        b = self.led.add("Which colour for the banner?", "Teal", "2026-01-03")
        self.assertEqual((a, b), ("D001", "D002"))
        self.assertEqual(self.led.rows()[0]["answer"], "No. Link goes in the first comment only.")

    def test_rephrased_question_matches(self):
        self.led.add("Should posts include a link in the body?", "No.", "2026-01-02")
        hits = self.led.check("can the post body have links included")
        self.assertEqual(hits[0][1]["id"], "D001")

    def test_unrelated_question_does_not_match(self):
        self.led.add("Should posts include a link in the body?", "No.")
        self.assertEqual(self.led.check("what is the render resolution for videos"), [])

    def test_plural_stripping(self):
        self.assertEqual(dl.keywords("Links and posts"), {"link", "post"})

    def test_empty_ledger_and_empty_inputs(self):
        self.assertEqual(self.led.check("anything"), [])
        with self.assertRaises(ValueError):
            self.led.add("", "x")

    def test_best_match_first(self):
        self.led.add("banner colour for the launch page", "Teal")
        self.led.add("banner colour", "Navy")
        hits = self.led.check("banner colour")
        self.assertEqual(hits[0][0], 1.0)
        self.assertEqual(len(hits), 2)

    def test_cli_no_match_exit_code(self):
        with contextlib.redirect_stdout(io.StringIO()):
            rc = dl.main([self.led.path, "check", "nothing here"])
        self.assertEqual(rc, 1)


if __name__ == "__main__":
    unittest.main()
