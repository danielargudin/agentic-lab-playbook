# Example 2: several agents, one ledger

Synthetic data in `docs/examples/data/ex2/`. Commands run by `tests/test_examples.py`.

**Scenario.** Four tasks in `ledger.jsonl`. Two agents each finish some and write closure lines to their own file. Nobody edits the ledger by hand; one person (or one designated agent) runs the merge.

```
ledger.jsonl            T-01 open, T-02 in_progress, T-03 done, T-04 open
closures-agent-a.jsonl  T-01 done; T-02 done with flags "two prices could not be re-read"
closures-agent-b.jsonl  T-03 -> open (no reopen flag); T-09 done (id typo); T-04 blocked
```

## Step 1: look before you write

```bash
cd docs/examples/data/ex2   # work on a copy in real use
python ../../../../tools/closure_merge.py ledger.jsonl closures-agent-a.jsonl closures-agent-b.jsonl --dry-run
```
```
applied  3 ['T-01', 'T-02', 'T-04']
skipped  0
unknown  1 ['T-09']
rejected 1 [('T-03', 'would reopen done row without reopen=true')]
RESULT: FAIL (dry run, nothing written)
```

(Run it on a copy: the next step writes.) The merge tells you what it would do and exits 1 because two closures need a human: `T-09` names a task that does not exist (it is **not** invented), and `T-03` would silently undo finished work.

## Step 2: merge

Without `--dry-run` the tool copies the ledger to `ledger.jsonl.bak-1`, applies the closures in timestamp order, and writes atomically. Resulting statuses:

| Task | Result | Why |
|---|---|---|
| T-01 | done | plain closure |
| T-02 | **review** | a `done` closure with non-empty `flags` becomes `review`: someone should look |
| T-03 | done (unchanged) | reopening a finished row needs `"reopen": true` |
| T-04 | blocked | applied |

## Step 3: run it again

Nothing changes and no second backup is made: each applied closure's content hash is recorded on its row, so the merge is idempotent.

## Why this shape

Agents that all rewrite one file lose each other's edits. Agents that append to their own file cannot. One writer applying the appended lines gives you history (`.bak-n`), a place to enforce rules (no silent reopen, no invented rows) and a way to see disagreement (`unknown`, `rejected`). It is the single-writer rule from [ADR 0004](../adr/0004-one-chrome-lane-lock-and-single-writer.md) applied to a task list.

## Limits

- Two people running the merge at the same instant can still race; there is no lock. Pair it with [`features/lane_lock`](../../features/lane_lock/) if that can happen.
- `ts` is compared as text. Use one sortable format (ISO 8601 UTC).
- Closure files are trusted input. A hostile agent can write any status it likes within the rules above.
