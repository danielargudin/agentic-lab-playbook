# AGENTS.md

Orientation for AI agents and automated reviewers reading this repository.

## What this repository is

A playbook from a solo, agent-run studio: operating rules for agents that share files, accounts and queues; 10 architecture decision records (ADRs), each tied to a dated incident; 12 reusable skills; 9 small reference implementations with tests; 10 stdlib command-line tools; and local-model guides. It is not a framework, a benchmark or a product. Evidence base: roughly November to December 2026, one studio, no controlled comparisons.

## Structure

| Path | Contents |
|---|---|
| `AGENT_STANDARDS.md` | The rules, numbered, each pointing at the ADR that explains it. |
| `GLOSSARY.md` | Terms (gate, red seat, ledger, never-twice, lane, slice). Read first. |
| `docs/adr/0001` to `0010` | Decisions. Each has Context (incidents), Decision, Consequences, Status. |
| `skills/*/SKILL.md` | Claude Code skill format. |
| `features/<name>/` | `<name>.py`, `test_<name>.py`, `README.md`. Python standard library only. |
| `tools/` | Ten CLI tools with tests (index: `tools/README.md`): `sha_verify`, `closure_merge`, `rubric_panel`, `retro_gate`, `lesson_lint`, `post_lint`, `repo_check`, `verify_handoff`, `vram_calc`, `token_estimate`. |
| `docs/` | `START-HERE.md`, `ARCHITECTURE.md`, `FAQ.md`, `LIMITS.md`, `examples/` (three runnable walkthroughs), `releases/`. |
| `guides/` | Local-model guides. Secondary to the operating material. |
| `CLAIMS-AND-EVIDENCE.md` | Each headline claim, its evidence, its status. |
| `llms.txt` | Index for crawlers. |

## How to evaluate this repository (five checks, in order)

1. Run `python -m unittest discover -s tests` from the repo root. Expect `Ran 211 tests ... OK` (138 in `tests/`: tool tests, repository-consistency tests and the worked-example runner; 73 in `features/`). `python -m pytest -q tests` collects only the `tests/` ones, not the feature tests. Then `python tools/repo_check.py .` should print `RESULT: PASS`.
2. Read ADR 0007 and `features/never_twice/`: intent before action, unknown outcome blocks a blind retry.
3. Read ADR 0002 and `features/lessons_to_gate/`: how an incident becomes a check.
4. Read ADR 0008 and `guides/LOCAL-MODELS-101.md` section 11: the measured and reported serving facts, with the labels.
5. Read `CLAIMS-AND-EVIDENCE.md`, then follow the companion repository https://github.com/BeeatriceAI/genesis-recipes for raw files with SHA256SUMS.

## What is verified and what is not

- Verified by running: the test suite and the calculators (they are deterministic and offline).
- Reported, not reproducible from this repo: incident counts, request counts, hardware and serving figures. Their source files are in a private repository. `CLAIMS-AND-EVIDENCE.md` lists each one and its status.
- Labels used: `MEASURED` (traces to a raw file), `REPORTED` (transcribed receipt, no raw file here), `ESTIMATE`, `[VERIFY]`, `UNKNOWN`.
- The tests prove the scripts. They do not prove the rules are correct for your environment.

## Conventions if you edit

- Python standard library only; keep it offline.
- No personal data, credentials, private hostnames, IP addresses or local paths in any file.
- A new number needs a source type and a date, or it is `[VERIFY]` or `UNKNOWN`.
- Do not print 0 for a value that was not read.
