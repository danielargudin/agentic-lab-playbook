<p align="center"><img src="assets/hero.png" alt="Agentic Lab Playbook: rules, ADRs, skills and tested tools from an agent-run studio" width="100%"></p>

<p align="center">
<a href="LICENSE"><img alt="MIT licence" src="https://img.shields.io/badge/licence-MIT-blue"></a>
<a href="https://github.com/danielargudin/agentic-lab-playbook/actions/workflows/tests.yml"><img alt="tests" src="https://github.com/danielargudin/agentic-lab-playbook/actions/workflows/tests.yml/badge.svg"></a>
<img alt="Python standard library only" src="https://img.shields.io/badge/python-stdlib%20only-3776AB">
<img alt="runs offline" src="https://img.shields.io/badge/runs-offline-success">
<a href="CONTRIBUTING.md"><img alt="PRs welcome" src="https://img.shields.io/badge/PRs-welcome-ff69b4"></a>
</p>

# Agentic Lab Playbook

**What we learned running AI agents every day for eight months, as rules you can copy, scripts you can run, and a guide to running small models on your own laptop.**

- **No API key, no GPU, no pip installs.** The tools are pure Python standard library (Python 3 required) and run offline.
- **Tested.** 9 reference tools and 2 calculators with unit tests.
- **Honest.** Every number carries a source type or a `[VERIFY]` flag.

## Try it in 30 seconds

```bash
git clone https://github.com/danielargudin/agentic-lab-playbook.git
cd agentic-lab-playbook
python tools/vram_calc.py --params 8 --quant q4_k_m --context 8192   --layers 32 --kv-heads 8 --head-dim 128 --vram 12
# bits per weight : 4.89 (approximate, q4_k_m)
# total x 1.15    :  6.86 GB ...  verdict: FITS COMFORTABLY
python -m unittest discover -s tests   # no install needed (or: pip install pytest && python -m pytest -q tests)
```

## Run a model on your own laptop in about 10 minutes

```bash
# install Ollama from https://ollama.com/download, then:
ollama run llama3.2:3b
```

The 10 minutes assumes a normal home connection: Ollama and the roughly 2 GB model download first, then it runs with no internet. Slow connection, longer wait. Speed and quality depend on your hardware.

Your prompts stay on your machine. Not sure what "Qwen4-35B-A3B" means or what fits your hardware?

| Start here | What you get |
|---|---|
| [`guides/WHAT-THE-NAMES-MEAN.md`](guides/WHAT-THE-NAMES-MEAN.md) | Parameters, "A3B" (mixture of experts), tokens, context, GGUF, quantization names, with analogies. |
| [`guides/RECIPES.md`](guides/RECIPES.md) | Ollama, LM Studio and llama.cpp recipes, a "which model fits my machine" table, ten fun mini-projects. |
| [`guides/LOCAL-MODELS-101.md`](guides/LOCAL-MODELS-101.md) | Deeper: quantizing, serving a team, measuring. |
| [`guides/ENTERPRISE-OPEN-WEIGHTS.md`](guides/ENTERPRISE-OPEN-WEIGHTS.md) | Licence, security and data checklist before using open weights at work. |
| [`guides/FAQ.md`](guides/FAQ.md) | Short answers. |
| [`guides/WHAT-PEOPLE-WANT-LOCAL-AI.md`](guides/WHAT-PEOPLE-WANT-LOCAL-AI.md) | The questions people ask about local AI, and where this repo answers each. |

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

The loop: every failure becomes a gate, not a reminder (see ADR 0002).

## What is inside

| Path | What it is |
|---|---|
| `GLOSSARY.md` | The vocabulary (gate, red seat, ledger, never-twice, lane, slice ...) readable cold by a human or an agent. |
| `AGENT_STANDARDS.md` | Coding-standards-style rules for agent behaviour: facts, evidence, deletion, writers, posting, untrusted input. |
| `docs/adr/` | 10 architecture decision records, each tied to a real incident or ruling. |
| `skills/` | 12 `SKILL.md` files in Claude Code skill format. Copy a folder into `.claude/skills/`. |
| `features/` | 9 small tested reference implementations (never-twice ledger, decisions ledger, lane lock, preflight gate, handoff bundle, unknown-not-zero, GPU idle check, standup digest, lesson-to-lint). Index: `features/README.md`. |
| `guides/` | Local-model guides and recipes (above). |
| `tools/` | `vram_calc.py` (memory estimate), `token_estimate.py` (approximate token count), `verify_handoff.py`. |

