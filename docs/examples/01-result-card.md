# Result card: example 1

One page for the operator. The full walkthrough is [`01-incident-to-gate.md`](01-incident-to-gate.md); every command below is run by `tests/test_examples.py`.

| | |
|---|---|
| **Question it answers** | Did this retro name a mechanism, a wider fix and a check, and does a draft break a written lesson? |
| **Run (retro)** | `python tools/retro_gate.py docs/examples/data/ex1/retro-good.md --root .` |
| **Good looks like** | `RESULT: PASS`, exit code 0. |
| **Bad looks like** | `RESULT: FAIL`, exit code 1, with one line per problem: `root cause stops at a person`, `wider fix is 'n/a'`, `check section names no backticked path or command`. |
| **Run (lint)** | `python tools/lesson_lint.py tools/examples/lesson_rules.json docs/examples/data/ex1/workflow-draft.md --summary` |
| **Lint result on the example** | `RESULT: FAIL (2 finding(s))`, exit code 1: rules `L-001` and `L-002` each hit once. The draft is meant to fail. |
| **If you see FAIL on your own file** | Fix the line named. Do not delete the rule. To keep a deliberate exception, write `lint-ignore: <rule id> <reason>` on that line or the one above. |
| **What a PASS does not mean** | That the root cause is correct, or that the lesson is worth keeping. The gate checks form and cited paths, not truth. |
| **Where it ran** | 2026-12-16, commit `4456aec`, Python 3.14.4, Windows 11, offline. Output matches the walkthrough. |
