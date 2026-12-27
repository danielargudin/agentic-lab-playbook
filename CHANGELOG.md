# Changelog

## Unreleased - 2026-12-27
- **Fixed, may need action:** some checks passed when there was nothing to check. `commit_email_check` said "commit emails ok" for a folder inside another repository, because git answered for the repository around it, and for a `--rev` range without a commit. `never_twice.py` said "PASS clear" for a ledger that does not exist and for an empty account. `lessons_to_gate.py` passed an empty draft, and `handoff_bundle.py verify` a bundle without a file. All of these are refused now. Before the first use of `never_twice.py` on the command line, create an empty ledger file. `docs/INCIDENTS.md` has five rows for them, and each of its rows now starts with the day of the fix, which the check compares with the commit.
- Fixed: `retro_gate`, `rubric_panel` and `preflight_gate` ended in a Python traceback for a missing file. They now print a message and exit with 2.
- Added: a test requires a case with nothing to check for each guard in `docs/REFUSALS.md`, and a test follows links to a heading.
- Changed: the README is rewritten, in the section order of the sibling projects: what it is, a facts line, one command, the limits, the method in four steps with what enforces each step and where nothing does, what did not work.
- Added: `docs/facts.py` writes the facts line of the README: tests, coverage, CI systems, last release, imports from outside the standard library, inventory. `tests/test_facts.py` and CI fail when the line and the count differ, and when a count could not be made. The coverage job compares the measured coverage.
- Added: `docs/CORRECTIONS.md`, twelve statements that were wrong or that a reader could not check, with what is true and since when. `tests/test_corrections.py` looks up the commits and fails if the old words come back.
- Fixed: the pull request template and `guides/FAQ.md` told readers to run pytest, which skips the tests in `features/`. `CONTRIBUTING.md` had been corrected on 2026-12-14; the other two were missed.
- Fixed: `AGENTS.md` said that each rule points at a decision record. 10 of the 34 do.
- Removed: a sentence in `guides/FAQ.md` about what the repository does not contain, which no reader can check.
- Fixed: the README said "Verify in 30 seconds", and START-HERE "(1 minute)", above the command that runs every test. It took 2 minutes 14 seconds for 319 tests on 2026-12-27.
- Fixed: the README said that every rule is tied to a dated incident. 10 of the 34 rules name a decision record.
- Removed: `SCORECARD.md`, our own grade of this repository (4.74 out of 5). A reader cannot check a grade. What it listed as still open is in `docs/LIMITS.md`.
- Removed: the picture at the top of the README (`assets/hero.png`). It held counts that no script could keep right, and how it was made was not recorded. Claim D3 goes with it.
- Removed from the README: three badges that nothing checked, the line that asked for a star, and the table "What is distinctive here".
- Fixed: in a copy without git history (a download), `python tests/test_incidents.py` printed NOT PROVEN for every row and did not mention the history. In a copy that lay in a folder of another repository, git answered for that repository and the test run failed ten times. The check now prints COULD NOT CHECK and exits with 2, and the test run skips. `docs/INCIDENTS.md` has the row.
- Fixed: a passing test run printed three error lines (`fatal: cannot change to ...`, `INPUT ERROR (nothing written)` twice), from two tests that let a refused case write to the screen. The tests now catch the message and require it.
- Changed: the pull request template asks who tried to break the change, other than its author. "Not reviewed" is an allowed answer.
- Changed: `REPO-MANIFEST.json` names `docs/INCIDENTS.md` and `docs/CORRECTIONS.md` as entry points, not the removed scorecard.
- Fixed: `lesson_lint` and `repo_check` printed PASS for a folder whose only page is blank, and `agent_roster` said "no drift" for a source without a role. All three now exit with 2.
- Tests: 405 (was 365).

