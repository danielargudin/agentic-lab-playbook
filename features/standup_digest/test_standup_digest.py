import datetime
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import standup_digest as sd  # noqa: E402

NOW = datetime.datetime(2026, 1, 10, 12, 0, tzinfo=datetime.timezone.utc)


def ago(h):
    return (NOW - datetime.timedelta(hours=h)).strftime("%Y-%m-%dT%H:%M:%SZ")


def row(i, state, h, **kw):
    return dict({"id": i, "lane": "demo", "title": "task " + i, "state": state, "updated_at": ago(h)}, **kw)


class StandupDigestTests(unittest.TestCase):
    def test_classification(self):
        self.assertEqual(sd.classify(row("a", "landed", 3), NOW), "landed")
        self.assertEqual(sd.classify(row("a", "landed", 100), NOW), "old")
        self.assertEqual(sd.classify(row("a", "needs_owner", 100), NOW), "owner")
        self.assertEqual(sd.classify(row("a", "stuck", 2), NOW), "stuck")
        self.assertEqual(sd.classify(row("a", "in_progress", 30), NOW), "stale")
        self.assertEqual(sd.classify(row("a", "in_progress", 1), NOW), "progress")

    def test_stale_boundary_is_configurable(self):
        r = row("a", "in_progress", 10)
        self.assertEqual(sd.classify(r, NOW, stale_hours=8), "stale")
        self.assertEqual(sd.classify(r, NOW, stale_hours=12), "progress")

    def test_missing_or_bad_timestamp_is_stale_not_fresh(self):
        self.assertEqual(sd.classify({"id": "x", "state": "in_progress"}, NOW), "stale")
        self.assertEqual(sd.classify({"id": "x", "state": "in_progress", "updated_at": "yesterday"}, NOW), "stale")
        self.assertEqual(sd.classify({"id": "x", "state": "landed"}, NOW), "old")

    def test_render_sections_and_ask(self):
        rows = [row("L1", "landed", 2), row("O1", "needs_owner", 5, ask="Approve spend?"),
                row("S1", "stuck", 1, note="waiting on login"), row("T1", "in_progress", 50)]
        text = sd.render(rows, NOW)
        self.assertIn("## LANDED (last 24h) (1)", text)
        self.assertIn("Approve spend?", text)
        self.assertIn("## STALE (no update in 24h, or age unknown) (1)", text)
        self.assertIn("waiting on login", text)
        self.assertIn("## IN PROGRESS (0)\n- none", text)

    def test_load_rows_from_folder_with_bad_file(self):
        with tempfile.TemporaryDirectory() as d:
            for name, payload in (("one.json", json.dumps(row("a", "landed", 1))),
                                  ("two.json", json.dumps([row("b", "stuck", 1), row("c", "stuck", 2)])),
                                  ("bad.json", "{nope")):
                with open(os.path.join(d, name), "w", encoding="utf-8") as f:
                    f.write(payload)
            rows, errs = sd.load_rows(d)
            self.assertEqual(len(rows), 3)
            self.assertEqual(len(errs), 1)
            self.assertIn("UNREADABLE STATUS FILES (1)", sd.render(rows, NOW, errors=errs))


if __name__ == "__main__":
    unittest.main()
