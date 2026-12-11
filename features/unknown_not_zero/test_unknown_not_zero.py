import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import unknown_not_zero as uz  # noqa: E402


class UnknownNotZeroTests(unittest.TestCase):
    def test_missing_prints_unknown_not_zero(self):
        m = uz.Metric("views")
        self.assertEqual(m.render_value(), "UNKNOWN")
        self.assertNotIn("0", m.render_value())

    def test_real_zero_with_source_prints_zero(self):
        m = uz.Metric("sales", 0, "shop export", "2026-01-01")
        self.assertEqual(m.render_value(), "0")
        self.assertEqual(m.render_source(), "shop export @ 2026-01-01")

    def test_number_without_source_is_flagged(self):
        m = uz.Metric("likes", 12)
        self.assertTrue(m.render_value().startswith("UNSOURCED"))
        self.assertEqual(m.status, "unsourced")

    def test_unit_rendered(self):
        self.assertEqual(uz.Metric("len", 3, "tape", unit="min").render_value(), "3 min")

    def test_total_is_floor_when_parts_unknown(self):
        ms = [uz.Metric("a", 5, "s"), uz.Metric("b"), uz.Metric("c", 2, "s")]
        self.assertEqual(uz.total(ms), "total: >= 7 (+1 UNKNOWN)")

    def test_total_exact_when_all_known(self):
        self.assertEqual(uz.total([uz.Metric("a", 1, "s"), uz.Metric("b", 2, "s")]), "total: 3")

    def test_total_all_unknown(self):
        self.assertIn("UNKNOWN", uz.total([uz.Metric("a"), uz.Metric("b", 4)]))
        self.assertNotIn(": 0", uz.total([uz.Metric("a")]))

    def test_unsourced_numbers_not_counted_in_total(self):
        self.assertEqual(uz.total([uz.Metric("a", 9), uz.Metric("b", 1, "s")]), "total: >= 1 (+1 UNKNOWN)")

    def test_table_has_every_row_and_source_column(self):
        t = uz.render_table([uz.Metric("a", 1, "src1"), uz.Metric("b")])
        self.assertIn("src1", t)
        self.assertIn("UNKNOWN", t)
        self.assertEqual(len(t.splitlines()), 4)


if __name__ == "__main__":
    unittest.main()
