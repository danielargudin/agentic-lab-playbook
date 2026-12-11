# lessons_to_gate

**Problem.** A lesson written as prose did not stop the next recurrence; we kept re-learning it. A lesson counts only when a check exists that would have caught it. See ADR 0002 and the `retro-to-gate` skill.

**What it does.** A skeleton: `Lesson(id, text, rule)`, a `@lesson(...)` decorator that registers a rule `fn(draft_text) -> [Finding]`, `run_lints()`, and `coverage()` which reads a lessons file and lists lessons still `PROSE-ONLY`. One worked rule, L-001 "a comment must be one line": on some platforms a newline in a comment box submits it, so a two-line comment posts as two partial comments. Draft comments are blocks separated by `---`; each block must be one line.

**How we use it.** After every incident the retro produces a lesson and, the same day, a rule plus a failing test for it. Gates run before the outward action (see `preflight_gate`).

**Adopt.**
```
python lessons_to_gate.py example_draft_bad.txt --lessons example_lessons.md   # exit 1, L-001
```
To add a rule: write a failing test first, then a function decorated with `@lesson("L-002", "text")`.

Test: `python test_lessons_to_gate.py`
