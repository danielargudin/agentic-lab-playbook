# 0006. Red seat panels for public output

Status: Accepted (owner ruling 2026-11-13; panels extended 2026-12-07)

## Context

Public output (posts, listings, repos, videos, articles) can leak, overclaim or embarrass, and the author of a thing is the worst reviewer of it. Incidents:

- A public recipes repository needed a scrub for anything that should not be public. The owner asked for red agents to go through it, then made red squads and panels as mandatory as retrospectives.
- A results post framed a gap inside noise (0.973 versus 0.891, n of 3 to 13) as a win, with a headline from n=3 and a model link that did not match. A word-checking gate and an LLM approver both passed it; only the data owner's audit caught it.
- A reveal post said a poll was split 50/50 while the live poll read 4 to 3 (7 votes). The gate checked wording and tags, not figures.
- Four posters with art running into titles, and four mugs with a single hiding photo, went Active after a composite was treated as evidence.
- Sticker art was judged "really bad" by the owner after it was listed.

## Decision

- Every workflow has a mandatory red-seat step before anything goes public and after big public changes.
- Red seats are independent, run with distinct lenses (privacy and infrastructure leaks; claims and overreach; legal, brand and persona), and have no stake in the work. They return findings; they do not fix.
- Findings reach the owner before fixes. Deletions in a public repo stay the owner's own yes.
- Standing review classes (see the red-seat skill): false green, DONE without evidence, stale count, claim past the evidence, wrong object (composite instead of the product), figure not re-read.
- A gate approving wording does not replace the data owner's claim audit. A card image counts as copy.
- For visual QC, run panels and measurements and take the strictest verdict, until the models pass known-bad cases.

## Consequences

- Slower to publish and more expensive in review tokens. We accept this for outward actions, which are the ones we cannot undo.
- Red seats find what they are pointed at. A review with no lens is not a review.
- Models agreeing with each other is not independence. Prefer different tools, different inputs or direct measurement.
- Related: ADR 0002, ADR 0007, ADR 0009.
