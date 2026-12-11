# handoff_bundle

**Problem.** A session ends and the next one (or the owner) inherits a pile of files with no statement of what is done, what is not, and what is unverified. See ADR 0003.

**What it does.** `build()` copies a folder into `payload/` and writes `manifest.json` (hashes, byte counts, parent link, added/changed/removed since the previous bundle), `hashes.tsv`, a `STATUS.md` skeleton and a `NEEDS-OWNER.md` skeleton. It refuses to overwrite an existing bundle. `verify_dir()` re-hashes everything and cross-checks manifest against `hashes.tsv`; `unfilled()` reports skeletons nobody completed. `verify_zip()` delegates to `tools/verify_handoff.py` in this repo, which checks a zip without extracting or executing it; the verifier is not duplicated here.

**How we use it.** Each checkpoint is a new bundle that names its parent, so the chain shows what changed. The author fills STATUS.md honestly (missing is not completed) and lists only owner-only decisions in NEEDS-OWNER.md.

**Adopt.**
```
python handoff_bundle.py build ./work ./bundles/cp-02 --name cp-02 --previous ./bundles/cp-01 --zip cp-02.zip
python handoff_bundle.py verify ./bundles/cp-02
python ../../tools/verify_handoff.py cp-02.zip --all
```

Test: `python test_handoff_bundle.py`
