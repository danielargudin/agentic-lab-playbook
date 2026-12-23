# Scorecard

A self-assessment against a fixed rubric, so changes can be judged and re-run. It is the maintainers' own grade, not an outside review. Scores are 1 to 5 (5 = no gap we can find). Half points are allowed.

Rubric: **Accuracy** of claims; **Reproducibility** (every tool runs, tests pass); **Clarity** (README quickstart); **Safety and privacy** (no secrets, hosts, usernames, internal paths, employer material); **Usefulness** to a stranger; **Maintenance** (tests, licence, changelog, templates); **Honesty** (limits stated, no overclaims).

## Baseline (v0.2.4, commit fb3dcba, checked 2026-12-14)

| Criterion | Score | Evidence |
|---|---|---|
| Accuracy | 4 | `CLAIMS-AND-EVIDENCE.md` labels every headline claim. But `CONTRIBUTING.md` told contributors to run `pytest`, which collects 26 of 99 tests (contradicting README and `AGENTS.md`), and the 99, 12, 10 counts were hand-written with no check. |
| Reproducibility | 4 | `python -m unittest discover -s tests`: 99 tests, OK (Python 3.14.4, Windows 11). But the run printed demo output including `RESULT: FAIL`, 14 `open()` calls leaked file handles (ResourceWarning), `token_estimate.py --help` treated the flag as text, and CI ran on Ubuntu only. |
| Clarity | 4 | Quickstart is three lines with no expected output and no note on `python` vs `python3`. |
| Safety and privacy | 4 | Pattern scan of the tree: no LAN addresses, UNC or user paths, tokens or employer markers; history uses a noreply address only. Gaps: nothing enforced this in CI, and GPU model and memory sizes are published on purpose. |
| Usefulness | 4 | Ten ADRs with incidents, twelve skills, nine tested reference tools, guides. Stranger can copy a feature folder alone. Single-studio evidence only. |
| Maintenance | 4 | MIT licence, CHANGELOG, CONTRIBUTING, issue and PR templates, CI. Counts in docs and relative links were not tested. |
| Honesty | 5 | Honest-limits section, status labels (VERIFIED, REPORTED, ESTIMATE, UNKNOWN), AI-assistance statement, fixture-vs-production caveat. |

Baseline mean: 4.1.

## v2 (v0.2.5, 2026-12-14)

| Criterion | Score | What changed and the evidence |
|---|---|---|
| Accuracy | 4.5 | `CONTRIBUTING.md` fixed; `tests/test_repo_consistency.py` fails if the ADR, skill, feature or tool counts, relative links, skill front matter or ADR sections drift; test-count claims updated to 107 (27 tools, 7 repo checks, 73 features) in README, `AGENTS.md`, `CLAIMS-AND-EVIDENCE.md`. Incident claims remain REPORTED, so not 5. |
| Reproducibility | 4.5 | `python -W error::ResourceWarning -m unittest discover -s tests` prints `Ran 107 tests ... OK` with no stray output (Python 3.14.4, Windows 11). File handles closed, CLI test output captured, `--help` fixed. CI now runs the same command on Ubuntu and Windows (first run on commit 2c863c4: both Ubuntu and Windows jobs passed). Only 3.12 and 3.14 have been run. |
| Clarity | 4.5 | README quickstart states the expected test line, the expected calculator verdict, the `python3`/`py` fallback and the versions actually run. |
| Safety and privacy | 4.5 | `PrivacyScreen` tests scan every text file for private LAN addresses, UNC and user-profile paths, employer marker, token shapes, and check that commit emails are noreply only. A pattern screen, not a secret scanner; it cannot catch names or prose. |
| Usefulness | 4 | Unchanged in scope; the fixes remove friction (noisy failures, wrong contributor command). Still one studio's evidence. |
| Maintenance | 4.5 | Cross-OS CI, drift tests, CHANGELOG 0.2.5, CITATION version synced. No release automation, no linter. |
| Honesty | 5 | New claim A10 is labelled "screen only"; this scorecard says it is a self-assessment. |

v2 mean: 4.5.

## v3 (v0.3.0, 2026-12-14)

Still a self-assessment; no independent grader output exists for this repository. Scores are held down where a limit is real.

