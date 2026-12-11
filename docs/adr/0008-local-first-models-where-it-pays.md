# 0008. Local-first models where it pays, and say only what was measured

Status: Accepted (2026-12-04 routing direction); numbers below are from files on disk, not from vendor claims

## Context

The studio runs a local inference server on two 96 GB workstation GPUs (RTX PRO 6000 Blackwell Max-Q class; recorded in our hardware notes and in `guides/LOCAL-MODELS-101.md` section 11). From 2026-12-04 the default route moved from an older 27B-class model to Qwen4. What we have on disk:

- Before that, on 2026-11-17: everything ran on one resident model (272 of 273 agents on it), a smaller second model got 10 of about 10,000 requests, and the average request was about 122k prompt tokens, so prompt size, caching and slots mattered as much as model size.
- Disk lesson (2026-12-04): the Qwen4 weights sat on a rotational disk with lazy memory-mapping; a cold 100k-token prompt took about 990 s there versus 43 s to first token for 225k on NVMe. How much of the first benchmark's median (20.9 s) and p95 (168 s) was disk is UNKNOWN until the warm NVMe rerun.
- A 2026-12-10 morning brief reads GPU0 at 3% (Qwen4 resident; the 90.8 GB is the card's total use, the Qwen4 server itself held about 62 GiB on 2026-12-11) while GPU1 ran 99%; GPU0 was idle at three readings overnight though the plan was to refill it.
- A public results post overstated a within-noise gap (see ADR 0006).

We did not run a controlled quality or cost comparison against hosted models. Claims of "better", "cheaper" or "faster than X" are NOT supported by anything in our files.

## Decision

- Route routine, high-volume and private work to local models when the receipts show they are adequate; keep judgment, planning and anything with outward effect on the strongest available model. Escalate on evidence, not prompt size, and move no task type down before regression parity plus a week of shadow runs.
- Before serving a model, record: trained or declared maximum context, configured context and why it is lower, KV bytes per token, free memory per card, slots, whether the KV is unified, cold prefill time versus every client timeout, quantised-KV support. Mark UNKNOWN where unread.
- Know where the weights live (fast disk) before benchmarking cold paths.
- Publish only numbers from the model owner's postable-facts list, label effort and sample size, and prefer robust categories.
- Treat idle GPUs as a defect to fill with queued jobs, not as a vanity metric; but never at the cost of a quality gate.
- Licence checks come before quantising or publishing a model; account creation and tokens stay the owner's own yes.

## Consequences

- Local-first buys privacy, no per-token spend and control; costs setup time, driver and runtime upgrades that need the owner's hands (reboot), and our own benchmark discipline.
- The honest status today: measured on disk is memory residency, a cold-start disk effect and utilisation snapshots. Task-quality parity with hosted models is UNKNOWN.
- Related: ADR 0006, ADR 0009. See `guides/` for the practical local-model material.
