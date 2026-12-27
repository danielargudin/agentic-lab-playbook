<p align="center"><img src="assets/hero.png" alt="Agentic Lab Playbook: rules, ADRs, skills and tested tools from an agent-run studio" width="100%"></p>

<p align="center">
<a href="LICENSE"><img alt="MIT licence" src="https://img.shields.io/badge/licence-MIT-blue"></a>
<a href="https://github.com/danielargudin/agentic-lab-playbook/actions/workflows/tests.yml"><img alt="tests" src="https://github.com/danielargudin/agentic-lab-playbook/actions/workflows/tests.yml/badge.svg"></a>
<img alt="Python standard library only" src="https://img.shields.io/badge/python-stdlib%20only-3776AB">
<img alt="runs offline" src="https://img.shields.io/badge/runs-offline-success">
<a href="CONTRIBUTING.md"><img alt="PRs welcome" src="https://img.shields.io/badge/PRs-welcome-ff69b4"></a>
</p>

# Agentic Lab Playbook

**Operating rules, decision records and small tested reference code from a studio where many AI agents work on shared files, accounts and queues. Every rule is tied to a dated incident. Where we could not measure something, we say so.**

New here? [`docs/START-HERE.md`](docs/START-HERE.md) is the ten-minute path; [`docs/LIMITS.md`](docs/LIMITS.md) is what does not work. Machine-readable entry points: [`AGENTS.md`](AGENTS.md), [`llms.txt`](llms.txt), [`CLAIMS-AND-EVIDENCE.md`](CLAIMS-AND-EVIDENCE.md).

## In 30 seconds
One of the 12 tools, on two example files from this repository. `retro_gate` refuses an incident review that names no mechanism:

```console
$ python tools/retro_gate.py docs/examples/data/ex1/retro-bad.md
FAIL docs/examples/data/ex1/retro-bad.md
  - root cause stops at a person ('Human error'); name the mechanism
  - wider fix is 'n/a'; say what was swept (or 'swept X, none found')
  - check section names no backticked path or command
RESULT: FAIL
$ python tools/retro_gate.py docs/examples/data/ex1/retro-good.md
PASS docs/examples/data/ex1/retro-good.md
RESULT: PASS
```

No install: Python 3.10 or newer and a clone. The full walkthrough is [`docs/examples/01-incident-to-gate.md`](docs/examples/01-incident-to-gate.md).

## Work in progress

This is early and we are still learning how to share it well.

