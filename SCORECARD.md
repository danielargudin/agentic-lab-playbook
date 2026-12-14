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

## Re-run it

```bash
python -W error::ResourceWarning -m unittest discover -s tests   # expect: Ran 107 tests ... OK
python tools/token_estimate.py --help
```

## Still open

- Python 3.10 and 3.11 are untested; add them to the CI matrix once run.
- Throughput, quality parity and concurrent-request behaviour for the local-model guides stay UNKNOWN (see `CLAIMS-AND-EVIDENCE.md` C8, C9).
- Incident receipts behind the ADRs are private and cannot be reproduced from this repo.
