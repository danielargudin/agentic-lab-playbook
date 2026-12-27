# never_twice

**Problem.** Some actions cannot be taken back: a public post, a sent message, a paid request. Agents retry when a response goes missing, or two lanes do the same job, and the duplicate goes out. See ADR 0007.

**What it does.** An append-only JSON-lines ledger. Each action gets an intent entry, then a resolution (`done`, `failed`, `unknown`). The key is account + content hash + permalink:

- account spellings are normalised (`@Acme.Studio`, `acme_studio` and `Acme Studio` are one account), so key drift does not defeat the check;
- text is case- and whitespace-normalised before hashing;
- a permalink match alone counts as a duplicate;
- an unresolved intent or an `unknown` outcome blocks any retry until someone reads the live state and calls `reconcile()` (reconcile-before-retry).

**How we use it.** Every lane ticks the ledger at action time, including tools outside the agent. The check runs next to the preflight gate.

**Adopt.**
```python
from never_twice import Ledger, DuplicateAction
led = Ledger("actions.jsonl")
aid = led.record_intent("@acme", "text", permalink=None)   # raises DuplicateAction if seen
# ... do the action, then:
led.resolve(aid, "done", permalink="https://example.com/p/1")
# no answer came back?  led.resolve(aid, "unknown"), look at the live page, then:
led.reconcile(aid, observed_live=True)
```
On the command line, `python never_twice.py actions.jsonl ACCOUNT TEXT` looks up an action and writes nothing. The ledger file has to exist: before the first action, create an empty one. A mistyped path would otherwise read as "never done".

Limits: single-machine file append, no cross-host locking; pair it with `lane_lock` when several writers share a file.

**Concurrency and crashes.** Check-then-append runs under a short-lived `O_EXCL` guard file, so two processes on one machine cannot both record the same intent (tested with six real processes). An abandoned guard is removed only under `<ledger>.guard.takeover`, as in `lane_lock`; if a process dies during a takeover, remove that file by hand. A half-written last line (a crash mid-append) makes `check()` return HOLD until a person fixes the file; a corrupt line anywhere else raises. This is not a distributed lock and was not tested against power loss.

Test: `python test_never_twice.py`
