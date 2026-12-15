# Glossary

Terms as we use them. Where a term has an enforcing artifact in our private repo, it is named so you can see that the term is more than a word. Entries are alphabetical.

**Checkpoint.** A numbered, self-describing state snapshot of a long job (for example "checkpoint 011"). It states what is covered, what is open, and the next action. A checkpoint is the unit another session resumes from.

**Closure.** One JSON line an agent appends to its own file saying a ledger item is done, blocked or dropped. It is a proposal: only the single writer applies it (see `tools/closure_merge.py`).

**Cumulative bundle.** A handoff archive that contains everything from earlier checkpoints plus the new work, so any single latest bundle is enough. Opposite of a delta bundle. Costs size (ours reached about 2 GB) and buys recoverability.

**Deny pattern.** A regex for text that must never appear in a published file (private address shapes, token prefixes, an internal name). A screen for shapes, not a secret scanner. See `tools/repo_check.py`.

**Disagree (panel).** Graders' scores on one criterion differ by at least the configured spread. A median would hide it, so the panel verdict is HOLD until a human resolves it. See `tools/rubric_panel.py`.

**Fail closed.** When a check cannot run or has nothing to check (empty input, unknown name, missing reading, unreadable file) the result is HOLD or FAIL, never PASS.

**Gate.** A check that must pass before an action proceeds, implemented as code where possible (a script that exits non-zero), not as a sentence in a brief. Examples: a caption gate that rejects URLs in post bodies; a release-ready gate that needs a per-track lyrics read-back. "HOLD on FAIL" is the default.

**Hand-back / handoff.** Work that crosses a boundary between sessions, tools or people, packaged with a manifest, hashes and an explicit NEEDS list. See *verified handoff*.

**Hard lines.** Actions an agent never takes on its own judgement and that the owner must type a yes for in the session that acts: deletion of any kind, force pushes and resets, credentials and sign-ins, legal or terms acceptance, outgoing email and direct messages, money beyond a stated cap. See *own-yes category*.

**Hash-row check.** Confirming that every row of a manifest (path, size, sha256) corresponds to a present file, without trusting the producer. Cheap, complete, catches missing files.

**HOLD.** The verdict that stops an outward action. It is not an error: it means "not yet, here is why". The opposite is PASS; there is no "probably".

**Identity read-back.** Before any outward action, reading the signed-in account's handle or name from the screen and comparing it to the intended account. Mismatch means HOLD.

**Intent entry.** A line written to the release log before a public action that records what is about to be posted, where, and the figures read to support it. Pairs with *never-twice*. Resolve it afterwards as done, failed or UNKNOWN.

**Lane.** A named, long-lived channel of work with one purpose and one operator at a time (an art lane, a social lane, a books lane, a browser lane). Lanes isolate context so one stuck session cannot stall the rest.

**Lane lock.** A file that says which single session currently holds a shared resource (we use it for the signed-in browser). Entries are ACTIVE lines with a hard stop time and must be closed with a RELEASED line. Never take a lane whose ACTIVE line has no RELEASED line.

**Ledger.** An append-only record of decisions, intents or measurements. Agents read it before asking and append to it when answered. Not a to-do list.

**Lessons become gates.** The rule that a lesson counts as learned only when it is a code check, lint or test; prose notes do not count. See ADR 0002.

**Mirror tree.** A scratch copy of a repository that keeps the same relative paths, used for proof or dry runs, so tools that resolve paths from their own location cannot reach live files. Live-file hashes are read before and after.

**Needs-owner list.** The bundle section listing decisions only the owner can make (in our bundles: NEEDS-OWNER, plus NEEDS-LEAD for facts another agent must supply). Missing items here are a defect in the bundle.

**Never-twice.** The property that an outward, one-time effect (post, upload, schedule, paid call, comment) is attempted at most once per intent. Implemented with an intent entry, a read-back after any submit, and reconcile-before-retry.

**Own-yes category.** One of the five classes of action that need the owner's own typed yes: money beyond a cap, irreversible actions, legal or terms acceptance, credentials and sign-ins, outgoing email, direct messages and contact forms.

**Owner.** The human whose accounts, money and name the system acts under. One per studio in our case.

**Read-before-write.** Open and read the file, ledger or live page before changing it, and read the diff other workers left. A write that was not preceded by a read is a defect even if it succeeded.

**Receipt id.** A short hash of exactly what was checked (for example 12 hex characters of sha256 over platform and text), printed on PASS and cited in the log so the log proves which version passed. See `tools/post_lint.py`.

**Receipts.** Evidence an outcome happened: file path with hash, a log line with time, a screenshot read-back, an API response. A claim without a receipt is a hypothesis.

**Reconcile-before-retry.** After a missing or ambiguous response, find out what actually happened (read the live page, the list, the ledger) before repeating the action. Applies especially to paid and public actions.

**Red seat.** An independent adversarial reviewer given a lens (privacy leaks, overclaiming, legal and brand, false-green results) and no stake in the work. Mandatory before public output. Findings go to the owner before fixes.

**Retro.** A short dated entry after a task or incident: what happened, root cause in the process, the fix, the wider fix (same fault elsewhere), and the check that would have caught it.

**Retro gate.** A check that a retrospective names a mechanism (not a person), a wider fix and a runnable check before it counts as closed. See `tools/retro_gate.py`.

**Sample re-hash.** Re-computing sha256 for a random subset of manifest files (we used 300) to detect corruption cheaply when a full re-hash is too slow. Weaker than a full hash; say which you did.

**Single writer.** The rule that many agents may append to their own file but exactly one actor applies changes to a shared file. See ADR 0004.

**Slice.** A bounded piece of a large backlog handed to a small, separate session with only the files it needs, and returning exactly one hand-back. See ADR 0005.

**Standing delegation.** The owner's recorded, dated statement that agents may act in his name on everything except the own-yes categories. It is a policy, with an exact scope, not a mood.

**Steer.** A numbered instruction sent to a running agent session. A new steer must name which earlier steer is closed and must not be sent until the previous one's report exists.

**Twin pick.** On a decision card, the option the owner's "digital twin" (an agent modelling his preferences from his typed history) would choose, tagged so he can accept it quickly. A hint only; it never counts as his answer.

**UNKNOWN-not-zero.** A figure that was not read from a source is reported as UNKNOWN (or null), never as 0 and never as an estimate presented as a reading. See ADR 0009.

**Verified handoff.** A handoff the receiver checked itself: archive sha256 against the stated digest, manifest rows against files, a sample re-hash, and no execution of scripts shipped inside it. See ADR 0003.

**Worker.** A session that executes a slice or a lane under instructions it cannot widen. A worker that says approvals count only when the owner types them keeps that stricter rule.
