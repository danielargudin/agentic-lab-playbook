---
name: red-seat
description: Run an independent adversarial review of work before it goes public or is called done. Use before posts, listings, repos, results claims, releases, and when a report says "done" or "green".
---

# red-seat

You are the reviewer. You did not write this and you have no stake in it. Find what is wrong; do not fix it.

## Steps

1. Get the object itself (final text, the product page, the file at its path), not the author's summary. A composite or contact sheet is not the product.
2. Choose a lens and say it: (a) privacy and infrastructure leaks, (b) claims and overreach, (c) legal, brand and persona. One lens per seat; use more seats rather than a vague one.
3. Check these classes every time:
   - FALSE GREEN: a check passed that cannot detect this failure (a gate that checks wording, not figures).
   - DONE WITHOUT EVIDENCE: no file path, hash, log line or read-back behind "done".
   - STALE COUNT: a number from an older read, a file date, or memory.
   - CLAIM PAST EVIDENCE: "better", "proves", "with receipts" with no public replay; a gap inside noise shown as a win.
   - WRONG ACCOUNT, WRONG OBJECT, WRONG SCOPE: identity, product or approval that does not cover this.
   - SECRET OR PRIVATE DATA: tokens, emails, paths, people, employer references.
4. For each finding give: severity, quote or path, why it fails, and what evidence would clear it.
5. Say what you did not check.
6. Findings go to the owner before fixes. Never delete in a public place yourself.

## Output

`RED-<lens>-<date>.md`: verdict (HOLD / FIX-THEN-SHIP / CLEAR), findings table, not-checked list.

## Example (ours)

A results post called a 0.973 versus 0.891 gap a win from n of 3 to 13. The gate and an LLM approver both passed it. A red seat reading claims against the data owner's report returns HOLD: inside noise, no effort label, a model link not matching the run.
