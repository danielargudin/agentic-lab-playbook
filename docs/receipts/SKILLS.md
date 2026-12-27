# Which skills have a receipt

**Limits first.** Two of twelve skills have a receipt. In both cases an AI agent (Claude Opus 5.6) read the `SKILL.md` as a plain file on 2026-12-23 and then did the work with it. No skill loader was involved, and we did not compare the result with work done without the skill, so this does not show that a skill helps. The same agent job did the work, wrote these pages and wrote the test, and it did so to have a receipt. The test shows only that the skill file has not changed since.

"Not exercised here" means that this repository holds no evidence. Some of these skills come from work in private; we cannot show that, so we do not count it.

The third column is the start of the sha256 of the `SKILL.md` that was read. `tests/test_receipts.py` fails when a skill changes after its receipt, when a skill is missing in the table, or when the receipt does not name the skill.

**Do they load?** All twelve are listed by Claude Code, but not by opening a clone. On 2026-12-27 version 2.1.265 (Windows) was started three times on a clean clone, with an empty configuration and not signed in, so no model answered:

- in the clone as it is: 0 of 12, because `skills/` is not a folder it looks in;
- in a project with the skill folders copied to `.claude/skills/`, as the README says: 12 of 12;
- with `--plugin-dir <clone>`: 12 of 12.

The lists are in [skill-load.json](skill-load.json); [skill_load_check.py](skill_load_check.py) makes them again if you have the program. CI does not have it. There, `tests/test_skills_load.py` checks only the structure of each `SKILL.md` in a clean clone, and that the receipt was made from the same files. Listed means that the program found and read the skill, not that anybody used it.

| Skill | Work receipt | SKILL.md | What was done |
|---|---|---|---|
| `domain-modeling` | not exercised here | - | - |
| `five-questions-speed-claims` | [2026-12-23-five-questions](2026-12-23-five-questions.md) | `991d372737a059d8` | Checked one of our own published claims and narrowed it. Step 4 (red seat) was left to the review of the pull request. |
| `grill-with-ledger` | not exercised here | - | - |
| `post-preflight` | not exercised here | - | - |
| `red-seat` | not exercised here | - | - |
| `retro-to-gate` | [2026-12-22-hook-retro](2026-12-22-hook-retro.md) | `449c0d33aff62344` | Wrote the retro of the hook defect. Steps 7 and 8 (briefs, lesson list) were not done: they concern files outside this repository. |
| `split-a-monster-task` | not exercised here | - | - |
| `teach` | not exercised here | - | - |
| `to-handoff` | not exercised here | - | - |
| `to-spec` | not exercised here | - | - |
| `unslop-the-claims` | not exercised here | - | - |
| `verify-handoff` | not exercised here | - | - |
