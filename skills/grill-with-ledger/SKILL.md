---
name: grill-with-ledger
description: Interview the owner about a plan, but only on questions the decisions ledger and memory do not already answer. Use before asking any question, building a decision card, or starting a spec.
---

# grill-with-ledger

A grill that re-asks answered questions is nagging. Search first, then ask the smallest set of questions that are truly open.

## Steps

1. List the decisions the plan depends on, as short topics (price, name, cap, audience, platform, timing).
2. For each topic, search the dated decisions ledger, the pre-ask check log and the memory index. Quote the matching line with its date and scope.
3. Classify each topic:
   - ANSWERED: use it and quote it. Do not ask.
   - DECLINED or "skip for now": closed. Do not re-push; note it in the result.
   - ANSWERED BUT DIFFERENT CASE: say in one line why it does not cover this, then ask.
   - OPEN: candidate question.
4. Check the answer's scope: caps, dates and "proposal only" limits stay as written.
5. Order the open questions by what blocks the most work. Drop any you can route around.
6. For each question that remains: ONE question, at most three options, plain words, recommended option first, no internal ids. Tag the option a model of the owner would likely pick as a hint only.
7. Ask through the channel the owner actually reads. A bare screenshot or path from him is FYI, not an ask.
8. When he answers, append to the ledger at once: id, date, his words, scope, where recorded.

## Output

A table: topic | ledger line (quoted) or NONE FOUND | verdict | question text if any.

## Example (ours)

Dawn list of 35 open cards. Reading the ledger first showed a licence acceptance, an age-gate setting, a password-manager item ("declined; do not nag") and a card-photo item ("skip for now") were already closed. They were dropped, and the lead was told in a result row.