| Criterion | Score | What changed and the evidence |
|---|---|---|
| Accuracy | 4.7 | Stated counts are now enforced two ways: `tests/test_repo_consistency.py` and a CI step running `tools/repo_check.py` with `--claim` (fails if the README says another ADR or skill count, or if the claim matches no text). Test totals re-counted after the change: 198 total, 125 in `tests/` (`pytest --collect-only` also reports 125). `CLAIMS-AND-EVIDENCE.md` gains A11 (fail-closed behaviour) and A12 (examples run). Incident claims remain REPORTED, so not 5. |
| Reproducibility | 4.7 | `python -W error::ResourceWarning -m unittest discover -s tests` prints `Ran 198 tests ... OK` locally on Python 3.11, 3.13 and 3.14 (Windows 11). CI (commit d2b88ee) passed on Ubuntu with 3.10, 3.12, 3.13 and on Windows with 3.12. The worked-example commands are executed by `tests/test_examples.py`. Python 3.12 has not been run locally, only in CI; macOS is untested. |
| Clarity | 4.7 | `docs/START-HERE.md` (a path per goal, one command each), `docs/ARCHITECTURE.md` (two diagrams, layer table), `docs/FAQ.md`, `tools/README.md` (CLI and exit codes for every tool), eight new glossary terms. Output blocks in the examples are hand-copied from real runs; the test asserts only their load-bearing lines. |
| Safety and privacy | 4.6 | `tools/repo_check.py` makes the privacy screen reusable with custom deny patterns and runs in CI on every push. Pre-push review for this release: tree grep for private addresses, share paths, employer marker, tokens, non-noreply emails, host or user names found only regex definitions in tool and test source; the maintainers' public-text gate flagged only the repository URL and one pattern definition. Still a pattern screen: `docs/LIMITS.md` says it cannot see names or prose. |
| Usefulness | 4.6 | Seven new generic tools (89 tests) a stranger can point at their own files, three worked examples, a limits page. Not 5: still one studio's evidence, no external adopter, and the tools have been exercised on synthetic data only. |
| Maintenance | 4.7 | CODEOWNERS, `.gitattributes`, four-job CI matrix plus a consistency step, a consistency test that fails when a tool is missing from `tools/README.md` or has no test file, release notes `docs/releases/v0.3.0.md`, tagged release. No linter, no dependabot, no release automation. |
| Honesty | 5 | `docs/LIMITS.md` lists what does not work (evidence, code, missing on purpose, rough edges); this scorecard states it is self-graded and names what keeps each score below 5. |

v3 mean: 4.71 (4.7+4.7+4.7+4.6+4.6+4.7+5 = 33.0, divided by 7 = 4.71). Baseline 4.1, v2 4.5.

## v4 (Unreleased, 2026-12-18)

Still a self-assessment. An AI-simulated two-persona grade (not an outside review) is kept outside the repository and cited in `CHANGELOG.md` only by its existence.

| Criterion | Score | What changed and the evidence |
|---|---|---|
| Accuracy | 4.8 | Stale `CLAIMS-AND-EVIDENCE.md` header and counts refreshed; KV-cache numbers in `guides/RECIPES.md` are now checked against `tools/vram_calc.py` by `tests/test_guides.py`; `REPO-MANIFEST.json` is checked against the tree. Incident claims remain REPORTED, so not 5. |
| Reproducibility | 4.8 | 227 tests (`python -W error::ResourceWarning -m unittest discover -s tests`, Python 3.14.4, Windows 11). New six-process race tests found two real bugs (never_twice double-record, lane_lock guard crash on Windows) that were fixed. Linux results come from CI only; power loss and network shares are untested. |
| Clarity | 4.8 | PowerShell twins for every POSIX-only snippet in the guides, with output copied from a real run; Windows note in README and START-HERE. Not 5: the README is still long and uses studio vocabulary early. |
| Safety and privacy | 4.4 | Lowered from 4.6: two public commits (`038de70`, `84b6ca2`) carry a work address and CI was red because of it. Fixed for new commits; the two are an explicit, capped exception until the owner approves a history rewrite (`docs/LIMITS.md`, CLAIMS D5). |
| Usefulness | 4.6 | Unchanged in scope; Windows readers can now follow the guides, and never_twice is safe against concurrent writers on one machine. Still one studio's evidence, no outside adopter. |
| Maintenance | 4.8 | Manifest drift check in CI, concurrency tests, 12 tools indexed. No linter, no dependabot, no release automation. |
| Honesty | 5 | The leaked-address exception, the bugs the new tests found and what is still UNKNOWN are stated in `docs/LIMITS.md`, CLAIMS and CHANGELOG. |

v4 mean: 4.74 (4.8+4.8+4.8+4.4+4.6+4.8+5 = 33.2, divided by 7 = 4.74). v3 was 4.71; the gain is small on purpose.

## Re-run it

```bash
python -W error::ResourceWarning -m unittest discover -s tests   # expect: Ran 282 tests ... OK
python tools/repo_check.py .                                       # expect: RESULT: PASS (0 finding(s))
python tools/repo_manifest.py . --check REPO-MANIFEST.json   # expect: OK
python tools/token_estimate.py --help
```

## Still open

- Python 3.12 runs only in CI, not locally; macOS and Python 3.9 are untested.
- Seven of the 12 tools have run on real files of ours ([`docs/receipts`](docs/receipts/README.md)); the other five only on made-up data here. A first real adopter's feedback is the next evidence.
- No outside review of this scorecard exists.
- Throughput, quality parity and concurrent-request behaviour for the local-model guides stay UNKNOWN (see `CLAIMS-AND-EVIDENCE.md` C8, C9).
- Incident receipts behind the ADRs are private and cannot be reproduced from this repo.
