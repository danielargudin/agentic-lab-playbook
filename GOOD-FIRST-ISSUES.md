# Good first issues (seed list)

Small, self-contained ways to help. Open an issue saying which one you take.

1. Add Q-format rows (`Q4_0`, `Q4_1`, `IQ1_S`) to `tools/vram_calc.py` with a source link and a test.
2. Add a `--json` output flag to `tools/vram_calc.py`.
3. Improve `tools/token_estimate.py` with a `--lang` hint that widens the range for non-English text; add tests.
4. Translate `guides/WHAT-THE-NAMES-MEAN.md` into another language.
5. Add a recipe for another runtime (MLX on Apple Silicon, KoboldCpp, Jan) to `guides/RECIPES.md`, verified on a real machine.
6. Re-verify every command in `guides/LOCAL-MODELS-101.md` on Windows and report drift.
7. Add a worked example to one skill in `skills/` (the template: see an existing skill).
8. Add a Python 3.9 / 3.13 matrix check to `.github/workflows/tests.yml`.
9. Write an ADR for a decision you faced running agents, following `docs/adr/` format.
10. Spot a claim without a source? Add the link or mark it `[VERIFY]`.
