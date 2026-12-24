#!/usr/bin/env python3
"""sha_verify: create and check a SHA256SUMS file. Standard library only.

  python tools/sha_verify.py create DIR [--out SHA256SUMS] [--exclude NAME ...]
  python tools/sha_verify.py check SUMS [--root DIR] [--strict]

Format is the `sha256sum` one: `<64 hex>  <relative path>` (a `*` before the path,
meaning binary mode, is accepted). Paths use forward slashes.

`check` prints one line per entry (OK, FAILED, MISSING, UNSAFE) and, with
--strict, EXTRA for files under the root that the sums file does not list.
Exit 0 only if every entry is OK (and, with --strict, nothing is EXTRA).
Entries that are absolute or climb out of the root with `..` are UNSAFE and
never opened. An empty sums file is a failure, not a pass.
Exit 2 on unreadable input, and for `create` on a missing folder or a folder with no file to list.
"""
import argparse
import fnmatch
import hashlib
import os
import re
import sys

LINE = re.compile(r"^([0-9a-fA-F]{64}) [ *](.+)$")
DEFAULT_EXCLUDE = ("SHA256SUMS", ".git", "__pycache__", "*.pyc")


def sha256_file(path, chunk=1 << 20):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(chunk), b""):
            h.update(block)
    return h.hexdigest()


def _excluded(name, patterns):
    return any(fnmatch.fnmatch(name, p) for p in patterns)


def _raise(error):
    raise error


def walk(root, exclude=DEFAULT_EXCLUDE):
    """Sorted relative paths (forward slashes) of regular files under root."""
    found = []
    for base, dirs, files in os.walk(root, onerror=_raise):
        dirs[:] = sorted(d for d in dirs if not _excluded(d, exclude))
        for name in files:
            if _excluded(name, exclude):
                continue
            rel = os.path.relpath(os.path.join(base, name), root)
            found.append(rel.replace(os.sep, "/"))
    return sorted(found)


def create(root, exclude=DEFAULT_EXCLUDE):
    """Return the text of a SHA256SUMS file for root."""
    lines = ["%s  %s" % (sha256_file(os.path.join(root, *rel.split("/"))), rel)
             for rel in walk(root, exclude)]
    return "\n".join(lines) + ("\n" if lines else "")


def parse(text):
    """Return ([(hash, path)], [bad_line_numbers]). Blank lines and # comments are skipped."""
    entries, bad = [], []
    for n, line in enumerate(text.splitlines(), 1):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        m = LINE.match(line)
        if m:
            entries.append((m.group(1).lower(), m.group(2)))
        else:
            bad.append(n)
    return entries, bad


def _unsafe(rel):
    p = rel.replace("\\", "/")
    return p.startswith("/") or re.match(r"^[A-Za-z]:", p) is not None or ".." in p.split("/")


def check(text, root, strict=False, exclude=DEFAULT_EXCLUDE):
    """Return (ok, results) where results is a list of (status, path)."""
    entries, bad = parse(text)
    results = [("BADLINE", "line %d" % n) for n in bad]
    seen = set()
    for want, rel in entries:
        seen.add(rel)
        if _unsafe(rel):
            results.append(("UNSAFE", rel))
            continue
        path = os.path.join(root, *rel.split("/"))
        if not os.path.isfile(path):
            results.append(("MISSING", rel))
        elif sha256_file(path) != want:
            results.append(("FAILED", rel))
        else:
            results.append(("OK", rel))
    if strict:
        for rel in walk(root, exclude):
            if rel not in seen:
                results.append(("EXTRA", rel))
    ok = bool(entries) and all(s == "OK" for s, _ in results)
    if not entries:
        results.append(("EMPTY", "no entries in sums file"))
    return ok, results


def main(argv=None):
    p = argparse.ArgumentParser(description="create or check a SHA256SUMS file")
    sub = p.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("create")
    c.add_argument("dir")
    c.add_argument("--out", help="write here instead of stdout")
    c.add_argument("--exclude", action="append", default=[], help="extra name/glob to skip (repeatable)")
    k = sub.add_parser("check")
    k.add_argument("sums")
    k.add_argument("--root", help="directory the paths are relative to (default: the sums file's folder)")
    k.add_argument("--strict", action="store_true", help="also fail on files the sums file does not list")
    a = p.parse_args(argv)
    if a.cmd == "create":
        try:
            text = create(a.dir, DEFAULT_EXCLUDE + tuple(a.exclude))
        except OSError as e:  # a missing folder, or a file or folder that cannot be read
            print("INPUT ERROR (nothing written): %s" % e, file=sys.stderr)
            return 2
        if not text:
            print("INPUT ERROR (nothing written): no file to list under %s" % a.dir, file=sys.stderr)
            return 2
        if a.out:
            with open(a.out, "w", encoding="utf-8", newline="\n") as f:
                f.write(text)
            print("wrote %s (%d entries)" % (a.out, text.count("\n")))
        else:
            sys.stdout.write(text)
        return 0
    if a.root is not None and not a.root.strip():
        print("INPUT ERROR (nothing passed): --root was given an empty value", file=sys.stderr)
        return 2
    try:
        with open(a.sums, encoding="utf-8") as f:
            text = f.read()
        root = a.root or os.path.dirname(os.path.abspath(a.sums))
        ok, results = check(text, root, a.strict)
    except (OSError, UnicodeDecodeError) as e:
        print("INPUT ERROR (nothing passed): %s" % e, file=sys.stderr)
        return 2
    for status, rel in results:
        print("%-8s %s" % (status, rel))
    print("RESULT: %s" % ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
