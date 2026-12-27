#!/usr/bin/env python3
"""handoff_bundle: build and verify a cumulative checkpoint bundle.

A bundle is what one session leaves for the next. Layout (zip root or folder):

    payload/...        copies of the files being handed over
    manifest.json      {bundle, created, sequence, parent_manifest_sha256, files:[{path,sha256,bytes}], diff}
    hashes.tsv         "<sha256><TAB><path>" per payload file (sha256sum-like)
    STATUS.md          skeleton the author MUST fill in (done / not done / next)
    NEEDS-OWNER.md     the decisions only the human owner can make

Cumulative means each bundle may name its parent: pass `previous=<older bundle
folder>` and the manifest records the parent manifest hash plus which payload
files were added, changed or removed since then.

Zip-level verification is NOT re-implemented here: verify_zip() delegates to
tools/verify_handoff.py in this repository (it reads members as bytes and never
extracts or executes anything). verify_dir() is the folder equivalent.
Standard library only.
"""
import pathlib
import datetime
import hashlib
import importlib.util
import json
import os
import shutil
import sys
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
VERIFIER = os.path.join(HERE, "..", "..", "tools", "verify_handoff.py")

STATUS_SKELETON = """# STATUS: {name}

Created: {created}
Sequence: {sequence}

## Done (with evidence: path, hash or command output)
- TODO

## Not done (say so plainly; missing is not completed)
- TODO

## Unknown outcomes (reconcile before retry)
- TODO

## Next executable task
- TODO
"""

NEEDS_OWNER_SKELETON = """# NEEDS OWNER: {name}

Only list decisions the human owner must make (money beyond a cap, irreversible
actions, legal acceptance, credentials, outgoing messages). Everything else the
agent decides and records. One line each: the question, the options, the default
if the owner stays silent (or "no default: blocked").

- TODO (or "nothing needs the owner")
"""


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def scan(src):
    out = {}
    for root, _, files in os.walk(src):
        for fn in sorted(files):
            full = os.path.join(root, fn)
            rel = os.path.relpath(full, src).replace(os.sep, "/")
            out[rel] = {"path": "payload/" + rel, "sha256": sha256_file(full), "bytes": os.path.getsize(full)}
    return out


def _load_manifest(bundle_dir):
    p = os.path.join(bundle_dir, "manifest.json")
    with open(p, encoding="utf-8") as f:
        return json.load(f), sha256_file(p)


