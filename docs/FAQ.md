# FAQ

(Questions about running local models are in [`guides/FAQ.md`](../guides/FAQ.md).)

**Is this a framework?** No. It is rules, decision records, a few skills and small stand-alone Python scripts. You take the parts you want. Nothing imports a framework; nothing needs installing.

**Which agents or models does it work with?** The rules are model-agnostic. The `skills/` folder uses the Claude Code `SKILL.md` format; other tools can read the same Markdown. The Python tools never call a model.

**Why standard library only?** So a stranger can run the tests with no install step, offline, and read every line. The cost is more code than a dependency would need (for example argument parsing and Markdown scanning are hand-rolled).

**Why are some things "REPORTED" instead of verified?** Because the receipts are in a private repository. A number we cannot reproduce for you carries a label saying so. See [`CLAIMS-AND-EVIDENCE.md`](../CLAIMS-AND-EVIDENCE.md).

**Do these rules work for teams?** Unknown. The evidence is one operator. Rules about reviewers, approvals and ownership would need a team to test them.

**What is the difference between `features/` and `tools/`?** Features are teaching-sized reference implementations, most of one ADR each, each copy-out-able. Tools are command-line utilities you point at your own files, with an exit-code contract. See [`ARCHITECTURE.md`](ARCHITECTURE.md).

**What does "fail closed" mean here?** An empty input, an unknown platform, a missing score or an unreadable file is a failure, never a pass. A check that cannot run is HOLD.

**Why does a missing score make the panel HOLD instead of averaging the rest?** Because 4.5 over two criteria is not a statement about the third. [ADR 0009](adr/0009-unknown-is-not-zero-reporting.md): a value that was not read is UNKNOWN, never 0.

**Can I use `repo_check` as a secret scanner?** No. It is a pattern screen for shapes (private IP ranges, token prefixes, user-profile paths). Use a dedicated scanner and review the diff yourself.

**How do I add my own private-string patterns to `repo_check`?** `--deny REGEX` (repeatable) or `--deny-file FILE`. Keep that file out of the public repository: the patterns are themselves the secret.

**Why does `closure_merge` refuse to reopen done work?** An agent that did not know a task was finished would silently undo it. Reopening needs `"reopen": true`, so it is a decision somebody typed.

**Why does `lesson_lint` demand a story for every rule?** A rule without the incident behind it is the first thing deleted when it is inconvenient. The story is the reason to keep it.

**A tool gave me a false positive. What now?** For `lesson_lint`, add `lint-ignore: <ID> <reason>` on or above the line. For `repo_check`, narrow the pattern or skip that check with `--skip`. Then open an issue: a false positive is a bug.

**Does a green CI mean the playbook is right?** No. It means the code does what its tests say. See [`LIMITS.md`](LIMITS.md).

**Can I copy parts into my own repo?** Yes, MIT licence. Keep the licence notice. Examples are ours: verify before you adopt.

**How do I cite it?** [`CITATION.cff`](../CITATION.cff).

**How do I report a security issue?** [`SECURITY.md`](../SECURITY.md). Do not open a public issue for a secret you found.

**Who wrote this?** Drafted with AI assistance from the studio's own logs, reviewed and approved by the human owner, who is accountable for what is published. See the Provenance section of the [README](../README.md).
