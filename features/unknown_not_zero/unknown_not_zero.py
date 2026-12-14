#!/usr/bin/env python3
"""unknown_not_zero: report metrics so a missing measurement never looks like 0.

Rules the renderer enforces:
  * value None  -> prints UNKNOWN (never 0, never blank).
  * value present but no source -> prints the number flagged UNSOURCED, because a
    number nobody can trace is a rumour. (A real 0 with a source prints 0.)
  * every sourced number prints its source and as-of time.
  * totals over metrics with unknowns print as a floor, ">= N (+k UNKNOWN)",
    never as an exact sum.
Standard library only.
"""
import pathlib
import sys

UNKNOWN = "UNKNOWN"


class Metric:
    def __init__(self, name, value=None, source=None, as_of=None, unit=""):
        self.name, self.value, self.source, self.as_of, self.unit = name, value, source, as_of, unit

    @property
    def status(self):
        if self.value is None:
            return "unknown"
        return "ok" if self.source else "unsourced"

    def render_value(self):
        if self.value is None:
            return UNKNOWN
        v = "%s%s" % (self.value, (" " + self.unit) if self.unit else "")
        return v if self.source else "UNSOURCED " + v

    def render_source(self):
        if self.value is None:
            return "no measurement (%s)" % self.source if self.source else "no measurement"
        if not self.source:
            return "no source given"
        return "%s%s" % (self.source, (" @ " + self.as_of) if self.as_of else "")


def total(metrics, label="total"):
    """Return a string; exact only when every part is a sourced number."""
    known = [m.value for m in metrics if m.status == "ok"]
    bad = [m for m in metrics if m.status != "ok"]
    s = sum(known)
    if not metrics:
        return "%s: %s (nothing measured)" % (label, UNKNOWN)
    if not known:
        return "%s: %s (all %d parts missing or unsourced)" % (label, UNKNOWN, len(bad))
    if bad:
        return "%s: >= %s (+%d %s)" % (label, s, len(bad), UNKNOWN)
    return "%s: %s" % (label, s)


def render_table(metrics):
    rows = [("metric", "value", "source")] + [(m.name, m.render_value(), m.render_source()) for m in metrics]
    w = [max(len(r[i]) for r in rows) for i in range(3)]
    lines = []
    for i, r in enumerate(rows):
        lines.append("  ".join(c.ljust(w[j]) for j, c in enumerate(r)).rstrip())
        if i == 0:
            lines.append("  ".join("-" * x for x in w))
    return "\n".join(lines)


def main(argv=None):
    import argparse
    import json
    p = argparse.ArgumentParser(description="render metrics from a JSON list of {name,value,source,as_of,unit}")
    p.add_argument("json_file")
    a = p.parse_args(argv)
    ms = [Metric(**row) for row in json.loads(pathlib.Path(a.json_file).read_text(encoding="utf-8"))]
    print(render_table(ms))
    print(total(ms))
    return 0


if __name__ == "__main__":
    sys.exit(main())
