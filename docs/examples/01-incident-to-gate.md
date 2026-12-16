# Example 1: from incident to gate

All data here is synthetic (`docs/examples/data/ex1/`). The commands are run by `tests/test_examples.py`, so they cannot silently rot.

Short on time? The one-page [result card](01-result-card.md) lists the commands, what pass and fail look like, and what a pass does not mean.

**Scenario.** An agent retried an action after a missing response, and the same comment went out twice. We want the fix to survive: a retro that cannot end in "be more careful", a lint that catches the same mistake in the next draft.

## Step 1: write the retro and gate it

A retro needs five sections: What happened, Root cause, Fix, Wider fix, and Check that would have caught it. The gate refuses a retro that blames a person, hand-waves the wider fix, or cites no check.

```bash
python tools/retro_gate.py docs/examples/data/ex1/retro-good.md --root .
```
```
PASS docs/examples/data/ex1/retro-good.md
RESULT: PASS
```

`--root .` also verifies that the backticked path the retro cites (`features/never_twice/test_never_twice.py`) exists, so a retro cannot point at a test nobody wrote.

Now the retro that sounds fine but names no mechanism:

```bash
python tools/retro_gate.py docs/examples/data/ex1/retro-bad.md
```
```
FAIL docs/examples/data/ex1/retro-bad.md
  - root cause stops at a person ('Human error'); name the mechanism
  - wider fix is 'n/a'; say what was swept (or 'swept X, none found')
  - check section names no backticked path or command
RESULT: FAIL
```

Exit code is 1, so this works as a CI step or a pre-merge hook.

## Step 2: turn the lesson into a rule

The retro produced a story and a date. Put them in a rules file next to a regex that would have caught the mistake (`tools/examples/lesson_rules.json` has two). Every rule must carry `id`, `pattern`, `message`, `lesson` and `incident`: a rule without its story gets deleted the first time it is inconvenient.

```bash
python tools/lesson_lint.py tools/examples/lesson_rules.json docs/examples/data/ex1/workflow-draft.md --summary
```
```
docs/examples/data/ex1/workflow-draft.md:3 [L-001] a fade under 1 s can read as a black frame on autoplay; state a duration of at least 1 s
docs/examples/data/ex1/workflow-draft.md:4 [L-002] do not call something ready without naming the gate that said so
  L-001: 1 hit(s)
  L-002: 1 hit(s)
RESULT: FAIL (2 finding(s))
```

A deliberate exception is allowed but costs a reason: `lint-ignore: L-001 quoting the banned phrase` on the same line or the line above. A suppression with no reason, or naming a rule that does not exist, is itself a finding. `--summary` lists rules with zero hits so dead rules are visible.

## Step 3: keep the repo itself honest

```bash
python tools/repo_check.py . --claim "(\d+) architecture decision records=docs/adr/[0-9]*.md"
```

This fails if a doc says a number that disagrees with the files (and flags broken relative links and private-looking strings). It is how this repository stops its own README drifting.

## What this does and does not give you

- It gives you a retro format that cannot end at "be more careful", and a lint that carries the incident with it.
- It does **not** know whether your root cause is correct. A confident wrong mechanism passes the gate. A human or a red-seat review ([ADR 0006](../adr/0006-red-seat-panels-for-public-output.md)) still judges that.
- Regexes catch wording, not meaning. Some lessons cannot be mechanised; leave them as labelled prose.
