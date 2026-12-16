# First-reader run, 2026-12-16

A cold run of [`START-HERE.md`](START-HERE.md) in a clean temporary folder, following it as written. The point is to find what a new reader trips on, not to show a green tick. One person did this (an AI agent working for the owner), on one machine, once. It says nothing about your setup.

## Setup

| | |
|---|---|
| Pinned revision | `4456aec084e36fffdfbae01c9147f44b88f1de80` (the head of `main` when the run started) |
| Machine | Windows 11, Git Bash, Python 3.14.4, offline apart from the clone |
| Folder | a new empty temporary folder; nothing installed |
| Clone | `git clone https://github.com/danielargudin/agentic-lab-playbook.git` |
| Working tree after the run | `git status --short` printed nothing (no tool wrote into the repo) |

## Step 0: check that it runs

```
python -W error::ResourceWarning -m unittest discover -s tests
```
```
Ran 198 tests in 2.238s

OK
```
Matches the page (`Ran 198 tests ... OK`). About 2.7 s wall time.

## Step 1: the path table, every command run

| Command | Exit | Output (last lines) |
|---|---:|---|
| `python tools/retro_gate.py docs/examples/data/ex1/retro-good.md --root .` | 0 | `PASS docs/examples/data/ex1/retro-good.md` / `RESULT: PASS` |
| `python tools/retro_gate.py docs/examples/data/ex1/retro-bad.md` | 1 | three reasons, then `RESULT: FAIL` (as in example 1) |
| `python tools/lesson_lint.py tools/examples/lesson_rules.json docs/examples/data/ex1/workflow-draft.md --summary` | 1 | `L-001: 1 hit(s)`, `L-002: 1 hit(s)`, `RESULT: FAIL (2 finding(s))` |
| `python tools/closure_merge.py --help` | 0 | usage text only |
| `python tools/closure_merge.py docs/examples/data/ex2/ledger.jsonl docs/examples/data/ex2/closures-agent-a.jsonl docs/examples/data/ex2/closures-agent-b.jsonl --dry-run` | 1 | `applied 3 ['T-01', 'T-02', 'T-04']` ... `RESULT: FAIL (dry run, nothing written)` |
| `python tools/post_lint.py --rules tools/examples/post_rules.json --platform short --text-file docs/examples/data/ex3/draft-good.txt` | 0 | `RESULT: PASS receipt=e5b04c2d3a6f` |
| `python features/never_twice/test_never_twice.py` | 0 | `Ran 11 tests in 0.032s` / `OK` |
| `python tools/repo_check.py .` | 0 | `RESULT: PASS (0 finding(s))` |
| `python tools/vram_calc.py --params 8 --quant q4_k_m --context 8192 --layers 32 --kv-heads 8 --head-dim 128 --vram 12` | 0 | `verdict : FITS COMFORTABLY (57% of VRAM)` |

## Step 2: adopt one rule

I did not write a new rule. I did run the example rules over this repository's own `docs/` folder, as the page's command shape suggests (`python tools/lesson_lint.py tools/examples/lesson_rules.json docs/`). It exited 1 with two findings, both from the deliberately bad draft in `docs/examples/data/ex1/`.

## What confused me, and what changed

1. **No expected output in the path table.** Every row except the first gave a command and left me to guess what success looked like. The table now has a "You should see" column.
2. **`closure_merge.py --help` proved nothing.** It printed usage and exited 0, so the row did not show the tool working. It now runs the dry run from example 2, and the page says the FAIL is the demonstration.
3. **Example rules over `docs/` fail.** That is correct (the example draft is meant to fail) but it looks like a broken command. Step 2 now says not to do this.
4. **Mixed slashes on Windows** in tool output (`docs/examples\data\ex1\...`). Cosmetic; one line added.
5. **Nothing failed.** No command errored, no file was missing, and every count on the page matched.

## What this run does not show

Linux and macOS (CI covers Ubuntu, see [`SCORECARD.md`](../SCORECARD.md)), any Python other than 3.14.4, a reader who has never used a terminal, or whether the rules are right for your setup.

## Second pass after the fixes

Same machine, a new clean clone of `main` at `9d9a531`. `python -W error::ResourceWarning -m unittest discover -s tests` printed `Ran 211 tests ... OK`; `python tools/repo_check.py .` printed `RESULT: PASS (0 finding(s))`; the new closure_merge row printed `RESULT: FAIL (dry run, nothing written)` as the page now says it should; `git status --short` printed nothing. GitHub Actions for that commit: all four jobs (Ubuntu 3.10, 3.12, 3.13 and Windows 3.12) passed.
