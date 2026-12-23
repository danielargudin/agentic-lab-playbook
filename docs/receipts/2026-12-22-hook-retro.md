# Retro: the pre-push hook did not stop anything on Linux

Written with the skill [`retro-to-gate`](../../skills/retro-to-gate/SKILL.md) by an AI agent (Claude Opus 5.6) working for the owner. A real defect of this repository, not an example.

## What happened
On 2026-12-22 the first test that makes a real `git push` failed on Linux. We expected the hook in `tools/hooks/pre-push` to stop a commit with an address that is not allowed. Instead git ignored the hook, because the file was not marked as executable, and sent the commit. A second test showed that the hook let the push through when it found no Python. The test noticed it; no user reported it. We do not know whether a push ever went past the hook for one of these reasons.

## Root cause
The hook was added with tests for its Python part only. Those tests call the functions directly, so they pass whether or not git runs the hook. The author's machine runs Windows, where git runs the hook without looking at the file mode, so trying it by hand there would not have shown the first defect. The line for a missing Python was written to be convenient (`exit 0`), and no test covered it.

## Fix
The file is marked as executable in git, and the hook ends with exit 1 when it finds no Python or no repository.

## Wider fix
Swept the five public repositories that carry this hook (this one, genesis-recipes, postgate, ledgerchain, benchgate): all five had both defects, and each gets the same fix and the same kind of test. Fault class: a guard that is tested as a function but never through the thing that starts it. In this repository no other file is started by git or by a shell; the CI workflow starts the tools directly.

## Check that would have caught it
`tests/test_commit_email_check.py`, class `RealPush`: a real `git push` from a temporary repository through the copied hook. Run `python -m unittest discover -s tests -p test_commit_email_check.py`. A smaller one for the second defect only: the rule in `docs/receipts/material/hook-rules.json` finds two hits in the old hook and none in the new one.
