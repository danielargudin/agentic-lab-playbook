#!/usr/bin/env python3
"""repo_manifest: print (or check) a machine-readable inventory of this repository.

Standard library only. The manifest lists the ADRs, skills, features, tools and the claim
rows of CLAIMS-AND-EVIDENCE.md with their status labels, plus the commands that verify the
repository. It deliberately holds no test count and no timestamp, so it only changes when
the inventory changes.

  python tools/repo_manifest.py [ROOT]                 print JSON to stdout
  python tools/repo_manifest.py [ROOT] --write FILE    write it to FILE
  python tools/repo_manifest.py [ROOT] --check FILE    exit 1 if FILE differs from a fresh build

Exit codes: 0 ok, 1 manifest out of date, 2 bad input (missing root, unreadable file).
"""
import argparse
import glob
import json
import os
import re
import sys

STATUS_WORDS = ("VERIFIED", "REPORTED", "MEASURED-EXTERNAL", "ESTIMATE", "UNVERIFIED", "UNKNOWN", "OPEN")


def _read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def _rel(root, path):
    return os.path.relpath(path, root).replace(os.sep, "/")


def _cff(root, key):
    path = os.path.join(root, "CITATION.cff")
    if not os.path.exists(path):
        return None
    m = re.search(r"(?m)^%s:\s*\"?([^\"\n]+?)\"?\s*$" % re.escape(key), _read(path))
    return m.group(1) if m else None


def _adrs(root):
    out = []
    for p in sorted(glob.glob(os.path.join(root, "docs", "adr", "[0-9][0-9][0-9][0-9]-*.md"))):
        body = _read(p)
        title = re.search(r"(?m)^#\s+(.*)$", body)
        status = re.search(r"(?m)^Status:\s*(.*)$", body)
        out.append({"id": os.path.basename(p)[:4], "path": _rel(root, p),
                    "title": title.group(1).strip() if title else "",
                    "status": status.group(1).strip() if status else ""})
    return out


def _skills(root):
    out = []
    for p in sorted(glob.glob(os.path.join(root, "skills", "*", "SKILL.md"))):
        desc = re.search(r"(?m)^description:\s*(.*)$", _read(p))
        out.append({"name": os.path.basename(os.path.dirname(p)), "path": _rel(root, p),
                    "description": desc.group(1).strip().strip("\"'") if desc else ""})
    return out


def _features(root):
    out = []
    for d in sorted(glob.glob(os.path.join(root, "features", "*"))):
        if os.path.isdir(d):
            n = os.path.basename(d)
            out.append({"name": n, "path": _rel(root, d), "readme": _rel(root, os.path.join(d, "README.md")),
                        "test": _rel(root, os.path.join(d, "test_%s.py" % n))})
    return out


def _tools(root):
    out = []
    for p in sorted(glob.glob(os.path.join(root, "tools", "*.py"))):
        n = os.path.basename(p)
        doc = re.search(r'^"""(.*?)(?:\n\s*\n|""")', _read(p), re.S)
        first = doc.group(1).strip().splitlines()[0] if doc and doc.group(1).strip() else ""
        out.append({"name": n[:-3], "path": _rel(root, p), "test": "tests/test_%s" % n, "summary": first})
    return out


def _claims(root):
    path = os.path.join(root, "CLAIMS-AND-EVIDENCE.md")
    if not os.path.exists(path):
        return []
    out = []
    for line in _read(path).splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if line.startswith("|") and len(cells) >= 4 and re.fullmatch(r"[A-Z]\d+", cells[0]):
            status = cells[-1]
            label = next((w for w in STATUS_WORDS if status.replace("*", "").startswith(w)), "UNLABELLED")
            out.append({"id": cells[0], "status": label, "status_text": status.replace("*", ""),
                        "claim": cells[1]})
    return out


def build(root):
    root = os.path.abspath(root)
    if not os.path.isdir(root):
        raise FileNotFoundError(root)
    return {
        "schema": 1,
        "name": "agentic-lab-playbook",
        "version": _cff(root, "version"),
        "license": _cff(root, "license"),
        "language": "python (standard library only)",
        "entry_points": [p for p in ("AGENTS.md", "llms.txt", "CLAIMS-AND-EVIDENCE.md", "docs/START-HERE.md",
                                     "docs/LIMITS.md", "docs/INCIDENTS.md", "docs/CORRECTIONS.md") if os.path.exists(os.path.join(root, p))],
        "verify": ["python -W error::ResourceWarning -m unittest discover -s tests",
                   "python tools/repo_check.py ."],
        "adrs": _adrs(root),
        "skills": _skills(root),
        "features": _features(root),
        "tools": _tools(root),
        "claims": _claims(root),
    }


def render(manifest):
    return json.dumps(manifest, indent=2, ensure_ascii=False, sort_keys=False) + "\n"


def main(argv=None):
    p = argparse.ArgumentParser(description="machine-readable repository inventory")
    p.add_argument("root", nargs="?", default=".")
    g = p.add_mutually_exclusive_group()
    g.add_argument("--write", metavar="FILE")
    g.add_argument("--check", metavar="FILE")
    a = p.parse_args(argv)
    for flag, value in (("--write", a.write), ("--check", a.check)):    # an unset shell variable arrives as ""
        if value is not None and not value.strip():
            print("ERROR: %s was given an empty value" % flag, file=sys.stderr)
            return 2
    try:
        text = render(build(a.root))
    except (OSError, UnicodeDecodeError) as e:
        print("ERROR: %s" % e, file=sys.stderr)
        return 2
    if a.write:
        with open(a.write, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
        print("wrote %s" % a.write)
        return 0
    if a.check:
        try:
            with open(a.check, encoding="utf-8", newline="") as f:
                have = f.read().replace("\r\n", "\n")
        except OSError as e:
            print("ERROR: %s" % e, file=sys.stderr)
            return 2
        if have != text:
            print("FAIL: %s is out of date; regenerate with --write" % a.check)
            return 1
        print("OK: %s matches the repository" % a.check)
        return 0
    sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
