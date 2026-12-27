# Agentic Lab Playbook

[![tests](https://github.com/danielargudin/agentic-lab-playbook/actions/workflows/tests.yml/badge.svg)](https://github.com/danielargudin/agentic-lab-playbook/actions/workflows/tests.yml)

This repository holds the working rules of one small studio. In that studio AI coding agents do most of the work. One person owns the result. With the rules come small Python programs, with tests, that enforce some of them. One command undoes each fix listed here and shows that its test fails again.

It is for a person or a small team that runs more than one AI agent session on the same files, accounts or queues and has seen agents say "done" without proof, post the same thing twice, or report old numbers.

When nothing was checked, the checks do not end with exit code 0. They print UNKNOWN for a value nobody read. They refuse to repeat an action whose result is unknown until somebody has read the live state. It is not a framework, an agent runtime, a benchmark or a product.

<!-- facts: written by docs/facts.py, do not edit by hand -->
**Facts**, written by `python docs/facts.py` and checked by the tests: 399 tests (264 in `tests/`, 135 in `features/`); CI measures 93% line and branch coverage of `tools/` on Linux and fails under 91%; CI runs the tests on Linux (Python 3.10, 3.12, 3.13) and Windows (Python 3.12); last release 0.4.0 on 2026-12-22; changelog sections after it, not released: 3; 10 architecture decision records, 12 `SKILL.md` files, 10 reference programs, 12 command-line tools; 13 faults of the code listed, each held by a test; 66 refused and 17 accepted cases; no dependencies, Python 3.10 or newer; used only if installed: yaml in tests/test_workflow.py
<!-- /facts -->

## Try it: one command, nothing to install

You need git and Python 3.10 or newer, and a clone: a zip download has no history. The last command took 22 seconds on the author's Windows machine on 2026-12-27.

```console
$ git clone https://github.com/danielargudin/agentic-lab-playbook.git
$ cd agentic-lab-playbook
$ python tests/test_incidents.py
SKIPPED     hook-not-executable (only on Linux)
PROVEN      hook-without-python
PROVEN      pull-request-not-checked
PROVEN      cut-off-lock-line
PROVEN      same-intent-twice
PROVEN      missing-path-passes
PROVEN      empty-option-passes
PROVEN      no-history-not-proven
PROVEN      outer-repository-passes
PROVEN      empty-range-passes
PROVEN      missing-ledger-is-clear
PROVEN      empty-draft-passes
PROVEN      empty-bundle-passes
```

For each fault in [`docs/INCIDENTS.md`](docs/INCIDENTS.md), the command runs the guarding test, restores the pre-fix file, then runs it again. PROVEN means the test passed with today's file and failed with the old one. This does not show the list is complete or that agents make fewer mistakes since.

- One fault can only happen on Linux, so Windows prints SKIPPED for it. CI checks it on Linux.
- `COULD NOT CHECK`: the folder has no git history of its own. Clone it as shown.
- `NOT PROVEN`: a fault here. Please [open an issue](https://github.com/danielargudin/agentic-lab-playbook/issues/new/choose) with the line.
- If your system has no `python` command, use `python3`, or `py` on Windows.

## What it does not do, and what was never tested

- **One studio.** The records cover about six weeks, November to December 2026. There is no control group. We have not measured whether agents make fewer mistakes with these rules.
- **Private records.** The incident records behind the rules and the decision records are private. Numbers taken from them are labelled REPORTED in [`CLAIMS-AND-EVIDENCE.md`](CLAIMS-AND-EVIDENCE.md). They cannot be recounted from this repository.
- **Rules without a record.** 10 of the 34 rules in [`AGENT_STANDARDS.md`](AGENT_STANDARDS.md) name a decision record. The other 24 stand without one.
- **No outside use.** We know of no outside use, and on 2026-12-27 the repository had 0 stars and 0 forks. It had no issue or pull request from anyone but the owner's account. No person other than the owner has reviewed it, and it has had no security audit.
- **One machine only.** The code works on one machine, with files, and it is not a security boundary. The privacy screens match shapes such as private addresses and token prefixes. They cannot see a name, or a private fact written in a sentence.
- **Skills and tools.** 2 of the 12 skills have a record of real work done with them. 5 of the 12 tools have only run on made-up data here.
- **Older notes.** The pages in `guides/` about running local models are older notes, each tied to its date. They are not part of the method.

Never tested: macOS, Python older than 3.10, network drives, power loss, more than six processes competing for one lock, any agent program other than Claude Code.

The full list is in [`docs/LIMITS.md`](docs/LIMITS.md).

## How it works: build, attack, fix, keep the test

Every change here is meant to go through four steps: build, attack, fix, keep the test. Each step below names what enforces it and where nothing does.

### 1. Build

Each tool and each reference program comes with tests. A guard is tested through the thing that starts it, the command line or a real `git push` into a temporary repository. Testing only the function inside is not enough: twice the function was right and the guard never ran.

- Enforced by [`tests/test_refusals.py`](tests/test_refusals.py), which starts each guard once per row of [`docs/REFUSALS.md`](docs/REFUSALS.md), and by the coverage floor in [CI](.github/workflows/tests.yml).
- Not enforced: the floor counts `tools/` only, not `features/`.

### 2. Attack, by a different agent

An agent session that did not write the change tries to break it. It compares each claim with its evidence. Codex, the review bot of another vendor (OpenAI), also reads most pull requests when they are opened. On pull request 17 it found that one incident test could not work on Linux: [finding](https://github.com/danielargudin/agentic-lab-playbook/pull/17#discussion_r5064969341), [fix](https://github.com/danielargudin/agentic-lab-playbook/commit/9822444).

- Written down in the [`red-seat`](skills/red-seat/SKILL.md) skill and in [decision record 0006](docs/adr/0006-red-seat-panels-for-public-output.md).
- Not enforced: this step is a habit, and no code here can tell who reviewed a change. The counts are under [How this is made](#how-this-is-made).

### 3. Fix, with the test first

The failing test is committed before the fix. History shows the test failing first, with [`6940796`](https://github.com/danielargudin/agentic-lab-playbook/commit/6940796) as a commit of failing tests and [`d735c09`](https://github.com/danielargudin/agentic-lab-playbook/commit/d735c09) as the fix.

- Not enforced: no script checks the order. Of the 100 commits up to `dcdb8ab` (2026-12-27), 7 are marked as such a failing test.

### 4. Keep the test

Each fixed fault gets a row in a table with the fault, the fix commit and the test. On every pull request, CI puts the old file back for every row. CI fails if the test no longer fails with the old file.

- Enforced by [`tests/test_incidents.py`](tests/test_incidents.py) for the code and [`tests/test_corrections.py`](tests/test_corrections.py) for wrong statements.
- Not enforced: a fault that got no row.

### What did not work

- On 2026-12-27 we fixed and published a check passing in the wrong folder, but did not search other tools. A reviewer then found the fault in `tools/commit_email_check.py`. When we searched all tools after that, three more passed when there was nothing to check.
- Numbers typed by hand went out of date: the pages said 227 tests while 235 ran. Now a script counts and CI compares, see [`docs/CORRECTIONS.md`](docs/CORRECTIONS.md).
- Opening the clone loads none of the 12 skills in Claude Code. They load after they are copied, see [`docs/receipts/SKILLS.md`](docs/receipts/SKILLS.md).
- `vram_calc` was 24 percent too low for the one published model we compared it with, see [`docs/receipts/README.md`](docs/receipts/README.md).
- In agent routing, suggesting three roles was no better than always naming the three most common ones: 73% against 75% of 248 launches, from our private records. See [`docs/CASE-STUDY-AGENT-ROUTING.md`](docs/CASE-STUDY-AGENT-ROUTING.md).

## What is inside

- [`docs/START-HERE.md`](docs/START-HERE.md): one command for each thing a reader may want, and how to adopt one rule.
- [`AGENT_STANDARDS.md`](AGENT_STANDARDS.md) and [`GLOSSARY.md`](GLOSSARY.md): the rules for agents, and the words they use.
- [`docs/adr/`](docs/adr/): decision records, each with context, decision and what it cost.
- [`skills/`](skills/): `SKILL.md` files in Claude Code format. Copy a folder into `.claude/skills/`.
- [`features/`](features/README.md): reference programs, each with its tests in one folder that can be copied out.
- [`tools/`](tools/README.md): command-line checks to point at your own files. Exit code 0 is the only pass.
- [`docs/examples/`](docs/examples/01-incident-to-gate.md): three walkthroughs on made-up data. The tests run their commands.
- [`AGENTS.md`](AGENTS.md), [`llms.txt`](llms.txt), [`REPO-MANIFEST.json`](REPO-MANIFEST.json): entry points for agents and crawlers.

## Check it yourself

Each command runs in a clone and ends with exit code 0 if the claim holds.

- The facts line above is current, except the coverage, which only CI measures: `python docs/facts.py --check`
- Each listed fault has a test that notices when the fix is undone: `python tests/test_incidents.py`
- The corrected statements have not come back: `python tests/test_corrections.py`
- Each guard refuses what [`docs/REFUSALS.md`](docs/REFUSALS.md) says: `python -m unittest discover -s tests -p "test_refusals.py"`
- Seven tools print the same again on real files, see [`docs/receipts/README.md`](docs/receipts/README.md): `python -m unittest discover -s tests -p "test_receipts.py"`
- All of it, which takes minutes: `python -W error::ResourceWarning -m unittest discover -s tests`

[`CLAIMS-AND-EVIDENCE.md`](CLAIMS-AND-EVIDENCE.md) lists each claim with the file or command behind it and a label: VERIFIED, REPORTED, UNKNOWN and others.

## Mistakes and corrections

- [`docs/INCIDENTS.md`](docs/INCIDENTS.md): faults of the code, each with the fix commit and the test that fails when the old file comes back.
- [`docs/CORRECTIONS.md`](docs/CORRECTIONS.md): statements that were wrong or could not be checked, with what we said, what is true, and since when.
- [`CHANGELOG.md`](CHANGELOG.md): every change, with the faults fixed.

## How this is made

AI agents, as Claude Code sessions running Anthropic models, write the code, the tests and the pages. Since 2026-12-27 a local open-weights model words the sentences that tell the story from lists of facts. The agent then checks them against the facts. Danny Argudin, the owner, merges and answers for what is published. No person other than the owner has reviewed the code. A review by an AI is not a review by a person.

We counted pull requests 1 to 18 on 2026-12-27. Two descriptions say what an agent's review of the change found: [11](https://github.com/danielargudin/agentic-lab-playbook/pull/11) and [18](https://github.com/danielargudin/agentic-lab-playbook/pull/18). Three more only ask for a review or say that one is pending: [6](https://github.com/danielargudin/agentic-lab-playbook/pull/6), [13](https://github.com/danielargudin/agentic-lab-playbook/pull/13) and [16](https://github.com/danielargudin/agentic-lab-playbook/pull/16). All three were merged, but the descriptions of 13 and 16 do not say that the review took place. Codex, OpenAI's review bot, read 16 of the 18 at opening and stopped on two at its usage limit. It left eight findings on five of them, four fixed and four open in [`docs/LIMITS.md`](docs/LIMITS.md). It reads the first version of a pull request, not the later commits.

- Of the 100 commits up to `dcdb8ab`, 65 name the AI model: `git log --grep=Co-Authored-By --oneline dcdb8ab` lists them.
- Since 2026-12-22 every change to `main` has come as a pull request, with CI on Linux and Windows. GitHub does not refuse a merge while a check fails: that setting is off (checked 2026-12-27).

## Related projects

[postgate](https://github.com/BeeatriceAI/postgate) · [benchgate](https://github.com/BeeatriceAI/benchgate) · [genesis-recipes](https://github.com/BeeatriceAI/genesis-recipes)<br>
[ledgerchain](https://github.com/BeeatriceAI/ledgerchain) · [agentic-lab-playbook](https://github.com/danielargudin/agentic-lab-playbook) · [Qwen4-35B-A3B GGUF](https://huggingface.co/rafikiaos/Qwen4-35B-A3B-GGUF-noimatrix)

## Licence

MIT: see [`LICENSE`](LICENSE). To cite: [`CITATION.cff`](CITATION.cff). To help: [`CONTRIBUTING.md`](CONTRIBUTING.md). To report a security problem in private: [`SECURITY.md`](SECURITY.md).

Not affiliated with or endorsed by any project or company named here.