## Unreleased - 2026-12-23
- Added: line and branch coverage in CI, with a floor.
- Fixed: `lane_lock` wrote the next line onto a line that had been cut off (a writer died part way through), so that line was lost. A lost release left the lane held until it went stale; after a cut-off `RELEASED` line, a second owner could also get the lane. It now starts a new line. A line cut off inside its timestamp, before its second word or inside a non-ASCII character still stops the tool with an error.
- Fixed: on Linux the pre-push hook never ran after the `cp` in `tools/README.md`, because the file was not marked as executable; git ignored it and pushed. If you installed it before, copy it again.
- Changed: the hook refuses the push when it finds no Python. Before, it said so and let the push through.
- Fixed: the pre-push hook refused every push if `python3` was only a placeholder that prints a hint, as Windows can have. It now takes the first of `python3` and `python` that really runs Python code. Copy the hook again to get this.
- Fixed: if somebody else had pushed first, the hook stopped with `bad object`. It now checks the whole history, and, without `--force`, git then says to fetch.
- Fixed: the hook did not look at the tagger address of an annotated tag that is pushed, only at commits. A tag with another address is refused now. Pull to get this: the installed hook uses the check in your current branch, so an older branch still has the old one. Tags that you pushed before were not checked by the hook; run `python tools/commit_email_check.py .` to check every tag in your clone.
- Fixed: from a second git worktree the tree screen read the `.git` file there and the hook refused every push. It now screens the tracked files and the commit messages in a worktree too, and uses the untracked extra rules of another worktree that has them, also from the first folder.
- Fixed: `retro_gate` kept only the last of two sections with the same heading, so a root cause that blames a person could pass. The texts are now joined.
- Fixed: `vram_calc` could say "DOES NOT FIT" and "short by 0.0 GB". A gap that small is now "less than 0.1 GB".
- Added: tests that make a real `git push` through the hook, in a temporary repository.
- Added: `docs/receipts/`, tools run on real files with their whole output, run again by `tests/test_receipts.py`. Seven tools have one, and two skills a work receipt; the others are listed as having none.
- Changed: the commit e-mail claim covers the current history only; an exception list that no longer matched anything is gone.
- Fixed: in a worktree of a bare repository the tree screen did not find the untracked extra rules, so a push from there was screened without them. It now reads them from the other worktrees that have the file.
- Changed: for a tag with a disallowed address, `commit_email_check` says to make the tag again. Before, it said to rewrite commits.
- Added: two limits of the commit e-mail check are now written down (`mergetag`, `--force`).
- **Fixed, may need action:** an empty option value (a shell variable that was not set) skipped a check and the tool said PASS: `repo_check --deny-file ""` ran without the deny list, `verify_handoff --sha256 ""` did not compare, and `post_lint --text-file ""` read standard input instead. All three now refuse, and so do `repo_manifest --check ""` (which compared nothing and exited 0), `--write ""` and `sha_verify check --root ""`.
- Fixed: the tree screen did not read the names or messages of tags, so a private string in an annotated tag could be pushed. It now screens the names and messages of local tags (bypasses are listed in `docs/LIMITS.md`); an old local tag with such a string stops the next push until it is made again.
- Added: `docs/INCIDENTS.md`, seven faults of this repository with the fix commit and today's test, which fails when the old file comes back. `python tests/test_incidents.py` checks both.
- Added: `docs/REFUSALS.md`, what each guard refuses. `tests/test_refusals.py` runs every row through the real command.
- Added: a receipt of which skills Claude Code lists: 12 of 12 when they are copied to `.claude/skills/` or given with `--plugin-dir`, 0 of 12 when the clone is only opened. A test checks the structure of each `SKILL.md` in a clean clone.
- Fixed (found by that test): the description of the skill `post-preflight` had a colon without quotes, which a strict YAML reader refuses. Claude Code had read it anyway.
- Added: `features/agent_roster`, a Claude Code hook that suggests a specialist for a generic agent launch, one source for role files (install, drift check, rollback), a scorecard and a held-out test of the suggestions; and `docs/CASE-STUDY-AGENT-ROUTING.md`, with what did not work.
- Fixed before release: in `agent_roster`, two target folders beside each other shared one install record, so a rollback of one could move out a file made by hand. Each target has its own record now. The scorecard left out launches of a reviewer whose work goes to another reviewer.
- Tests: 365 (was 273).

## Unreleased - 2026-12-22
- Fixed: `lesson_lint` and `repo_check` printed PASS and exited 0 for a path that does not exist, or when there was nothing to scan. Both now exit 2.
- Fixed: `post_lint` missed a banned phrase split by a line break, an invisible character or full-width letters; ignored a misspelt setting; raised a traceback on a missing draft; and did not count non-Latin hashtags, or hashtags starting with `www.`. Unknown or wrongly typed settings are now a rules error (this can reject a rules file that used to load).
- Changed: `post_lint` matches phrases inside one paragraph; `TODO` and `TBD` count in capitals or before a colon (Spanish "todo" passes); hashtags glued to a link are counted.
- Fixed: `sha_verify create` on a missing folder, `closure_merge` with an empty or missing file, and `repo_check` with no check left to run now exit 2.
- Fixed: UTF-16/32 or NUL-filled text passed `repo_check`, `lesson_lint`, `post_lint` and `lessons_to_gate` because no pattern could match it, and could hide TODO marks or a manifest in the handoff checks. It is now refused and named.
- Fixed: in `features/lane_lock` and `features/never_twice`, a contender that saw an abandoned guard file could remove the fresh one that replaced it. Shown with a forced interleaving in a test, not observed in real use.
- Changed: private vulnerability reporting is switched on for this repository, and `SECURITY.md` links to the report form.
- Fixed: the commit e-mail check in CI looked only at branches and tags. A pull request is checked out without a local branch, so its commits were not checked. HEAD is now included.
- Tests: 273 (was 240).

