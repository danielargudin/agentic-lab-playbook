#!/usr/bin/env python3
"""lesson_lint: scan a folder of workflow docs/scripts for patterns that past incidents banned. Stdlib only.

Where `features/lessons_to_gate` shows the shape of one lesson-as-code, this is the scanner you
point at a whole tree. Each rule is a small JSON object:

  {"id": "L-001", "pattern": "<regex>", "files": ["*.md"], "message": "what to do instead",
   "lesson": "the incident in one sentence", "incident": "YYYY-MM-DD"}

A rule MUST carry `id`, `pattern`, `message`, `lesson` and `incident`: a rule without the story
behind it gets deleted the first time it is inconvenient. `files` is a list of globs matched against
the file name (default `*`).

Suppression is explicit and costs a reason. Put `lint-ignore: L-001 <reason>` on the same line or
the line above; a suppression with no reason, or naming no existing rule, is itself a finding.

  python tools/lesson_lint.py RULES.json PATH [PATH ...] [--summary]
Exit 0 clean, 1 findings, 2 bad rules or bad input. Bad input means a path that does not exist,
a folder or file that cannot be read, a text file that is UTF-16/32 or holds NUL bytes, or a run in
which no file with text in it matched any rule: nothing was checked, so nothing passed. Other 8-bit encodings are
still checked. Binary files found inside a folder are skipped. `--summary` appends a per-rule count (rules with 0 hits are listed so dead rules are visible).
"""
import argparse
import fnmatch
import json
import os
import re
import sys

REQUIRED = ("id", "pattern", "message", "lesson", "incident")
SKIP_DIRS = {".git", "__pycache__", "node_modules"}
IGNORE = re.compile(r"lint-ignore:\s*([A-Z]+-\d+)(?:\s+(\S.*))?")


TEXT_EXT = (".md", ".txt", ".py", ".yml", ".yaml", ".json", ".jsonl", ".toml", ".cfg", ".ini", ".csv", ".cff", ".sh")


def wide(data):
    """True for UTF-16/32 (by its mark) or any NUL byte: no pattern can match such text."""
    return b"\x00" in data or data.startswith((b"\xff\xfe", b"\xfe\xff"))


class RuleError(ValueError):
    pass


def load_rules(path):
    with open(path, encoding="utf-8") as f:
        rules = json.load(f)
    if not isinstance(rules, list) or not rules:
        raise RuleError("rules file must be a non-empty JSON list")
    seen = set()
    for r in rules:
        missing = [k for k in REQUIRED if not str(r.get(k, "")).strip()]
        if missing:
            raise RuleError("rule %r lacks %s" % (r.get("id", "?"), ", ".join(missing)))
        if r["id"] in seen:
            raise RuleError("duplicate rule id %s" % r["id"])
        seen.add(r["id"])
        try:
            r["_rx"] = re.compile(r["pattern"])
        except re.error as e:
            raise RuleError("rule %s has a bad pattern: %s" % (r["id"], e))
    return rules


def _raise(error):
    raise error


def iter_files(paths):
    for p in paths:
        if os.path.isfile(p):
            yield p
        else:
            for base, dirs, files in os.walk(p, onerror=_raise):
                dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS)
                for f in sorted(files):
                    yield os.path.join(base, f)


def scan_text(name, text, rules):
    """Return a list of (line_no, rule_id, message) for one file's text."""
    ids = {r["id"] for r in rules}
    lines = text.splitlines()
    ignores = {}
    findings = []
    for i, line in enumerate(lines, 1):
        m = IGNORE.search(line)
        if m:
            rid, reason = m.group(1), (m.group(2) or "").strip()
            if rid not in ids:
                findings.append((i, "SUPPRESS", "lint-ignore names unknown rule %s" % rid))
            elif not reason:
                findings.append((i, "SUPPRESS", "lint-ignore %s needs a reason" % rid))
            else:
                ignores.setdefault(i, set()).add(rid)
                ignores.setdefault(i + 1, set()).add(rid)
    for r in rules:
        globs = r.get("files") or ["*"]
        if not any(fnmatch.fnmatch(os.path.basename(name), g) for g in globs):
            continue
        for i, line in enumerate(lines, 1):
            if r["_rx"].search(line) and r["id"] not in ignores.get(i, set()):
                findings.append((i, r["id"], r["message"]))
    return sorted(findings)


def main(argv=None):
    p = argparse.ArgumentParser(description="scan files for patterns that past incidents banned")
    p.add_argument("rules")
    p.add_argument("paths", nargs="+")
    p.add_argument("--summary", action="store_true")
    a = p.parse_args(argv)
    try:
        rules = load_rules(a.rules)
    except (OSError, ValueError) as e:
        print("RULES ERROR: %s" % e)
        return 2
    counts = {r["id"]: 0 for r in rules}
    total = scanned = 0
    missing = [x for x in a.paths if not os.path.exists(x)]
    if missing:
        print("INPUT ERROR (nothing passed): no such path: %s" % ", ".join(missing))
        return 2
    try:
        for path in iter_files(a.paths):
            with open(path, "rb") as f:
                data = f.read()
            # text we are meant to check: named, a usual text type, or targeted by a rule's glob
            meant = path in a.paths or path.lower().endswith(TEXT_EXT) or any(
                g != "*" and fnmatch.fnmatch(os.path.basename(path), g) for r in rules for g in r.get("files") or [])
            if wide(data):
                if meant:
                    raise ValueError("cannot read %s as text (UTF-16/32 or NUL bytes); save it as UTF-8" % path)
                continue  # a binary file inside a folder
            try:
                text = data.decode("utf-8-sig", errors="replace" if meant else "strict")
            except UnicodeDecodeError:
                continue  # a non-text file inside a folder
            if text.strip() and any(fnmatch.fnmatch(os.path.basename(path), g) for r in rules for g in r.get("files") or ["*"]):
                scanned += 1
            for line_no, rid, msg in scan_text(path, text, rules):
                print("%s:%d [%s] %s" % (path, line_no, rid, msg))
                counts[rid] = counts.get(rid, 0) + 1
                total += 1
    except (OSError, ValueError) as e:
        print("INPUT ERROR (nothing passed): %s" % e)
        return 2
    if not scanned and not total:
        print("INPUT ERROR (nothing passed): no file with text in it under the given paths matched any rule")
        return 2
    if a.summary:
        for rid, n in counts.items():
            print("  %s: %d hit(s)%s" % (rid, n, "  <- dead rule? confirm it still matches something real" if n == 0 else ""))
    print("RESULT: %s (%d finding(s))" % ("FAIL" if total else "PASS", total))
    return 1 if total else 0


if __name__ == "__main__":
    sys.exit(main())
