# Architecture overview

This repository is not a framework. It is a set of small, separable parts that all serve one loop: **an incident becomes a rule, a rule becomes a check, a check runs before the next outward action.** This page shows how the parts relate and where each lives.

## The loop

```mermaid
flowchart LR
  subgraph Learn
    I[Incident] --> R[Retro with root cause]
    R --> RG{{retro_gate}}
    RG -->|pass| L[Lesson with id, date, story]
  end
  subgraph Enforce
    L --> LR[lesson rule]
    LR --> LL{{lesson_lint}}
    LR --> PL{{post_lint}}
    LL --> CI[CI and local runs]
    PL --> PF[preflight_gate]
  end
  subgraph Act
    PF -->|PASS| A[Outward action]
    A --> NT[never_twice ledger]
    A --> RCPT[Receipt with id]
  end
  RCPT --> I
```

Square boxes are written things; hexagons are tools in `tools/`; `preflight_gate` and `never_twice` are reference features in `features/`.

## Layers

| Layer | Question it answers | Where | Failure it prevents |
|---|---|---|---|
| Vocabulary | What do we mean by gate, lane, ledger, UNKNOWN? | [`GLOSSARY.md`](../GLOSSARY.md) | Two agents using one word for two things. |
| Rules | What may an agent do alone? | [`AGENT_STANDARDS.md`](../AGENT_STANDARDS.md) | Unbounded improvisation; claims past evidence. |
| Decisions | Why this rule, and what did it cost? | [`docs/adr/`](adr/) | Re-litigating, or deleting a rule that had a reason. |
| Skills | How do I run this procedure? | [`skills/`](../skills/) | Re-inventing prompts per session. |
| Reference features | What does the mechanism look like in code? | [`features/`](../features/) | Rules nobody can mechanise. |
| Tools | Can I run a check on my own repo today? | [`tools/`](../tools/README.md) | Checks that exist only as advice. |
| Evidence | How sure are we? | [`CLAIMS-AND-EVIDENCE.md`](../CLAIMS-AND-EVIDENCE.md), [`CORRECTIONS.md`](CORRECTIONS.md) | Overclaiming. |

## Tools versus features

- **Features** (`features/<name>/`) are teaching-sized reference implementations, most of one ADR each. Each folder is copy-out-able and imports nothing from the others (one documented exception).
- **Tools** (`tools/*.py`) are command-line utilities you point at your own files. Each has a documented CLI, an exit-code contract (0 pass, 1 findings, 2 bad input) and tests in `tests/`.

Both are standard-library Python, offline, and file-based. Nothing here opens a network connection.

## How the tools compose

```mermaid
flowchart TD
  subgraph Authoring
    RETRO[retro.md] --> retro_gate
    RULES[rules.json] --> lesson_lint --> DOCS[workflow docs and scripts]
    RULES2[post rules.json] --> post_lint --> DRAFT[draft post]
  end
  subgraph Review
    GRADES[graders' scores] --> rubric_panel --> V{PASS or HOLD}
  end
  subgraph Coordination
    CL1[closures-agent-a.jsonl] --> closure_merge
    CL2[closures-agent-b.jsonl] --> closure_merge
    closure_merge --> LEDGER[(ledger.jsonl + .bak-n)]
  end
  subgraph Integrity
    BUNDLE[release folder] --> sha_verify --> SUMS[SHA256SUMS]
    REPO[any repo] --> repo_check
  end
```

None of the tools calls another. They share conventions instead: **fail closed** (empty input, an unknown name or a missing reading is a failure), **say every reason** (not just the first), **UNKNOWN is not zero** ([ADR 0009](adr/0009-unknown-is-not-zero-reporting.md)), and **never delete** (closure merge backs up and appends; checks only read).

## Single writer, many readers

The coordination pattern behind most of this: agents may *append* to their own file, but one writer owns each shared file. [`closure_merge`](../tools/README.md#closure_merge) is that writer for a work ledger; [`lane_lock`](../features/lane_lock/) is the writer-of-record for a shared resource such as a signed-in browser; [`never_twice`](../features/never_twice/) is the append-only record that makes retries safe. See ADRs [0004](adr/0004-one-chrome-lane-lock-and-single-writer.md) and [0007](adr/0007-never-twice-posting-ledger-and-identity-read-back.md).

## What the architecture does not give you

No scheduler, no agent runtime, no model, no network service, no authentication, no cross-machine locking. See [`LIMITS.md`](LIMITS.md).