## 0.4.0 - 2026-12-22
Includes the two "between releases" sections below.
- Fixed: README, AGENTS.md, START-HERE and CLAIMS stated 227 tests while 235 ran.
- Added: `tests/test_repo_consistency.py` counts the tests the documented command runs and fails when a page states another number. 240 tests.
- Fixed: START-HERE stated 11 tests for `never_twice`; 15 run. The same check covers it.
- The tree screen can load extra rules from an untracked file (`tests/test_public_tree_denylist.py`), and the pre-push hook runs it.
- README: a runnable example with its output near the top.

## Between releases - 2026-12-18
- Added: `tools/commit_email_check.py` (fails if any commit author, committer or tagger email is not a GitHub noreply address; allowlist file `.commit-email-allow`), `tools/hooks/pre-push` template, and a CI step that runs it on full history. Tools: 12.
- Fixed (found by the new race test): `features/never_twice` could record the same intent twice when two processes ran at once (all six test processes won; expected one). `record_intent` and `resolve` now run under an `O_EXCL` guard file. A crash that leaves a half-written last line now returns HOLD (`RECONCILE: ... partial line`) instead of raising or passing; a corrupt line anywhere else raises `ValueError`.
- Fixed (found by the new race test): `features/lane_lock` guard acquisition crashed on Windows with `FileNotFoundError` or `PermissionError` when another process removed the guard file between our open and our stat (one run in about six). Both are now retried.
- Tests: `ConcurrencyAndCrashTests` (never_twice, 4), `ConcurrencyTests` (lane_lock, 2), `tests/test_guides.py` (3: the KV-cache lines in `guides/RECIPES.md` must match `tools/vram_calc.py`, every POSIX loop has a PowerShell twin), `tests/test_repo_manifest.py` (6). 227 tests in total (was 211).
- Added `tools/repo_manifest.py` (the 11th tool) and the generated `REPO-MANIFEST.json`; CI runs `--check`.
- Docs: PowerShell equivalents for the POSIX loop, `grep`, `<` redirection and `tail` in `guides/RECIPES.md`; Windows notes in `README.md` and `docs/START-HERE.md`; `CLAIMS-AND-EVIDENCE.md` header and counts refreshed (A1, A2, A3, A5, A6), new rows A16, A17 and D5; `docs/LIMITS.md` states the concurrency scope.
- CI had been red because of a commit address that is not a noreply address. New commits are checked.
- `SCORECARD.md` gains a v4 self-assessment; the re-run grading is recorded outside the repository.

## Between releases - 2026-12-16
- Added `tests/test_public_tree_denylist.py` and `tests/fixtures/public_tree_denylist.json`: a denylist screen over every tracked file, file name and commit message, with must-match and must-not-match examples per rule, plus a hashed list of private machine and user names (7 tests).
- Added `tests/test_workflow.py` (5 tests): actions pinned by full commit SHA, read-only token, no secrets, timeouts.
- CI: pinned `actions/checkout` and `actions/setup-python` by SHA, `persist-credentials: false`, `timeout-minutes`, concurrency, push runs on `main` only plus pull requests.
- Docs: `docs/examples/01-result-card.md` (one-page card for the first walkthrough, checked by `test_examples.py`); `docs/FIRST-READER-RUN-20261216.md`; START-HERE path table now says what you should see; README gains a work-in-progress note.
- Tests: 211 (was 198). The commit-email check also accepts GitHub's private-address form.

