# Start here: ten minutes

You do not need to read the whole repository. Pick the path that matches what you want.

## 0. Check that it runs

```bash
git clone https://github.com/danielargudin/agentic-lab-playbook.git
cd agentic-lab-playbook
python -W error::ResourceWarning -m unittest discover -s tests
```

Expect `Ran 386 tests ... OK`. Use `python3` or `py` if `python` is not on your PATH. The suite has been run locally on Python 3.11, 3.13 and 3.14; CI runs 3.10, 3.12 and 3.13 on Ubuntu and 3.12 on Windows (the facts block of the [README](../README.md#facts) is counted from the CI file). The whole suite takes minutes, not seconds: see the time measured there. For a first check in seconds, run `python tests/test_incidents.py`.

## 1. Choose a path

| I want to... | Read | Run | You should see |
|---|---|---|---|
| Stop agents repeating a mistake | [ADR 0002](adr/0002-lessons-become-gates-not-notes.md), [example 1](examples/01-incident-to-gate.md), [result card](examples/01-result-card.md) | `python tools/retro_gate.py docs/examples/data/ex1/retro-good.md --root .` | `RESULT: PASS`, exit code 0 |
| Let several agents share a task list safely | [ADR 0004](adr/0004-one-chrome-lane-lock-and-single-writer.md), [example 2](examples/02-closure-merge.md) | `python tools/closure_merge.py docs/examples/data/ex2/ledger.jsonl docs/examples/data/ex2/closures-agent-a.jsonl docs/examples/data/ex2/closures-agent-b.jsonl --dry-run` | Exit code 1 and `RESULT: FAIL (dry run, nothing written)`. The FAIL is the demonstration: two closures need a human. Nothing is written. |
| Gate a public post or release before it ships | [ADR 0006](adr/0006-red-seat-panels-for-public-output.md), [example 3](examples/03-publish-gate.md) | `python tools/post_lint.py --rules tools/examples/post_rules.json --platform short --text-file docs/examples/data/ex3/draft-good.txt` | `RESULT: PASS receipt=...`, exit code 0 |
| Avoid double-posting after a retry | [ADR 0007](adr/0007-never-twice-posting-ledger-and-identity-read-back.md), [`features/never_twice`](../features/never_twice/) | `python features/never_twice/test_never_twice.py` | `Ran 18 tests ... OK` |
| Get specialist agents launched, and keep their files in step | [case study](CASE-STUDY-AGENT-ROUTING.md), [`features/agent_roster`](../features/agent_roster/) | `python features/agent_roster/agent_roster.py suggest "Fix the login test"` | `systems-engineer` first |
| Check my own docs repo for broken links and private strings | [`tools/README.md`](../tools/README.md#repo_check) | `python tools/repo_check.py .` | `RESULT: PASS (0 finding(s))` on this repository |
| Know whether a model fits my GPU | [`guides/LOCAL-MODELS-101.md`](../guides/LOCAL-MODELS-101.md) | `python tools/vram_calc.py --params 8 --quant q4_k_m --context 8192 --layers 32 --kv-heads 8 --head-dim 128 --vram 12` | ends with `verdict : FITS COMFORTABLY (57% of VRAM)` |

On Windows, paths in tool output may show a mix of `/` and `\`. That is cosmetic. Every command in the table is a single line and runs unchanged in PowerShell. In the guides, POSIX-only forms (`for ... in`, `grep`, `<` redirection, `\` line continuation) have a PowerShell twin right below them; start with [`guides/RECIPES.md`](../guides/RECIPES.md) sections 6 and 7.

A fresh-reader run of this page, with exact output and the revision it was pinned to, is in [`FIRST-READER-RUN-20261216.md`](FIRST-READER-RUN-20261216.md).

## 2. Adopt one rule today (5 minutes)

The point of this repository is to turn prose into checks. The smallest useful step:

1. Pick the last mistake your agents repeated.
2. Write it down as a `lesson_lint` rule (id, regex, message, the one-sentence incident, the date). Copy `tools/examples/lesson_rules.json`.
3. Run `python tools/lesson_lint.py your-rules.json your-docs/`. (Do not point the example rules at this repository's `docs/`: the worked example there contains a draft that is meant to fail.)
4. Add that line to CI or to the step before you publish.

If you cannot write a regex for it, write a failing test or an `AGENT_STANDARDS.md` line, and mark it prose-only so you can see how many lessons are still unenforced (`features/lessons_to_gate` prints that report).

## 3. Learn the vocabulary (2 minutes)

Skim [`GLOSSARY.md`](../GLOSSARY.md). The terms you will see most: *gate* (a check that must pass), *ledger* (append-only record), *lane* (one operator at a time), *UNKNOWN-not-zero* (a value that was not read is never printed as 0), *own-yes* (an action only the owner may approve).

## 4. Know the limits

Read [`LIMITS.md`](LIMITS.md) before relying on anything here. In one sentence: these are single-machine, file-based reference tools from one studio's weeks of experience, not audited, not benchmarked and not a security boundary.

## Where next

[`ARCHITECTURE.md`](ARCHITECTURE.md) shows how the parts fit. [`FAQ.md`](FAQ.md) answers the usual questions. [`CONTRIBUTING.md`](../CONTRIBUTING.md) explains how to add a tool.
