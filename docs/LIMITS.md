# What does not work, and the limits

Read this before adopting anything. It is deliberately blunt.

## Evidence limits

- **One studio, a few weeks.** The incidents behind the ADRs come from one operator running many agent sessions between roughly November and December 2026. There is no control group and no before/after measurement. "It held for us" is [UNVERIFIED](../CLAIMS-AND-EVIDENCE.md) for you.
- **Receipts are private.** The incident counts, request counts and timings quoted in ADRs are labelled REPORTED. You cannot reproduce them from this repository.
- **Self-assessment.** [`SCORECARD.md`](../SCORECARD.md) is the maintainers' own grade against their own rubric. It has not been reviewed by an outside party. Treat it as a changelog with numbers, not as a rating.

## Code limits

- **Single machine, file based.** Every tool reads and writes local files. There is no cross-host locking, no database and no network service.
- **No concurrency guarantee.** [`closure_merge`](../tools/README.md#closure_merge) writes atomically and backs up, but two simultaneous runs can race. `features/lane_lock` and `features/never_twice` are tested with six real processes racing on one machine (exactly one wins) and with a simulated crash; behaviour under heavy contention, on a network share, or after power loss is UNKNOWN. Neither is a distributed lock.
- **Not a security boundary.** The privacy and deny-pattern screens ([`repo_check`](../tools/README.md#repo_check)) match shapes such as private IP ranges and token prefixes. They cannot see a name, a secret that looks ordinary, or private facts written in prose. They are a last line of cheap defence, not a secret scanner. The public-tree denylist test (`tests/test_public_tree_denylist.py`) has the same limit: it cannot recognise a personal name or a private fact written in plain prose. Use a dedicated scanner and human review before publishing.
- **Regex is not understanding.** [`lesson_lint`](../tools/README.md#lesson_lint) and [`post_lint`](../tools/README.md#post_lint) catch wording. A rephrased mistake gets through. A rule that matches too much trains people to suppress it.
- **A gate can only check what it was told to check.** [`retro_gate`](../tools/README.md#retro_gate) verifies a retro has a mechanism and a check; it cannot tell whether the mechanism is correct. [`rubric_panel`](../tools/README.md#rubric_panel) aggregates numbers; it cannot tell whether the graders were independent.
- **Placeholder platform rules.** The limits in `tools/examples/post_rules.json` are invented for the example. Platforms change their limits; set yours from current documentation.
- **Python versions.** CI runs the full suite on the versions listed in `.github/workflows/tests.yml`. Others are untested.

## Things that are missing on purpose

- No agent runtime, no scheduler, no model, no hosted service.
- No multi-person approval flow. The owner was one person; rules about two-person review are absent because we never needed them.
- No controlled comparison of the local-model serving guides: throughput under concurrent requests, quality difference between quantizations and tool-call pass-through beyond light testing are UNKNOWN ([`CLAIMS-AND-EVIDENCE.md`](../CLAIMS-AND-EVIDENCE.md) C8, C9).

## Known rough edges

- **Two public commits carry a non-noreply author address.** `038de70` and `84b6ca2` (2026-12-18) were committed from a machine whose global git identity was a work address; the address is not repeated here. Removing it needs a history rewrite and a force push, which only the owner can approve, so it is OPEN. `tests/test_repo_consistency.py` lists exactly those two SHAs in `KNOWN_UNREWRITTEN`, fails for any other commit, and a second test caps the list at two entries. Treat the address as already public until the history is rewritten (and even then, forks and caches may hold it).

- `closure_merge` compares `ts` as text; mixed time formats sort wrongly.
- `repo_check --claim` takes one capture group; it cannot compare two numbers in one sentence.
- `sha_verify` follows the `sha256sum` text format only (no manifest signing). A hash list proves a file is unchanged since the list was made, not that the list is trustworthy; sign or publish it separately if that matters.
- `token_estimate TEXT` counts the words you type. If you give it a file name, it counts the name, not the file; use `token_estimate.py - < FILE`.
- `vram_calc` was 24 percent too low for the weights of the one published model we compared ([`docs/receipts`](receipts/README.md)): the model's name does not tell its extra table. Use the real file size.
- The pre-push hook was tried on Linux and Windows, not on macOS, and `git push --no-verify` skips it.
- The worked examples use fixture data. A pass on a fixture is not a claim about your production system.

## If you find a limit not listed here

Open an issue using the bug template. A limit nobody wrote down is a bug in this page.
