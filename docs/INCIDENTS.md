# Incidents that became checks

**Limits first.** These are faults of this repository, found by our own tests and reviews in December 2026. `no-history-not-proven` is a fault of the check of this page itself, and `outer-repository-passes` is the same fault in another tool: we fixed the first one on 2026-12-27 and did not look for it elsewhere until a reviewer found it. No user reported one, and we do not know whether any did harm before it was found. The list is not complete. That a test fails without a fix shows that the test guards that fix; it does not show that agents make fewer mistakes since.

Each row is one chain: what went wrong, the commit that fixed it with its day, and the test in today's suite that fails when the old file comes back.

| Id | What went wrong | Fixed in | File | Test | With the old file the test says |
|---|---|---|---|---|---|
| `hook-not-executable` | Fixed 2026-12-23. On Linux the pre-push hook never ran after the `cp` in `tools/README.md`: the file was not marked as executable, so git ignored it and pushed. | `e817a55` | `tools/hooks/pre-push` | `test_commit_email_check.RealPush.test_the_hook_stops_another_address_before_anything_is_sent` | `(0, True) != (1, False)` |
| `hook-without-python` | Fixed 2026-12-23. The same hook let the push through when it found no Python to check with. | `e817a55` | `tools/hooks/pre-push` | `test_commit_email_check.RealPush.test_the_hook_stops_the_push_if_it_finds_no_python` | `(0, True) != (1, False)` |
| `pull-request-not-checked` | Fixed 2026-12-22. The commit e-mail check in CI passed pull requests without looking at their commits: CI checks them out without a local branch, and only branches and tags were read. | `8e25172` | `tools/commit_email_check.py` | `test_commit_email_check.Tests.test_commit_on_no_local_branch_is_scanned` | `Lists differ: [] != [` |
| `cut-off-lock-line` | Fixed 2026-12-24. A lock line cut off by a writer that died swallowed the next line, so a release was lost and the lane stayed held. | `b099c15` | `features/lane_lock/lane_lock.py` | `test_lane_lock.LaneLockTests.test_cut_off_line_does_not_swallow_the_next_one` | `'STALE' != 'FREE'` |
| `same-intent-twice` | Fixed 2026-12-18. Six processes that started together could each record the same intent, in the ledger whose one job is to allow it once. | `30206db` | `features/never_twice/never_twice.py` | `test_never_twice.ConcurrencyAndCrashTests.test_parallel_processes_record_one_intent_only` | `!= 1 : [' ... 'WON'` |
| `missing-path-passes` | Fixed 2026-12-22. `lesson_lint` printed PASS for a path that does not exist. | `4b77997` | `tools/lesson_lint.py` | `test_lesson_lint.NothingScannedTests.test_missing_path_exit_2` | `0 != 2 : RESULT: PASS` |
| `empty-option-passes` | Fixed 2026-12-23. `repo_check --deny-file ""`, as an unset shell variable gives it, ran without the deny list and printed PASS. | `f4676d0` | `tools/repo_check.py` | `test_repo_check.NothingCheckedTests.test_an_empty_deny_file_value_exits_2` | `0 != 2 : RESULT: PASS` |
| `no-history-not-proven` | Fixed 2026-12-27. In a copy without git history, the check of this page printed NOT PROVEN for every row and said nothing about the history. If the copy lay in a folder of another repository, git answered for that repository and the test run failed ten times. | `fb1226b` | `tests/test_incidents.py` | `test_without_history.WithoutHistory.test_a_download_says_that_it_could_not_check` | `(1, True) != (2, False)` |
| `outer-repository-passes` | Fixed 2026-12-27. The commit e-mail check said `commit emails ok` for a folder without a history of its own that lies inside another repository: git answered for the repository around it. | `d735c09` | `tools/commit_email_check.py` | `test_commit_email_check.Tests.test_a_folder_inside_another_repository_is_not_checked` | `(0, True) != (2, False)` |
| `empty-range-passes` | Fixed 2026-12-27. The same check said `commit emails ok` for a `--rev` range that holds no commit. | `d735c09` | `tools/commit_email_check.py` | `test_commit_email_check.Tests.test_a_range_without_a_commit_is_not_a_pass` | `(0, True) != (2, False)` |
| `missing-ledger-is-clear` | Fixed 2026-12-27. `never_twice.py` said `PASS clear` for a ledger file that does not exist, so a mistyped path cleared an action that had been done before. | `d735c09` | `features/never_twice/never_twice.py` | `test_never_twice.NeverTwiceTests.test_cli_a_ledger_that_does_not_exist_is_not_clear` | `(0, True) != (2, False)` |
| `empty-draft-passes` | Fixed 2026-12-27. `lessons_to_gate.py` printed PASS for an empty draft. | `d735c09` | `features/lessons_to_gate/lessons_to_gate.py` | `test_lessons_to_gate.LessonsToGateTests.test_cli_an_empty_draft_is_not_a_pass` | `(0, True) != (2, False)` |
| `empty-bundle-passes` | Fixed 2026-12-27. A mistyped source folder gave a handoff bundle without any file, and `handoff_bundle.py verify` passed it. | `d735c09` | `features/handoff_bundle/handoff_bundle.py` | `test_handoff_bundle.HandoffBundleTests.test_a_bundle_without_a_file_is_not_a_pass` | `(0, True) != (1, False)` |

## Check it yourself

In a full clone (not a zip download, which has no history):

```
python tests/test_incidents.py
```

Exit code 0 means every row is proven, 1 that a row is not. In a copy without history it prints `COULD NOT CHECK` and exits with 2.

For each row it looks up the commit, copies the repository to a temporary folder, runs the test there, puts back the old file from git and runs the test again. The first run has to pass, the second has to fail with the text in the last column. CI does the same on every pull request.

- The first row can only fail on Linux; on Windows it is reported as skipped, because git there runs the hook whatever its file mode.
- One commit fixed both hook rows, and on Linux the first fault hides the second. So the first row puts back only the old file mode, and the second only the old text.
- `same-intent-twice` is a race, so the old file may be tried up to five times until it shows. Both parts of its text have to be there: with a winner in the list, a count other than 1 can only be too many. The number before `!= 1` is how many processes recorded the intent; we have seen 3 and 6.
- In the other rows the old file is the whole file from just before the fix, so it also lacks later changes. That is why the text of the failure has to match.

## What they have in common

- **A guard that did not run looked like a guard that passed.** That is true of the two hook rows, `pull-request-not-checked`, `missing-path-passes`, `empty-option-passes` and the last five rows. We test a guard through the thing that starts it (a real `git push`, the command line), and "nothing was checked" is an exit code other than 0. Until 2026-12-27 that was a rule without a test, and the last five rows broke it. Now a test requires such a case for each guard. The cases are in [REFUSALS.md](REFUSALS.md).
- **Appending to a file is not one step.** That is true of `cut-off-lock-line` and `same-intent-twice`.

The retro of the first two rows is in [receipts](receipts/2026-12-22-hook-retro.md).
