# What people ask about local AI, and where this repo answers

**Evidence level, read first.** This list was gathered on 2026-12-11 by asking a web-and-X-searching assistant (Grok, Expert mode) for the questions people are asking about running models locally, and reading its answer. It gave no per-item links and no search volumes, so treat every row as **an observed question to cover, not a measured demand figure** **[UNVERIFIED]**. We will replace rows with linked, dated sources as we collect them.

| People ask | Where it is answered here |
|---|---|
| What does "35B-A3B" mean? What does A3B mean in a model name? | [`WHAT-THE-NAMES-MEAN.md`](WHAT-THE-NAMES-MEAN.md) |
| Why is a mixture-of-experts model faster than a dense one of similar size? | [`WHAT-THE-NAMES-MEAN.md`](WHAT-THE-NAMES-MEAN.md) (MoE saves time, not memory) |
| Q4_K_M vs Q5_K_M vs Q8_0: which quantization should I use? | [`LOCAL-MODELS-101.md`](LOCAL-MODELS-101.md), [`WHAT-THE-NAMES-MEAN.md`](WHAT-THE-NAMES-MEAN.md) |
| How much VRAM does a model need? What fits my GPU? | `python tools/vram_calc.py` (estimate; confirm with your engine's startup log) |
| How big is a GGUF file for an 8B model? | Size table in [`LOCAL-MODELS-101.md`](LOCAL-MODELS-101.md) |
| Ollama vs llama.cpp? Running on 8 GB of VRAM? | [`RECIPES.md`](RECIPES.md) |
| Can I run a small model fully offline on a laptop? | README quickstart and [`RECIPES.md`](RECIPES.md) (offline after the first download) |
| What is AGENTS.md? Skills vs MCP? | [`../AGENT_STANDARDS.md`](../AGENT_STANDARDS.md), [`../skills/`](../skills/) |
| Can my company use open-weight models? | [`ENTERPRISE-OPEN-WEIGHTS.md`](ENTERPRISE-OPEN-WEIGHTS.md) |

Prompt packs came up too, but as a commercial search; this repo is free and MIT-licensed and does not sell anything.

Missing a question you keep hearing? Open an issue using the "idea" template.
