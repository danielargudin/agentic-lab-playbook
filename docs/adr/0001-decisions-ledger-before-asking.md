# 0001. Read the decisions ledger before asking the owner

Status: Accepted (rule from 2026-11-23, extended 2026-12-09)

## Context

The owner answers questions in many places: chat, decision cards, review pages, other agents' sessions. Agents kept re-asking things he had already answered, because the search they ran (a decision log plus a memory index) did not include the file where his newest answers lived. On 2026-12-09 a morning "buffet" of open cards listed 35 rows that his central ledger had already answered or declined, including a licence acceptance, an age-gate setting, a password-manager question marked "declined; do not nag" and a card-photo item marked "skip for now". Asking twice costs his attention, which is the scarcest resource in the studio, and a repeated ask he already declined reads as nagging.

## Decision

- One dated, append-only decisions ledger records the owner's typed answers: id, date, answer, scope or limits, where it is recorded.
- Every session greps that ledger (card id or topic) before asking anything, and also runs the pre-ask check over the older decision log and memory index.
- A ledger line such as "declined; do not nag" or "skip for now" closes the ask. It is not re-pushed in a waiting list. Quote the ledger line as the source.
- A match is not proof of coverage: if it concerns a different case, say so in one line and ask. Never stretch an answer past its stated cap, date or scope.
- New answers are appended the moment he gives them, with exact scope ("look only", "plan only, no cap set", "proposal only").
- When asking is unavoidable: one question, at most three options, recommended first, via the channel he actually sees.

## Consequences

- Fewer, better questions. The ledger doubles as the single place to check what is authorised.
- The ledger becomes load-bearing: a missing entry causes a re-ask, a wrong entry causes a wrong action. Entries copy his words, not our paraphrase.
- Keyword search can miss synonyms; that is why rule 4 (different case, say so) exists. The code fix for the 2026-12-09 miss was tracked as a task row, not left as a note.
- Related: ADR 0002 (the miss became a rule plus a check), ADR 0010.
