#!/usr/bin/env python3
"""facts: count the facts that the README states, and keep its facts line equal to the count.

    python docs/facts.py                       print the line
    python docs/facts.py --write               put it into README.md, between the two marker lines
    python docs/facts.py --check               exit 1 if README.md holds another line (CI and the tests run this)
    python docs/facts.py --check --coverage N  the same, and the measured coverage has to be N (the coverage job in CI)

Nothing in the line is typed by hand. Where each part comes from:

    tests           the tests that `python -m unittest discover -s tests` would run, listed, not run
    coverage        N from `python -m coverage report --format=total`, on Linux. WITHOUT --coverage this script only
                    repeats the number that the README states and cannot say whether it is right
    coverage floor  `--fail-under=N` in .github/workflows/tests.yml
    platforms       the matrix rows of the same file; the oldest Python there is the one that is needed
    last release    the newest numbered heading of CHANGELOG.md, which has to agree with CITATION.cff
    dependencies    every import in tools/, features/, tests/ and docs/ that is neither in Python's own
                    list of standard-library modules nor a file of this repository; "optional" is an
                    import inside a `try` that catches ImportError
    inventory       files counted in docs/adr, skills, features, tools; table rows of two pages. A count of 0 is
                    refused, because a missing folder gives 0 too

Exit codes: 0 ok, 1 the README is out of date, 2 the count could not be made (a missing file, folder or marker,
two sources that disagree). Standard library only.
"""
import argparse
import ast
import glob
import os
import re
import subprocess
import sys

START = "<!-- facts: written by docs/facts.py, do not edit by hand -->"
END = "<!-- /facts -->"
SYSTEMS = {"ubuntu": "Linux", "windows": "Windows", "macos": "macOS"}
LIST_TESTS = ("import unittest\n"
              "def ids(s):\n"
              "    for t in s:\n"
              "        if isinstance(t, unittest.TestSuite): yield from ids(t)\n"
              "        else: yield t.id()\n"
              "for i in ids(unittest.defaultTestLoader.discover('tests')): print(i)")


class CannotCount(Exception):
    pass


def _read(root, *rel):
    path = os.path.join(root, *rel)
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except OSError:
        raise CannotCount("cannot read %s" % "/".join(rel))


def tests(root):
    """(total, in tests/, in features/). A file that fails to load counts as a fault, not as one test."""
    p = subprocess.run([sys.executable, "-B", "-c", LIST_TESTS], cwd=root, capture_output=True, text=True)
    ids = p.stdout.split()
    if p.returncode or not ids or any(i.startswith("unittest.loader._FailedTest") for i in ids):
        raise CannotCount("the tests could not be listed: %s" % (p.stderr.strip()[-300:] or ids[:3]))
    feature = {os.path.basename(f)[:-3] for f in glob.glob(os.path.join(root, "features", "*", "test_*.py"))}
    in_features = sum(i.split(".")[0] in feature for i in ids)
    return len(ids), len(ids) - in_features, in_features


def workflow(root):
    """(coverage floor, {system: [python versions]}) as the CI file states them."""
    text = _read(root, ".github", "workflows", "tests.yml")
    floors = set(re.findall(r"--fail-under=(\d+)", text))
    rows = re.findall(r"(?m)^\s*-\s*\{os:\s*([a-z]+)-[\w.]+,\s*python:\s*\"([\d.]+)\"\}", text)
    if len(floors) != 1 or not rows:
        raise CannotCount("tests.yml: expected one --fail-under and a matrix of {os, python} rows")
    systems = {}
    for system, version in rows:
        systems.setdefault(SYSTEMS.get(system, system), []).append(version)
    return int(floors.pop()), systems


def release(root):
    """(version, date, changelog sections above it that are not released)."""
    heads = re.findall(r"(?m)^## (.+)$", _read(root, "CHANGELOG.md"))
    for n, head in enumerate(heads):
        m = re.fullmatch(r"(\d+\.\d+\.\d+) - (\d{4}-\d{2}-\d{2})", head.strip())
        if m:
            cited = re.search(r"(?m)^version:\s*(\S+)", _read(root, "CITATION.cff"))
            if not cited or cited.group(1) != m.group(1):
                raise CannotCount("CHANGELOG.md says %s, CITATION.cff says %s" % (m.group(1), cited and cited.group(1)))
            return m.group(1), m.group(2), n
    raise CannotCount("CHANGELOG.md has no heading like '## 1.2.3 - 2026-01-31'")


def other_imports(root):
    """(required, optional): sorted 'file: module' for every import that is not standard library and not a file of
    this repository. Optional means inside a `try` that catches ImportError, so the file still runs without it."""
    files = [f for pat in ("tools/*.py", "features/*/*.py", "tests/*.py", "docs/*.py", "docs/*/*.py")
             for f in glob.glob(os.path.join(root, *pat.split("/")))]
    if not files:
        raise CannotCount("no Python files found")
    own = {os.path.basename(f)[:-3] for f in files}
    found = {False: set(), True: set()}
    for path in files:
        rel = os.path.relpath(path, root).replace(os.sep, "/")
        try:
            tree = ast.parse(_read(root, rel))
        except SyntaxError as e:
            raise CannotCount("%s does not parse: %s" % (rel, e))
        guarded = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Try) and any(
                    isinstance(h.type, ast.Name) and h.type.id in ("ImportError", "ModuleNotFoundError") for h in node.handlers):
                guarded.update(id(x) for stmt in node.body for x in ast.walk(stmt))
        for node in ast.walk(tree):
            names = [a.name for a in node.names] if isinstance(node, ast.Import) else \
                    [node.module] if isinstance(node, ast.ImportFrom) and node.module and not node.level else []
            for name in names:
                top = name.split(".")[0]
                if top not in sys.stdlib_module_names and top not in own:
                    found[id(node) in guarded].add("%s: %s" % (rel, top))
    return sorted(found[False]), sorted(found[True])


