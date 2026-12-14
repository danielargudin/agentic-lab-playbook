import pathlib
import os
import sys
import tempfile
import unittest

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


if __name__ == "__main__":
    unittest.main()
