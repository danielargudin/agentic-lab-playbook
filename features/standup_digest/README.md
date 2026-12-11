# standup_digest

**Problem.** A daily standup that is written by hand drifts from reality, and a status nobody has touched for two days still looks "in progress".

**What it does.** Reads a folder of JSON status rows (`id`, `lane`, `title`, `state`, `updated_at`, `note`, `ask`) and renders one markdown digest: LANDED (inside the window), NEEDS THE OWNER, STUCK, STALE, IN PROGRESS. A row not updated for N hours is STALE; a row with a missing or unparseable timestamp is also STALE, because unknown age is not fresh. Unreadable files are listed, not skipped silently.

**How we use it.** Each lane writes its own status row; the digest is generated, never composed from memory. The owner reads one page: what landed, what is stuck, what needs a yes.

**Adopt.**
```
python standup_digest.py ./status-rows --stale-hours 24
```
Row example: `{"id": "T-1", "lane": "video", "title": "Render batch", "state": "needs_owner", "updated_at": "2026-01-02T09:30:00Z", "ask": "Approve spend?"}`

Test: `python test_standup_digest.py`
