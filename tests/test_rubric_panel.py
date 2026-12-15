import copy
import io
import json
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stdout

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools"))
import rubric_panel as rp  # noqa: E402

BASE = {
    "scale": [1, 5], "pass_overall": 4.0, "min_graders": 2, "disagree_spread": 2,
    "criteria": [{"name": "Accuracy", "weight": 2, "min": 3}, {"name": "Clarity"}],
    "grades": [
        {"grader": "r1", "scores": {"Accuracy": 5, "Clarity": 4}},
        {"grader": "r2", "scores": {"Accuracy": 4, "Clarity": 4}},
    ],
}


def spec(**over):
    s = copy.deepcopy(BASE)
    s.update(over)
    return s


class EvaluateTests(unittest.TestCase):
    def test_pass(self):
        r = rp.evaluate(spec())
        self.assertEqual(r["verdict"], "PASS")
        self.assertAlmostEqual(r["overall"], (2 * 4.5 + 4) / 3)

    def test_median_resists_one_outlier(self):
        s = spec()
        s["grades"].append({"grader": "r3", "scores": {"Accuracy": 1, "Clarity": 4}})
        r = rp.evaluate(s)
        acc = [c for c in r["criteria"] if c["name"] == "Accuracy"][0]
        self.assertEqual(acc["median"], 4)
        self.assertEqual(acc["status"], "DISAGREE")
        self.assertEqual(r["verdict"], "HOLD")

    def test_null_is_unknown_not_zero(self):
        s = spec()
        s["grades"][1]["scores"]["Clarity"] = None
        r = rp.evaluate(s)
        clarity = [c for c in r["criteria"] if c["name"] == "Clarity"][0]
        self.assertEqual(clarity["status"], "UNKNOWN")
        self.assertIsNone(clarity["median"])
        self.assertEqual(r["verdict"], "HOLD")
        self.assertAlmostEqual(r["overall"], 4.5)  # computed only from what was read

    def test_missing_criterion_counts_as_not_read(self):
        s = spec()
        del s["grades"][0]["scores"]["Clarity"]
        self.assertEqual(rp.evaluate(s)["verdict"], "HOLD")

    def test_below_overall_threshold_holds(self):
        s = spec(pass_overall=4.9)
        self.assertEqual(rp.evaluate(s)["verdict"], "HOLD")

    def test_below_criterion_min_holds_even_if_overall_high(self):
        s = spec(pass_overall=1)
        s["criteria"][0]["min"] = 5
        r = rp.evaluate(s)
        self.assertEqual(r["verdict"], "HOLD")
        self.assertTrue(any("minimum" in x for x in r["reasons"]))

    def test_weights_matter(self):
        s = spec(pass_overall=1)
        s["grades"] = [{"grader": "a", "scores": {"Accuracy": 5, "Clarity": 1}},
                       {"grader": "b", "scores": {"Accuracy": 5, "Clarity": 1}}]
        s["criteria"][0]["weight"] = 3
        self.assertAlmostEqual(rp.evaluate(s)["overall"], (15 + 1) / 4)

    def test_no_graders_holds(self):
        r = rp.evaluate(spec(grades=[]))
        self.assertEqual(r["verdict"], "HOLD")
        self.assertIsNone(r["overall"])

    def test_input_errors(self):
        bad = spec()
        bad["grades"][0]["scores"]["Accuracy"] = 9
        with self.assertRaises(rp.PanelError):
            rp.evaluate(bad)
        bad = spec()
        bad["grades"][0]["scores"]["Nope"] = 3
        with self.assertRaises(rp.PanelError):
            rp.evaluate(bad)
        bad = spec()
        bad["grades"][1]["grader"] = "r1"
        with self.assertRaises(rp.PanelError):
            rp.evaluate(bad)
        with self.assertRaises(rp.PanelError):
            rp.evaluate(spec(criteria=[]))
        bad = spec()
        bad["grades"][0]["scores"]["Accuracy"] = True
        with self.assertRaises(rp.PanelError):
            rp.evaluate(bad)


class CliTests(unittest.TestCase):
    def run_cli(self, data, *extra):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "panel.json")
            with open(path, "w", encoding="utf-8") as f:
                json.dump(data, f)
            buf = io.StringIO()
            with redirect_stdout(buf):
                code = rp.main([path] + list(extra))
        return code, buf.getvalue()

    def test_exit_codes(self):
        self.assertEqual(self.run_cli(BASE)[0], 0)
        self.assertEqual(self.run_cli(spec(grades=[]))[0], 1)
        bad = spec()
        bad["grades"][0]["scores"]["Accuracy"] = 99
        code, out = self.run_cli(bad)
        self.assertEqual(code, 2)
        self.assertIn("INPUT ERROR", out)

    def test_json_output(self):
        code, out = self.run_cli(BASE, "--json")
        self.assertEqual(json.loads(out)["verdict"], "PASS")


if __name__ == "__main__":
    unittest.main()
