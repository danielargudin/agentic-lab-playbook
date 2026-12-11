# preflight_gate

**Problem.** Outward actions go wrong in predictable ways: wrong signed-in account, two posts too close together, text that breaks a rule, a repeat of something already sent. Reminders did not stop them; a check that runs does. See ADR 0007 and the `post-preflight` skill.

**What it does.** A rule-runner. Register named checks, run them against a context dict, get `PASS` or `HOLD` plus the reasons. Fail closed: a check that raises, or lacks the data it needs (identity not read back, last action time unknown), is a HOLD. An empty gate is a HOLD. Built-in factories: `identity_matches`, `spacing_ok(min_minutes)`, `text_lint(rules)`, `not_duplicate(fn)` (plug in a `never_twice` lookup).

**How we use it.** Run immediately before typing or sending, on the exact final text. HOLD means stop and fix, not "try anyway".

**Adopt.**
```python
from preflight_gate import Gate, identity_matches, spacing_ok, text_lint, DEFAULT_RULES
g = Gate().add("identity", identity_matches()).add("spacing", spacing_ok(60)).add("lint", text_lint(DEFAULT_RULES))
print(g.run({"expected_account": "@acme", "observed_account": "acme",
             "last_action_ts": t_last, "now_ts": t_now, "text": draft}).report())
```
Replace `DEFAULT_RULES` with your own; every rule should trace to a lesson (see `lessons_to_gate`).

Test: `python test_preflight_gate.py`
