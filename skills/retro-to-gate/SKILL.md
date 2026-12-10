---
name: retro-to-gate
description: Turn a mistake into an RCA, a wider sweep, and a check that fails closed (lint, test or gate script). Use after any defect, repeated correction or incident.
---

# retro-to-gate

A lesson written as prose did not hold for us. The deliverable here is code that would have failed the original mistake.

## Steps

1. Write what happened in five lines: date, who (real executor), what was expected, what occurred, who noticed.
2. Root cause in the process, not "agent erred": which brief, gate or handoff allowed it? Why did the earlier lesson, if any, not apply?
3. Name the fault class (for example "URL in a public body", "attachment in the wrong dialog", "figure not re-read").
4. Wider fix: search for the class elsewhere (queued jobs, caption snapshots, other workflows). Fix or list what you find.
5. Write the check: the smallest script or test that fails on the original input. Run it on the bad case (must FAIL) and a good case (must PASS). Keep both as tests.
6. Wire it where agents already pass: the shared gate, the lint over workflows, the pre-post step. A check nobody runs is prose.
7. Update the briefs that told agents the wrong thing. Remove superseded copies from folders agents read.
8. Append the dated lesson with: cause, rule, gate name, sweep result, verify id. If it cannot be mechanised, say so and say what stays manual.
9. Do not call it closed until the check ran on live input once.

## Output

Lesson entry + the check's path + test command and result + sweep list.

## Example (ours)

A verse reel posted with the shop URL in the body. Cause: caption files held the URL and the approver judged wording, not placement. Gate: the caption gate fails any URL in a non-YouTube post body, with a test. Sweep: 22 of 34 drafts in one set, 4 of 6 in another, plus snapshot folders. Briefs updated; link moved to a separate first-comment file.
