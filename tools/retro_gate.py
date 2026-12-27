#!/usr/bin/env python3
"""retro_gate: refuse a retrospective that ends in prose instead of a check. Stdlib only.

A retro passes only if it has these `##` sections, each non-empty:
  What happened / Root cause / Fix / Wider fix / Check that would have caught it
and, in addition:
  * Root cause must not stop at a person ("human error", "be more careful", "remember to",
    "should have noticed", "was careless"): those name no mechanism, so no check can follow.
  * The check section must name something runnable or inspectable: at least one backticked
    path or command. With --root, a backticked token that looks like a file path (has a
    directory separator or a known extension) must exist under the root, so a retro cannot
    cite a gate that was never written.
  * "Wider fix" must say what was swept (it may say "none found", but may not be blank or "n/a").

  python tools/retro_gate.py RETRO.md [RETRO.md ...] [--root DIR]
Exit 0 if all pass, 1 if any fails (every reason printed), 2 if a file cannot be read.
"""
import argparse
import os
import re
import sys

SECTIONS = ["What happened", "Root cause", "Fix", "Wider fix", "Check that would have caught it"]
BLAME = re.compile(r"human error|be more careful|remember to|should have (noticed|checked|known)|was careless|"
                   r"not paying attention|operator error", re.I)
EXTS = (".py", ".sh", ".md", ".json", ".jsonl", ".yml", ".yaml", ".txt", ".toml", ".ini", ".js", ".ts")


def split_sections(text):
    """Return {heading: body} for `##` headings (case-insensitive keys). A repeated heading adds to its section."""
    out, cur = {}, None
    for line in text.splitlines():
        m = re.match(r"^##\s+(.+?)\s*#*\s*$", line)
        if m:
            cur = m.group(1).strip().lower()
            out.setdefault(cur, [])
        elif cur is not None:
            out[cur].append(line)
    return {name: "\n".join(lines).strip() for name, lines in out.items()}


def looks_like_path(tok):
    return ("/" in tok or "\\" in tok or tok.endswith(EXTS)) and " " not in tok and not tok.startswith("-")


def check_retro(text, root=None):
    """Return a list of reasons the retro fails (empty list = pass)."""
    reasons = []
    secs = split_sections(text)
    for name in SECTIONS:
        body = secs.get(name.lower())
        if body is None:
            reasons.append("missing section: ## %s" % name)
        elif not body.strip():
            reasons.append("empty section: ## %s" % name)
    rc = secs.get("root cause", "")
    m = BLAME.search(rc)
    if m:
        reasons.append("root cause stops at a person (%r); name the mechanism" % m.group(0))
    wf = secs.get("wider fix", "")
    if wf and re.fullmatch(r"(n/?a|none|-|tbd|todo)\.?", wf.strip(), re.I):
        reasons.append("wider fix is %r; say what was swept (or 'swept X, none found')" % wf.strip())
    chk = secs.get("check that would have caught it", "")
    if chk:
        ticks = re.findall(r"`([^`\n]+)`", chk)
        if not ticks:
            reasons.append("check section names no backticked path or command")
        elif root is not None:
            for tok in ticks:
                if looks_like_path(tok.split()[0]) and not os.path.exists(os.path.join(root, tok.split()[0])):
                    reasons.append("check cites a path that does not exist under --root: %s" % tok.split()[0])
    return reasons


def main(argv=None):
    p = argparse.ArgumentParser(description="gate retrospectives on having a real check")
    p.add_argument("retros", nargs="+")
    p.add_argument("--root", help="verify backticked paths in the check section exist under this directory")
    a = p.parse_args(argv)
    failed = 0
    for path in a.retros:
        try:
            with open(path, encoding="utf-8") as f:
                reasons = check_retro(f.read(), a.root)
        except (OSError, UnicodeDecodeError) as e:
            print("INPUT ERROR (nothing passed): %s: %s" % (path, e))
            return 2
        if reasons:
            failed += 1
            print("FAIL %s" % path)
            for r in reasons:
                print("  - " + r)
        else:
            print("PASS %s" % path)
    print("RESULT: %s" % ("FAIL" if failed else "PASS"))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
