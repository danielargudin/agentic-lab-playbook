# Case study: getting the right agent launched

One studio, one owner, many Claude Code sessions. The figures were counted on 2026-12-27 from private launch records and are REPORTED: you cannot recount them from this repository. The code is in [`features/agent_roster`](../features/agent_roster/README.md), and there you can measure your own.

## The problem

By 18 December we had 24 role files for audits, a shop and a comic. None of them had been launched by name. Of 2,621 dated launches from 26 September to 21 December, 99% went to the generic agent, and on each of the last 14 of those days it was 97 to 100%. (Another 2,653 launch records carry no date and are left out.)

- **The sessions could not see the files. This is the simplest cause, and we found it last.** The 24 files lay in one repository. The sessions we counted ran in another folder, and neither that folder nor the home folder had a folder for roles. From 6 October to 22 December the main session's record holds 375 lists of the agents it could launch, and none names one of our roles. Claude Code gives no warning, because it cannot know that you meant it to look elsewhere.
- **There was also no role for the everyday work.** Reviews, website jobs and code changes had no file to pick.

## What we changed

1. **The night of 21 to 22 December, all together:** the 24 files copied to where the sessions look, six new roles for everyday work, an instruction to the lead agent to use specialists, and a hook that answered every generic launch with the list of all roles.
2. **27 December:** one source for all role files, with install, drift check and rollback, and a hook that names the one to three best roles instead of all of them. The copies had made this necessary: five days after they were equal, five files differed between two folders, and a reviewer found a third folder that we had not listed, the one that our main session really read.

## What happened

From 22 to 26 December the generic share was 3 to 13% a day (69 of 931 launches).

- **Before that night the figure could not have been much lower.** Only the agents built into the program could be launched, so 99% generic says nothing about what the lead agent would have chosen.
- **We cannot say which change did it.** Without the files in the right place no role could be launched at all; the new roles, the instruction and the hook came the same night. None gets sole credit.
- **Copying the old files alone would probably not have done it.** The six new roles took 761 of the 931 launches (82%). The 24 older ones took 34.
- **The ranking gets no credit at all.** It came five days later, so there is no result for it yet.
- The two periods were counted in different ways: before from the transcripts of one project's sessions, after from the hook's log, which holds one long session. Most transcript records after the change carry no date. Placed by the dated records around them, the transcripts give 13% generic from 22 to 27 December (107 of 845) and 99% before (4,688 of 4,727), so the change does not hang on the way of counting.
- **We have no figure that shows the work itself got better.** We counted launches, not quality.

## Is the suggestion right?

We wrote the trigger words from two thirds of the launch descriptions and tested them on the rest. "Right" means the same role that the lead agent had chosen, or, for generic launches, the role that a separate AI agent chose without seeing the suggestion. No person checked those labels.

| Held-out descriptions | First suggestion right | Always the most common role | One of three right | Always the three most common |
|---|---|---|---|---|
| 248 launches where a role had been named | 66% | 33% | 73% | 75% |
| 18 generic launches, 22 to 27 December | 39% (7) | 28% (5) | 44% (8) | 33% (6) |
| 39 generic launches, 10 to 21 December | 74% (29) | 8% (3) | 82% (32) | 62% (24) |

How we read it:

- The first suggestion is better than a fixed guess on the large set. **Three suggestions are not:** 73% against 75%.
- The hook speaks only on generic launches, so the 39% row is the closest to real use. It is 18 launches; 7 against 5 right proves nothing. Expect well under 66%.
- The easy role lifts the average. Reviews were recognised in 74 of 81 cases, all other roles together in 90 of 167 (54%).
- Generic launches with no fitting role are left out of the table. There were three among the recent ones, and the hook would still have suggested a role for one.
- The test rows come from the same weeks and projects as the training rows, so new kinds of work will do worse.

## What did not work

- **A "wrong role" note.** When a named role looked wrong, the hook said so. On 164 held-out launches it spoke up 10 times and the labels agreed 4 times. It is not in the public version.
- **A review-coverage column.** "Jobs with no reviewer launched afterwards" was 0 for every role. It looked like full coverage and only showed that in a long session some reviewer always starts later. The public scorecard prints two plain counts instead.
- **A stricter column.** "No reviewer named the job's files" was true for nearly every job, because the records did not know which files most jobs had written: 550 of 657 had none recorded. It measured missing data.
- **The first installer.** An independent review found that a file held open left a half install, that the rollback command printed afterwards then led back to the half install, and that an edit made during an install was lost. We fixed these before we used it. A second review found that a stopped or killed process could still cause the first two; the public version stops and names the right backup.
- **Our own version was not portable.** On Linux its hook would not have seen a project's roles, because its test for "on this machine" needed a drive letter.

- **Our first account of the cause.** Until a second reviewer checked it, this page said that eight files could not be launched because of a colon without quotes. That was wrong: the session listed all 24 within about half an hour of the copy, while the colons were still there. Version 2.1.265 drops such a file only when it also has Windows line endings, and ours had none.

## What we would do again

1. Before anything else, look whether a session lists your roles at all ([how](../features/agent_roster/README.md#use-it-for-your-own-roles)). A file that nobody can launch looks exactly like a file that nobody chooses.
2. Then look at what is really launched, and write roles for that work.
3. Keep one source for role files and let a check find the drift.
4. Compare every suggestion with "always name the most common role" before believing it.
5. Give the reviewer the installer, not only the prompts. That is where the faults were.

## Not measured

Quality, cost or speed of the finished work; the effect of the ranked suggestion; any studio but ours; any agent program but Claude Code.
