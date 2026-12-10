# 0002. Lessons become gates, not notes

Status: Accepted (owner ruling 2026-11-30; reinforced 2026-12-07)

## Context

We kept writing lessons as prose in the workflow that learned them, and then repeating the mistake in a workflow that did not inherit the prose. Three examples from our lessons file:

- Black covers reached a short-video platform after we already had a rule against them (since 2026-11-16). New briefs, written later, inherited nothing; enforcement sat inside one renderer.
- Band-tee art printed too high twice (2026-11-23 and again 2026-12-07, 8 products went Active). The first lesson was only prose. The second time the lead relayed an agent's report without looking.
- A shop sweep found overlapping text on products already live, even though a visual QC pass existed. The check was a human-readable instruction, not a measurement.

The owner's instruction after the cover incident, in substance: find why it was not applied, and make sure we do not miss other things we already corrected.

## Decision

1. A lesson counts as learned only when it exists as code: a lint, a test or a gate script that fails closed. Prose is the explanation, not the control.
2. Every defect gets an RCA with a wider fix: name the fault class, search for it elsewhere, fix or list what is found.
3. New workflows, briefs and scripts are run through a lessons lint before use, and cite the shared gates (caption gate, media gate, listen-copy gate, release-ready gate, placement gate, art clip gate).
4. When a rule changes, sweep every queued but unposted job in the same step.
5. Where a model cannot yet be trusted to judge (visual QC), run panels and measurements, and strictest verdict wins, until it passes known-bad cases.
6. A claim of "ready" for a distributor release is not allowed until the release-ready gate prints its pass line.

## Consequences

- Real cost: every lesson needs engineering time, tests and a place in the shared gates. Some lessons are not mechanisable; those stay prose and are labelled as such.
- Gates can themselves be wrong (a caption gate checked wording and tags but not vote figures). Each incident either extends a gate or documents why it cannot.
- Prose lessons are still recorded, dated, because the RCA is the training data for the next gate.
- Related: ADR 0006, ADR 0007.
