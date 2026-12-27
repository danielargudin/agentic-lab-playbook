#!/usr/bin/env python3
"""rubric_panel: combine several graders' scores against one rubric, fail closed. Stdlib only.

Input JSON:
{
  "scale": [1, 5],
  "pass_overall": 4.0,
  "min_graders": 2,
  "disagree_spread": 2,
  "criteria": [{"name": "Accuracy", "weight": 2, "min": 3}, {"name": "Clarity"}],
  "grades": [
    {"grader": "reviewer-1", "scores": {"Accuracy": 4, "Clarity": 5}},
    {"grader": "reviewer-2", "scores": {"Accuracy": 4, "Clarity": null}}
  ]
}

Rules (each is covered by a test):
  * A score of null or a missing criterion is NOT READ. It is never counted as 0.
  * A criterion with fewer than `min_graders` readings is UNKNOWN. Any UNKNOWN criterion makes
    the verdict HOLD (a panel that did not read everything has not passed anything).
  * Per criterion the panel value is the MEDIAN (one outlier cannot carry or sink it).
  * If max - min across graders >= `disagree_spread`, the criterion is flagged DISAGREE and the
    verdict is HOLD until a human resolves it.
  * A criterion's median below its own `min` makes the verdict HOLD.
  * Overall = weighted mean of criterion medians (weights default 1). PASS needs overall >=
    `pass_overall`, no UNKNOWN, no DISAGREE, no criterion under its min.
  * Scores outside `scale`, unknown criteria in grades, duplicate graders: input error (exit 2).

  python tools/rubric_panel.py panel.json [--json]
Exit 0 PASS, 1 HOLD, 2 bad input.
"""
import argparse
import json
import statistics
import sys


class PanelError(ValueError):
    pass


def evaluate(spec):
    lo, hi = spec.get("scale", [1, 5])
    min_graders = int(spec.get("min_graders", 2))
    spread_limit = float(spec.get("disagree_spread", 2))
    pass_overall = float(spec.get("pass_overall", 4.0))
    criteria = spec.get("criteria") or []
    if not criteria:
        raise PanelError("rubric has no criteria")
    names = [c["name"] for c in criteria]
    if len(set(names)) != len(names):
        raise PanelError("duplicate criterion names")
    graders = [g.get("grader") for g in spec.get("grades", [])]
    if len(set(graders)) != len(graders):
        raise PanelError("duplicate grader names")
    readings = {n: [] for n in names}
    for g in spec.get("grades", []):
        for crit, val in g.get("scores", {}).items():
            if crit not in readings:
                raise PanelError("grader %r scored unknown criterion %r" % (g.get("grader"), crit))
            if val is None:
                continue
            if isinstance(val, bool) or not isinstance(val, (int, float)) or not lo <= val <= hi:
                raise PanelError("grader %r: %r score %r outside scale %s-%s" % (g.get("grader"), crit, val, lo, hi))
            readings[crit].append(val)
    rows, reasons = [], []
    total_w = acc = 0.0
    for c in criteria:
        vals = readings[c["name"]]
        row = {"name": c["name"], "n": len(vals), "scores": sorted(vals)}
        w = float(c.get("weight", 1))
        if len(vals) < min_graders:
            row.update(median=None, status="UNKNOWN")
            reasons.append("%s: %d reading(s), need %d" % (c["name"], len(vals), min_graders))
        else:
            med = statistics.median(vals)
            row.update(median=med, spread=max(vals) - min(vals), status="OK")
            if row["spread"] >= spread_limit:
                row["status"] = "DISAGREE"
                reasons.append("%s: graders differ by %g" % (c["name"], row["spread"]))
            if "min" in c and med < c["min"]:
                row["status"] = "BELOW_MIN" if row["status"] == "OK" else row["status"]
                reasons.append("%s: median %g under its minimum %g" % (c["name"], med, c["min"]))
            total_w += w
            acc += w * med
        rows.append(row)
    overall = (acc / total_w) if total_w else None
    if overall is None:
        reasons.append("no criterion could be scored")
    elif overall < pass_overall:
        reasons.append("overall %.2f under pass threshold %.2f" % (overall, pass_overall))
    verdict = "PASS" if not reasons else "HOLD"
    return {"verdict": verdict, "overall": overall, "criteria": rows, "reasons": reasons,
            "scored_weight_share": (total_w / sum(float(c.get("weight", 1)) for c in criteria))}


def main(argv=None):
    p = argparse.ArgumentParser(description="aggregate rubric scores from several graders")
    p.add_argument("panel")
    p.add_argument("--json", action="store_true")
    a = p.parse_args(argv)
    try:
        with open(a.panel, encoding="utf-8") as f:
            result = evaluate(json.load(f))
    except (OSError, PanelError, ValueError, KeyError) as e:
        print("INPUT ERROR: %s" % e)
        return 2
    if a.json:
        print(json.dumps(result, indent=2))
    else:
        for r in result["criteria"]:
            med = "UNKNOWN" if r["median"] is None else "%g" % r["median"]
            print("%-24s median %-8s n=%d %s" % (r["name"], med, r["n"], r["status"]))
        print("overall: %s" % ("UNKNOWN" if result["overall"] is None else "%.2f" % result["overall"]))
        for reason in result["reasons"]:
            print("  - " + reason)
        print("RESULT: " + result["verdict"])
    return 0 if result["verdict"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
