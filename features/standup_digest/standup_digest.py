#!/usr/bin/env python3
"""standup_digest: render a daily digest from a folder of JSON status rows.

Each *.json file holds one row, or a list of rows:
  {"id": "T-12", "lane": "video", "title": "...", "state": "landed|in_progress|stuck|needs_owner",
   "updated_at": "2026-01-02T09:30:00Z", "note": "...", "ask": "question for the owner"}

Sections: LANDED (in the window), NEEDS THE OWNER, STUCK, STALE, IN PROGRESS.
A row not updated for `stale_hours` and not landed is STALE. A row with a missing
or unreadable timestamp is STALE too: unknown age is not fresh.
Standard library only. `now` is injectable for tests.
"""
import datetime
import glob
import json
import os
import sys


def parse_ts(s):
    if not s:
        return None
    try:
        return datetime.datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=datetime.timezone.utc)
    except ValueError:
        return None


def load_rows(folder):
    rows, errors = [], []
    for p in sorted(glob.glob(os.path.join(folder, "*.json"))):
        try:
            with open(p, encoding="utf-8") as f:
                data = json.load(f)
        except (OSError, ValueError) as e:
            errors.append("%s: %s" % (os.path.basename(p), e))
            continue
        for r in (data if isinstance(data, list) else [data]):
            if isinstance(r, dict):
                r["_file"] = os.path.basename(p)
                rows.append(r)
    return rows, errors


def classify(row, now, stale_hours=24, landed_window_hours=24):
    state = row.get("state", "unknown")
    ts = parse_ts(row.get("updated_at"))
    age = None if ts is None else (now - ts).total_seconds() / 3600.0
    if state == "landed":
        return "landed" if age is not None and age <= landed_window_hours else "old"
    if state == "needs_owner":
        return "owner"
    if age is None or age > stale_hours:
        return "stale"
    if state == "stuck":
        return "stuck"
    return "progress"


def render(rows, now, stale_hours=24, landed_window_hours=24, errors=()):
    buckets = {k: [] for k in ("landed", "owner", "stuck", "stale", "progress", "old")}
    for r in rows:
        buckets[classify(r, now, stale_hours, landed_window_hours)].append(r)

    def line(r):
        ts = parse_ts(r.get("updated_at"))
        age = "age UNKNOWN" if ts is None else "%.0fh ago" % ((now - ts).total_seconds() / 3600.0)
        extra = r.get("ask") or r.get("note") or ""
        return "- [%s] %s (%s, %s)%s" % (r.get("id", "?"), r.get("title", "(untitled)"),
                                         r.get("lane", "no lane"), age, (": " + extra) if extra else "")
    out = ["# Standup digest %s" % now.strftime("%Y-%m-%d %H:%MZ"), ""]
    for key, head in (("landed", "LANDED (last %dh)" % landed_window_hours), ("owner", "NEEDS THE OWNER"),
                      ("stuck", "STUCK"), ("stale", "STALE (no update in %dh, or age unknown)" % stale_hours),
                      ("progress", "IN PROGRESS")):
        out.append("## %s (%d)" % (head, len(buckets[key])))
        out.extend(line(r) for r in buckets[key]) if buckets[key] else out.append("- none")
        out.append("")
    if errors:
        out.append("## UNREADABLE STATUS FILES (%d)" % len(errors))
        out.extend("- " + e for e in errors)
        out.append("")
    return "\n".join(out)


def main(argv=None):
    import argparse
    p = argparse.ArgumentParser(description="daily digest from JSON status rows")
    p.add_argument("folder")
    p.add_argument("--stale-hours", type=float, default=24)
    a = p.parse_args(argv)
    rows, errs = load_rows(a.folder)
    print(render(rows, datetime.datetime.now(datetime.timezone.utc), a.stale_hours, errors=errs))
    return 0


if __name__ == "__main__":
    sys.exit(main())
