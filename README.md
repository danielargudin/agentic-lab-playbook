# Agentic Lab Playbook

A working set of rules, decisions and reusable prompts from a one-person AI studio that is run day to day by agents (Claude Code, OpenCode, ChatGPT-based workers and local models) with one human owner who approves the things that cannot be undone.

It is the "what do we hand an agent so it makes the right call" layer: a shared vocabulary, standing rules, architecture decision records and portable skills.

## Who this is for

- Anyone running more than one agent session against the same files, accounts or queues.
- Solo builders and small teams who found that agents fail in boring, repeatable ways (claiming done without evidence, double posting, stale numbers) and want the fixes written as rules, gates and prompts instead of reminders.
- Readers of agent-engineering repos (slash skills, glossaries, ADRs, coding standards) who want to see the same ideas applied to operations and publishing work, not only code.

## Provenance (read this before adopting anything)

Distilled from real receipts of a solo agent-run studio: dated lesson entries, decision ledgers, ingest logs and retros from roughly November to December 2026. The examples are ours. Numbers quoted here come from those files and are labelled with their source type; anything we could not trace is marked `[VERIFY]`. This is not a benchmark, not a product and not advice. Verify before you adopt: your accounts, platforms and risk tolerance differ, and some rules here exist because of one specific incident.

Nothing in this repo was published to a remote when it was created. It is a local git repository.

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

Licensed under the MIT License (see `LICENSE`). Use it, fork it, adapt it; examples are ours, so verify before you adopt.
