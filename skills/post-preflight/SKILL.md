---
name: post-preflight
description: Run the pre-submit checks for any public post, upload, comment or schedule (intent entry, identity read-back, gate, spacing, attachment read-back, never-twice). Use immediately before typing or clicking Post.
---

# post-preflight

Public actions cannot be undone without the owner's own yes. Do these in order. Any failure means HOLD.

## Steps

1. Authority: is this post inside an approved campaign, an exact-item approval recorded before the run, or the delegated single post? If not, prepare and log only.
2. Lane: hold the browser lane lock (ACTIVE line, hard stop). Own tab, explicit tab id.
3. Intent entry: write to the release log before acting: platform, account, exact text, assets, figures read from live sources with read time.
4. Identity read-back: read the signed-in handle on screen; compare to the row's account. Mismatch = HOLD.
5. Never-twice: search the release log and the live profile for this exact post. If found or unsure, reconcile; do not post.
6. Spacing: read the account's newest post time from the live profile (not only our log); use the page clock; apply the spacing rule.
7. Gate the exact final text (caption gate, media gate, hashtags set, body rules such as no URL in body, character limits, platform disclosure toggles). FAIL = HOLD.
8. Attach: put the image or video in the dialog that will be submitted; read it back there (count of attachments).
9. Submit once. Newline in a comment box may submit; write multi-line text as one line.
10. After submit: read the live result (post, comment list, count). Never type again before reading.
11. Resolve the intent entry: done / failed / UNKNOWN, with the URL or the screenshot reference.

## Output

Log line `<agent> for <owner>: <platform> <account> <result> <time>` plus the resolved intent.

## Example (ours)

A two-line first comment on a photo platform posted as two partial comments, and a retry duplicated the first line. Under this checklist the text is one line, and step 10 reads the list before any retry; the missing line was added as a reply, since deleting the duplicate is an owner-only action.
