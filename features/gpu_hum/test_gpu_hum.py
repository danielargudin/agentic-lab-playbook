import pathlib
import io
import os
import sys
import unittest
from contextlib import redirect_stdout

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import gpu_hum as gh  # noqa: E402


class GpuHumTests(unittest.TestCase):
    def test_parse_snapshot_handles_na(self):
        s = gh.parse_snapshot("0, A, 50, 100\n1, B, [N/A], [N/A]\n")
        self.assertEqual(s["0"]["util"], 50)
        self.assertIsNone(s["1"]["util"])
        self.assertIsNone(s["1"]["mem_mb"])

    def test_flag_only_after_n_consecutive(self):
        tr = gh.IdleTracker(threshold=5, consecutive=3)
        idle = {"0": {"name": "A", "util": 1, "mem_mb": 0}}
        self.assertEqual(tr.feed(idle), [])
        self.assertEqual(tr.feed(idle), [])
        self.assertEqual(tr.feed(idle), [("0", "A", 3)])

    def test_busy_sample_resets_streak(self):
        tr = gh.IdleTracker(5, 3)
        idle = {"0": {"name": "A", "util": 1, "mem_mb": 0}}
        busy = {"0": {"name": "A", "util": 80, "mem_mb": 0}}
        tr.feed(idle)
        tr.feed(idle)
        tr.feed(busy)
        self.assertEqual(tr.feed(idle), [])

    def test_unknown_reading_is_not_idle(self):
        tr = gh.IdleTracker(5, 2)
        na = {"0": {"name": "A", "util": None, "mem_mb": None}}
        for _ in range(5):
            self.assertEqual(tr.feed(na), [])
        self.assertEqual(tr.unknown(na), ["0"])

    def test_threshold_is_strict(self):
        tr = gh.IdleTracker(5, 1)
        self.assertEqual(tr.feed({"0": {"name": "A", "util": 5, "mem_mb": 0}}), [])

    def test_fixture_parse_and_cli_dry_run(self):
        path = os.path.join(HERE, "fixture_idle.csv")
        snaps = gh.parse_fixture(pathlib.Path(path).read_text(encoding="utf-8"))
        self.assertEqual(len(snaps), 3)
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = gh.main(["--fixture", path])
        self.assertEqual(code, 1)
        self.assertIn("IDLE: GPU 1", buf.getvalue())
        self.assertNotIn("GPU 0 (", buf.getvalue())


if __name__ == "__main__":
    unittest.main()
