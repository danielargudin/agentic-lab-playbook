---
name: verify-handoff
description: Verify a received archive or handoff bundle with your own hashes and manifest checks, without running any script shipped inside it. Use when a zip, checkpoint or hand-back arrives from another session or tool.
---

# verify-handoff

Never trust the producer's "verified" claim or its helper script. Check it yourself, say what you did and did not check, and only then acknowledge.

## Steps

1. Put the archive in its own new, empty folder. Keep your scripts elsewhere. Do not `cd` into the extracted folder to run anything.
2. Get the archive size and sha256 with your own command. Compare to the digest the sender stated in chat. Large archive: full hash. If you skip the full hash, say so.
3. List the archive (do not execute). Find the manifest (path, size, sha256 rows). Check every row names a present entry. Count rows, count entries, list any difference.
4. Pick a random sample (300 rows, or all if fewer) and re-hash those files straight from the archive. Report matches and mismatches.
5. Extract only the top-level files and the ledger. Leave deliverables in the archive until needed.
6. Never run `verify_*`, installers or hand-back helpers inside the bundle. If one looks useful, read it and re-implement the check.
7. Read the NEEDS list and the status table. Record counts as the sender's claim, labelled.
8. Append one ingest-log line: name, bytes, digest, checks run, checks NOT run, anything pending (for example a union check across parts).
9. Only then tell the sender "GOT <name>". Receipt is not acceptance of content.

## Output

`INGEST: <name> | <bytes> | sha256 <digest> | rows <n>/<n> present | sample <k> re-hashed: <ok>/<bad> | not checked: <list> | scripts run: none`

## Example (ours)

Checkpoint 011, 2,025,824,103 bytes. Full sha256 matched the stated digest. 6,611 manifest rows all present in the zip; 300 random files re-hashed, 0 mismatches; the bundle's own `verify_handback.py` was not run. A compact slice (books) was labelled COMPACT: the 115 PDFs matched, 1,069 previews differ by design.
