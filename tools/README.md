# Tools

Command-line utilities, Python standard library only, each with unit tests in `tests/`. Exit codes: **0** pass, **1** findings or failure, **2** bad input (where noted). All print every reason they fail, not just the first. Synthetic example inputs live in `tools/examples/` and `docs/examples/data/`.

| Tool | One line |
|---|---|
| [`sha_verify.py`](#sha_verify) | Create and check a `SHA256SUMS` file. |
| [`closure_merge.py`](#closure_merge) | Fold agents' closure lines into one ledger; single writer, idempotent, never deletes. |
| [`rubric_panel.py`](#rubric_panel) | Combine several graders' scores; UNKNOWN is not zero; disagreement holds. |
| [`retro_gate.py`](#retro_gate) | Refuse a retro that blames a person or cites no check. |
| [`lesson_lint.py`](#lesson_lint) | Scan a tree for patterns past incidents banned; every rule carries its story. |
| [`post_lint.py`](#post_lint) | Config-driven pre-publish lint for a draft; prints a receipt id on pass. |
| [`repo_check.py`](#repo_check) | Broken links, deny patterns and stated-count checks for any docs repo. |
| [`repo_manifest.py`](#repo_manifest) | Print or check a machine-readable inventory (`REPO-MANIFEST.json`): ADRs, skills, features, tools, claim statuses. |
| [`commit_email_check.py`](#commit_email_check) | Fail if any commit author, committer or tagger email is not a GitHub noreply address. |
| [`verify_handoff.py`](verify_handoff.py) | Verify a checkpoint zip against its manifest (see ADR 0003). |
| [`vram_calc.py`](vram_calc.py) | Estimate model memory (arithmetic, not a measurement). |
| [`token_estimate.py`](token_estimate.py) | Approximate token count (flagged as approximate). |

Run any of them with `--help`. Tests: `python -m unittest discover -s tests`.

## sha_verify

```
python tools/sha_verify.py create DIR [--out SHA256SUMS] [--exclude GLOB ...]
python tools/sha_verify.py check SUMS [--root DIR] [--strict]
```
`sha256sum` format, forward slashes, sorted. `check` prints `OK`, `FAILED`, `MISSING`, `UNSAFE` (absolute or `..` paths, never opened), `BADLINE`, and with `--strict` `EXTRA`. An empty sums file fails. Skips `SHA256SUMS`, `.git`, `__pycache__`, `*.pyc` by default.

## closure_merge

```
python tools/closure_merge.py LEDGER CLOSURE_FILE [CLOSURE_FILE ...] [--dry-run]
```
Ledger rows: `{"id", "status", ...}`. Closure lines: `{"id", "ts", "status", "by", "note", "flags", "reopen"}`. Statuses: `open in_progress blocked done review dropped`. Applies in `ts` order; `done` with non-empty `flags` becomes `review`; reopening a finished row needs `reopen: true`; unknown ids are reported, never created; writes `LEDGER.bak-N` first, then replaces atomically; rerunning is a no-op. Walkthrough: [`docs/examples/02-closure-merge.md`](../docs/examples/02-closure-merge.md).

## rubric_panel

```
python tools/rubric_panel.py panel.json [--json]
```
Input has `scale`, `pass_overall`, `min_graders`, `disagree_spread`, `criteria` (`name`, optional `weight`, `min`) and `grades`. Null or missing = not read. Fewer readings than `min_graders` = UNKNOWN and HOLD. Median per criterion. Spread at or above `disagree_spread` = DISAGREE and HOLD. Exit 0 PASS, 1 HOLD, 2 bad input.

## retro_gate

```
python tools/retro_gate.py RETRO.md [RETRO.md ...] [--root DIR]
```
Needs `##` sections: What happened, Root cause, Fix, Wider fix, Check that would have caught it. Root cause may not stop at "human error", "be more careful", "remember to" and similar. Wider fix may not be blank or "n/a". The check section needs a backticked path or command; with `--root`, cited paths must exist. A heading that appears twice counts as one section. A file that cannot be read is exit 2.

## lesson_lint

```
python tools/lesson_lint.py RULES.json PATH [PATH ...] [--summary]
```
Rules need `id`, `pattern`, `message`, `lesson`, `incident`; optional `files` globs. `lint-ignore: ID reason` suppresses one line (or the next); a suppression without a reason, or naming a missing rule, is a finding. `--summary` lists rules with zero hits. Exit 2 on a bad rules file or bad input: a path that does not exist, a file that cannot be read, a text file that is UTF-16/32 or holds NUL bytes (other 8-bit encodings are still checked), or no file matching any rule.

## post_lint

```
python tools/post_lint.py --rules RULES.json --platform NAME [--text-file FILE]
```
Per platform: `min_chars max_chars min_hashtags max_hashtags url_in_body required_phrases`; global `banned_phrases`. Also fails on leftover placeholders (`TODO`, `TBD`, `[VERIFY]`, `{{...}}`), duplicate hashtags and runs of blank lines. An unknown or wrongly typed setting, and an unreadable input, exit 2. Phrases are also matched with invisible characters removed, full-width letters folded and line breaks collapsed; look-alike letters and Markdown marks still get through. Phrases must sit inside one paragraph. `TODO` and `TBD` count in capitals or before a colon. An unknown platform or empty text fails. On pass prints `receipt=<12 hex>` of sha256(platform + text). The limits in `examples/post_rules.json` are placeholders.

## repo_manifest

```
python tools/repo_manifest.py [ROOT] [--write FILE | --check FILE]
```
Builds the JSON inventory that is committed as `REPO-MANIFEST.json` (no test count, no timestamp, so it only changes when the inventory does). `--check` exits 1 if the committed file is stale and 2 on a missing root or file; a test and the CI consistency step both run it. A claim row without a recognised status label is reported as `UNLABELLED`.

## repo_check

```
python tools/repo_check.py [ROOT] [--deny REGEX] [--deny-file FILE] [--claim "REGEX=GLOB"] [--skip links|deny|claims] [--allow-unused]
```
Relative Markdown links (fenced code ignored); built-in deny screen (private IPv4 ranges, UNC paths, user-profile paths, token-shaped strings, private-key headers) plus yours; stated counts (`--claim "(\d+) decision records=docs/adr/[0-9]*.md"` fails if any doc says another number, or if the claim matches no text at all). A pattern screen, not a secret scanner. Exit 2 if ROOT is not a folder or holds no text file, the deny file cannot be read, a file to be checked is UTF-16/32 or holds NUL bytes, or no check is left to run: a run that checked nothing is not a pass.

## commit_email_check

```
python tools/commit_email_check.py [REPO] [--rev REV ...] [--allow-file FILE]
python tools/commit_email_check.py --pre-push REPO     # reads git pre-push lines on stdin
```
Scans every branch and tag (author, committer, annotated-tag tagger). Only `@users.noreply.github.com` addresses pass, plus exact addresses listed in `.commit-email-allow`. Offending addresses are never printed, only the commit, the role and a count. CI runs it with full history (`fetch-depth: 0`). Local guard: `cp tools/hooks/pre-push .git/hooks/pre-push`; without Python it refuses the push; the tagger of a pushed tag is checked; it also refuses a push when `git config user.email` is not a noreply address. REPO has to be the top folder of a repository: git would answer for the one around it. A `--rev` range without a commit is refused. In a shallow clone only the commits that are there are read. Exit 0 clean, 1 offending address, 2 bad input or nothing to check.
