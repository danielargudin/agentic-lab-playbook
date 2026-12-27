# Claims and evidence

Each headline claim in this repository, the exact evidence behind it, and its status. First written 2026-12-11; rows A1-A3, A5, A6, A16 and A17 re-checked 2026-12-18 against `main` of that day plus the 2026-12-18 change set (see `CHANGELOG.md`, Unreleased). Rows not named here keep the date in their own cell. `REPO-MANIFEST.json` lists every row id with its status label.

Status labels: **VERIFIED** (you can re-run it from this repo), **REPORTED** (transcribed from our records; the source is not in this repo), **MEASURED-EXTERNAL** (raw file with a hash in the companion repository https://github.com/BeeatriceAI/genesis-recipes), **ESTIMATE**, **UNVERIFIED** (we cannot show it from public material), **UNKNOWN** (not measured), **OPEN** (a known defect or exception, with its next step stated).

## A. What you can re-run

| # | Claim | Evidence | Status |
|---|---|---|---|
| A1 | The 12 tools and 10 reference features have unit tests, and all pass. | `python -W error::ResourceWarning -m unittest discover -s tests` prints `Ran 365 tests ... OK (skipped=1)`. Run 2026-12-27, Python 3.14, Windows 11. Split: 231 in `tests/` (tools, repository checks, worked-example runner), 134 in `features/*/test_*.py`. | VERIFIED |
| A2 | `python -m pytest -q tests` collects only the 231 tests in `tests/`, not the 365 total (counted 2026-12-27: 231 of 365). | `pytest -q tests` on 2026-12-23 printed `212 passed, 1 skipped`. The feature tests load through a `unittest` shim, so CI now uses `unittest` (see `CHANGELOG.md` 0.2.4). | VERIFIED |
| A3 | The repo holds 10 ADRs, 12 skills, 10 features, 12 tools. | `ls docs/adr skills features tools`; `tests/test_repo_consistency.py` fails if a count, a relative link, a skill front-matter name or an ADR section drifts. | VERIFIED |
| A10 | The working tree has no private LAN address, UNC or user-profile path, token-shaped string, or non-noreply commit email. | `tests/test_repo_consistency.py` `PrivacyScreen` (a pattern screen, not a secret scanner; it cannot catch names or prose). | VERIFIED (screen only) |
| A13 | No tracked file, file name or commit message matches the public-tree denylist: private ranges, UNC and home paths, private hostnames, email addresses other than noreply ones, token shapes, private-key headers and credential assignments, plus extra rules a checkout supplies. Each rule is tested against its own examples. | `tests/test_public_tree_denylist.py` with `tests/fixtures/public_tree_denylist.json`. A pattern screen: it cannot see personal names, prose, or secrets that do not look like these shapes. | VERIFIED (screen only) |
| A14 | The CI workflow pins every action by full commit SHA, uses a read-only token, references no secrets and sets a timeout. | `tests/test_workflow.py`. Whether the pinned SHAs are the ones you would choose is for you to check. | VERIFIED |
| A15 | A one-off regex pass over every commit (diffs, messages, author fields; 18 commits at 4456aec) found no private path, address, hostname, token shape or non-noreply email. | Run 2026-12-16 with the same shapes as A13 plus a long-hex pass. The script is not in this repository, so you cannot re-run that exact pass; the A13 test covers messages and authors only. | REPORTED |
| A4 | The VRAM calculator follows `weights = params x bits / 8` plus KV cache `2 x layers x kv_heads x head_dim x bytes x context`, times a 1.15 overhead factor. | `tools/vram_calc.py` source; `tests/test_vram_calc.py`. The 1.15 factor is a rule of thumb, not a measurement (stated in the source). | VERIFIED (arithmetic only; not a memory measurement) |
| A5 | The never-twice ledger blocks a duplicate irreversible action and blocks a blind retry after an unknown outcome. | `features/never_twice/never_twice.py`, 18 tests in `test_never_twice.py`; design in ADR 0007. | VERIFIED for the reference code. The incidents that motivated it: REPORTED (B1). |
| A6 | The lane lock makes acquisition atomic with an `O_EXCL` guard file and detects stale locks. | `features/lane_lock/lane_lock.py` (`_guarded`); 15 tests, including `ConcurrencyTests`: six processes start together and exactly one acquires, and a holder that never releases goes stale and is broken. `StaleGuardRaceTests` simulates the interleaving in which a second contender would remove a fresh guard file (a forced sequence, not a natural race). A file mutex on one machine is the stated scope. | VERIFIED (six-process race and a stale-holder case on one machine, Windows 11; Linux runs only in CI); behaviour under heavy load or on a network share UNKNOWN |
| A7 | An empty preflight gate or a raising check returns HOLD. | `features/preflight_gate/`, 10 tests. | VERIFIED |
| A8 | A missing measurement prints UNKNOWN, never 0. | `features/unknown_not_zero/`, 9 tests; ADR 0009. | VERIFIED |
| A9 | A written lesson can be turned into an executable lint and uncovered lessons are listed. | `features/lessons_to_gate/`, 8 tests. | VERIFIED |
| A16 | Two processes cannot both record the same intent in the never-twice ledger, and a crash that leaves a half-written last line blocks action instead of passing. | `features/never_twice/test_never_twice.py` `ConcurrencyAndCrashTests`: six processes race to record one intent and exactly one wins; a partial last line returns HOLD; a corrupt middle line raises. Before this fix the race test failed (all six won), see `CHANGELOG.md`. | VERIFIED (single machine; not a distributed lock; not run against power loss) |
| A17 | `REPO-MANIFEST.json` matches the repository, and the KV-cache numbers printed in `guides/RECIPES.md` match what `tools/vram_calc.py` prints. | `tests/test_repo_manifest.py`, `tests/test_guides.py`. | VERIFIED (arithmetic and inventory only) |
| A11 | The seven gate tools fail closed: empty input, an unknown platform, a missing score, an empty checksum file and an unusable path are failures, not passes. The exit code differs by tool: some report a missing file as a Python traceback with exit 1. | One test per case in `tests/test_post_lint.py`, `test_rubric_panel.py`, `test_sha_verify.py`, `test_retro_gate.py`, `test_closure_merge.py`, `test_lesson_lint.py`, `test_repo_check.py`. | VERIFIED (synthetic data) |
| A12 | The commands in `docs/examples/` produce the output shown there. | `tests/test_examples.py` runs them. Output blocks are hand-copied; the test asserts the load-bearing lines. | VERIFIED (fixtures; not a claim about production) |
| A18 | Seven of the 12 tools print the committed output again when run on real files: this repository, a real defect of it, and published measurements. Two of the 12 skills have a work receipt. | `docs/receipts/`; `tests/test_receipts.py` runs them again. Five tools and ten skills have no receipt, and the pages say so. | VERIFIED for the tools (our own files; not a claim about usefulness); REPORTED for the two skills |
| A19 | Seven faults of this repository each have a fix commit in the history and a test that fails when the old file comes back. | `docs/INCIDENTS.md`; `python tests/test_incidents.py` checks both, also in CI. One row can only be checked on Linux. | VERIFIED (for these seven; not a claim that such faults became rarer) |
| A20 | Each guard refuses the cases listed in `docs/REFUSALS.md`, with the exit code and message shown. | `tests/test_refusals.py` runs every row through the command, and the hook through a real `git push`. | VERIFIED (made-up inputs) |
| A21 | Claude Code 2.1.265 lists all 12 skills when they are copied to `.claude/skills/` or given with `--plugin-dir`, and none when the clone is only opened. | `docs/receipts/skill-load.json`, made by `docs/receipts/skill_load_check.py` on 2026-12-27, not signed in. CI checks the structure of the files only. | VERIFIED on one machine (listed, not used) |
| A22 | A real Claude Code 2.1.265 runs the `agent_roster` hook, passes its advice to the model and launches the agent; with the hook's folder gone it still launches the agent. It lists and drops role files as the table behind `lint` says (43 forms, with plain and with Windows line endings). | `python features/agent_roster/claude_code_check.py`, run 2026-12-27 on Windows 11 with a stand-in model on the same machine, not signed in. Not in CI. The rest of the feature: 43 tests in `test_agent_roster.py`. | VERIFIED on one machine (that the advice arrives, not that a model follows it) |

## B. Incident-backed claims (sources private)

| # | Claim | Where stated | Status |
|---|---|---|---|
| B1 | The ADRs record real incidents with dates (for example ADR 0002 band-tee art printed too high on 2026-11-23 and 2026-12-07; ADR 0007 duplicate comments after a retry). | `docs/adr/0002`, `0007`, `0009` | REPORTED. Lesson files and release logs are in a private repository. Not reproducible from public material. |
| B2 | Before 2026-12-04, 272 of 273 agents used one resident model; about 10,000 requests; average about 122k prompt tokens. | ADR 0008, Context | REPORTED. Source counters not published. |
| B3 | Median 20.9 s and p95 168 s for a first benchmark, with the disk share UNKNOWN. | ADR 0008, Context | REPORTED. Sample size not recorded here. |
| B4 | The rules "held" for us. | README Honest limits | UNVERIFIED. One studio, weeks, no controlled comparison, no before/after measurement. |
| B5 | Before 2026-12-22, 99% of 2,621 dated agent launches were generic; from 22 to 26 December 3 to 13% a day. The first suggestion was right on 66% of 248 held-out launches (33% for always naming the most common role) and on 7 of 18 recent generic ones. | `docs/CASE-STUDY-AGENT-ROUTING.md` | REPORTED. The launch records are private. Before that date the counted sessions could not see any role file. Putting the files in place, six new roles, an instruction and the hook arrived on the same night, so none gets sole credit; quality of the work was not measured. |

## C. Serving and measurement claims

| # | Claim | Evidence | Status |
|---|---|---|---|
| C1 | Cold-start disk effect: first request of about 101,747 prompt tokens took about 990 s on a hard disk with a fresh server; a fresh server with page cache evicted took 43 s for 225,044 tokens on NVMe; a warm server on the hard disk took 94 s for 249,173 tokens. | genesis-recipes `recipes/028-qwen4-35b-a3b-llamacpp/RECIPE.md` section 3 (one sample each, 2026-12-04). The prompts are not identical and no matched A/B was run, so we give no speed-up ratio. | REPORTED. Hashes in that recipe are of private originals. |
| C2 | The served setup: llama.cpp build b12977, Q8_0 weights in 3 shards (about 49 GB), q8_0 KV cache, 4 slots sharing a 1,048,576-token pool, MTP draft depth 3; the process held about 62 GiB of one GPU per `nvidia-smi` on 2026-12-11. | `guides/LOCAL-MODELS-101.md` section 11 (metadata block); command, commit and file hashes in genesis-recipes `recipes/028-qwen4-35b-a3b-llamacpp/CONFIG.md`. | REPORTED. We cannot show the `nvidia-smi` output here. |
| C3 | Q8_0 weights of Qwen4-35B-A3B are about 49 GB on disk while 35e9 x 8.5 / 8 predicts about 37 GB. | `guides/WHAT-THE-NAMES-MEAN.md`. Reason from our data: llama.cpp counts about 55.5B parameters, including a roughly 20B-entry n-gram table that the publisher stores at 4-bit class (IQ4_NL), per genesis-recipes 028 `CONFIG.md`. Arithmetic: about 35B x 8.5 / 8 + 20B x 4.5 / 8 is about 48 GB. | ESTIMATE. Consistent with the 49 GB shard sizes (measured 2026-12-11). Not confirmed by a tensor-type dump. |
| C4 | Image-model seconds per image on one card, from 253 jobs. | genesis-recipes `recipes/016-.../raw/image-job-timings-20261106.csv`; its `SHA256SUMS.txt` verifies for the CSV (checked 2026-12-11 with CR characters stripped from the sums file). | MEASURED-EXTERNAL |
| C5 | Kinetic prompts versus label-only prompts, frame-difference proxy: 1.4 and 2.6 versus 10.1 to 19.3. | genesis-recipes recipe 023, `raw/kinetic-ab-metrics.csv`. One seed per variant; a proxy, not a quality score. | MEASURED-EXTERNAL (small sample) |
| C6 | Held frames: 33.5 s of a 195 s cut (17.2 percent). | genesis-recipes recipe 024. The fix is stated as not yet run. | MEASURED-EXTERNAL |
| C7 | A second large-context request overran a 262,144-token shared cache in four episodes. | genesis-recipes recipe 018, `raw/`. One evening, one engine. | MEASURED-EXTERNAL |
| C8 | Quality parity with hosted models, "better", "cheaper" or "faster than X". | Not claimed. ADR 0008 says none of our files support it. | UNKNOWN |
| C9 | Throughput with more than one concurrent request on the Qwen4 setup; Q8_0 versus FP8/BF16 quality deltas; tool-call pass-through beyond light testing. | `guides/LOCAL-MODELS-101.md` section 11, "Known open items". | UNKNOWN |

## D. Provenance and housekeeping

| # | Claim | Evidence | Status |
|---|---|---|---|
| D1 | The text and code were written with AI assistance and approved by the owner. | README Provenance. Commit trailers name the AI co-author where present. | REPORTED (our statement) |
| D2 | Commands in the guides were "checked against upstream docs on 2026-12-10/11". | Point-in-time. Flags change; each guide carries `[VERIFY]` where we could not confirm. | REPORTED |
| D3 | `assets/hero.png` is the hero image. | Generation tool and licence not recorded in this repo. | UNVERIFIED (provenance UNKNOWN) |
| D5 | Every commit author and committer address in the current history is a noreply address or on the list in `.commit-email-allow`. | `tests/test_repo_consistency.py` `test_only_noreply_commit_emails`; `python tools/commit_email_check.py .` in a full clone. | VERIFIED (current history only) |
| D4 | Third-party facts in `guides/ENTERPRISE-OPEN-WEIGHTS.md` (a named vendor model). | Read from two web pages in December 2026; the guide labels them "not verified". Re-read before relying on them. | UNVERIFIED |

## How to add a claim

Add a row with the exact file, command or receipt, the date you ran it, and one of the labels above. If you cannot name a file or command, the row is UNVERIFIED.