def inside(root):
    def n(*pat):
        return len(glob.glob(os.path.join(root, *pat)))

    def rows(*rel):
        return sum(line.startswith("| `") for line in _read(root, *rel).splitlines())

    refusals = [line.split(" | ") for line in _read(root, "docs", "REFUSALS.md").splitlines() if line.startswith("| `")]
    counts = {"adrs": n("docs", "adr", "[0-9][0-9][0-9][0-9]-*.md"), "skills": n("skills", "*", "SKILL.md"),
            "features": sum(os.path.isdir(d) for d in glob.glob(os.path.join(root, "features", "*"))),
            "tools": n("tools", "*.py"), "incidents": rows("docs", "INCIDENTS.md"),
            "refused": sum(len(r) > 2 and r[2].strip() != "0" for r in refusals),
            "accepted": sum(len(r) > 2 and r[2].strip() == "0" for r in refusals)}
    empty = sorted(name for name, count in counts.items() if not count)
    if empty:       # a folder that is not there also gives 0: UNKNOWN is not zero
        raise CannotCount("nothing found for: %s (is a folder missing?)" % ", ".join(empty))
    return counts


def stated_coverage(root):
    """The measured coverage as the README states it. Only the coverage job in CI can say whether it is right."""
    found = re.search(r"CI measures (\d+)% line", in_readme(_read(root, "README.md")) or "")
    if not found:
        raise CannotCount("README.md states no measured coverage; give it with --coverage N")
    return int(found.group(1))


def build(root, coverage=None):
    total, in_tests, in_features = tests(root)
    floor, systems = workflow(root)
    version, date, unreleased = release(root)
    required, optional = other_imports(root)
    return {"tests": total, "tests_in_tests": in_tests, "tests_in_features": in_features, "coverage_floor": floor,
            "coverage": stated_coverage(root) if coverage is None else coverage,
            "systems": systems, "version": version, "released": date, "unreleased_sections": unreleased,
            "required_imports": required, "optional_imports": optional, "inside": inside(root)}


def render(f):
    """The block as it stands in the README, marker lines included."""
    i, required, optional = f["inside"], f["required_imports"], f["optional_imports"]
    oldest = min((v for versions in f["systems"].values() for v in versions), key=lambda v: [int(x) for x in v.split(".")])
    needs = "no dependencies" if not required else "needs packages from outside the standard library (%s)" % ", ".join(required)
    return "\n".join([
        START,
        "**Facts**, written by `python docs/facts.py` and checked by the tests: "
        "%d tests (%d in `tests/`, %d in `features/`); CI measures %d%% line and branch coverage of `tools/` on Linux and fails under %d%%; "
        "CI runs the tests on %s; last release %s on %s; changelog sections after it, not released: %d; "
        "%d architecture decision records, %d `SKILL.md` files, %d reference programs, "
        "%d command-line tools; %d faults of the code listed, each held by a test; %d refused and %d accepted cases; "
        "%s, Python %s or newer%s"
        % (f["tests"], f["tests_in_tests"], f["tests_in_features"], f["coverage"], f["coverage_floor"],
           " and ".join("%s (Python %s)" % (name, ", ".join(v)) for name, v in sorted(f["systems"].items())),
           f["version"], f["released"], f["unreleased_sections"],
           i["adrs"], i["skills"], i["features"], i["tools"], i["incidents"], i["refused"], i["accepted"], needs, oldest,
           "; used only if installed: " + ", ".join("%s in %s" % tuple(reversed(o.split(": "))) for o in optional) if optional else ""),
        END])


def in_readme(text):
    """The block that the README holds, or None if the two marker lines are not there exactly once, in order."""
    if text.count(START) != 1 or text.count(END) != 1 or text.index(START) > text.index(END):
        return None
    return text[text.index(START):text.index(END) + len(END)]


def main(argv=None):
    p = argparse.ArgumentParser(description="count the facts the README states")
    p.add_argument("--root", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
    g = p.add_mutually_exclusive_group()
    g.add_argument("--write", action="store_true", help="put the line into README.md")
    g.add_argument("--check", action="store_true", help="exit 1 if README.md holds another line")
    p.add_argument("--coverage", type=int, metavar="N", help="the measured coverage in percent, not the one the README states")
    args = p.parse_args(argv)
    root = os.path.abspath(args.root)
    try:
        if not args.root.strip() or not os.path.isdir(root):
            raise CannotCount("--root is not a folder: %r" % args.root)
        facts = build(root, args.coverage)
        block = render(facts)
        if not (args.write or args.check):
            print(block)
            return 0
        readme = _read(root, "README.md")
        old = in_readme(readme)
        if old is None:
            raise CannotCount("README.md needs these two lines, once each and in this order:\n%s\n%s" % (START, END))
    except CannotCount as e:
        print("facts: %s\nRESULT: COULD NOT COUNT" % e, file=sys.stderr)
        return 2
    if args.check:
        if old != block:
            print("README.md states other facts than the count gives. Run: python docs/facts.py --write\n"
                  "--- README.md\n%s\n--- counted\n%s\nRESULT: FAIL" % (old, block))
            return 1
        print("RESULT: PASS (the README states what was counted: %d tests)" % facts["tests"])
        return 0
    with open(os.path.join(root, "README.md"), "w", encoding="utf-8", newline="\n") as f:
        f.write(readme.replace(old, block))
    print("README.md: facts line %s" % ("unchanged" if old == block else "updated"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
