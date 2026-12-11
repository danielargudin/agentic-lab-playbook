# Changelog

## 0.2.3 - 2026-12-11
- Names guide and Local Models 101: re-measured the served Qwen4-35B-A3B Q8_0 setup (49 GB weights across 3 shards, about 62 GiB GPU memory, 4 slots, 1,048,576-token pool, llama.cpp build 12977); noted the roughly 20B lookup table behind llama.cpp's 55.5B parameter count.
- ADR 0008: the 90.8 GB reading was the whole card, not the model alone.
- README: softer "about 10 minutes" wording with the download caveat; test command that needs no install.
- Added `guides/WHAT-PEOPLE-WANT-LOCAL-AI.md`.

## 0.2.2 - 2026-12-11
- Names guide: Qwen4-35B-A3B Q8_0 sizes now use measured figures (about 45 GB weights on disk, about 63 GB GPU memory in use with long context).

## 0.2.1 - 2026-12-11
- Names guide now decodes `Qwen4-35B-A3B` (the model our lab runs); size figures marked as estimate or [VERIFY].

## 0.2.0 - 2026-12-11
- Added `guides/RECIPES.md` (run small models locally, quantization picker, ten mini-projects).
- Added `guides/WHAT-THE-NAMES-MEAN.md` (parameters, MoE "A3B", tokens, context, GGUF) and `guides/FAQ.md`.
- Added `tools/token_estimate.py` (approximation, flagged) with tests.
- Added community files: CONTRIBUTING, SECURITY, CODE_OF_CONDUCT, issue and PR templates, CITATION.cff, GOOD-FIRST-ISSUES.
- Added CI workflow, hero image, architecture diagram, README rewrite.

## 0.1.0 - 2026-12-10
- First public release: glossary, standards, 10 ADRs, 12 skills, 9 tested reference features, local-model guides, VRAM calculator.
