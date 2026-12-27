#!/usr/bin/env python3
"""preflight_gate: run named checks before an outward action; return PASS or HOLD.

Design rules (each earned by a failure mode):
  * Fail closed. A check that raises, or that is missing the data it needs, is a
    HOLD with a reason. Unknown is never PASS.
  * Every check reports a name and a human reason, so a HOLD is actionable.
  * Checks are plain functions of a context dict; the gate has no side effects.

Built-in check factories: identity_matches, spacing_ok, text_lint, not_duplicate.
Standard library only.
"""
import pathlib
import re
import sys


class Result:
    def __init__(self, checks):
        self.checks = checks  # list of (name, ok, reason)

    @property
    def verdict(self):
        return "PASS" if all(ok for _, ok, _ in self.checks) else "HOLD"

    @property
    def reasons(self):
        return ["%s: %s" % (n, r) for n, ok, r in self.checks if not ok]

    def report(self):
        lines = ["[%s] %s: %s" % ("ok" if ok else "XX", n, r) for n, ok, r in self.checks]
        lines.append("VERDICT: " + self.verdict)
        return "\n".join(lines)


class Gate:
    def __init__(self):
        self._checks = []

    def add(self, name, fn):
        self._checks.append((name, fn))
        return self

    def run(self, ctx):
        out = []
        for name, fn in self._checks:
            try:
                ok, reason = fn(ctx)
            except Exception as e:  # fail closed
                ok, reason = False, "check raised %s: %s" % (type(e).__name__, e)
            out.append((name, bool(ok), reason))
        if not out:
            out.append(("gate", False, "no checks registered; an empty gate is not a pass"))
        return Result(out)


def _norm_handle(h):
    return re.sub(r"[\s._\-]+", "", h.strip().lower().lstrip("@"))


def identity_matches(expected_key="expected_account", observed_key="observed_account"):
    """Compare the account the task says with the account actually signed in on screen."""
    def check(ctx):
        exp, obs = ctx.get(expected_key), ctx.get(observed_key)
        if not exp or not obs:
            return False, "identity not read back (expected=%r observed=%r)" % (exp, obs)
        if _norm_handle(exp) != _norm_handle(obs):
            return False, "signed in as %s but the task targets %s" % (obs, exp)
        return True, "signed in as %s" % obs
    return check


def spacing_ok(min_minutes, last_key="last_action_ts", now_key="now_ts"):
    """Timestamps are epoch seconds. last_action_ts None = unknown -> HOLD."""
    def check(ctx):
        last, now = ctx.get(last_key), ctx.get(now_key)
        if last is None or now is None:
            return False, "last action time unknown; read the live account first"
        gap = (now - last) / 60.0
        if gap < min_minutes:
            return False, "only %.0f min since last action (need >= %s)" % (gap, min_minutes)
        return True, "%.0f min since last action" % gap
    return check


def text_lint(rules, text_key="text"):
    """rules: list of (name, regex, message). Any match fails."""
    compiled = [(n, re.compile(rx), m) for n, rx, m in rules]

    def check(ctx):
        text = ctx.get(text_key)
        if not text or not text.strip():
            return False, "no text to lint"
        bad = ["%s (%s)" % (n, m) for n, rx, m in compiled if rx.search(text)]
        return (False, "lint: " + "; ".join(bad)) if bad else (True, "text passes %d rules" % len(compiled))
    return check


def not_duplicate(is_duplicate, text_key="text"):
    """is_duplicate: callable(ctx) -> bool, for example a never_twice ledger lookup."""
    def check(ctx):
        return (False, "duplicate of an earlier action") if is_duplicate(ctx) else (True, "no duplicate found")
    return check


DEFAULT_RULES = [
    ("no-url-in-body", r"https?://", "links belong in a comment, not the body"),
    ("no-double-space-typos", r"\S {3,}\S", "run of spaces"),
]


def main(argv=None):
    import argparse
    import json
    import time
    p = argparse.ArgumentParser(description="preflight gate demo: reads a JSON context file")
    p.add_argument("context_json")
    p.add_argument("--min-minutes", type=float, default=60)
    a = p.parse_args(argv)
    try:
        ctx = json.loads(pathlib.Path(a.context_json).read_text(encoding="utf-8"))
        ctx.setdefault("now_ts", time.time())
    except (OSError, ValueError, AttributeError) as e:      # no file, no JSON, or JSON that is not an object
        print("INPUT ERROR (nothing passed): %s: %s" % (a.context_json, e))
        return 2
    gate = (Gate().add("identity", identity_matches())
            .add("spacing", spacing_ok(a.min_minutes))
            .add("lint", text_lint(DEFAULT_RULES)))
    r = gate.run(ctx)
    print(r.report())
    return 0 if r.verdict == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
