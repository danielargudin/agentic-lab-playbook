---
name: unslop-the-claims
description: Strip invented numbers, vague adjectives and unsupported claims from a draft, and mark what cannot be traced as [VERIFY]. Use before publishing copy, articles, reports or posts.
---

# unslop-the-claims

Edit for truth first, then voice. Every number, name and superlative must trace to a file or become `[VERIFY]` or disappear.

## Steps

1. Extract every factual unit: numbers, dates, prices, names, quotes, comparisons ("faster", "first", "best"), counts ("dozens").
2. For each, find the source in this session (file path, page, command output). Write it next to the claim in a trace table.
3. Decide per unit:
   - TRACED: keep, with the exact figure from the source.
   - UNTRACED: replace with a general sentence, or keep and tag `[VERIFY]` if the owner can confirm.
   - UNTRACEABLE ADJECTIVE ("blazing", "revolutionary", "massive"): delete.
4. Check scope: does the sentence say more than the evidence (n, effort, window, conditions)? Narrow it.
5. Remove self-congratulation, hedging filler and "AI voice" patterns (stacked adjectives, "in today's world", rule-of-three padding). Keep short, concrete verbs.
6. No private data: tokens, emails, local paths, private people, internal ids in public prose.
7. Re-read the final text against the trace table once more. A result card image is copy too.
8. Hand off to a red seat if public.

## Output

Clean text plus the trace table (claim | source | action). `[VERIFY]` count at the top.

## Example (ours)

Draft: "Our local model crushes the competition with receipts." Trace: the gap was inside noise, n of 3 to 13; there was no public replay. Rewrite: "On our run (effort label, n), the local model scored X and Y on these categories; the difference is within noise." The "receipts" word was removed until a public replay existed.
