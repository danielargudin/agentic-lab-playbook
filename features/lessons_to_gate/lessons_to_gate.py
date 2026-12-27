#!/usr/bin/env python3
"""lessons_to_gate: a written lesson becomes an executable lint.

Skeleton, with one worked rule. A lesson is prose that someone wrote after a
failure. It only counts once a check exists that would have caught it
(ADR 0002). This module shows the shape:

  Lesson(id, text, rule)  ->  rule(draft_text) returns a list of Finding

and a coverage report that lists lessons which are still PROSE-ONLY.

Worked example: L-001 "a comment must be one line". On some platforms a newline
typed into a comment box submits it, so a two-line comment posts as two partial
comments. Our draft format puts comments in blocks separated by a line of `---`;
every block must be a single non-empty line.

To add a rule: write a function(text) -> [Finding], register it with `lesson()`,
and add a test that fails on the bad input first. Standard library only.
"""
import pathlib
import re
import sys


class Finding:
    def __init__(self, lesson_id, line, message):
        self.lesson_id, self.line, self.message = lesson_id, line, message

    def __repr__(self):
        return "%s line %d: %s" % (self.lesson_id, self.line, self.message)


class Lesson:
    def __init__(self, lesson_id, text, rule=None):
        self.id, self.text, self.rule = lesson_id, text, rule


REGISTRY = {}


def lesson(lesson_id, text):
    """Decorator: register an executable rule for a lesson."""
    def deco(fn):
        REGISTRY[lesson_id] = Lesson(lesson_id, text, fn)
        return fn
    return deco


def split_blocks(text):
    """Yield (first_line_no, [non-empty lines]) for each block between `---` lines."""
    block, start = [], 1
    for no, line in enumerate(text.splitlines(), 1):
        if re.fullmatch(r"\s*---+\s*", line):
            yield start, block
            block, start = [], no + 1
        elif line.strip():
            if not block:
                start = no
            block.append(line)
    yield start, block


@lesson("L-001", "A comment must be one line: a newline in the comment box submits it.")
def comment_must_be_one_line(text):
    out = []
    for start, lines in split_blocks(text):
        if len(lines) > 1:
            out.append(Finding("L-001", start, "comment spans %d lines; split into separate one-line comments" % len(lines)))
    return out


def run_lints(text, only=None):
    findings = []
    for lid, les in sorted(REGISTRY.items()):
        if only and lid not in only:
            continue
        findings.extend(les.rule(text))
    return findings


def parse_lessons(markdown):
    """Lessons file format: lines like `- L-002: some prose`. Returns [(id, text)]."""
    return [(m.group(1), m.group(2).strip())
            for m in re.finditer(r"^- (L-\d+):\s*(.+)$", markdown, re.M)]


def coverage(markdown):
    """Return (gated, prose_only) lists of lesson ids from a lessons file."""
    ids = [i for i, _ in parse_lessons(markdown)]
    return [i for i in ids if i in REGISTRY], [i for i in ids if i not in REGISTRY]


def main(argv=None):
    import argparse
    p = argparse.ArgumentParser(description="lint a draft file against registered lessons")
    p.add_argument("draft")
    p.add_argument("--lessons", help="lessons markdown, to report prose-only lessons")
    a = p.parse_args(argv)
    try:
        data = pathlib.Path(a.draft).read_bytes()
        if b"\x00" in data:  # UTF-16/32 without a byte order mark: no rule would match
            raise ValueError("NUL bytes; save it as UTF-8")
        draft = data.decode("utf-8-sig")
        if not draft.strip():
            raise ValueError("the draft is empty")
    except (OSError, ValueError) as e:
        print("INPUT ERROR (nothing passed): %s: %s" % (a.draft, e))
        return 2
    findings = run_lints(draft)
    for f in findings:
        print("FAIL", f)
    if a.lessons:
        _, prose = coverage(pathlib.Path(a.lessons).read_text(encoding="utf-8"))
        for i in prose:
            print("PROSE-ONLY (no gate yet):", i)
    print("RESULT: " + ("FAIL" if findings else "PASS"))
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
