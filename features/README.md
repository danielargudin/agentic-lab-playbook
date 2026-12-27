# Features: reference implementations

Small, generic, standard-library-only Python versions of the operating systems behind this playbook. They are fresh code written for this repo from the ideas in the ADRs, not extracts of private tooling. Data in examples and tests is fake. Each feature folder holds `<name>.py`, `test_<name>.py` and a `README.md` (problem, how we use it, how to adopt). Copy a folder out on its own; nothing imports across features except `handoff_bundle`, which calls `tools/verify_handoff.py`.

Run everything: `python -m unittest discover -s tests` from the repo root (`tests/test_features.py` pulls in each `features/*/test_*.py`), or `python test_<name>.py` inside a feature folder.

| Feature | Pitch |
|---|---|
| [never_twice](never_twice/) | An append-only ledger that refuses a duplicate irreversible action. Survives account-spelling drift and blocks blind retries until the live state is read (ADR 0007). |
| [decisions_ledger](decisions_ledger/) | Grep before you ask. Records the owner's answers verbatim and matches new questions against them so nobody is asked twice (ADR 0001). |
| [lane_lock](lane_lock/) | A file mutex with ACTIVE/RELEASED lines, stale-lock detection and wait-with-timeout, for one shared resource such as a browser (ADR 0004). |
| [preflight_gate](preflight_gate/) | A fail-closed rule-runner before any outward action: identity read-back, spacing, text lint, duplicate check. Returns PASS or HOLD with reasons. |
| [handoff_bundle](handoff_bundle/) | Builds and verifies a cumulative checkpoint bundle (manifest, hashes, STATUS and NEEDS-OWNER skeletons); zip checking is delegated to `tools/verify_handoff.py` (ADR 0003). |
| [unknown_not_zero](unknown_not_zero/) | Reporting where a missing measurement prints UNKNOWN, never 0, and every number carries its source (ADR 0009). |
| [gpu_hum](gpu_hum/) | Polls `nvidia-smi` (or replays a CSV fixture) and flags GPUs idle for N consecutive samples; unreadable counts as unknown. |
| [standup_digest](standup_digest/) | Renders a daily digest (landed, stuck, needs the owner) from JSON status rows, with STALE-after-N-hours logic. |
| [lessons_to_gate](lessons_to_gate/) | Turns a written lesson into an executable lint, with a coverage report of lessons that are still prose only (ADR 0002). |
| [agent_roster](agent_roster/) | Suggests the best specialist when a generic agent is launched, keeps one source for role files with drift check and rollback, and measures how often the suggestion is right ([case study](../docs/CASE-STUDY-AGENT-ROUTING.md)). |

Honest limits: these are reference implementations with unit tests, not hardened products. They are single-machine, file-based and unaudited for adversarial use. The test count says the code does what its tests say, nothing about your environment.
