# 0007. Never-twice posting ledger and identity read-back

Status: Accepted (rules accumulated 2026-11-25 to 2026-12-10)

## Context

Posting is the action we cannot take back: deleting a public post or comment is itself an own-yes action. Incidents, all from our lessons file:

- After a sign-in reset, a poster landed on different accounts than the targets (a personal account instead of the brand account on two platforms). Nothing in the brief required comparing what was on screen with the row.
- A post went out 32 minutes after an unlogged post from another lane, so the 60-minute spacing check passed on a log that was incomplete.
- A text-only post went out because the image attached to the home-page composer instead of the post dialog; nobody looked before Post.
- A bulk image helper fired twice and attached 8 images on one platform.
- On a photo-sharing platform, a newline typed into a comment box acts as Enter and submits. A two-line first comment was posted as two partial comments, then a retry duplicated line 1 and the second line never posted. Removing the duplicate was an own-yes deletion, so we added the missing line as a reply.
- Pressing Enter with a side panel open did not send; an order sat unsent in a chat composer for about 75 minutes.

## Decision

1. **Intent first.** Before any public action, write an intent entry to the release log: platform, account, exact text or asset ids, and any figures read from live sources with their read time. Resolve it afterward as done, failed or UNKNOWN.
2. **Identity read-back.** Read the signed-in handle on screen and compare it with the row's account before typing. Mismatch means HOLD. Record in the posting plan which account each browser profile is signed into.
3. **Gate the exact final text** immediately before typing; HOLD on FAIL.
4. **Check the live account** for its newest post time before applying the spacing rule, and use the page clock.
5. **Read back after every submit.** After any submit, count or read the visible result (comments list, bubble, image count, attachment inside the dialog) before touching the composer again. A retry after an unseen submit duplicates.
6. **Reconcile before retry.** A missing response is an unknown outcome: read the live state first.
7. **One line per comment** where newline submits; separate single-line comments otherwise.
8. **Tick the ledger** (every lane, including outside tools) at posting time so the next check can trust the log.

## Consequences

- Posting is slower by a few reads per action. Whether this stops recurrence is `[VERIFY]`: the evidence base is a few weeks of use.
- The ledger is useful only if every lane writes it; a lane that does not is a hole, which is why rule 4 also reads the live account.
- Platform quirks (pickers, composers, autocomplete) go in a nuances file, not in the general rule.
- Related: ADR 0004, ADR 0006, ADR 0010.
