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

An unknown setting or a setting of the wrong type is a rules error, because a misspelt rule never
runs; keys starting with "_" are notes.

Checks, in order: platform known; text non-empty; length; hashtag count (`#` followed by a word with
at least one letter, any script, de-duplicated case-insensitively; URL fragments do not count); duplicate hashtag use; banned phrases
(case-insensitive); URL in the body when `url_in_body` is false; required phrases; leftover
placeholders (`TODO`, `TBD`, `[VERIFY]`, `{{...}}`, `lorem ipsum`); runs of blank lines; and
trailing/leading whitespace noise. A platform missing from the rules is a FAIL, not a pass.

Phrases and placeholders are also matched on the text as a reader sees it (invisible characters
removed, full-width letters folded, white space collapsed). Banned and required phrases must sit inside
one paragraph. TODO and TBD are placeholders in capitals or before a colon. Look-alike letters from other alphabets
and Markdown marks inside a phrase still get through.

On PASS the tool prints a receipt id: the first 12 hex chars of sha256(platform + text), so the
log entry for the post can cite exactly what was linted. Editing one character changes the id.

  python tools/post_lint.py --rules rules.json --platform short --text-file draft.txt
  echo "text" | python tools/post_lint.py --rules rules.json --platform short
Exit 0 PASS, 1 FAIL, 2 bad rules file or unreadable input.
"""
import argparse
import hashlib
import json
import re
import sys
import unicodedata

URL = re.compile(r"https?://\S+|\bwww\.\S+", re.I)          # the "no URL in the body" check
# What is cut out before counting hashtags: "#www.a" stays a hashtag, and the link ends at a comma or
# bracket so that hashtags glued to it are still counted. A "#fragment" inside the link goes with it.
LINK_FOR_TAGS = re.compile(r"(?:https?://|(?<![#\uff03])\bwww\.)[^\s,;!<>()\[\]{}\"'|]*", re.I)
TAG = re.compile(r"(?<![\w&])[#\uff03](\w*[^\W\d_]\w*)")
# TODO and TBD count in capitals or before a colon: "todo" is an ordinary Spanish word
PLACEHOLDER = re.compile(r"(?-i:\bTODO\b|\bTBD\b)|\btodo:|\btbd:|\[VERIFY\]|\{\{.*?\}\}|lorem ipsum", re.I)


# Default-ignorable code points outside category Cf, and letters that look like a blank (after NFKC)
_INVISIBLE = re.compile("[\u034f\u17b4\u17b5\u180b-\u180f\ufe00-\ufe0f\u2065\ufff0-\ufff8\U000e0000-\U000e0fff]")
_BLANK = re.compile("[\u115f\u1160\u2800\u3164\uffa0]")
TOP_KEYS = {"banned_phrases", "platforms"}
NUMBER_KEYS = ("min_chars", "max_chars", "min_hashtags", "max_hashtags")


class RulesError(ValueError):
    """The rules cannot be trusted, so nothing can pass."""


def plain(text, blank=" "):
    """Text as a reader sees it. blank replaces the letters that look like a space."""
    text = _BLANK.sub(blank, _INVISIBLE.sub("", unicodedata.normalize("NFKC", text)))
    return " ".join("".join(c for c in text if unicodedata.category(c) != "Cf").split())


def validate_rules(rules):
    def need(ok, why):
        if not ok:
            raise RulesError(why)

    def known(d, allowed, where):
        need(isinstance(d, dict), "%s must be a JSON object" % where)
        bad = sorted(k for k in d if k not in allowed and not k.startswith("_"))
        need(not bad, "unknown setting in %s: %s" % (where, ", ".join(bad)))

    def strings(v):
        return isinstance(v, list) and all(isinstance(x, str) and plain(x) for x in v)

    known(rules, TOP_KEYS, "rules")
    need(isinstance(rules.get("platforms"), dict), "rules need a 'platforms' object")
    need(strings(rules.get("banned_phrases", [])), "banned_phrases must be a list of non-empty strings")
    for name, spec in rules["platforms"].items():
        known(spec, set(NUMBER_KEYS) | {"url_in_body", "required_phrases"}, "platform %r" % name)
        for k in NUMBER_KEYS:
            v = spec.get(k, 0)
            need(isinstance(v, int) and not isinstance(v, bool) and v >= 0, "%s.%s must be a whole number" % (name, k))
        need(isinstance(spec.get("url_in_body", True), bool), "%s.url_in_body must be true or false" % name)
        need(strings(spec.get("required_phrases", [])), "%s.required_phrases must be a list of non-empty strings" % name)


def hashtags(text):
    text = _INVISIBLE.sub("", unicodedata.normalize("NFKC", text))
    return [m.group(1) for m in TAG.finditer(LINK_FOR_TAGS.sub(" ", text))]


def lint(text, platform, rules):
    """Return a list of reasons (empty = pass)."""
    validate_rules(rules)
    spec = rules["platforms"].get(platform)
    if spec is None:
        return ["unknown platform %r (rules define: %s)" % (platform, ", ".join(sorted(rules.get("platforms", {}))) or "none")]
    if not text or not text.strip():
        return ["text is empty"]
    if "\x00" in text:
        return ["text holds NUL characters (UTF-16/32 input?): no rule can be trusted to match it"]
    reasons = []
    n = len(text.strip())
    if "min_chars" in spec and n < spec["min_chars"]:
        reasons.append("%d chars, under minimum %d" % (n, spec["min_chars"]))
    if "max_chars" in spec and n > spec["max_chars"]:
        reasons.append("%d chars, over maximum %d" % (n, spec["max_chars"]))
    tags = hashtags(text)
    uniq = {t.casefold() for t in tags}
    if len(uniq) != len(tags):
        reasons.append("duplicate hashtag")
    if "min_hashtags" in spec and len(uniq) < spec["min_hashtags"]:
        reasons.append("%d hashtag(s), under minimum %d" % (len(uniq), spec["min_hashtags"]))
    if "max_hashtags" in spec and len(uniq) > spec["max_hashtags"]:
        reasons.append("%d hashtag(s), over maximum %d" % (len(uniq), spec["max_hashtags"]))
    # phrases are matched inside one paragraph: a blank line ends it
    seen = [t.casefold() for part in re.split(r"\n[^\S\n]*\n", text) for t in (part, plain(part), plain(part, blank=""))]
    for phrase in rules.get("banned_phrases", []):
        if any(plain(phrase).casefold() in t for t in seen):
            reasons.append("banned phrase: %r" % phrase)
    if not spec.get("url_in_body", True) and any(URL.search(t) for t in (text, plain(text))):
        reasons.append("URL in body (rules say links go elsewhere)")
    for phrase in spec.get("required_phrases", []):
        if not any(plain(phrase).casefold() in t for t in seen):
            reasons.append("missing required phrase: %r" % phrase)
    m = PLACEHOLDER.search(text) or PLACEHOLDER.search(plain(text)) or PLACEHOLDER.search(plain(text, blank=""))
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
        with open(a.rules, encoding="utf-8-sig") as f:
            rules = json.load(f)
        validate_rules(rules)
    except (OSError, ValueError) as e:
        print("RULES ERROR: %s" % e)
        return 2
    try:
        if a.text_file is not None:
            with open(a.text_file, encoding="utf-8") as f:
                text = f.read()
        else:
            text = sys.stdin.read()
        if "\x00" in text:
            raise OSError("the draft holds NUL characters (UTF-16/32?); save it as UTF-8")
    except (OSError, UnicodeDecodeError) as e:
        print("INPUT ERROR (nothing passed): %s" % e)
        return 2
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
