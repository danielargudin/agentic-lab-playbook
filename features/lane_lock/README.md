# lane_lock

**Problem.** One browser, one signed-in profile, one output folder: two agents using it at once corrupt each other's work (wrong account, half-typed text). See ADR 0004.

**What it does.** A human-readable lock log with `ACTIVE` and `RELEASED` lines; the last line decides. An `ACTIVE` line older than `stale_after` seconds is `STALE` (the holder probably crashed) and can be broken, which writes an explicit RELEASED line naming who broke it. `acquire()` waits with a timeout; a context manager releases on error. A short-lived `O_EXCL` guard file makes check-then-write atomic on one machine. A guard older than 30 s is treated as abandoned; only the holder of `<guard>.takeover` may remove it, after looking at its age again, and a holder removes only a guard that carries its own token. A process that dies during a takeover leaves the `.takeover` file, and others then time out until a person removes it.

**How we use it.** The browser lane is a single lock; whoever holds it is the only writer. Everyone else queues work rather than waiting silently.

**Adopt.**
```python
from lane_lock import LaneLock
lock = LaneLock("browser.lock", stale_after=900)
with lock.hold("agent-a", "post batch 3", timeout=120):
    ...  # use the shared resource
```
Pick `stale_after` longer than your longest legitimate job. Limits: a local file lock, not a distributed lock; network filesystems may break `O_EXCL` guarantees.

Test: `python test_lane_lock.py`
