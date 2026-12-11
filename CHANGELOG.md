# Changelog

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
