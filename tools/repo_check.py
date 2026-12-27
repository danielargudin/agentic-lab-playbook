#!/usr/bin/env python3
"""repo_check: generic repository-consistency checker for any docs-heavy repo. Stdlib only.

Three checks, each opt-out with --skip:
  links   every relative Markdown link `[text](path#anchor)` resolves to a file or folder
          (http(s), mailto and pure #anchors are ignored; fenced code blocks are ignored).
  deny    no text file matches a deny pattern. Built-in screen: private IPv4 ranges, UNC paths,
          Windows user-profile paths, token-shaped strings, private-key headers. Add your own
          with --deny REGEX (repeatable) or --deny-file FILE (one regex per line, # comments).
  claims  a stated count matches reality. `--claim "REGEX=GLOB"`: REGEX has ONE capture group
          holding an integer; every match of it in the Markdown files must equal the number of
          files/folders matching GLOB (relative to the root). Example:
              --claim "(\\d+) decision records=docs/adr/[0-9]*.md"
          A claim that matches no text anywhere is reported as UNUSED (a stale check is a
          failing check) unless --allow-unused.

  python tools/repo_check.py [ROOT] [--deny REGEX] [--deny-file F] [--claim R=G] [--skip links]
Exit 0 clean, 1 findings, 2 bad input (ROOT is not a folder, its text files are missing or blank, the deny file
cannot be read, a file to be checked is UTF-16/32 or holds NUL bytes, or no check is left to run: nothing was checked, so nothing passed). Prints `file:line [check] message`. A pattern screen is not a secret
scanner: it cannot see names, prose or secrets that do not look like the patterns.
"""
import argparse
import glob
import os
import re
import sys

TEXT_EXT = (".md", ".txt", ".py", ".yml", ".yaml", ".json", ".jsonl", ".toml", ".cfg", ".ini", ".csv", ".cff", ".sh")
SKIP_DIRS = {".git", "__pycache__", "node_modules", ".venv", "venv", ".wrangler"}
BUILTIN_DENY = {
    "private IPv4": r"\b(?:192\.168|10\.\d{1,3}|172\.(?:1[6-9]|2\d|3[01]))\.\d{1,3}\.\d{1,3}\b",
    "UNC path": r"\\\\[A-Za-z][\w.-]*\\[\w$]+",
    "user-profile path": r"[A-Za-z]:\\Users\\|/home/[a-z][\w.-]*/|/Users/[A-Za-z][\w.-]*/",
    "token-shaped": r"\bsk-[A-Za-z0-9]{20,}|\bghp_[A-Za-z0-9]{20,}|\bAKIA[0-9A-Z]{16}\b|\bxox[bap]-[A-Za-z0-9-]{10,}",
    "private key": r"BEGIN [A-Z ]*PRIVATE KEY",
}
LINK = re.compile(r"(?<!\!)\[[^\]\n]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")


def _raise(error):
    raise error


def text_files(root, skip_names=()):
    for base, dirs, files in os.walk(root, onerror=_raise):
        dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS)
        for f in sorted(files):
            if f.endswith(TEXT_EXT) and f not in skip_names:
                yield os.path.join(base, f)


def wide(data):
    """True for UTF-16/32 (by its mark) or any NUL byte: no pattern can match such text."""
    return b"\x00" in data or data.startswith((b"\xff\xfe", b"\xfe\xff"))


def read(path):
    with open(path, "rb") as f:
        data = f.read()
    if wide(data):
        raise OSError("cannot read %s as text (UTF-16/32 or NUL bytes); save it as UTF-8" % path)
    return data.decode("utf-8-sig", errors="replace")  # other 8-bit encodings are still checked


def strip_fences(text):
    """Blank out fenced code blocks, keeping line numbers."""
    out, fenced = [], False
    for line in text.splitlines():
        if line.lstrip().startswith("```"):
            fenced = not fenced
            out.append("")
        else:
            out.append("" if fenced else line)
    return "\n".join(out)