## Who this is for

- Anyone running more than one agent session against the same files, accounts or queues.
- Solo builders and small teams who found agents fail in boring, repeatable ways (claiming done without evidence, double posting, stale numbers) and want fixes written as rules and gates.
- Curious people who want to run a language model locally and understand the vocabulary.

## How to use it

1. Read `GLOSSARY.md` once. The other files use its terms.
2. Point your agent at `AGENT_STANDARDS.md` from its main instruction file. Cut rules you cannot enforce.
3. Read the ADRs for the reasoning; each says what it cost us.
4. Install the skills you need; each is short and ends with a worked example.
5. Turn at least one rule into a check the same day (ADR 0002).

## Contributing

Starter tasks: [`GOOD-FIRST-ISSUES.md`](GOOD-FIRST-ISSUES.md). Rules: [`CONTRIBUTING.md`](CONTRIBUTING.md). Security: [`SECURITY.md`](SECURITY.md). If it helped, a star helps others find it.

## Provenance (read this before adopting anything)

Distilled from real receipts of a solo agent-run studio: dated lesson entries, decision ledgers, ingest logs and retros from roughly November to December 2026. The examples are ours. Numbers quoted here come from those files and are labelled with their source type; anything we could not trace is marked `[VERIFY]`. This is not a benchmark, not a product and not advice. Verify before you adopt: your accounts, platforms and risk tolerance differ, and some rules here exist because of one specific incident.

Public since 2026-12-10 under the MIT licence. Issues and ideas welcome.

## Layout

| Path | What it is |
|---|---|
| `GLOSSARY.md` | The domain vocabulary (gate, red seat, ledger, never-twice, lane, slice ...) written so a human or an agent can read it cold. |
| `AGENT_STANDARDS.md` | The equivalent of a coding-standards file, for agent behaviour: facts, evidence, deletion, writers, posting, untrusted input. |
| `docs/adr/` | Ten architecture decision records (Context, Decision, Consequences, Status), each tied to a real incident or ruling. |
| `skills/` | Twelve `SKILL.md` files in Claude Code skill format: reusable prompts distilled from what we do. Copy a folder into `.claude/skills/` to use it. |
| `features/` | Nine small standard-library Python reference implementations with unit tests (never-twice ledger, decisions ledger, lane lock, preflight gate, handoff bundle, unknown-not-zero reporting, GPU idle check, standup digest, lesson-to-lint). Index: `features/README.md`. |
| `guides/`, `tools/` | Local-model guides and a VRAM calculator (maintained separately; see their own files). |

## How to use it

1. Read `GLOSSARY.md` once. The other files use its terms without re-defining them.
2. Point your agent at `AGENT_STANDARDS.md` from its main instruction file. Keep the list short; cut rules you cannot enforce.
3. Read the ADRs for the reasoning. Each one says what it cost us, not only what it bought.
4. Install the skills you need. Each is 25 to 60 lines and ends with a worked example from our work.
5. Turn at least one rule into a check (a lint, a test, a gate script) the same day. See ADR 0002: a rule that lives only as prose did not hold for us.

## Honest limits

- One owner, one machine room. Rules about multi-person approval are absent because we had none.
- Many of our gates are scripts in a private repository that are not included. The ADRs describe their contract, not their code.
- "It worked for us" means one studio over weeks. We did not run controlled comparisons.
- The agents that wrote the original receipts also made the mistakes recorded in them. The retros are the point.

## Licence

MIT (see `LICENSE`). Use it, fork it, adapt it; examples are ours, so verify before you adopt. Cite it with `CITATION.cff`. Changes: `CHANGELOG.md`.

Not affiliated with or endorsed by Alibaba/Qwen, Ollama, Hugging Face, Anthropic or any other project named here; names are used to describe tools and models.
