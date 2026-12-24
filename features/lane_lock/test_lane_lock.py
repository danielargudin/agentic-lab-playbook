import contextlib
import pathlib
import os
import sys
import tempfile
import time
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lane_lock as ll  # noqa: E402


class Clock:
    def __init__(self, t=1_800_000_000.0):
        self.t = t

    def __call__(self):
        return self.t

    def sleep(self, s):
        self.t += s


class LaneLockTests(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.clock = Clock()
        self.path = os.path.join(d.name, "lane.lock")
        self.lk = ll.LaneLock(self.path, stale_after=600, clock=self.clock, sleep=self.clock.sleep)

    def test_cut_off_line_does_not_swallow_the_next_one(self):
        """A writer that died mid-line must not glue the next RELEASED line onto its own."""
        with open(self.path, "w", encoding="utf-8") as f:
            f.write("2026-01-01T00:00:00Z ACTIVE bo")  # no newline
        self.assertTrue(self.lk.release("bo"))
        self.assertEqual(self.lk.state()[0], "FREE")

    def test_free_then_active_then_released(self):
        self.assertEqual(self.lk.state()[0], "FREE")
        self.assertTrue(self.lk.try_acquire("a", "batch"))
        self.assertEqual(self.lk.state()[:2], ("ACTIVE", "a"))
        self.assertTrue(self.lk.release("a"))
        self.assertEqual(self.lk.state()[0], "FREE")
        lines = pathlib.Path(self.path).read_text(encoding="utf-8").splitlines()
        self.assertIn("ACTIVE a batch", lines[0])
        self.assertIn("RELEASED a", lines[1])

    def test_second_owner_is_refused(self):
        self.lk.try_acquire("a")
        self.assertFalse(self.lk.try_acquire("b"))

    def test_wrong_owner_cannot_release(self):
        self.lk.try_acquire("a")
        with self.assertRaises(PermissionError):
            self.lk.release("b")

    def test_wait_times_out(self):
        self.lk.try_acquire("a")
        with self.assertRaises(ll.LockTimeout):
            self.lk.acquire("b", timeout=5, poll=1)
        self.assertEqual(self.lk.state()[1], "a")

    def test_stale_lock_detected_and_broken(self):
        self.lk.try_acquire("a", "crashed job")
        self.clock.t += 601
        self.assertEqual(self.lk.state()[0], "STALE")
        self.assertTrue(self.lk.try_acquire("b"))
        self.assertEqual(self.lk.state()[:2], ("ACTIVE", "b"))
        self.assertIn("stale-broken-by:b", pathlib.Path(self.path).read_text(encoding="utf-8"))

    def test_stale_not_broken_when_disabled(self):
        self.lk.try_acquire("a")
        self.clock.t += 601
        self.assertFalse(self.lk.try_acquire("b", break_stale=False))

    def test_context_manager_releases_on_error(self):
        with self.assertRaises(RuntimeError):
            with self.lk.hold("a", "work"):
                self.assertEqual(self.lk.state()[0], "ACTIVE")
                raise RuntimeError("boom")
        self.assertEqual(self.lk.state()[0], "FREE")

    def test_waiter_gets_lock_after_release(self):
        self.lk.try_acquire("a")
        released = []

        def sleeper(s):
            self.clock.sleep(s)
            if not released:
                self.lk.release("a")
                released.append(1)

        lk2 = ll.LaneLock(self.path, 600, self.clock, sleeper)
        lk2.acquire("b", timeout=30, poll=1)
        self.assertEqual(lk2.state()[1], "b")

    def test_no_guard_file_left_behind(self):
        self.lk.try_acquire("a")
        self.assertFalse(os.path.exists(self.path + ".guard"))


RACE_CHILD = r"""
import os, sys, time
sys.path.insert(0, sys.argv[1])
import lane_lock as ll
start = float(sys.argv[3])
while time.time() < start:
    pass
ok = ll.LaneLock(sys.argv[2], stale_after=600).try_acquire("proc-" + sys.argv[4], "race")
print("WON" if ok else "BUSY")
"""


class ConcurrencyTests(unittest.TestCase):
    """Real processes on one machine; this is a file mutex, not a distributed lock."""

    def test_parallel_processes_exactly_one_wins(self):
        import subprocess
        import time
        here = os.path.dirname(os.path.abspath(__file__))
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "lane.lock")
            start = time.time() + 2.0
            procs = [subprocess.Popen([sys.executable, "-c", RACE_CHILD, here, path, repr(start), str(i)],
                                      stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
                     for i in range(6)]
            outs = []
            for p in procs:
                out, err = p.communicate(timeout=60)
                self.assertEqual(p.returncode, 0, err)
                outs.append(out.strip())
            self.assertEqual(outs.count("WON"), 1, outs)
            lines = [l for l in pathlib.Path(path).read_text(encoding="utf-8").splitlines() if l.strip()]
            self.assertEqual([l.split(" ")[1] for l in lines], ["ACTIVE"])
            self.assertFalse(os.path.exists(path + ".guard"))

    def test_holder_that_never_releases_goes_stale_and_is_broken(self):
        clock = Clock()
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "lane.lock")
            lk = ll.LaneLock(path, stale_after=600, clock=clock, sleep=clock.sleep)
            lk.try_acquire("crashed-agent", "long job")  # then the process dies: no release
            clock.t += 601
            self.assertEqual(lk.state()[0], "STALE")
            self.assertTrue(lk.try_acquire("next-agent"))
            text = pathlib.Path(path).read_text(encoding="utf-8")
            self.assertIn("stale-broken-by:next-agent", text)

class StaleGuardRaceTests(unittest.TestCase):
    """B sees a stale guard; A replaces it before B removes it. B must leave A's guard alone."""

    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.obj = ll.LaneLock(os.path.join(d.name, "lane.lock"), sleep=lambda s: None)
        self.guard = self.obj.guard

    def put_guard(self, age):
        with open(self.guard, "w", encoding="ascii") as f:
            f.write("contender-a")
        then = time.time() - age
        os.utime(self.guard, (then, then))

    def test_fresh_guard_survives_a_contender_that_saw_the_old_one(self):
        self.put_guard(3600)
        real, seen = os.path.getmtime, []

        def getmtime(path):
            value = real(path)
            if path == self.guard and not seen:
                seen.append(1)
                self.put_guard(0)  # A takes over between B's look and B's remove
            return value

        entered = False
        with mock.patch("os.path.getmtime", getmtime):
            try:
                with self.obj._guarded():
                    entered = True
            except (ll.LockTimeout):
                pass
        self.assertTrue(seen)
        self.assertFalse(entered, "B entered although A holds a fresh guard")
        self.assertTrue(os.path.exists(self.guard))

    def test_release_leaves_another_holders_guard(self):
        with self.obj._guarded():
            with contextlib.suppress(OSError):  # Windows refuses to remove an open file
                os.remove(self.guard)
            self.put_guard(0)
        self.assertTrue(os.path.exists(self.guard))

    def test_abandoned_guard_is_still_broken(self):
        self.put_guard(3600)
        with self.obj._guarded():
            pass
        self.assertFalse(os.path.exists(self.guard))
        self.assertFalse(os.path.exists(self.guard + ".takeover"))


if __name__ == "__main__":
    unittest.main()