def check_links(root, files):
    found = []
    for path in files:
        if not path.endswith(".md"):
            continue
        for n, line in enumerate(strip_fences(read(path)).splitlines(), 1):
            for m in LINK.finditer(line):
                url = m.group(1)
                if url.startswith(("http://", "https://", "mailto:", "#", "<")):
                    continue
                target = url.split("#", 1)[0]
                if not target:
                    continue
                full = os.path.normpath(os.path.join(os.path.dirname(path), target))
                if not os.path.exists(full):
                    found.append((path, n, "links", "broken link: %s" % url))
    return found


def check_deny(files, patterns, skip_self=None):
    found = []
    for path in files:
        if skip_self and os.path.abspath(path) == skip_self:
            continue
        for n, line in enumerate(read(path).splitlines(), 1):
            for name, pat in patterns.items():
                if re.search(pat, line, re.I if name != "token-shaped" else 0):
                    found.append((path, n, "deny", "matches %s" % name))
    return found


def check_claims(root, files, claims, allow_unused=False):
    found = []
    md = [f for f in files if f.endswith(".md")]
    for spec in claims:
        rx, _, pattern = spec.rpartition("=")
        if not rx or not pattern:
            found.append((spec, 0, "claims", "claim must look like REGEX=GLOB"))
            continue
        actual = len(glob.glob(os.path.join(root, pattern), recursive=True))
        used = False
        for path in md:
            for n, line in enumerate(strip_fences(read(path)).splitlines(), 1):
                for m in re.finditer(rx, line):
                    used = True
                    if int(m.group(1)) != actual:
                        found.append((path, n, "claims", "says %s, %s matches %d" % (m.group(1), pattern, actual)))
        if not used and not allow_unused:
            found.append((spec, 0, "claims", "UNUSED: claim regex matched no text"))
    return found


def run(root, deny=None, claims=(), skip=(), allow_unused=False, skip_self=None):
    files = list(text_files(root))
    patterns = dict(BUILTIN_DENY)
    for i, rx in enumerate(deny or [], 1):
        patterns["custom-%d" % i] = rx
    found = []
    if "links" not in skip:
        found += check_links(root, files)
    if "deny" not in skip:
        found += check_deny(files, patterns, skip_self)
    if "claims" not in skip:
        found += check_claims(root, files, claims, allow_unused)
    return found


def main(argv=None):
    p = argparse.ArgumentParser(description="links, deny-patterns and stated-count checks for a repo")
    p.add_argument("root", nargs="?", default=".")
    p.add_argument("--deny", action="append", default=[])
    p.add_argument("--deny-file")
    p.add_argument("--claim", action="append", default=[])
    p.add_argument("--skip", action="append", default=[], choices=["links", "deny", "claims"])
    p.add_argument("--allow-unused", action="store_true")
    a = p.parse_args(argv)
    deny = list(a.deny)
    try:
        if not os.path.isdir(a.root):
            raise OSError("ROOT is not a folder: %s" % a.root)
        filled = [f for f in text_files(a.root) if read(f).strip()]         # a blank page gives nothing to check
        if not filled:
            raise OSError("no text to check under %s" % a.root)
        skip = set(a.skip)
        links = "links" not in skip and any(f.endswith(".md") for f in filled)
        if not (links or "deny" not in skip or ("claims" not in skip and a.claim)):
            raise OSError("no check left to run (skipped, or nothing for it to look at)")
        if a.deny_file is not None:
            deny += [l.strip() for l in read(a.deny_file).splitlines() if l.strip() and not l.startswith("#")]
        found = run(a.root, deny, a.claim, a.skip, a.allow_unused, os.path.abspath(a.deny_file) if a.deny_file is not None else None)
    except OSError as e:
        print("INPUT ERROR (nothing passed): %s" % e)
        return 2
    for path, n, check, msg in found:
        rel = os.path.relpath(path, a.root) if os.path.isabs(path) or os.path.exists(path) else path
        print("%s:%d [%s] %s" % (rel, n, check, msg))
    print("RESULT: %s (%d finding(s))" % ("FAIL" if found else "PASS", len(found)))
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
