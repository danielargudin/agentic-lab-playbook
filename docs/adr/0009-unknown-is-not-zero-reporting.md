# 0009. UNKNOWN is not zero

Status: Accepted (applied across reporting from 2026-11-24; restated 2026-12-10)

## Context

Reports are decisions inputs. When a value could not be read, the cheap and tempting move is to print 0, "none" or a plausible number. Receipts of that failure:

- A standup builder showed the newest decision id from a file date (D930 shown, D971 real), one flag of two, and a scheduled-task result copied after the task had run (stale 267011 versus real 0).
- Release-log time ranges were parsed as next-day timestamps, so owner ages read 0.0 h. A parsed time later than the read time is a defect, not evidence.
- A reveal post stated a vote split from memory; the live poll differed.
- A single outlier post (14 reactions, 7+ comments) was explained with confidence while the other platforms showed no lift; per-post numbers not read from a screen stayed null in the performance ledger.
- Amazon pages the browser extension refused: fields were recorded as not read, never fetched around the block or invented.
- Progress throughput quoted three ways in one chat (49, 28, 42 per hour), each correct for its own window and none labelled.

## Decision

1. A value not read this session from a source is UNKNOWN (null in data). Never 0, never an estimate dressed as a reading.
2. Every number carries its source and read time. Cross-check builders by hand until the code does it.
3. Say what was not checked. "Sampled 300 of 6,611" is a sentence, not a footnote.
4. Distinguish: bound, resolved and provider-tested; begun and done; fixture pass and production behaviour.
5. Counts of capability use the item definition, not files or tests.
6. A digest, sales summary or status page that cannot read a figure prints UNKNOWN and says why. A blocked read is data.
7. Words like "consistent with" replace "proves"; one confounded post is a hypothesis.

## Consequences

- Reports look less clean. That is the point: the owner sees where the gaps are.
- Downstream tools must accept null. Some dashboards needed changes.
- Related: ADR 0003, ADR 0006.