def build(src, out, name, previous=None, created=None, zip_path=None):
    """Copy `src` into out/payload and write the metadata files. Returns the manifest dict."""
    if os.path.exists(out) and os.listdir(out):
        raise FileExistsError("output folder is not empty: never overwrite a bundle")
    files = scan(src)
    for rel in files:
        dest = os.path.join(out, "payload", rel)
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        shutil.copy2(os.path.join(src, rel), dest)
    os.makedirs(out, exist_ok=True)
    seq, parent_hash = 1, None
    diff = {"added": sorted(files), "changed": [], "removed": []}
    if previous:
        pm, parent_hash = _load_manifest(previous)
        seq = pm.get("sequence", 0) + 1
        old = {f["path"][len("payload/"):]: f["sha256"] for f in pm["files"]}
        new = {r: f["sha256"] for r, f in files.items()}
        diff = {"added": sorted(set(new) - set(old)),
                "changed": sorted(r for r in new if r in old and old[r] != new[r]),
                "removed": sorted(set(old) - set(new))}
    created = created or datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    manifest = {"bundle": name, "created": created, "sequence": seq,
                "parent_manifest_sha256": parent_hash,
                "files": [files[r] for r in sorted(files)], "diff": diff}
    with open(os.path.join(out, "manifest.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2, sort_keys=True)
    with open(os.path.join(out, "hashes.tsv"), "w", encoding="utf-8", newline="\n") as f:
        for r in sorted(files):
            f.write("%s\t%s\n" % (files[r]["sha256"], files[r]["path"]))
    ctx = {"name": name, "created": created, "sequence": seq}
    with open(os.path.join(out, "STATUS.md"), "w", encoding="utf-8") as f:
        f.write(STATUS_SKELETON.format(**ctx))
    with open(os.path.join(out, "NEEDS-OWNER.md"), "w", encoding="utf-8") as f:
        f.write(NEEDS_OWNER_SKELETON.format(**ctx))
    if zip_path:
        make_zip(out, zip_path)
    return manifest


def make_zip(bundle_dir, zip_path):
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as z:
        for root, _, files in os.walk(bundle_dir):
            for fn in sorted(files):
                full = os.path.join(root, fn)
                z.write(full, os.path.relpath(full, bundle_dir).replace(os.sep, "/"))


def verify_dir(bundle_dir):
    """Return (ok, problems). Checks files, hashes, hashes.tsv agreement, unfilled skeletons."""
    problems = []
    try:
        manifest, _ = _load_manifest(bundle_dir)
    except (OSError, ValueError) as e:
        return False, ["manifest.json unreadable: %s" % e]
    if not manifest["files"]:
        problems.append("the manifest lists no file, so there is nothing to verify")
    tsv = {}
    try:
        for line in pathlib.Path(bundle_dir, "hashes.tsv").read_text(encoding="utf-8").splitlines(True):
            if line.strip():
                h, p = line.rstrip("\n").split("\t", 1)
                tsv[p] = h
    except OSError:
        problems.append("hashes.tsv missing")
    for f in manifest["files"]:
        full = os.path.join(bundle_dir, *f["path"].split("/"))
        if not os.path.exists(full):
            problems.append("missing: " + f["path"])
        elif sha256_file(full) != f["sha256"]:
            problems.append("hash mismatch: " + f["path"])
        if tsv.get(f["path"]) not in (None, f["sha256"]):
            problems.append("manifest and hashes.tsv disagree: " + f["path"])
        if f["path"] not in tsv:
            problems.append("not in hashes.tsv: " + f["path"])
    for meta in ("STATUS.md", "NEEDS-OWNER.md"):
        if not os.path.exists(os.path.join(bundle_dir, meta)):
            problems.append("missing: " + meta)
            continue
        data = pathlib.Path(bundle_dir, meta).read_bytes()
        if b"\x00" in data or data.startswith((b"\xff\xfe", b"\xfe\xff")):
            problems.append("not UTF-8 text, so its TODO marks cannot be read: " + meta)
    return not problems, problems


def unfilled(bundle_dir):
    """Skeleton files still containing the TODO marker (author has not finished)."""
    out = []
    for meta in ("STATUS.md", "NEEDS-OWNER.md"):
        p = os.path.join(bundle_dir, meta)
        if os.path.exists(p) and "- TODO" in pathlib.Path(p).read_text(encoding="utf-8", errors="replace"):
            out.append(meta)
    return out


def verify_zip(zip_path, **kw):
    """Delegate to tools/verify_handoff.py (not duplicated here). Returns (ok, lines)."""
    spec = importlib.util.spec_from_file_location("verify_handoff", VERIFIER)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.verify(zip_path, **kw)


def main(argv=None):
    import argparse
    p = argparse.ArgumentParser(description="build or verify a handoff bundle")
    sub = p.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build")
    b.add_argument("src")
    b.add_argument("out")
    b.add_argument("--name", required=True)
    b.add_argument("--previous")
    b.add_argument("--zip")
    v = sub.add_parser("verify")
    v.add_argument("bundle")
    a = p.parse_args(argv)
    if a.cmd == "build":
        m = build(a.src, a.out, a.name, a.previous, zip_path=a.zip)
        print("built %s: %d files, sequence %d" % (a.name, len(m["files"]), m["sequence"]))
        return 0
    ok, problems = verify_dir(a.bundle)
    for pr in problems:
        print("FAIL " + pr)
    for u in unfilled(a.bundle):
        print("WARN %s still has TODO placeholders" % u)
    print("RESULT: " + ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
