#!/usr/bin/env python3
"""verify_handoff: check a handoff .zip WITHOUT extracting or executing anything.

Standard library only. Checks:
  1. full SHA-256 of the zip vs an expected value (--sha256 HEX)
  2. zip integrity (CRC of every member, read-only streaming)
  3. presence of at least one manifest: MANIFEST.json, HASHES.tsv, SHA256SUMS.tsv
     (any directory depth, case-insensitive name match)
  4. every manifest entry exists in the zip
  5. a random sample (default 10, or --all) of entries re-hashed and compared

Members are only ever read as bytes. Nothing is extracted, imported or run.
Member names that are absolute or contain '..' are reported as warnings.

Exit codes: 0 all checks passed, 1 a check failed, 2 usage or unreadable zip.

Manifest formats accepted
  MANIFEST.json : a list of {"path"|"name"|"file": ..., "sha256"|"hash": ...},
                  or {"files": [ ...same... ]}, or {"<path>": "<sha256>", ...}
  *.tsv         : one entry per line, tab or whitespace separated, one column a
                  64-hex SHA-256 and another the path (either order); a leading
                  '*' on the path (sha256sum binary mode) and header/comment
                  lines are tolerated.
"""
import argparse
import hashlib
import json
import posixpath
import random
import re
import sys
import zipfile

MANIFEST_NAMES = ("manifest.json", "hashes.tsv", "sha256sums.tsv")
HEX64 = re.compile(r"^[0-9a-fA-F]{64}$")
CHUNK = 1024 * 1024


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(CHUNK), b""):
            h.update(block)
    return h.hexdigest()


def sha256_member(zf, name):
    h = hashlib.sha256()
    with zf.open(name) as f:  # read-only stream
        for block in iter(lambda: f.read(CHUNK), b""):
            h.update(block)
    return h.hexdigest()


def norm(p):
    p = p.replace("\\", "/").lstrip("*")
    while p.startswith("./"):
        p = p[2:]
    return p


def parse_json_manifest(text):
    data = json.loads(text)
    if isinstance(data, dict) and isinstance(data.get("files"), (list, dict)):
        data = data["files"]
    out = {}
    if isinstance(data, dict):
        for k, v in data.items():
            if isinstance(v, str) and HEX64.match(v):
                out[norm(k)] = v.lower()
            elif isinstance(v, dict):
                h = v.get("sha256") or v.get("hash")
                if isinstance(h, str) and HEX64.match(h):
                    out[norm(k)] = h.lower()
    elif isinstance(data, list):
        for e in data:
            if not isinstance(e, dict):
                continue
            p = e.get("path") or e.get("name") or e.get("file")
            h = e.get("sha256") or e.get("hash")
            if isinstance(p, str) and isinstance(h, str) and HEX64.match(h):
                out[norm(p)] = h.lower()
    return out


def parse_tsv_manifest(text):
    out = {}
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split("\t") if "\t" in line else line.split(None, 1)
        parts = [x.strip() for x in parts if x.strip()]
        if len(parts) < 2:
            continue
        for i, cand in enumerate(parts):
            if HEX64.match(cand):
                rest = [x for j, x in enumerate(parts) if j != i]
                # path = first non-hex column
                path = next((x for x in rest if not HEX64.match(x)), None)
                if path:
                    out[norm(path)] = cand.lower()
                break
    return out


def parse_manifest(name, raw):
    text = raw.decode("utf-8-sig", errors="replace")
    if name.lower().endswith(".json"):
        return parse_json_manifest(text)
    return parse_tsv_manifest(text)


def find_member(names, entry):
    """Map a manifest path to a zip member: exact, then suffix match on a path boundary."""
    if entry in names:
        return entry
    hits = [n for n in names if n.endswith("/" + entry)]
    if len(hits) == 1:
        return hits[0]
    # manifest may carry a top-level dir that the zip does not
    tail = entry.split("/", 1)[1] if "/" in entry else None
    if tail and tail in names:
        return tail
    return None


