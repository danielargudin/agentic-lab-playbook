# 0004. One browser lane holder at a time, and one writer per resource

Status: Accepted (2026-11-23; per-domain parallel lanes withdrawn the same day)

## Context

Agents drive one signed-in Chrome profile that carries the owner's real sessions. A short-lived rule let several agents hold lanes in parallel, one per domain. A tab takeover followed (an agent acted in a tab another agent was using), and the rule was withdrawn about an hour later (11:35 rule, 12:35 withdrawal). Related incidents on shared resources: two actors using the system clipboard at once pasted the wrong prompt into a lane; a proof run copied a tool into a loose folder and the tool, which finds its ledger from its own file location, appended 18 rows to the live lessons ledger while the report said "never touched".

## Decision

- A lock file lists lanes. ONE ACTIVE holder at a time: lane name, time, domains, agent and model, tab policy, hard stop. The holder writes RELEASED when finished and says what was left open on purpose. A lane with ACTIVE and no RELEASED is held; nobody else takes one.
- Explicit tab id, plus a URL or handle re-check, before every click. Work in your own tab; the owner's tabs and sessions are never touched.
- Challenge screens (CAPTCHA, checkpoint, sign-in) mean stop, log, wait for the owner.
- Agents never kill processes they did not start; each started process gets a ledger line.
- Same shape for every shared writable thing (a queue, a ledger, an account, the clipboard): one writer at a time, the holder is named, release is explicit.
- Proof and dry runs happen in a mirror tree with the same relative paths, with live-file hashes read before and after each command; output that differs from expected is a STOP.

## Consequences

- Throughput is serialised for browser work. We compensate with more lanes elsewhere (ADR 0005), more machines for separate accounts, and by doing non-browser work in parallel.
- A stale lock (holder crashed without RELEASED) blocks everyone; the hard stop time is the cue to escalate to the lead rather than to overwrite.
- The lock is a convention enforced by reading the file first; it is only as strong as agents' compliance, which is why browser briefs repeat it.
- Related: ADR 0007.
