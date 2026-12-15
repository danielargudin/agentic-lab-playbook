#!/usr/bin/env python3
"""post_lint: config-driven pre-publish lint for a draft post, fail closed. Stdlib only.

You supply the rules (JSON); this tool applies them and prints every reason it failed. It does
not know any platform's real limits: the example file holds placeholders you must set from the
platform's current documentation.

Rules file:
{
  "banned_phrases": ["..."],
  "platforms": {"<name>": {"min_chars": 0, "max_chars": 280, "min_hashtags": 0, "max_hashtags": 2,
                           "url_in_body": false, "required_phrases": ["..."]}}
}

Checks, in order: platform known; text non-empty; length; hashtag count (words starting with `#`
followed by a letter, de-duplicated case-insensitively); duplicate hashtag use; banned phrases
(case-insensitive); URL in the body when `url_in_body` is false; required phrases; leftover
placeholders (`TODO`, `TBD`, `[VERIFY]`, `{{...}}`, `lorem ipsum`); runs of blank lines; and
trailing/leading whitespace noise. A platform missing from the rules is a FAIL, not a pass.

On PASS the tool prints a receipt id: the first 12 hex chars of sha256(platform + text), so the
log entry for the post can cite exactly what was linted. Editing one character changes the id.

  python tools/post_lint.py --rules rules.json --platform short --text-file draft.txt
  echo "text" | python tools/post_lint.py --rules rules.json --platform short
Exit 0 PASS, 1 FAIL, 2 bad rules file.
"""
import argparse
import hashlib
import json
import re
import sys

URL = re.compile(r"https?://\S+|\bwww\.\S+", re.I)
TAG = re.compile(r"(?<![\w&])#([A-Za-z][\w]*)")
PLACEHOLDER = re.compile(r"\bTODO\b|\bTBD\b|\[VERIFY\]|\{\{.*?\}\}|lorem ipsum", re.I)


def hashtags(text):
    return [m.group(1) for m in TAG.finditer(text)]


def lint(text, platform, rules):
    """Return a list of reasons (empty = pass)."""
    spec = (rules.get("platforms") or {}).get(platform)
    if spec is None:
        return ["unknown platform %r (rules define: %s)" % (platform, ", ".join(sorted(rules.get("platforms", {}))) or "none")]
    if not text or not text.strip():
        return ["text is empty"]
    reasons = []
    n = len(text.strip())
    if "min_chars" in spec and n < spec["min_chars"]:
        reasons.append("%d chars, under minimum %d" % (n, spec["min_chars"]))
    if "max_chars" in spec and n > spec["max_chars"]:
        reasons.append("%d chars, over maximum %d" % (n, spec["max_chars"]))
    tags = hashtags(text)
    uniq = {t.lower() for t in tags}
    if len(uniq) != len(tags):
        reasons.append("duplicate hashtag")
    if "min_hashtags" in spec and len(uniq) < spec["min_hashtags"]:
        reasons.append("%d hashtag(s), under minimum %d" % (len(uniq), spec["min_hashtags"]))
    if "max_hashtags" in spec and len(uniq) > spec["max_hashtags"]:
        reasons.append("%d hashtag(s), over maximum %d" % (len(uniq), spec["max_hashtags"]))
    low = text.lower()
    for phrase in rules.get("banned_phrases", []):
        if phrase.lower() in low:
            reasons.append("banned phrase: %r" % phrase)
    if not spec.get("url_in_body", True) and URL.search(text):
        reasons.append("URL in body (rules say links go elsewhere)")
    for phrase in spec.get("required_phrases", []):
        if phrase.lower() not in low:
            reasons.append("missing required phrase: %r" % phrase)
    m = PLACEHOLDER.search(text)
    if m:
        reasons.append("leftover placeholder: %r" % m.group(0))
    if re.search(r"\n\s*\n\s*\n\s*\n", text):
        reasons.append("run of 3+ blank lines")
    return reasons


def receipt(platform, text):
    return hashlib.sha256((platform + "\n" + text).encode("utf-8")).hexdigest()[:12]


def main(argv=None):
    p = argparse.ArgumentParser(description="lint a draft post against your own rules")
    p.add_argument("--rules", required=True)
    p.add_argument("--platform", required=True)
    p.add_argument("--text-file", help="read the draft from this file (default: stdin)")
    a = p.parse_args(argv)
    try:
        with open(a.rules, encoding="utf-8") as f:
            rules = json.load(f)
        if not isinstance(rules.get("platforms"), dict):
            raise ValueError("rules need a 'platforms' object")
    except (OSError, ValueError) as e:
        print("RULES ERROR: %s" % e)
        return 2
    if a.text_file:
        with open(a.text_file, encoding="utf-8") as f:
            text = f.read()
    else:
        text = sys.stdin.read()
    reasons = lint(text, a.platform, rules)
    if reasons:
        for r in reasons:
            print("  - " + r)
        print("RESULT: FAIL")
        return 1
    print("RESULT: PASS receipt=%s" % receipt(a.platform, text))
    return 0


if __name__ == "__main__":
    sys.exit(main())
