#!/usr/bin/env python3
"""lane_lock: a file-based mutex for one shared resource (for example one browser).

The lock file is an append-only text log, readable by humans:

    2026-01-02T10:00:00Z ACTIVE agent-a posting batch 3
    2026-01-02T10:07:41Z RELEASED agent-a

The LAST line decides the state. ACTIVE older than `stale_after` seconds is
STALE: the holder probably crashed. A stale lock may be broken, which writes an
explicit RELEASED line naming who broke it, so the log still tells the story.

Acquisition is made atomic with a short-lived guard file created with O_EXCL.
Standard library only. Clock and sleep are injectable for tests.
"""
import contextlib
import datetime
import os
import sys
import time


class LockTimeout(Exception):
    pass


def _fmt(ts):
    return datetime.datetime.fromtimestamp(ts, datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _parse(s):
    return datetime.datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=datetime.timezone.utc).timestamp()


class LaneLock:
    def __init__(self, path, stale_after=900, clock=time.time, sleep=time.sleep):
        self.path = path
        self.guard = path + ".guard"
        self.stale_after = stale_after
        self.clock = clock
        self.sleep = sleep

    def state(self):
        """Return (state, owner, since_ts, purpose); state in FREE, ACTIVE, STALE."""
        if not os.path.exists(self.path):
            return ("FREE", None, None, "")
        last = None
        with open(self.path, encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    last = line.strip()
        if last is None:
            return ("FREE", None, None, "")
        parts = last.split(" ", 3)
        ts, kind = _parse(parts[0]), parts[1]
        owner = parts[2] if len(parts) > 2 else ""
        purpose = parts[3] if len(parts) > 3 else ""
        if kind == "RELEASED":
            return ("FREE", owner, ts, "")
        if self.clock() - ts > self.stale_after:
            return ("STALE", owner, ts, purpose)
        return ("ACTIVE", owner, ts, purpose)

    def _cut_off(self):
        """True when the file ends without a newline: a writer died part way through a line."""
        try:
            with open(self.path, "rb") as f:
                f.seek(-1, os.SEEK_END)
                return f.read(1) != b"\n"
        except OSError:  # no file yet, or an empty one
            return False

    def _write(self, kind, owner, purpose=""):
        start = "\n" if self._cut_off() else ""
        with open(self.path, "a", encoding="utf-8") as f:
            f.write(start + ("%s %s %s %s" % (_fmt(self.clock()), kind, owner, purpose)).rstrip() + "\n")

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
        for _ in range(200):
            try:
                fd = os.open(self.guard, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
                break
            except (FileExistsError, PermissionError):
                # PermissionError: on Windows a guard that is being deleted cannot be reopened yet.
                if self._guard_is_old():
                    self._break_old_guard()
                self.sleep(0.01)
        else:
            raise LockTimeout("guard file busy")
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

    def try_acquire(self, owner, purpose="", break_stale=True):
        with self._guarded():
            st, holder, _, _ = self.state()
            if st == "STALE" and break_stale:
                self._write("RELEASED", "%s(stale-broken-by:%s)" % (holder, owner))
                st = "FREE"
            if st != "FREE":
                return False
            self._write("ACTIVE", owner, purpose)
            return True

    def acquire(self, owner, purpose="", timeout=60, poll=1.0, break_stale=True):
        deadline = self.clock() + timeout
        while True:
            if self.try_acquire(owner, purpose, break_stale):
                return
            if self.clock() >= deadline:
                st, holder, _, p = self.state()
                raise LockTimeout("lane held by %s (%s) after %ss" % (holder, p, timeout))
            self.sleep(poll)

    def release(self, owner):
        with self._guarded():
            st, holder, _, _ = self.state()
            if st == "FREE":
                return False
            if holder != owner:
                raise PermissionError("lock held by %s, not %s" % (holder, owner))
            self._write("RELEASED", owner)
            return True

    @contextlib.contextmanager
    def hold(self, owner, purpose="", timeout=60, poll=1.0):
        self.acquire(owner, purpose, timeout, poll)
        try:
            yield self
        finally:
            with contextlib.suppress(PermissionError):
                self.release(owner)


def main(argv=None):
    import argparse
    p = argparse.ArgumentParser(description="lane lock")
    p.add_argument("lockfile")
    p.add_argument("cmd", choices=["status", "acquire", "release"])
    p.add_argument("--owner", default="me")
    p.add_argument("--purpose", default="")
    p.add_argument("--timeout", type=float, default=0)
    p.add_argument("--stale-after", type=float, default=900)
    a = p.parse_args(argv)
    lk = LaneLock(a.lockfile, a.stale_after)
    if a.cmd == "status":
        st, owner, ts, purpose = lk.state()
        print("%s %s %s" % (st, owner or "-", purpose))
        return 0
    if a.cmd == "acquire":
        try:
            lk.acquire(a.owner, a.purpose, a.timeout)
        except LockTimeout as e:
            print("BUSY: %s" % e)
            return 1
        print("ACQUIRED")
        return 0
    try:
        lk.release(a.owner)
    except PermissionError as e:
        print(e)
        return 1
    print("RELEASED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