def verify(zip_path, expected_sha=None, sample=10, check_all=False, seed=None, max_manifest_bytes=64 * 1024 * 1024):
    """Return (ok, lines). Never extracts or executes members."""
    lines = []
    ok = True

    def rec(status, msg):
        nonlocal ok
        if status == "FAIL":
            ok = False
        lines.append("[%s] %s" % (status, msg))

    actual = sha256_file(zip_path)
    if expected_sha is not None:
        if actual.lower() == expected_sha.strip().lower():
            rec("PASS", "zip sha256 matches (%s)" % actual)
        else:
            rec("FAIL", "zip sha256 mismatch: expected %s, got %s" % (expected_sha.strip().lower(), actual))
    else:
        rec("INFO", "zip sha256 = %s (no --sha256 given, not compared)" % actual)

    with zipfile.ZipFile(zip_path) as zf:
        bad = zf.testzip()
        if bad is None:
            rec("PASS", "zip integrity: all member CRCs OK")
        else:
            rec("FAIL", "zip integrity: first bad member %r" % bad)

        infos = [i for i in zf.infolist() if not i.is_dir()]
        names = {norm(i.filename): i.filename for i in infos}
        for n in names:
            if n.startswith("/") or ".." in n.split("/") or re.match(r"^[A-Za-z]:", n):
                rec("WARN", "unsafe member name (not extracted by this tool): %r" % n)

        manifests = [n for n in names if posixpath.basename(n).lower() in MANIFEST_NAMES]
        if not manifests:
            rec("FAIL", "no manifest found (looked for MANIFEST.json, HASHES.tsv, SHA256SUMS.tsv)")
            return ok, lines
        rec("PASS", "manifest(s) present: " + ", ".join(sorted(manifests)))

        entries = {}
        for m in sorted(manifests):
            info = zf.getinfo(names[m])
            if info.file_size > max_manifest_bytes:
                rec("FAIL", "manifest %s too large (%d bytes)" % (m, info.file_size))
                continue
            try:
                raw = zf.read(names[m])
                if b"\x00" in raw or raw.startswith((b"\xff\xfe", b"\xfe\xff")):
                    rec("FAIL", "manifest %s unreadable: UTF-16/32 or NUL bytes" % m)
                    continue
                parsed = parse_manifest(m, raw)
            except (ValueError, json.JSONDecodeError) as e:
                rec("FAIL", "manifest %s unreadable: %s" % (m, e))
                continue
            if not parsed:
                rec("WARN", "manifest %s has no usable sha256 entries" % m)
            for p, h in parsed.items():
                if p in entries and entries[p] != h:
                    rec("FAIL", "manifests disagree on %s" % p)
                entries.setdefault(p, h)
        if not entries:
            rec("FAIL", "no hashable entries across manifests")
            return ok, lines

        resolved = {}
        missing = []
        for p, h in entries.items():
            if posixpath.basename(p).lower() in MANIFEST_NAMES:
                continue  # a manifest does not hash itself
            m = find_member(names, p)
            if m is None:
                missing.append(p)
            else:
                resolved[p] = (m, h)
        if missing:
            rec("FAIL", "%d manifest entries missing from zip (first: %s)" % (len(missing), ", ".join(sorted(missing)[:5])))
        else:
            rec("PASS", "all %d manifest entries exist in zip" % len(resolved))

        keys = sorted(resolved)
        if not check_all and len(keys) > sample:
            keys = random.Random(seed).sample(keys, sample)
        mismatches = []
        for p in keys:
            m, h = resolved[p]
            if sha256_member(zf, names[m]) != h:
                mismatches.append(p)
        label = "all" if check_all or len(resolved) <= sample else "random sample of"
        if mismatches:
            rec("FAIL", "%d of %d re-hashed entries differ (first: %s)" % (len(mismatches), len(keys), ", ".join(mismatches[:5])))
        else:
            rec("PASS", "re-hashed %s %d entries: all match" % (label, len(keys)))

        extra = len(infos) - len(resolved) - len(manifests)
        if extra > 0:
            rec("INFO", "%d zip members are not listed in any manifest" % extra)
    return ok, lines


def main(argv=None):
    p = argparse.ArgumentParser(description="Verify a handoff zip without executing anything in it.")
    p.add_argument("zip", help="path to the .zip")
    p.add_argument("--sha256", help="expected full SHA-256 of the zip file")
    p.add_argument("--sample", type=int, default=10, help="entries to re-hash (default 10)")
    p.add_argument("--all", action="store_true", help="re-hash every entry")
    p.add_argument("--seed", type=int, help="seed for a repeatable sample")
    a = p.parse_args(argv)
    try:
        ok, lines = verify(a.zip, a.sha256, a.sample, a.all, a.seed)
    except (OSError, zipfile.BadZipFile) as e:
        print("[ERROR] cannot read zip: %s" % e, file=sys.stderr)
        return 2
    print("\n".join(lines))
    print("RESULT: " + ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
