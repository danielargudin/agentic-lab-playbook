#!/usr/bin/env python3
"""never_twice: an append-only ledger that refuses a duplicate irreversible action.

Standard library only. The ledger is a JSON-lines file; nothing is ever edited
or deleted. State is derived by folding the lines in order.

Key = (normalised account, content hash, normalised permalink).
  * Account spellings drift ("@Brand.Name", "brand_name", "Brand Name"):
    they normalise to one form.
  * Content is normalised (case, whitespace) before hashing, so a retry with a
    stray space is still the same content.
  * A permalink match alone is a duplicate (same page, whoever claims it).

Lifecycle of one action:  intent -> done | failed | unknown
  * An intent with no resolution, or an UNKNOWN outcome, BLOCKS a retry until
    someone reads the live state and calls reconcile(). A missing response is
    not a failure; retrying blind is how duplicates happen.
  * failed means "observed that it did not happen"; a retry is then allowed.
"""
import hashlib
import json
import os
import re
import sys
import time
from urllib.parse import urlsplit

DONE, FAILED, UNKNOWN, INTENT = "done", "failed", "unknown", "intent"


class DuplicateAction(Exception):
    def __init__(self, decision):
        super().__init__(decision.reason)
        self.decision = decision


def norm_account(account):
    a = account.strip().lower().lstrip("@")
    return re.sub(r"[\s._\-]+", "", a)


def norm_text(text):
    return re.sub(r"\s+", " ", text.strip().lower())


def content_hash(text):
    return hashlib.sha256(norm_text(text).encode("utf-8")).hexdigest()


def norm_permalink(url):
    if not url:
        return ""
    u = url.strip()
    if "://" not in u:
        u = "//" + u
    p = urlsplit(u)
    host = p.netloc.lower()
    if host.startswith("www."):
        host = host[4:]
    return host + p.path.rstrip("/")


class Decision:
    def __init__(self, allowed, reason, matches=()):
        self.allowed = allowed
        self.reason = reason
        self.matches = list(matches)

    def __repr__(self):
        return "Decision(allowed=%r, reason=%r)" % (self.allowed, self.reason)


class Ledger:
    def __init__(self, path, clock=time.time):
        self.path = path
        self.clock = clock

    # -- storage ---------------------------------------------------------
    def _append(self, row):
        row["ts"] = self.clock()
        line = json.dumps(row, sort_keys=True) + "\n"
        with open(self.path, "a", encoding="utf-8") as f:
            f.write(line)

    def _rows(self):
        if not os.path.exists(self.path):
            return []
        with open(self.path, encoding="utf-8") as f:
            return [json.loads(l) for l in f if l.strip()]

    def entries(self):
        """Fold the log into {id: entry} with the latest status."""
        out = {}
        for r in self._rows():
            if r["kind"] == "intent":
                out[r["id"]] = {"id": r["id"], "account": r["account"], "hash": r["hash"],
                                "permalink": r["permalink"], "status": INTENT, "note": ""}
            elif r["id"] in out:
                e = out[r["id"]]
                e["status"] = r["status"]
                e["note"] = r.get("note", "")
                if r.get("permalink"):
                    e["permalink"] = r["permalink"]
        return out

    # -- decisions -------------------------------------------------------
    def check(self, account, text, permalink=None):
        acc, h, pl = norm_account(account), content_hash(text), norm_permalink(permalink)
        same, blocking = [], []
        for e in self.entries().values():
            if e["status"] == FAILED:
                continue
            hit = (e["account"] == acc and e["hash"] == h) or (pl and e["permalink"] == pl)
            if hit:
                same.append(e)
                if e["status"] in (INTENT, UNKNOWN):
                    blocking.append(e)
        if blocking:
            return Decision(False, "RECONCILE: entry %s is %s; read the live state and "
                            "reconcile() before any retry" % (blocking[0]["id"], blocking[0]["status"]), blocking)
        if same:
            return Decision(False, "DUPLICATE: already done as %s" % same[0]["id"], same)
        return Decision(True, "clear: no prior entry for this key")

    def record_intent(self, account, text, permalink=None):
        d = self.check(account, text, permalink)
        if not d.allowed:
            raise DuplicateAction(d)
        n = len(self._rows()) + 1
        aid = "A%04d" % n
        self._append({"kind": "intent", "id": aid, "account": norm_account(account),
                      "account_raw": account, "hash": content_hash(text),
                      "permalink": norm_permalink(permalink)})
        return aid

    def resolve(self, aid, status, permalink=None, note=""):
        if status not in (DONE, FAILED, UNKNOWN):
            raise ValueError("status must be done, failed or unknown")
        if aid not in self.entries():
            raise KeyError(aid)
        self._append({"kind": "resolve", "id": aid, "status": status,
                      "permalink": norm_permalink(permalink), "note": note})

    def reconcile(self, aid, observed_live):
        """After reading the live state: observed_live True -> done, False -> failed."""
        self.resolve(aid, DONE if observed_live else FAILED,
                     note="reconciled against live state")

    def open_items(self):
        return [e for e in self.entries().values() if e["status"] in (INTENT, UNKNOWN)]


def main(argv=None):
    import argparse
    p = argparse.ArgumentParser(description="never_twice ledger check")
    p.add_argument("ledger")
    p.add_argument("account")
    p.add_argument("text")
    p.add_argument("--permalink")
    a = p.parse_args(argv)
    d = Ledger(a.ledger).check(a.account, a.text, a.permalink)
    print(("PASS " if d.allowed else "HOLD ") + d.reason)
    return 0 if d.allowed else 1


if __name__ == "__main__":
    sys.exit(main())
