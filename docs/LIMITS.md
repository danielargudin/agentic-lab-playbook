# What does not work, and the limits

Read this before adopting anything. It is deliberately blunt.

## Evidence limits

- **One studio, a few weeks.** The incidents behind the ADRs come from one operator running many agent sessions between roughly November and December 2026. There is no control group and no before/after measurement. "It held for us" is [UNVERIFIED](../CLAIMS-AND-EVIDENCE.md) for you.
- **Receipts are private.** The incident counts, request counts and timings quoted in ADRs are labelled REPORTED. You cannot reproduce them from this repository.
- **No outside review.** No person other than the owner has reviewed this repository, and it has had no security audit. Until 2026-12-27 a file here held our own grade of it (4.74 out of 5); a reader could not check a grade, so the file is removed ([`CORRECTIONS.md`](CORRECTIONS.md)).
- **No outside use that we know of.** On 2026-12-27: 0 stars, 0 forks, no issue or pull request from anyone but the owner's account.
- **Review by a different agent is a habit, not a check.** Nothing in this repository can tell who reviewed a change. Of the 18 pull request descriptions up to 2026-12-27, two (11, 18) say what an agent's review found, and three (6, 13, 16) only ask for a review or say that one is pending. The other 13 do not mention one. The branch `main` is not protected: GitHub does not refuse a merge while a check fails.
- **The automated review sees the first version only.** Codex, OpenAI's review bot, read 16 of those 18 pull requests when they were opened and stopped on two (14, 15) at its usage limit. It left eight findings on five of them (3, 10, 12, 17, 18). No finding has a written answer on its pull request. Four are fixed; these four are open on 2026-12-27:
  - [3](https://github.com/danielargudin/agentic-lab-playbook/pull/3#discussion_r5019609167): an extra private rule that also matches the made-up leak in `test_scan_would_catch_a_planted_leak` makes that test fail on a clean tree.
  - [12](https://github.com/danielargudin/agentic-lab-playbook/pull/12#discussion_r5036539894): if the name of a git worktree folder holds a line break, the tree screen does not find the extra private rules in it.
  - [18](https://github.com/danielargudin/agentic-lab-playbook/pull/18#discussion_r5065519725): `agent_roster` keeps one record for all target folders with the same parent, so an install into one can lose what it knew about the other.
  - [18](https://github.com/danielargudin/agentic-lab-playbook/pull/18#discussion_r5065519728): the scorecard of `agent_roster` does not count a reviewer role that has a reviewer of its own.

## Code limits

- **Single machine, file based.** Every tool reads and writes local files. There is no cross-host locking, no database and no network service.
- **No concurrency guarantee.** [`closure_merge`](../tools/README.md#closure_merge) writes atomically and backs up, but two simultaneous runs can race. `features/lane_lock` and `features/never_twice` are tested with six real processes racing on one machine (exactly one wins) and with a simulated crash; behaviour under heavy contention, on a network share, or after power loss is UNKNOWN. Neither is a distributed lock.
- **Not a security boundary.** The privacy and deny-pattern screens ([`repo_check`](../tools/README.md#repo_check)) match shapes such as private IP ranges and token prefixes. They cannot see a name, a secret that looks ordinary, or private facts written in prose. They are a last line of cheap defence, not a secret scanner. The public-tree denylist test (`tests/test_public_tree_denylist.py`) has the same limit: it cannot recognise a personal name or a private fact written in plain prose. Use a dedicated scanner and human review before publishing.
- **Commit e-mail check.** It reads the commits that are in the clone: in a shallow clone those are the last ones only, and it does not say so. It has to be given the top folder of a repository. A merge of a signed tag copies the tag, tagger address included, into the merge commit (`mergetag`); neither the hook nor the check in CI reads that copy. The pre-push hook does not look at what a push replaces: with `--force`, a push over commits that somebody else pushed first goes through.
- **Tag screen.** The tree screen reads the names and messages of the local tags under `refs/tags`, not what is being sent. A listed string still gets through the hook in: a tag name given only in the push command (`HEAD:refs/tags/<name>`), the message of an inner tag of a nested tag, the content of a tagged file object (blob), and a tag object pushed by its id after the local tag was deleted.
- **Regex is not understanding.** [`lesson_lint`](../tools/README.md#lesson_lint) and [`post_lint`](../tools/README.md#post_lint) catch wording. A rephrased mistake gets through. A rule that matches too much trains people to suppress it.
- **A gate can only check what it was told to check.** [`retro_gate`](../tools/README.md#retro_gate) verifies a retro has a mechanism and a check; it cannot tell whether the mechanism is correct. [`rubric_panel`](../tools/README.md#rubric_panel) aggregates numbers; it cannot tell whether the graders were independent.
- **Placeholder platform rules.** The limits in `tools/examples/post_rules.json` are invented for the example. Platforms change their limits; set yours from current documentation.
- **Python versions and systems.** CI runs the full suite on the versions listed in `.github/workflows/tests.yml`. Others are untested: Python 3.9 and older, and macOS. Python 3.12 has run only in CI.
- **Nothing to check.** A test requires that each guard refuses one or more ways of being given nothing. It does not show that there is no other way. `post_lint` with rules that hold no limit for the platform still looks for placeholders and blank lines, and passes.
- **Coverage.** The floor in CI counts the lines and branches of `tools/` only. `features/` is not measured.
- **Tools on made-up data only.** Five of the twelve tools have no run on real files here ([`receipts`](receipts/README.md)).
- **Agent suggestions are word matching.** On our own held-out launches [`agent_roster`](../features/agent_roster/README.md) was right first time on 66% of 248 where a role had been named, and on 7 of 18 recent generic ones. Three suggestions were no better than always naming the three most common roles ([case study](CASE-STUDY-AGENT-ROUTING.md)).

## Things that are missing on purpose

- No agent runtime, no scheduler, no model, no hosted service.
- No multi-person approval flow. The owner was one person; rules about two-person review are absent because we never needed them.
- No controlled comparison of the local-model serving guides: throughput under concurrent requests, quality difference between quantizations and tool-call pass-through beyond light testing are UNKNOWN ([`CLAIMS-AND-EVIDENCE.md`](../CLAIMS-AND-EVIDENCE.md) C8, C9).

## Known rough edges

- The commit e-mail check covers the history you get with a clone. It says nothing about forks, caches or old copies.
- `closure_merge` compares `ts` as text; mixed time formats sort wrongly.
- `repo_check --claim` takes one capture group; it cannot compare two numbers in one sentence.
- `sha_verify` follows the `sha256sum` text format only (no manifest signing). A hash list proves a file is unchanged since the list was made, not that the list is trustworthy; sign or publish it separately if that matters.
- `token_estimate TEXT` counts the words you type. If you give it a file name, it counts the name, not the file; use `token_estimate.py - < FILE`.
- `vram_calc` was 24 percent too low for the weights of the one published model we compared ([`docs/receipts`](receipts/README.md)): the model's name does not tell its extra table. Use the real file size.
- The pre-push hook was tried on Linux and Windows, not on macOS, and `git push --no-verify` skips it.
- The worked examples use fixture data. A pass on a fixture is not a claim about your production system.

## If you find a limit not listed here

Open an issue using the bug template. A limit nobody wrote down is a bug in this page.
