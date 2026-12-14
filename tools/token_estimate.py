#!/usr/bin/env python3
"""token_estimate: ballpark token count with NO tokenizer. Standard library only.

APPROXIMATION. Real tokenizers differ by model. English prose averages about
4 characters or 0.75 words per token; code, numbers and non-English text use
more tokens per character. We report a range, not a number.
"""
import re
import sys

WORD_RE = re.compile(r"\S+")


def estimate(text):
    """Return (low, high) token estimates. Empty text gives (0, 0)."""
    if not text.strip():
        return 0, 0
    words = len(WORD_RE.findall(text))
    by_chars = len(text) / 4.0
    by_words = words / 0.75
    low = min(by_chars, by_words)
    high = max(by_chars, by_words)
    # Non-ASCII text and code-ish punctuation usually cost more tokens: widen upward.
    nonascii = sum(1 for c in text if ord(c) > 127) / max(len(text), 1)
    punct = sum(1 for c in text if c in "{}[]()<>=;:_/\\|#$%^&*") / max(len(text), 1)
    if nonascii > 0.2 or punct > 0.08:
        high *= 1.5
    return int(round(low)), int(round(high))


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 2
    if argv[1] in ("-h", "--help"):
        print(__doc__)
        print("usage: token_estimate.py TEXT...   or   token_estimate.py -  (read stdin)")
        return 0
    text = sys.stdin.read() if argv[1] == "-" else " ".join(argv[1:])
    lo, hi = estimate(text)
    print("about %d to %d tokens (approximation, not a real tokenizer)" % (lo, hi))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
