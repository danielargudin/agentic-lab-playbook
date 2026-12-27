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

Concurrency and crashes (one machine, one filesystem; not a distributed lock):
  * check-then-append runs under a short-lived O_EXCL guard file (`<ledger>.guard`),
    so two processes cannot both record the same intent.
  * A crash in the middle of a write leaves a partial last line. That is treated as
    an unknown outcome: check() returns HOLD until a person inspects the file and
    deletes or completes the partial line. An unparseable line anywhere else raises
    ValueError. Neither case is ever read as "no prior entry".
"""
import contextlib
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
    def __init__(self, path, clock=time.time, sleep=time.sleep):
        self.path = path
        self.guard = path + ".guard"
        self.clock = clock
        self.sleep = sleep

    def _guard_is_old(self):
        try:
            return time.time() - os.path.getmtime(self.guard) > 30  # real clock: mtime is real
        except OSError:  # the holder removed it between our open and our stat
            return False

    def _break_old_guard(self):
        """Remove an abandoned guard. Only the holder of `<guard>.takeover` may do it, and it looks
        at the age again first, so a contender that saw the old guard cannot remove a new one. A
        process that dies in here leaves the takeover file, and waiters then time out until a
        person removes it."""
        takeover = self.guard + ".takeover"
        try:
            os.close(os.open(takeover, os.O_CREAT | os.O_EXCL | os.O_WRONLY))
        except OSError:  # another contender is at it
            return
        try:
            if self._guard_is_old():
                with contextlib.suppress(OSError):
                    os.remove(self.guard)
        finally:
            with contextlib.suppress(OSError):
                os.remove(takeover)

    @contextlib.contextmanager
    def _guarded(self):
        for _ in range(500):
            try:
                fd = os.open(self.guard, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
                break
            except (FileExistsError, PermissionError):
                # PermissionError: on Windows a guard that is being deleted cannot be reopened yet.
                if self._guard_is_old():
                    self._break_old_guard()
                self.sleep(0.01)
        else:
            raise TimeoutError("guard file busy: %s" % self.guard)
        token = ("%d-%s" % (os.getpid(), os.urandom(8).hex())).encode("ascii")
        os.write(fd, token)
        try:
            yield
        finally:
            os.close(fd)
            with contextlib.suppress(OSError):
                with open(self.guard, "rb") as f:
                    mine = f.read() == token
                if mine:  # never remove a guard that someone else created after ours was broken
                    os.remove(self.guard)

    # -- storage ---------------------------------------------------------
    def _append(self, row):
        row["ts"] = self.clock()
        line = json.dumps(row, sort_keys=True) + "\n"
        with open(self.path, "a", encoding="utf-8") as f:
            f.write(line)

    def _read(self):
        """Return (rows, torn). torn is True when the last line is a partial write."""
        if not os.path.exists(self.path):
            return [], False
        with open(self.path, encoding="utf-8") as f:
            lines = f.read().split("\n")
        rows, torn = [], False
        last = max((i for i, l in enumerate(lines) if l.strip()), default=-1)
        for i, line in enumerate(lines):
            if not line.strip():
                continue
            try:
                rows.append(json.loads(line))
            except ValueError:
                if i == last and i == len(lines) - 1:  # no trailing newline: a crash mid-append
                    torn = True
                else:
                    raise ValueError("%s line %d is not valid JSON; refusing to guess" % (self.path, i + 1))
        return rows, torn

    def _rows(self):
        return self._read()[0]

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
        if self._read()[1]:
            return Decision(False, "RECONCILE: the ledger ends with a partial line (a crash mid-write?); "
                            "inspect %s and fix it by hand before any action" % self.path)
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
        with self._guarded():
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
        with self._guarded():
            if self._read()[1]:
                raise ValueError("ledger ends with a partial line; inspect %s first" % self.path)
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
    why = ("no ledger at %s; before the first action, create an empty file there" % a.ledger if not os.path.isfile(a.ledger)
           else "the account is empty" if not norm_account(a.account) else "the text is empty" if not a.text.strip() else "")
    if why:
        print("INPUT ERROR (nothing checked): " + why)
        return 2
    d = Ledger(a.ledger).check(a.account, a.text, a.permalink)
    print(("PASS " if d.allowed else "HOLD ") + d.reason)
    return 0 if d.allowed else 1


if __name__ == "__main__":
    sys.exit(main())
