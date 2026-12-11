#!/usr/bin/env python3
"""decisions_ledger: grep before you ask.

Append answered decisions (id, question, answer verbatim, date) to a JSON-lines
file, then check a new question against it before bothering the owner.
Matching is deliberately simple and explainable: lowercase, drop stopwords,
crude plural stripping, then overlap of keyword sets. Standard library only.

The answer is stored verbatim and never paraphrased: the owner's words are the
authority, not a summary of them.
"""
import json
import os
import re
import sys
import datetime

STOP = set("""a an and are as at be but by can do does for from has have how i if in is it
its me my of on or our should so that the their them then there these this to us was we
what when where which who whom why will with would you your shall may might could""".split())


def keywords(text):
    out = set()
    for w in re.findall(r"[a-z0-9]+", text.lower()):
        if w in STOP or len(w) < 2:
            continue
        if len(w) > 3 and w.endswith("s") and not w.endswith("ss"):
            w = w[:-1]
        out.add(w)
    return out


def score(q_words, row_words):
    """Overlap coefficient: shared / size of the smaller set."""
    if not q_words or not row_words:
        return 0.0
    return len(q_words & row_words) / min(len(q_words), len(row_words))


class DecisionsLedger:
    def __init__(self, path):
        self.path = path

    def rows(self):
        if not os.path.exists(self.path):
            return []
        with open(self.path, encoding="utf-8") as f:
            return [json.loads(l) for l in f if l.strip()]

    def add(self, question, answer, date=None):
        if not question.strip() or not answer.strip():
            raise ValueError("question and answer are both required")
        rows = self.rows()
        row = {"id": "D%03d" % (len(rows) + 1), "question": question,
               "answer": answer, "date": date or datetime.date.today().isoformat()}
        with open(self.path, "a", encoding="utf-8") as f:
            f.write(json.dumps(row) + "\n")
        return row["id"]

    def check(self, question, threshold=0.6, limit=3):
        """Return [(score, row)] of prior decisions that probably answer `question`."""
        q = keywords(question)
        hits = []
        for r in self.rows():
            s = score(q, keywords(r["question"]))
            if s >= threshold:
                hits.append((round(s, 2), r))
        hits.sort(key=lambda t: (-t[0], t[1]["id"]))
        return hits[:limit]


def main(argv=None):
    import argparse
    p = argparse.ArgumentParser(description="decisions ledger")
    p.add_argument("ledger")
    sub = p.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("add")
    a.add_argument("question")
    a.add_argument("answer")
    a.add_argument("--date")
    c = sub.add_parser("check")
    c.add_argument("question")
    c.add_argument("--threshold", type=float, default=0.6)
    args = p.parse_args(argv)
    led = DecisionsLedger(args.ledger)
    if args.cmd == "add":
        print(led.add(args.question, args.answer, args.date))
        return 0
    hits = led.check(args.question, args.threshold)
    if not hits:
        print("NO MATCH: ask the owner")
        return 1
    for s, r in hits:
        print("%s (%.2f) %s | answer: %s" % (r["id"], s, r["date"], r["answer"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
