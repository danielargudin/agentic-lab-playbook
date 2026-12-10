---
name: to-spec
description: Turn a conversation or a rough request into a one-page spec with acceptance checks, evidence rules and stop conditions. Use before building a workflow, product, release or automation.
---

# to-spec

One page. If it cannot be checked, it is not a requirement.

## Steps

1. State the goal in one sentence and name the reader or user.
2. Pull constraints from the ledger first (caps, vetoes, names already chosen). Quote them. Do not re-ask.
3. List inputs with paths and the facts you must not invent. Anything unknown becomes an open item, not a guess.
4. Define done as observable checks, each with a command or a read-back (for example "page read back shows cover and 2+ inline images").
5. List the gates this work must pass (caption gate, release-ready gate, red seat) and who runs them.
6. List own-yes steps (money, deletion, sign-in, terms, outgoing messages) and mark them OWNER ONLY.
7. Define evidence: what path or hash proves each step; what counts as UNKNOWN.
8. Define stop conditions: when to HOLD instead of proceeding (gate FAIL, identity mismatch, challenge screen).
9. Split into slices if bigger than one session (see split-a-monster-task).
10. Add a verification plan and a retro slot.

## Output

`SPEC.md` with: Goal | Reader | Constraints (quoted) | Inputs | Done checks | Gates | OWNER ONLY | Evidence | Stop conditions | Slices.

## Example (ours)

Digital planner listing: constraints quoted from the ledger (family name, lead edition, price proposal marked "proposal only", draft stays at $0.00 until the owner says go live). Done checks: ZIP attached, customer-path download test, delivery email read by the owner. OWNER ONLY: go-live, price, annotation-app check.