- **Solid:** the 365 tests (one skipped on the author's machine) run offline with only Python, the commands in the worked examples are run by the test suite, and every headline claim in [`CLAIMS-AND-EVIDENCE.md`](CLAIMS-AND-EVIDENCE.md) carries a label (VERIFIED, REPORTED, UNKNOWN and so on).
- **Early:** the evidence is one studio over about six weeks. The reference code is single-machine, file-based and unaudited. [`SCORECARD.md`](SCORECARD.md) is our own grading, not an outside review. The guides are point-in-time and may go stale.
- **Feedback:** if something is wrong, unclear or missing, please [open an issue](https://github.com/danielargudin/agentic-lab-playbook/issues/new/choose) (bug or idea) or send a pull request ([`CONTRIBUTING.md`](CONTRIBUTING.md)). For a security problem, use the private report form linked in [`SECURITY.md`](SECURITY.md), not a public issue.

## What is distinctive here

| Idea | Where | What it does |
|---|---|---|
| Multi-agent factory rules | [`AGENT_STANDARDS.md`](AGENT_STANDARDS.md), [`GLOSSARY.md`](GLOSSARY.md) | One rulebook for agents that share work: facts need a source, a pass on a fixture is not a claim about production, no turn ends on a promise. |
| Architecture decision records | [`docs/adr/`](docs/adr/) (10) | Each ADR names the incident, the decision and what it cost. |
| Lane lock and single writer | [`features/lane_lock`](features/lane_lock/), ADR 0004 | A file mutex with stale-lock detection so two agents never drive one browser profile at once. |
| Never-twice ledger | [`features/never_twice`](features/never_twice/), ADR 0007 | Append-only intent ledger for irreversible actions. A missing response is an unknown outcome and blocks a blind retry until live state is read. |
| Lessons become gates | [`features/lessons_to_gate`](features/lessons_to_gate/), ADR 0002 | A written lesson only counts once it is an executable check; a report lists lessons that are still prose. |
| Fail-closed preflight | [`features/preflight_gate`](features/preflight_gate/) | An empty gate or a raising check is HOLD, not PASS. |
| UNKNOWN is not zero | [`features/unknown_not_zero`](features/unknown_not_zero/), ADR 0009 | A value that was not read prints UNKNOWN, never 0. |
| Red-seat review | [`skills/red-seat`](skills/red-seat/SKILL.md), ADR 0006 | Named failure classes (false green, done without evidence, stale count, claim past evidence) applied to public output. |
| The right agent for the job | [`features/agent_roster`](features/agent_roster/), [case study](docs/CASE-STUDY-AGENT-ROUTING.md) | A Claude Code hook that suggests a specialist for a generic launch, one source for role files with drift check and rollback, and a test of how often the suggestion is right. The case study says what did not work. |
| Receipts and verified handoffs | ADR 0003, [`tools/verify_handoff.py`](tools/verify_handoff.py), [`tools/sha_verify.py`](tools/README.md#sha_verify) | Hash-checked checkpoint bundles and `SHA256SUMS` files. |
| Gate tools you can run on your own files | [`tools/README.md`](tools/README.md) | `retro_gate` (a retro must name a mechanism and a check), `lesson_lint` (rules carry their incident), `post_lint` (pre-publish lint with a receipt id), `rubric_panel` (UNKNOWN is not zero; disagreement holds), `closure_merge` (single-writer ledger), `repo_check` (links, deny patterns, stated counts), `repo_manifest` (machine-readable inventory, checked for drift). |
| Receipts on real material | [`docs/receipts/`](docs/receipts/README.md) | Seven of the 12 tools run on this repository, a real defect of it and published measurements; CI runs them again and compares the output. The other five have none, and the page says why. |
| Incidents and the checks they left | [`docs/INCIDENTS.md`](docs/INCIDENTS.md) | Seven real faults of this repository: the commit that fixed each, and today's test, which fails when the old file comes back. A script checks both. |
| What the guards refuse | [`docs/REFUSALS.md`](docs/REFUSALS.md) | Made-up bad inputs for each guard, with the exit code and message; CI runs every row through the real command. |
| Worked examples | [`docs/examples/`](docs/examples/01-incident-to-gate.md) | Three end-to-end walkthroughs whose commands are run by the test suite. |
| Measured bake-offs and serving recipes | [genesis-recipes](https://github.com/BeeatriceAI/genesis-recipes) | Our companion repository: recipes with raw files and SHA256SUMS, each number labelled MEASURED or REPORTED, failures included. |

Start with [`CLAIMS-AND-EVIDENCE.md`](CLAIMS-AND-EVIDENCE.md): every headline claim, the file or command behind it, and what we could not verify.

## Verify in 30 seconds

```bash
git clone https://github.com/danielargudin/agentic-lab-playbook.git
cd agentic-lab-playbook
python -W error::ResourceWarning -m unittest discover -s tests   # 365 tests: 12 tools, 10 features, repo checks; no install needed
python tools/vram_calc.py --params 8 --quant q4_k_m --context 8192 --layers 32 --kv-heads 8 --head-dim 128 --vram 12
```

Expect `Ran 365 tests ... OK (skipped=1)` (one test is skipped on the author's machine, two in CI) in a few minutes (2 minutes 20 on the author's machine on 2026-12-27, with other jobs running; most of it is real `git push` runs and old files put back). Use `python3` or `py` if `python` is not on your PATH; the CI matrix and the versions actually run are listed in [`SCORECARD.md`](SCORECARD.md). The vram command ends with `verdict : FITS COMFORTABLY (57% of VRAM)`.

Windows PowerShell: the commands above are single-line and run as written (the only change is `py` or `python` for `python3`). For the multi-line and `<`-redirect examples in the guides, PowerShell versions are given next to them (see section 6 and 7 of [`guides/RECIPES.md`](guides/RECIPES.md)); the KV-cache lines printed there are checked by a test.

The test result says the code does what its tests say. It says nothing about your environment, and nothing about whether the rules in the ADRs are right.

Coverage: CI measures line and branch coverage of the tools in `tools/` and fails under 91% (measured 93% on 2026-12-26, Windows, Python 3.14). The number says which lines ran, not that each is checked.

## What is inside

| Path | What it is |
|---|---|
| `AGENTS.md`, `llms.txt`, `REPO-MANIFEST.json` | Orientation for agents and crawlers; the manifest is generated and drift-checked by `tools/repo_manifest.py`. |
| `CLAIMS-AND-EVIDENCE.md` | Claim -> evidence -> status table. |
| `GLOSSARY.md` | The vocabulary (gate, red seat, ledger, never-twice, lane, slice ...). |
| `AGENT_STANDARDS.md` | Coding-standards-style rules for agent behaviour: facts, evidence, deletion, writers, posting, untrusted input. |
| `docs/adr/` | 10 architecture decision records (Context, Decision, Consequences, Status). |
| `skills/` | 12 `SKILL.md` files in Claude Code skill format. Copy a folder into `.claude/skills/`; opening the clone alone does not load them ([receipt](docs/receipts/SKILLS.md)). |
| `features/` | 10 small standard-library reference implementations with unit tests. Index: `features/README.md`. |
| `tools/` | 12 stdlib command-line tools with tests; index in `tools/README.md`. |
| `docs/` | [`START-HERE.md`](docs/START-HERE.md) (ten minutes), [`ARCHITECTURE.md`](docs/ARCHITECTURE.md) (diagrams), [`FAQ.md`](docs/FAQ.md), [`LIMITS.md`](docs/LIMITS.md) (what does not work), `examples/`, `releases/`. |
| `guides/` | Local-model material, below. |

## How to use it

1. Read `GLOSSARY.md` once. The other files use its terms.
2. Point your agent at `AGENT_STANDARDS.md` from its main instruction file. Cut rules you cannot enforce.
3. Read the ADRs for the reasoning; each says what it cost us.
4. Install the skills you need; each is short and ends with a worked example.
5. Turn at least one rule into a check the same day (ADR 0002).

## How the pieces fit

```mermaid
flowchart LR
  I[Incident or retro] --> L[Lesson entry]
  L --> G[Gate: script or lint]
  L --> A[ADR: why we decided]
  A --> S[Skill: reusable prompt]
  G --> F[features/: tested reference code]
  S --> AG[Your agent]
  F --> AG
  AG --> R[Receipt and evidence]
  R --> I
```

## Who this is for

- Anyone running more than one agent session against the same files, accounts or queues.
- Solo builders and small teams who found agents fail in boring, repeatable ways (claiming done without evidence, double posting, stale numbers) and want fixes written as rules and gates.

## Local-model guides (beginner track)

These are secondary to the operating material above. The first two are onboarding; the last two hold the measured serving facts.

| Guide | What you get |
|---|---|
| [`guides/RECIPES.md`](guides/RECIPES.md) | Run a small model on a laptop (for example `ollama run llama3.2:3b`; the download is about 2 GB, then it runs offline), a "which model fits" table, mini-projects. |
| [`guides/WHAT-THE-NAMES-MEAN.md`](guides/WHAT-THE-NAMES-MEAN.md) | Parameters, "A3B" (mixture of experts), tokens, context, GGUF, quantization names. |
| [`guides/LOCAL-MODELS-101.md`](guides/LOCAL-MODELS-101.md) | Quantizing, serving a team, measuring. Section 11 records what we run, with a metadata block. |
| [`guides/ENTERPRISE-OPEN-WEIGHTS.md`](guides/ENTERPRISE-OPEN-WEIGHTS.md) | Licence, security and data checklist before using open weights at work. |
| [`guides/FAQ.md`](guides/FAQ.md), [`guides/WHAT-PEOPLE-WANT-LOCAL-AI.md`](guides/WHAT-PEOPLE-WANT-LOCAL-AI.md) | Short answers; questions people ask about local AI. |

## Provenance (read this before adopting anything)

Distilled from receipts of a solo agent-run studio: dated lesson entries, decision ledgers, ingest logs and retros from roughly November to December 2026 (about six weeks of receipts). The examples are ours. Numbers quoted here come from those files; where we could trace a number we label its source type, and anything we could not trace is marked `[VERIFY]`, `UNKNOWN` or "unverified" in `CLAIMS-AND-EVIDENCE.md`. This is not a benchmark, not a product and not advice. Verify before you adopt: your accounts, platforms and risk tolerance differ, and some rules here exist because of one specific incident.

**How this was made.** This playbook was drafted by AI agents (Claude Code sessions and local models) from the studio's own logs, then reviewed and approved by the human owner, Danny Argudin, who is accountable for what is published. The incidents are real; the prose and the reference code were written with AI assistance, tested by the included test suite, and checked against upstream docs on the dates shown. Where we could not verify something we say so. `rafikiAOS` is the studio account used for commits.

Public since 2026-12-10 under the MIT licence.

## Honest limits

- One owner, one machine room. Rules about multi-person approval are absent because we had none.
- Many of our gates are scripts in a private repository that are not included. The ADRs describe their contract; `features/` is the public, generic subset, written fresh for this repo.
- "It worked for us" means one studio over weeks. We did not run controlled comparisons.
- Receipts behind the incident numbers are private. The reproducible raw data lives in the companion repository, and only for the recipes that say MEASURED.
- The reference features are single-machine, file-based and unaudited for adversarial use.
- Open questions we have not measured: throughput at more than one concurrent request, quality difference between Q8_0 and FP8/BF16, tool-call pass-through beyond light testing.
- The agents that wrote the original receipts also made the mistakes recorded in them. The retros are the point.

## Contributing

Starter tasks: [`GOOD-FIRST-ISSUES.md`](GOOD-FIRST-ISSUES.md). Rules: [`CONTRIBUTING.md`](CONTRIBUTING.md). Security: [`SECURITY.md`](SECURITY.md).

## Licence

MIT (see `LICENSE`). Use it, fork it, adapt it; examples are ours, so verify before you adopt. Cite it with `CITATION.cff`. Changes: `CHANGELOG.md`.

Not affiliated with or endorsed by Alibaba/Qwen, Ollama, Hugging Face, Anthropic or any other project named here; names are used to describe tools and models.

If this saved you time, please consider giving the repository a star.

## More from the same author

- [genesis-recipes](https://github.com/BeeatriceAI/genesis-recipes): local-LLM benchmark recipes
- [benchgate](https://github.com/BeeatriceAI/benchgate): gated LLM benchmark for shared servers
- [ledgerchain](https://github.com/BeeatriceAI/ledgerchain): tamper-evident JSONL ledger
- [postgate](https://github.com/BeeatriceAI/postgate): pre-publish gate for social captions
- [Qwen4-35B-A3B GGUF quantized models](https://huggingface.co/rafikiaos/Qwen4-35B-A3B-GGUF-noimatrix) on Hugging Face
- Built by the rafikiAOS studio: shop, music, books, apps at [rafikiaos.com](https://rafikiaos.com)
