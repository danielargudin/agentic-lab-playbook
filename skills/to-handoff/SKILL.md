---
name: to-handoff
description: Package a long-running task's state into a checkpoint bundle with manifest, hashes, status table and an explicit needs-owner list, so another session can resume. Use at the end of a work block or before handing a lane to someone else.
---

# to-handoff

The bundle is the memory. The next session should not need the conversation.

## Steps

1. Pick a checkpoint number (next integer). Say whether the bundle is cumulative (everything so far) or a delta; prefer cumulative when size allows.
2. Write STATE: for each original item, one of DONE, PARTIAL, BLOCKED, OPEN, with an evidence path. Count by the item definition, never by file count.
3. Write NEEDS-OWNER: decisions only the owner can make, each with options (at most three), recommended first, the ledger lines you already checked, and what is blocked until he answers.
4. Write NEEDS-LEAD: facts or evidence another agent must supply, each with the exact path or page.
5. Write NEXT: the first executable action, time, owner. Never end on a promise.
6. Generate the manifest (path, size, sha256) for every deliverable. Compute the archive sha256.
7. Split anything over the transfer limit into parts with a PARTS-INDEX of sizes and digests.
8. Do not include executable helper scripts the receiver is expected to run. Put verification instructions as commands the receiver writes itself.
9. State what is NOT included (omitted large files, compact previews) in a manifest note.
10. Final message: bundle name, bytes, digest, item counts, open cards count, one-line how to verify.

## Output

`<NAME>-<date>-seq<NNN>.zip` with STATE, NEEDS-OWNER, NEEDS-LEAD, NEXT, MANIFEST.tsv; digest line in chat.

## Example (ours)

Checkpoint 011: 6,612 entries, 352 of 983 items covered (239 complete, 113 partial), 79 first-time DONE, 20 new decision cards, digest stated in the chat message so the receiver could compare.
