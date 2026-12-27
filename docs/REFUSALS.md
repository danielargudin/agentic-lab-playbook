# What the guards refuse

**Limits first.** Every row is a made-up input in an empty temporary folder. The table shows that a guard refuses these cases, not that it refuses every bad input, and not that anybody obeys the exit code. What the guards cannot see is in [LIMITS.md](LIMITS.md).

`tests/test_refusals.py` starts each program as a user would, once per row, and requires the exit code and the text shown here. For a refused row it also requires that no `RESULT: PASS` is printed. The rows of `hooks/pre-push` are real `git push` commands to a second repository in a temporary folder, and refused means that nothing arrived there. CI runs all of it on Linux and Windows. A row that is only on the page, or only in the test, fails the test.

The first row of each guard is a good case, because a guard that refuses everything would fill the rest of the table too. Exit code 0 is the only pass. 1 means refused, 2 means that the check could not run.

| Guard | Case | Exit | It prints |
|---|---|---|---|
| `sha_verify.py` | nothing changed | 0 | `RESULT: PASS` |
| `sha_verify.py` | a listed file changed | 1 | `FAILED   a.txt` |
| `sha_verify.py` | a listed file missing | 1 | `MISSING  a.txt` |
| `sha_verify.py` | a path that leads out of the folder | 1 | `UNSAFE   ../a.txt` |
| `sha_verify.py` | an empty hash list | 1 | `EMPTY    no entries` |
| `sha_verify.py` | an empty value for `--root` | 2 | `--root was given an empty value` |
| `verify_handoff.py` | a zip that matches its manifest | 0 | `RESULT: PASS` |
| `verify_handoff.py` | a file that differs from the manifest | 1 | `re-hashed entries differ` |
| `verify_handoff.py` | a zip without a manifest | 1 | `no manifest found` |
| `verify_handoff.py` | another hash than the one expected | 1 | `zip sha256 mismatch` |
| `verify_handoff.py` | an empty value for `--sha256` | 1 | `zip sha256 mismatch` |
| `verify_handoff.py` | a file that is not a zip | 2 | `cannot read zip` |
| `retro_gate.py` | a cause, a fix and a check that is named | 0 | `RESULT: PASS` |
| `retro_gate.py` | a root cause that blames a person | 1 | `root cause stops at a person` |
| `retro_gate.py` | a check that names no file or command | 1 | `check section names no backticked path or command` |
| `retro_gate.py` | a wider fix of "n/a" | 1 | `wider fix is 'n/a'` |
| `retro_gate.py` | a retro that does not exist | 2 | `INPUT ERROR` |
| `lesson_lint.py` | a page without the banned wording | 0 | `RESULT: PASS` |
| `lesson_lint.py` | a page with the banned wording | 1 | `[L1]` |
| `lesson_lint.py` | a path that does not exist | 2 | `no such path: gone.md` |
| `lesson_lint.py` | a page saved as UTF-16, which no pattern can match | 2 | `UTF-16/32 or NUL bytes` |
| `lesson_lint.py` | a folder with only an empty page | 2 | `INPUT ERROR` |
| `post_lint.py` | a draft within the rules | 0 | `RESULT: PASS` |
| `post_lint.py` | a banned phrase | 1 | `banned phrase: 'game-changer'` |
| `post_lint.py` | a banned phrase split by a line break | 1 | `banned phrase: 'click the link'` |
| `post_lint.py` | a platform that is not in the rules | 1 | `unknown platform 'long'` |
| `post_lint.py` | an empty draft | 1 | `text is empty` |
| `post_lint.py` | a misspelt setting in the rules | 2 | `unknown setting` |
| `post_lint.py` | an empty value for `--text-file` | 2 | `INPUT ERROR` |
| `repo_check.py` | a link that resolves | 0 | `RESULT: PASS` |
| `repo_check.py` | a link to a file that is not there | 1 | `broken link: gone.md` |
| `repo_check.py` | a private network address in a page | 1 | `matches private IPv4` |
| `repo_check.py` | a folder that does not exist | 2 | `INPUT ERROR` |
| `repo_check.py` | a folder with only an empty page | 2 | `no text to check` |
| `repo_check.py` | an empty value for `--deny-file` | 2 | `INPUT ERROR` |
| `repo_manifest.py` | an inventory that is up to date | 0 | `OK: M.json matches` |
| `repo_manifest.py` | a tool added after the inventory was written | 1 | `M.json is out of date` |
| `repo_manifest.py` | an inventory that does not exist | 2 | `No such file` |
| `repo_manifest.py` | an empty value for `--check` | 2 | `--check was given an empty value` |
| `rubric_panel.py` | two graders who agree | 0 | `RESULT: PASS` |
| `rubric_panel.py` | a score that nobody read | 1 | `Accuracy: 1 reading(s), need 2` |
| `rubric_panel.py` | graders who are far apart | 1 | `graders differ by 3` |
| `rubric_panel.py` | a panel file that is not JSON | 2 | `INPUT ERROR` |
| `rubric_panel.py` | a panel file that does not exist | 2 | `INPUT ERROR` |
| `closure_merge.py` | a closing line for a known id | 0 | `RESULT: PASS` |
| `closure_merge.py` | a closing line for an unknown id | 1 | `unknown  1 ['T-9']` |
| `closure_merge.py` | a ledger with the same id twice | 1 | `ledger rows need unique ids` |
| `closure_merge.py` | a closing file that does not exist | 2 | `INPUT ERROR` |
| `lessons_to_gate.py` | one comment per block | 0 | `RESULT: PASS` |
| `lessons_to_gate.py` | a comment that runs over two lines | 1 | `L-001 line 1: comment spans 2 lines` |
| `lessons_to_gate.py` | a draft that does not exist | 2 | `INPUT ERROR` |
| `lessons_to_gate.py` | an empty draft | 2 | `the draft is empty` |
| `never_twice.py` | an action that is not in the ledger | 0 | `PASS clear` |
| `never_twice.py` | an action that was started and has no outcome yet | 1 | `is intent; read the live state` |
| `never_twice.py` | a ledger whose last line is cut off | 1 | `ends with a partial line` |
| `never_twice.py` | a ledger that does not exist | 2 | `no ledger at gone.jsonl` |
| `never_twice.py` | an empty value for the account | 2 | `the account is empty` |
| `lane_lock.py` | a lane that is free | 0 | `ACQUIRED` |
| `lane_lock.py` | a lane that somebody else holds | 1 | `BUSY: lane held by a` |
| `lane_lock.py` | a release by somebody who does not hold it | 1 | `lock held by a, not b` |
| `preflight_gate.py` | the right account, enough time since the last post, clean text | 0 | `VERDICT: PASS` |
| `preflight_gate.py` | another account than the intended one | 1 | `signed in as other but the task targets acme` |
| `preflight_gate.py` | an account that was not read | 1 | `identity not read back` |
| `preflight_gate.py` | too soon after the last post | 1 | `only 0 min since last action` |
| `preflight_gate.py` | a link in the text | 1 | `no-url-in-body` |
| `preflight_gate.py` | no text | 1 | `no text to lint` |
| `preflight_gate.py` | a context file that does not exist | 2 | `INPUT ERROR` |
| `handoff_bundle.py` | a bundle as it was built | 0 | `RESULT: PASS` |
| `handoff_bundle.py` | a file changed after it was built | 1 | `hash mismatch: payload/a.txt` |
| `handoff_bundle.py` | a bundle built from a folder that does not exist | 1 | `the manifest lists no file` |
| `agent_roster.py` | installed roles that match the source | 0 | `no drift` |
| `agent_roster.py` | an installed role changed by hand | 1 | `changed outside the source: writer.md` |
| `agent_roster.py` | an install over a role changed by hand | 1 | `refused, nothing was changed` |
| `agent_roster.py` | a folder that does not exist | 2 | `no folder` |
| `agent_roster.py` | an empty value for `--target` | 2 | `--target was given an empty value` |
| `agent_roster.py` | a source without a role | 2 | `no role` |
| `commit_email_check.py` | an address that is allowed | 0 | `commit emails ok` |
| `commit_email_check.py` | a commit with another address | 1 | `author email is not a GitHub noreply address` |
| `commit_email_check.py` | a folder that is not a repository | 2 | `not a git repository` |
| `commit_email_check.py` | a folder inside another repository | 2 | `is not the top folder of a git repository` |
| `commit_email_check.py` | a range without a commit | 2 | `no commit in HEAD..HEAD` |
| `hooks/pre-push` | a commit with an address that is allowed | 0 | `commit emails ok` |
| `hooks/pre-push` | a commit with another address | 1 | `author email is not a GitHub noreply address` |
| `hooks/pre-push` | a tag made with another address | 1 | `tagger email is not a GitHub noreply address` |
| `hooks/pre-push` | a tree screen that fails | 1 | `pre-push: tree screen failed` |
| `hooks/pre-push` | no Python on the machine | 1 | `python not found, so nothing was checked` |

Not in the table: `vram_calc.py` and `token_estimate.py` calculate and refuse only bad arguments; `decisions_ledger.py`, `gpu_hum.py`, `standup_digest.py` and `unknown_not_zero.py` report and guard nothing.

When nothing was checked, no guard here ends with exit code 0. For each guard except `lane_lock.py`, which reads no input to check, the table holds at least one such case, and a test requires it. One case for each guard does not show that there is no other way to give it nothing.

```
python -m unittest discover -s tests -p test_refusals.py
```

How some of these cases came to be refused is in [INCIDENTS.md](INCIDENTS.md).