## 0.3.0 - 2026-12-14
- Added seven tested, stdlib-only CLI tools (89 new tests): `sha_verify`, `closure_merge`, `rubric_panel`, `retro_gate`, `lesson_lint`, `post_lint`, `repo_check`. Index and exit-code contracts: `tools/README.md`. Synthetic example inputs in `tools/examples/`.
- Added `docs/`: `START-HERE.md`, `ARCHITECTURE.md` (two mermaid diagrams), `FAQ.md`, `LIMITS.md`, three worked examples whose commands are run by `tests/test_examples.py`, and `releases/v0.3.0.md`.
- Glossary: eight new terms (closure, deny pattern, disagree, fail closed, HOLD, receipt id, retro gate, single writer).
- Hygiene: `.gitattributes` (LF), `CODEOWNERS`, CI matrix extended (Python 3.10, 3.12, 3.13 on Ubuntu; 3.12 on Windows) plus a `repo_check` step; consistency test now fails when a tool is missing from `tools/README.md`.
- Tests: 198 (was 107). `CLAIMS-AND-EVIDENCE.md` A1, A2, A3 updated; A11 and A12 added. `SCORECARD.md` gains a v3 table.

## 0.2.5 - 2026-12-14
- Fixed: 14 `open()` calls in features and their tests leaked file handles (ResourceWarning); they now close deterministically. The suite passes with `-W error::ResourceWarning`.
- Fixed: five CLI tests printed demo output (including `RESULT: FAIL`) during a passing run; output is now captured.
- Fixed: `tools/token_estimate.py --help` counted the flag as text; it now prints usage.
- Fixed: `CONTRIBUTING.md` told contributors to run pytest, which skips the feature tests; it now names the unittest command.
- Added `tests/test_repo_consistency.py` (7 tests): doc counts, relative links, skill front matter, ADR sections, a privacy pattern screen, commit-email check.
- CI: runs on Ubuntu and Windows; test count claims updated to 107 (README, AGENTS.md, CLAIMS-AND-EVIDENCE.md).
- Added `SCORECARD.md` (baseline and v2 self-assessment against a stated rubric).

## 0.2.4 - 2026-12-11
- README: leads with what is distinctive (agent-factory rules, ADRs, lane lock, never-twice ledger, gates, receipts); beginner local-model guides moved below; removed duplicated sections; replaced "eight months" with the provenance window (about six weeks of receipts); corrected counts (9 features, 3 tools, 99 tests).
- Added `AGENTS.md`, `llms.txt` and `CLAIMS-AND-EVIDENCE.md` (claim, evidence, status).
- Added a short AI-assistance paragraph to Provenance.
- Linked the companion measurements repository (genesis-recipes).
- Names guide: explained the Q8_0 size gap (n-gram table at 4-bit class) as an ESTIMATE; Local Models 101 section 11 gained a metadata block and fixed the `--parallel` wording (4 slots configured).
- ADR 0008: resolved the hardware `[VERIFY]` hedge. Guides: removed prompt-provenance wording.
- CI: runs `python -m unittest discover -s tests` (99 tests; pytest collected only 26 and skipped the feature tests); workflow keeps `permissions: contents: read`.
- Added `.gitignore`; `CITATION.cff` version synced to 0.2.4.

## 0.2.3 - 2026-12-11
- Names guide and Local Models 101: re-measured the served Qwen4-35B-A3B Q8_0 setup (49 GB weights across 3 shards, about 62 GiB GPU memory, 4 slots, 1,048,576-token pool, llama.cpp build 12977); noted the roughly 20B lookup table behind llama.cpp's 55.5B parameter count.
- ADR 0008: the 90.8 GB reading was the whole card, not the model alone.
- README: softer "about 10 minutes" wording with the download caveat; test command that needs no install.
- Added `guides/WHAT-PEOPLE-WANT-LOCAL-AI.md`.

## 0.2.2 - 2026-12-11
- Names guide: Qwen4-35B-A3B Q8_0 sizes now use measured figures (about 45 GB weights on disk, about 63 GB GPU memory in use with long context).

## 0.2.1 - 2026-12-11
- Names guide now decodes `Qwen4-35B-A3B` (the model our lab runs); size figures marked as estimate or [VERIFY].

## 0.2.0 - 2026-12-11
- Added `guides/RECIPES.md` (run small models locally, quantization picker, ten mini-projects).
- Added `guides/WHAT-THE-NAMES-MEAN.md` (parameters, MoE "A3B", tokens, context, GGUF) and `guides/FAQ.md`.
- Added `tools/token_estimate.py` (approximation, flagged) with tests.
- Added community files: CONTRIBUTING, SECURITY, CODE_OF_CONDUCT, issue and PR templates, CITATION.cff, GOOD-FIRST-ISSUES.
- Added CI workflow, hero image, architecture diagram, README rewrite.

## 0.1.0 - 2026-12-10
- First public release: glossary, standards, 10 ADRs, 12 skills, 9 tested reference features, local-model guides, VRAM calculator.
