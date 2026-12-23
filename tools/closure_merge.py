#!/usr/bin/env python3
"""closure_merge: fold agents' closure lines into one ledger, single writer, never deleting. Stdlib only.

Pattern: many agents work items from a shared ledger (`ledger.jsonl`, one JSON row per
item with `id` and `status`). Agents never rewrite the ledger. Each agent appends
*closure lines* to its own file (`closures-*.jsonl`):

    {"id": "A-12", "ts": "2026-01-02T10:00:00Z", "status": "done", "by": "agent-b",
     "note": "...", "flags": ""}

One writer (a person or one designated agent) runs this tool, which:
  * applies closures in `ts` order (ties: file order);
  * records each applied closure's key on the row (`closures`: list of sha256
    prefixes), so running twice changes nothing (idempotent);
  * turns a `done` closure that carries non-empty `flags` into `review`;
  * refuses to reopen a `done` or `review` row unless the closure sets `"reopen": true`;
  * reports closures for unknown ids instead of inventing rows;
  * copies the ledger to `<ledger>.bak-<n>` before writing and never deletes a row;
  * writes atomically (temp file then replace).

  python tools/closure_merge.py LEDGER CLOSURE_FILE [CLOSURE_FILE ...] [--dry-run]

Exit 0 when every closure was applied or already applied; 1 when any was rejected or unknown; 2 when a file is
missing, unreadable or empty. A line that is not JSON stops the run with an error. In both cases nothing is written.
"""
import argparse
import hashlib
import json
import os
import sys

STATUSES = {"open", "in_progress", "blocked", "done", "review", "dropped"}
FINAL = {"done", "review"}


def load_jsonl(path):
    rows = []
    with open(path, encoding="utf-8-sig") as f:
        for n, line in enumerate(f, 1):
            if line.strip():
                try:
                    rows.append(json.loads(line))
                except ValueError as e:
                    raise ValueError("%s line %d: %s" % (path, n, e))
    return rows


def closure_key(c):
    """Stable identity of a closure: hash of its content (not its file name)."""
    return hashlib.sha256(json.dumps(c, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()[:16]


def apply(rows, closures):
    """Apply closures to rows in place. Returns dict with applied, skipped, rejected, unknown lists."""
    by_id = {r["id"]: r for r in rows}
    out = {"applied": [], "skipped": [], "rejected": [], "unknown": []}
    ordered = sorted(enumerate(closures), key=lambda p: (str(p[1].get("ts", "")), p[0]))
    for _, c in ordered:
        cid = c.get("id")
        key = closure_key(c)
        row = by_id.get(cid)
        if row is None:
            out["unknown"].append(cid)
            continue
        if key in row.get("closures", []):
            out["skipped"].append(cid)
            continue
        new = c.get("status")
        if new not in STATUSES:
            out["rejected"].append((cid, "bad status %r" % (new,)))
            continue
        if row.get("status") in FINAL and new not in FINAL and not c.get("reopen"):
            out["rejected"].append((cid, "would reopen %s row without reopen=true" % row.get("status")))
            continue
        if new == "done" and str(c.get("flags", "")).strip():
            new = "review"
        row["status"] = new
        for field in ("by", "note", "flags", "ts"):
            if field in c:
                row["closed_" + field if field in ("by", "ts") else field] = c[field]
        row.setdefault("closures", []).append(key)
        out["applied"].append(cid)
    return out


def write_atomic(path, rows):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n")
    os.replace(tmp, path)


def backup(path):
    n = 1
    while os.path.exists("%s.bak-%d" % (path, n)):
        n += 1
    dest = "%s.bak-%d" % (path, n)
    with open(path, "rb") as src, open(dest, "wb") as dst:
        dst.write(src.read())
    return dest


def main(argv=None):
    p = argparse.ArgumentParser(description="merge closure files into a ledger (single writer)")
    p.add_argument("ledger")
    p.add_argument("closures", nargs="+")
    p.add_argument("--dry-run", action="store_true")
    a = p.parse_args(argv)
    try:
        loaded = [load_jsonl(path) for path in [a.ledger] + a.closures]
        empty = [path for path, got in zip([a.ledger] + a.closures, loaded) if not got]
        if empty:
            raise OSError("no rows in %s" % ", ".join(empty))
    except OSError as e:
        print("INPUT ERROR (nothing written): %s" % e)
        return 2
    rows = loaded[0]
    ids = [r.get("id") for r in rows]
    if len(ids) != len(set(ids)) or any(i is None for i in ids):
        print("RESULT: FAIL (ledger rows need unique ids)")
        return 1
    closures = [c for got in loaded[1:] for c in got]
    result = apply(rows, closures)
    for name in ("applied", "skipped", "unknown", "rejected"):
        print("%-8s %d %s" % (name, len(result[name]), result[name] if result[name] else ""))
    if not a.dry_run and result["applied"]:
        print("backup   %s" % backup(a.ledger))
        write_atomic(a.ledger, rows)
    bad = bool(result["rejected"] or result["unknown"])
    print("RESULT: %s%s" % ("FAIL" if bad else "PASS", " (dry run, nothing written)" if a.dry_run else ""))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
