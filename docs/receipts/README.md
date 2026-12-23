# Receipts: our tools on real material

**Limits first.** These are runs on our own files, so they show that a tool works on something real, not that it is useful to you. Seven of the twelve tools have a receipt; five have none, and the table says why. In [`docs/examples`](../examples/01-incident-to-gate.md) the data is made up; here it is not.

`tests/test_receipts.py` runs every command below again, here and in CI, and compares the exit code and the whole output with [`receipts.json`](receipts.json). Which skills were really used is in [SKILLS.md](SKILLS.md).

| Tool | Command | Real material | Exit | What it shows, and what not |
|---|---|---|---|---|
| `sha_verify.py` | `python tools/sha_verify.py check docs/receipts/material/genesis-039/SHA256SUMS.txt` | Published measurements of genesis-recipes 039, three files with their own hash list | 0 | The three files here are the published ones. It does not show that the measurements are right. |
| `vram_calc.py` | `python tools/vram_calc.py --params 35 --quant q8_0` | The model of genesis-recipes 039, to compare with its measured sizes in `material/genesis-039/load-and-quality.csv` | 0 | **Too low.** It says 37.19 GB of weights; the published file has 49.00 GB. The model has a large extra table that its name does not tell (CLAIMS C3). Look at the file size, not at the name. |
| `retro_gate.py` | `python tools/retro_gate.py docs/receipts/2026-12-22-hook-retro.md --root .` | The retro of a real defect of this repository | 0 | The retro names a mechanism, a sweep and a check that exists. Whether they are right, the tool cannot tell. |
| `lesson_lint.py` | `python tools/lesson_lint.py docs/receipts/material/hook-rules.json docs/receipts/material/pre-push-283f56c.txt` | The pre-push hook of this repository as it was at commit 283f56c | 1 | One rule made from that defect finds it in the old file. |
| `lesson_lint.py` | `python tools/lesson_lint.py docs/receipts/material/hook-rules.json tools/hooks/pre-push` | The hook as it is now | 0 | The same rule finds nothing now. It sees only this wording; the real check is the test with a `git push`. |
| `repo_check.py` | `python tools/repo_check.py .` | This repository | 0 | No broken relative link and nothing that looks like a private address or token. Names and prose it cannot see. |
| `repo_manifest.py` | `python tools/repo_manifest.py . --check REPO-MANIFEST.json` | This repository | 0 | The committed inventory is the real one. |
| `commit_email_check.py` | `python tools/commit_email_check.py . --rev 283f56c` | The history of this repository up to commit 283f56c | 0 | Every address in that history is a noreply address or on the list in `.commit-email-allow`. Needs the full history; skipped in a zip download. |
| `closure_merge.py` | no receipt yet | - | - | Our real ledgers are private. |
| `post_lint.py` | no receipt yet | - | - | The rules in this repository are placeholders, and a receipt with placeholder rules would show nothing. |
| `rubric_panel.py` | no receipt yet | - | - | We have no panel scores here that we may publish. |
| `token_estimate.py` | no receipt yet | - | - | We have no public text with a real token count next to it. |
| `verify_handoff.py` | no receipt yet | - | - | Our real handoff archives are private. |

The files in `material/genesis-039/` are copied without change from [genesis-recipes 039](https://github.com/BeeatriceAI/genesis-recipes/tree/main/recipes/039-qwen4-35b-a3b-five-quants-memory-and-speed/raw) (MIT licence, by the same author). `material/pre-push-283f56c.txt` is the old hook, from the history of this repository.
