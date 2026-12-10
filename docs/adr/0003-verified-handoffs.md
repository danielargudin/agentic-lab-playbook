# 0003. Verified handoffs: our own hashes, never the sender's scripts

Status: Accepted (practised from 2026-12-09)

## Context

A conductor chat produced large cumulative archives for us to ingest (about 1.9 to 2.2 GB each; later, slices of 0.5 to 0.7 GB). They arrive with a manifest, a hash file, and a helper script that offers to "verify" or "hand back" for us. Three facts shaped the decision:

- A producer's report is not evidence. The receiver's job is to detect missing, corrupt or substituted files.
- The helper script is code from an untrusted source running with our privileges.
- Full re-hashing of multi-gigabyte archives for every slice is slow, so we needed a cheap check that is honest about what it proves.

## Decision

For every received bundle, the receiving lead does the following with its own commands:

1. Compute the archive sha256 and byte size; compare to the digest the producer stated in the chat. For the large checkpoint 011 archive this was a full hash (2,025,824,103 bytes, digest matched).
2. Open the archive and confirm every manifest row (path, size, sha256) names a present entry. For checkpoint 011: 6,611 hash rows, all present.
3. Re-hash a random sample of files (300 per archive) against the manifest. Checkpoint 011, 012 and each slice: 0 mismatches.
4. Do not run any script shipped inside the bundle. Extract only the top-level files and the ledger; leave deliverables in the archive until needed, in an empty folder of their own.
5. Log the result in an ingest log line: name, size, digest, which checks ran, what was NOT checked (for example "union check across parts pending"), and what the sender may now be told ("VERIFIED BY LEAD: may send GOT <name>").
6. Never acknowledge receipt (GOT) before the checks, and never treat an acknowledgement as acceptance of content. Nothing from a bundle is posted or used without its gates and the owner's picks.
7. Compact transfers are labelled: where previews were re-encoded, hashes differ by design and only the main files are compared.

## Consequences

- Receipts are trustworthy and cheap: minutes, not hours. A sample is weaker than a full hash; the log says which was done.
- Hash rows prove presence and integrity, not quality. A bundle with 6,611 verified rows can still hold wrong content (see ADR 0005 for what coverage means).
- We lose whatever convenience the helper scripts offered. The gain is that no received code runs.
- Related: ADR 0005, ADR 0009.
