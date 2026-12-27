# Case study: getting the right agent launched

One studio, one owner, many Claude Code sessions, about three months of launch records. The figures were counted on 2026-12-27 from private launch records and are REPORTED: you cannot recount them from this repository. The code is in [`features/agent_roster`](../features/agent_roster/README.md), and there you can measure your own.

## The problem

We had written specialist agents and hardly used them. Of 2,621 recorded launches up to 2026-12-21, 99% went to the generic agent. On each of the last 14 of those days it was 97 to 100%.

The role files had drifted as well. The same role existed in several folders, and five files differed between two of them. A reviewer then found a third folder that we had not listed, the one that our main session really read.

## What we changed

1. **2026-12-22:** the owner told the lead agent to use specialists. On the same day a hook went live that answered every generic launch with the list of all roles.
2. **2026-12-27:** one source for all role files, with install, drift check and rollback, and a hook that names the one to three best roles instead of all of them.

## What happened

From 22 to 26 December the generic share was 3 to 13% a day (69 of 931 launches).

- **We cannot say which change did it.** The instruction and the hook arrived on the same day. Neither gets sole credit.
- **The ranking gets no credit at all.** It came five days later, so there is no result for it yet.
- The two periods were counted in different ways: before from the transcripts of one group of sessions, after from the hook's log of all sessions. Counted from the transcripts, 23 to 27 December gives 0 to 5% a day.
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
- **The first installer.** An independent review found that a file held open left a half install, that the rollback command printed afterwards then led back to the half install, and that an edit made during an install was lost. We fixed these before we used it. A second review found that a killed process still caused the first two; the public version stops and names the right backup.
- **Our own version was not portable.** On Linux its hook would not have seen a project's roles, because its test for "on this machine" needed a drive letter.

## What we would do again

1. Tell the lead agent to use specialists. It costs one sentence.
2. Keep one source for role files and let a check find the drift.
3. Compare every suggestion with "always name the most common role" before believing it.
4. Give the reviewer the installer, not only the prompts. That is where the faults were.

## Not measured

Quality, cost or speed of the finished work; the effect of the ranked suggestion; any studio but ours; any agent program but Claude Code.
