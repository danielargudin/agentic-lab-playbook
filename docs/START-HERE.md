# Start here: ten minutes

You do not need to read the whole repository. Pick the path that matches what you want.

## 0. Check that it runs (1 minute)

```bash
git clone https://github.com/danielargudin/agentic-lab-playbook.git
cd agentic-lab-playbook
python -W error::ResourceWarning -m unittest discover -s tests
```

Expect `Ran 198 tests ... OK`. Use `python3` or `py` if `python` is not on your PATH. The suite has been run locally on Python 3.11, 3.13 and 3.14; CI runs 3.10, 3.12 and 3.13 on Ubuntu and 3.12 on Windows (see [`SCORECARD.md`](../SCORECARD.md)).

## 1. Choose a path

| I want to... | Read | Run |
|---|---|---|
| Stop agents repeating a mistake | [ADR 0002](adr/0002-lessons-become-gates-not-notes.md), [example 1](examples/01-incident-to-gate.md) | `python tools/retro_gate.py docs/examples/data/ex1/retro-good.md --root .` |
| Let several agents share a task list safely | [ADR 0004](adr/0004-one-chrome-lane-lock-and-single-writer.md), [example 2](examples/02-closure-merge.md) | `python tools/closure_merge.py --help` |
| Gate a public post or release before it ships | [ADR 0006](adr/0006-red-seat-panels-for-public-output.md), [example 3](examples/03-publish-gate.md) | `python tools/post_lint.py --rules tools/examples/post_rules.json --platform short --text-file docs/examples/data/ex3/draft-good.txt` |
| Avoid double-posting after a retry | [ADR 0007](adr/0007-never-twice-posting-ledger-and-identity-read-back.md), [`features/never_twice`](../features/never_twice/) | `python features/never_twice/test_never_twice.py` |
| Check my own docs repo for broken links and private strings | [`tools/README.md`](../tools/README.md#repo_check) | `python tools/repo_check.py .` |
| Know whether a model fits my GPU | [`guides/LOCAL-MODELS-101.md`](../guides/LOCAL-MODELS-101.md) | `python tools/vram_calc.py --params 8 --quant q4_k_m --context 8192 --layers 32 --kv-heads 8 --head-dim 128 --vram 12` |

## 2. Adopt one rule today (5 minutes)

The point of this repository is to turn prose into checks. The smallest useful step:

1. Pick the last mistake your agents repeated.
2. Write it down as a `lesson_lint` rule (id, regex, message, the one-sentence incident, the date). Copy `tools/examples/lesson_rules.json`.
3. Run `python tools/lesson_lint.py your-rules.json your-docs/`.
4. Add that line to CI or to the step before you publish.

If you cannot write a regex for it, write a failing test or an `AGENT_STANDARDS.md` line, and mark it prose-only so you can see how many lessons are still unenforced (`features/lessons_to_gate` prints that report).

## 3. Learn the vocabulary (2 minutes)

Skim [`GLOSSARY.md`](../GLOSSARY.md). The terms you will see most: *gate* (a check that must pass), *ledger* (append-only record), *lane* (one operator at a time), *UNKNOWN-not-zero* (a value that was not read is never printed as 0), *own-yes* (an action only the owner may approve).

## 4. Know the limits

Read [`LIMITS.md`](LIMITS.md) before relying on anything here. In one sentence: these are single-machine, file-based reference tools from one studio's weeks of experience, not audited, not benchmarked and not a security boundary.

## Where next

[`ARCHITECTURE.md`](ARCHITECTURE.md) shows how the parts fit. [`FAQ.md`](FAQ.md) answers the usual questions. [`CONTRIBUTING.md`](../CONTRIBUTING.md) explains how to add a tool.
