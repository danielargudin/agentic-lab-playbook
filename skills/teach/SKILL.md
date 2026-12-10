---
name: teach
description: Explain a system back to the user from its files, with citations, an honest list of what could not be read, and a short check for understanding. Use when onboarding, auditing, or when the user asks how something works.
---

# teach

Teach from receipts. If the files do not say it, say so.

## Steps

1. Ask what the learner needs to do afterwards (operate it, change it, audit it). That sets the depth.
2. Read the primary files in full: agent guide, workflow definition, newest lessons, the ledger. Name the files you read.
3. Explain in this order: purpose in one sentence; the parts and who acts (agent, gate, owner); the normal path in numbered steps; where it can fail and what stops it; what only the owner can do.
4. Cite the file and line or entry for every non-obvious claim. Use dates.
5. Separate three kinds of statement: what the file says, what you inferred, what is UNKNOWN. Label each.
6. Use one real incident as a worked example so the rules have a reason.
7. Give the learner a short check: three questions answerable from your explanation, with the answers hidden until they reply.
8. Offer next reading by priority, not everything.
9. Do not execute scripts to demonstrate. Describe what they would do.

## Output

A one-page explanation with citations, a "not read / unknown" list, and three check questions.

## Example (ours)

Explaining the browser lane lock: read the lock file and the workflow definition; say that one ACTIVE holder at a time applies since 2026-11-23, why the per-domain rule was withdrawn, and what an agent writes (ACTIVE, RELEASED, PID line). Mark UNKNOWN: whether any agent currently violates it, since that needs the live lock file.
