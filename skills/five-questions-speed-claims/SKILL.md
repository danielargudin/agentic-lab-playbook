---
name: five-questions-speed-claims
description: Interrogate any speed, throughput or "faster/cheaper/better" claim about a model or pipeline before repeating or publishing it. Use before quoting benchmark numbers, rates per hour, or comparisons.
---

# five-questions-speed-claims

Our own distillation of what went wrong with performance claims. Ask all five; if any answer is UNKNOWN, the claim shrinks to what is known.

## The five questions

1. **Measured or claimed?** Is there a file on disk with the raw run (inputs, outputs, timestamps)? A vendor page, a chat summary or memory is a claim.
2. **What exactly was timed?** Warm or cold? Where did the weights or data live (fast disk or rotational)? Prompt size, output size, concurrency, effort setting, retries included or not?
3. **What is the spread?** Sample size, median and tail (p95), run count. A gap inside the noise is not a win. n of 3 is an anecdote.
4. **Compared with what, under what conditions?** Same task, same settings, same judge? Is the baseline the strongest honest alternative or a convenient one?
5. **Would the owner of the thing defend it?** Would the model's authors or the data owner sign the sentence, including the label of the run?

## Steps

- Answer each question in one line with its source path. UNKNOWN is a valid answer.
- Rewrite the claim to the narrowest true sentence ("on this run, thinking off, median X, p95 Y, n=Z").
- If a time window or definition changes the rate, show every window; do not choose one (we saw 49, 28 and 42 items per hour for the same run).
- Hand the rewritten claim to a red seat before it is public.

## Example (ours)

First benchmark: median 20.9 s, p95 168 s. Q2: weights were on a rotational disk with lazy loading (cold 100k prompt about 990 s versus 43 s for 225k on NVMe). How much of the tail was disk is UNKNOWN until a warm rerun, so no "faster" claim was made.
