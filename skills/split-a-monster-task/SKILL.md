---
name: split-a-monster-task
description: Break a huge backlog or a hung long-running session into lanes and small slices that each return one verifiable hand-back. Use when one conversation owns hundreds of items, stalls, or loses context.
---

# split-a-monster-task

One long chat is a single point of failure. Move state into files, then fan out.

## Steps

1. Recover first: gather every verified checkpoint, ledger, shared-link text extract and cumulative bundle. Verify them (verify-handoff). Stop depending on the stuck session.
2. Inventory the backlog by the original item definition. Compute covered, partial and uncovered counts per group. Report the definition used.
3. Group the uncovered items into lanes by workstream (for example art, campaign, books, site, ops).
4. Cut each lane into slices of a size one session can finish: a row range plus only the files it needs. Write a pickup prompt per slice: scope, inputs, rules, hand-back format, what it must not do.
5. Set a slice contract: exactly one bundle back, manifest and hashes, a status per row, BLOCKED rows name the evidence needed, a NEEDS list. No scripts for us to run.
6. Assign one writer per resource. Tell the old session to stop only after the new ones run.
7. Plan for failure: some sessions will not reply or will be rate-limited. Keep slices independent; pace launches; no CAPTCHA solving.
8. Ingest each slice with verify-handoff; record overlaps (shared row ids) and run a union check for multi-part slices.
9. Keep one rollup: items by status, definition stated, nothing counted from file totals.

## Output

LANES.md, one pickup prompt per slice, ingest log lines, rollup table.

## Example (ours)

983 items; checkpoint 011 covered 352 (6,611 hashed files verified); the conductor chat then hung. Checkpoint 012 left 616 uncovered (about 355 art, 159 campaign, 72 books, about 30 site and ops). We started a lane per workstream plus slices; the first returned slice had 40 rows: 3 DONE, 2 PARTIAL, 35 BLOCKED needing lead-supplied evidence.
