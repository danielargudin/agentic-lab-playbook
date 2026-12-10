# 0005. Split the monster chat into lanes and slices

Status: Accepted (2026-12-10)

## Context

A single "conductor" chat in an outside AI tool was asked to work a backlog of 983 original items in one conversation, fed by many parallel workers and handing back cumulative archives. It worked for a while:

- Through checkpoint 010: 160 of 983 items confirmed complete (16.3%).
- Checkpoint 011 (2026-12-09, about 2 GB): 352 distinct items covered, 239 complete and 113 partial; 79 first-time DONE; 6,611 hashed files verified.
- Checkpoint 012: 367 items with evidence (246 done, 121 partial), 7,152 hash rows.

Then the chat stalled. The outside tool's executor stopped accepting commands (about 00:41 on 12-10), later checkpoints never appeared, and on the morning of 12-10 the owner reported the old conductor chat hung on "Thinking" even after model swaps. At cp012, 616 of 983 items were still uncovered (art about 355, campaign about 159, books 72, site and ops about 30). Waiting for one conversation to recover meant the other 616 items did not move.

Also observed: its own throughput statements were not stable (49 per hour for one window, 28 per hour for the whole run, 42 if pending items passed review), and the progress percentage is only as good as the definition of "covered".

## Decision

1. Do not rely on one long conversation as the system of record. State lives in files: a ledger, checkpoints with NEXT lines, and bundles with manifests.
2. Extract everything recoverable from the stuck chat (a shared-link text extract, the cumulative archives already received and verified) and stop depending on it.
3. Start a new set of smaller sessions, one per lane (art, campaign, books, site, ops), each given a pickup prompt and only the files it needs, then smaller slices that each hand back exactly one bundle. We ended up with roughly ten small sessions: social, releases, books and kids, art roster, mixed, ops, books cumulative, art in parts, campaign and site.
4. Each slice returns a manifest, hashes and a NEEDS list. Each is ingested by ADR 0003. Rows that lack evidence come back as BLOCKED with the evidence needed, not as done.
5. Large deliverables go in parts below the transfer limit, with a parts index of sizes and digests. A single oversize archive that was never received is not "covered" by a chat claim that a backup exists.
6. Stop the old session once the lanes run, to avoid two writers on one resource (ADR 0004).

## Consequences

- Throughput no longer depends on one session. The cost is coordination: more bundles to verify, overlapping row ids between submissions (for example 37 shared row ids across two bundles), and a union check across parts.
- Slices reduce the damage of a bad session. They increase the number of places a stale count can hide; report coverage by item definition, never by file count.
- Several new sessions did not reply or hit rate limits (a collector run was skipped after two rate-limited runs). Plan for sessions to fail; keep slices independent.
- Related: ADR 0003, ADR 0004, ADR 0009.
