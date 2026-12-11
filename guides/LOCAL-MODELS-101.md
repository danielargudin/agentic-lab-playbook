# Local Models 101: smaller quantizations, smaller models, on hardware you own

A practical path from "I have a laptop or one GPU" to "I serve a model for a team".
Commands were checked against the upstream docs on 2026-12-10 (llama.cpp, Ollama,
vLLM, llm-compressor, Hugging Face CLI). Anything we could not confirm is marked
**[VERIFY]**. Flags change between releases: run `<tool> --help` on the version you
installed. No speed or quality numbers appear here on purpose; measure your own
(section 9).

Helper: `python tools/vram_calc.py --help` does the arithmetic in sections 3 and 6.

## 1. What a quantization is

A model is a pile of numbers (weights). Training stores them as 16-bit floats
(bf16/fp16). Quantization stores them in fewer bits and rescales on the fly.

- **Bits per weight (bpw):** the effective average, including the scale values stored
  alongside. A "4-bit" format is rarely exactly 4.0: Q4_K_M is about 4.9 bpw.
- **Group (block) size:** weights are quantized in small groups that share a scale
  (for example 32 or 128 weights). Smaller groups track the data better and cost more
  scale storage. This is why bpw is higher than the headline bit width.
- **What degrades:** rounding error. It shows first in long chains of reasoning,
  exact recall of numbers and rare facts, code, non-English text, and tool/JSON
  call formatting. Easy chat often looks unchanged. Below about 4 bpw the loss
  grows quickly; below 3 bpw it is usually obvious. Larger models tolerate
  quantization better than small ones. These are rules of thumb, not guarantees:
  test on your own task (section 9).
- **Weight-only vs weight+activation:** GGUF, AWQ and GPTQ shrink weights only.
  FP8 W8A8 also runs the math in 8-bit, which needs hardware support (see section 4).
- **KV cache** (section 6) is a separate thing you can also quantize.
- **Mixture-of-experts (MoE):** total parameters set the memory you need;
  active parameters set the compute per token. A "35B-A3B" model needs about
  35B parameters of memory but computes with about 3B.

### GGUF quant names (llama.cpp)

Effective bits per weight measured on one model (Llama-3.1-8B) in the llama.cpp
quantize README. Other models differ a little.

| Name | bpw | Notes |
|---|---|---|
| F16 | 16.0 | reference for GGUF |
| Q8_0 | 8.50 | near-lossless; large |
| Q6_K | 6.56 | |
| Q5_K_M | 5.70 | |
| Q4_K_M | 4.89 | the usual default balance |
| IQ4_XS | 4.46 | "i-quants": smaller, slower on CPU, work best with an importance matrix |
| Q3_K_M | 4.00 | |
| IQ3_M | 3.76 | |
| Q2_K | 3.16 | quality loss is usually obvious |
| IQ2_M | 2.93 | |

K-quants (`Q4_K_M`, ...) mix precisions across tensors; the suffix S/M/L is
small/medium/large mix. `IQ*` quants use codebook tricks and want an imatrix.

## 2. Pick the smallest thing that works (typical guidance, verify on your task)

| Memory you can spend | Typical starting point | Comment |
|---|---|---|
| Phone or laptop CPU, 4-8 GB RAM | 1-3B dense, Q4 | classification, extraction, short rewriting |
| 8-12 GB VRAM or 16 GB RAM | 7-8B, Q4_K_M | ~5 GB weights plus KV cache |
| 16 GB VRAM | 8-14B, Q4-Q6; or a small MoE with experts partly on CPU | |
| 24 GB VRAM | 14-32B, Q4 | 32B Q4 leaves little room for long context |
| 48 GB (one card, or two 24 GB) | 70B-class, Q4 | context length is the constraint |
| 96 GB | 70B at Q6-Q8, or ~100-120B MoE at 4-8 bit | |
| Multi-GPU server | larger models, or the same model in FP8 with more concurrency | use tensor parallel |

"Smallest thing that works" ladder: start at the smallest row that plausibly
fits your task, run your golden set (section 9), and only go up when it fails.
Going down a quant step (Q8 to Q5 to Q4) is usually a cheaper trade than going
down a model size, until you hit about 4 bpw. Never trust a rung you have not
tested on your own prompts, especially tool calling.

## 3. Sizing: formulas, no magic

```
weights_GB = params_in_billions * bits_per_weight / 8
KV_GB      = 2 * layers * kv_heads * head_dim * bytes_per_element * context * concurrent_sequences / 1e9
total_GB  ~= (weights_GB + KV_GB) * 1.1 to 1.2     # runtime buffers, CUDA context, fragmentation
```

Worked examples (arithmetic only):

| Model (params) | Format | Weights |
|---|---|---|
| 8B | FP16 (16 bpw) | 16.0 GB |
| 8B | Q4_K_M (4.89) | 4.9 GB |
| 32B | Q4_K_M | 19.6 GB |
| 70B | Q4_K_M | 42.8 GB |
| 70B | FP8 (8 bpw) | 70 GB |

Check the real file size on the model page; it is the ground truth for weights.
Use `vram_calc.py` for the rest:

```bash
python tools/vram_calc.py --params 8 --quant q4_k_m --context 8192 \
  --layers 32 --kv-heads 8 --head-dim 128 --vram 12
```

Read `layers`, `num_key_value_heads` and `head_dim` (or `hidden_size /
num_attention_heads`) from the model's `config.json`. For models that mix
attention types (sliding window, linear/state-space layers) only the
full-attention layers hold a growing KV cache; count those. MoE models: use
total parameters for weights.

## 4. Three common stacks

### A. Ollama (laptops, one GPU, quick start)

```bash
ollama pull <model>:<tag>        # from the Ollama library
ollama run <model>:<tag>
```

Import your own GGUF:

```
# Modelfile
FROM ./my-model-Q4_K_M.gguf
PARAMETER num_ctx 8192
```
```bash
ollama create my-model -f Modelfile
ollama run my-model
```

- Default context is small (docs: 4096 tokens); set `num_ctx` in the Modelfile,
  or `OLLAMA_CONTEXT_LENGTH=8192 ollama serve`, or `/set parameter num_ctx 8192`.
  Silent truncation of your prompt at the default is a classic "the model got dumb" cause.
- Environment for the server: `OLLAMA_FLASH_ATTENTION=1`, and
  `OLLAMA_KV_CACHE_TYPE=q8_0` (about half the KV memory of f16, little loss) or
  `q4_0` (about a quarter, noticeable loss at long context). KV cache quantization
  needs flash attention. Applies to all models.
- Ollama does not quantize a GGUF on import; quantize with `llama-quantize` first
  (section 5). `ollama create -q/--quantize <type>` for safetensors imports exists
  in the CLI **[VERIFY: not on the pages we could read; check `ollama create --help`]**.
- Custom `TEMPLATE` is Go-template syntax and must match the model's chat format (section 10).

### B. llama.cpp (full control, CPU+GPU split, GGUF)

Build from source per the repo README (CMake; add the CUDA/Metal/Vulkan option for your
backend, see the README), or install a packaged build. Then:

```bash
# download and serve straight from Hugging Face; default quant tag is Q4_K_M
llama-server -hf ggml-org/<model>-GGUF:Q4_K_M -c 8192 -ngl all --jinja

# or from a local file, with KV cache quantized
llama-server -m ./model-Q4_K_M.gguf -c 16384 -ngl all -fa on \
  -ctk q8_0 -ctv q8_0 --parallel 2 --jinja --host 127.0.0.1 --port 8080
```

- `-ngl/--n-gpu-layers` takes a number, `auto` or `all`; lower it to push layers to RAM.
- `-fa` takes `on|off|auto` (a value, not a bare switch).
- `-ctk/-ctv` accepted: `f32 f16 bf16 f8_e4m3 q8_0 q4_0 q4_1 iq4_nl q5_0 q5_1`; default f16.
  Quantized V cache needs flash attention.
- `--parallel N` splits the context across N slots; `-c` is the total.
- MoE models: `--cpu-moe` keeps all expert weights in RAM, `--n-cpu-moe N` does so for the
  first N layers. This is the main trick for running a big MoE on a small GPU.
- `--jinja` uses the model's own Jinja chat template (needed for tool calling).
- It exposes an OpenAI-compatible HTTP API.

### C. vLLM (server throughput, many concurrent users, safetensors)

```bash
pip install vllm            # use a fresh virtualenv; CUDA/driver must match the wheel
vllm serve <hf-org>/<model> \
  --max-model-len 32768 \
  --gpu-memory-utilization 0.90 \
  --served-model-name my-model
```

- One model that does not fit one GPU but fits one node: `--tensor-parallel-size N`
  (N = GPUs on the node). Multi-node: also `--pipeline-parallel-size` and a Ray backend
  (see the vLLM parallelism docs). Without NVLink, expect PCIe communication to cost throughput.
- Pre-quantized checkpoints (FP8, AWQ, GPTQ) load automatically from their config;
  you normally do not pass `--quantization`.
- Online FP8 of a bf16 model at load time (no calibration): `--quantization fp8_per_tensor`
  or `fp8_per_block` (current docs; older releases used `--quantization fp8`
  **[VERIFY on your version]**).
- KV cache: `--kv-cache-dtype fp8` (also `fp8_e4m3`, `fp8_e5m2`; `fp8` uses scales of 1.0 without
  calibration; llm-compressor can calibrate scales).
- Tool calling needs the right parser flags for your model
  (`--enable-auto-tool-choice --tool-call-parser <name>`) **[VERIFY name per model in vLLM docs]**.
- Hardware support differs by format (vLLM quantization table): FP8 W8A8 wants Ada/Hopper-class or
  newer; AWQ runs on Turing and newer; GPTQ on Volta and newer; GGUF is listed in vLLM with narrower hardware support (our recollection: experimental) [VERIFY];
  prefer llama.cpp for GGUF.
- vLLM preallocates memory (`--gpu-memory-utilization`), so `nvidia-smi` shows a near-full card
  regardless of load. It is not a leak.

### D. transformers (research, scripts, debugging)

```bash
pip install transformers accelerate torch
```
```python
from transformers import AutoModelForCausalLM, AutoTokenizer
mid = "<hf-org>/<model>"
tok = AutoTokenizer.from_pretrained(mid)
model = AutoModelForCausalLM.from_pretrained(mid, dtype="auto", device_map="auto")
msgs = [{"role": "user", "content": "Say hi in five words."}]
ids = tok.apply_chat_template(msgs, add_generation_prompt=True, return_tensors="pt").to(model.device)
print(tok.decode(model.generate(ids, max_new_tokens=50)[0][ids.shape[-1]:], skip_special_tokens=True))
```

`device_map="auto"` spreads layers over GPUs and CPU. Argument naming
(`dtype` vs `torch_dtype`) has changed between versions **[VERIFY on your version]**.
Not the fastest path for serving; good for checking a model behaves before you deploy it.

### Downloading

```bash
hf auth login                                   # token stays out of shell history
hf download <org>/<repo> --include "*.safetensors" "*.json" --local-dir ./model
hf download <org>/<repo> <file>.gguf --local-dir ./gguf --revision <commit-sha>
```

The CLI is `hf` (older `huggingface-cli` is the previous name). **Pin a commit with
`--revision` and record the sha256 of what you downloaded.** `main` moves.

## 5. Quantize your own

Do this only when no one has already published the quant you need, or you need your own
calibration data. Check the licence first (section 10): derived weights inherit its terms.

### GGUF with llama.cpp

```bash
# 1. get the llama.cpp repo (for convert_hf_to_gguf.py) and a build (for llama-quantize)
pip install -r requirements.txt               # inside the llama.cpp checkout

# 2. HF safetensors -> a 16-bit GGUF
python convert_hf_to_gguf.py /path/to/hf-model --outfile model-bf16.gguf --outtype bf16
#   (README documents bf16 and auto; the full list of --outtype values: run --help [VERIFY])

# 3. optional: importance matrix from your own text (strongly advised below ~4 bpw)
llama-imatrix -m model-bf16.gguf -f calibration.txt -o imatrix.gguf   # [VERIFY flags with --help]

# 4. quantize: input, output, type
llama-quantize --imatrix imatrix.gguf model-bf16.gguf model-Q4_K_M.gguf Q4_K_M
llama-quantize --dry-run model-bf16.gguf Q4_K_M     # prints sizes without writing [VERIFY syntax]
```

Notes: quantize from the highest-precision source you have (not from another quant;
`--allow-requantize` exists and is a quality hit). Multimodal models need a separate
projector file (`--mmproj` in the converter) and `llama-server` loads it alongside.
Quantizing a 100B+ model needs enough RAM to load the 16-bit file.

### FP8 or INT4 for vLLM with llm-compressor

AutoAWQ is deprecated; vLLM's docs point to llm-compressor for new work.

```bash
pip install llmcompressor
```

FP8 dynamic (no calibration data needed; weights static, activations scaled at runtime):

```python
from transformers import AutoModelForCausalLM, AutoTokenizer
from llmcompressor import oneshot
from llmcompressor.modifiers.quantization import QuantizationModifier

MODEL_ID = "<org>/<model>"
model = AutoModelForCausalLM.from_pretrained(MODEL_ID, dtype="auto")   # [VERIFY dtype kwarg]
tokenizer = AutoTokenizer.from_pretrained(MODEL_ID)

recipe = QuantizationModifier(targets="Linear", scheme="FP8_DYNAMIC", ignore=["lm_head"])
oneshot(model=model, recipe=recipe)

SAVE_DIR = MODEL_ID.split("/")[1] + "-FP8-Dynamic"
model.save_pretrained(SAVE_DIR)
tokenizer.save_pretrained(SAVE_DIR)
```

For MoE models also ignore the router/gate layers (the llm-compressor README does
this with `ignore=["lm_head", "re:.*mlp.gate$"]`); the pattern is model-specific.

INT4 weight-only (W4A16) with GPTQ needs calibration data. The vLLM docs example
uses `GPTQModifier(targets="Linear", scheme="W4A16", ignore=["lm_head"])`, 512
samples, sequence length 2048, from `HuggingFaceH4/ultrachat_200k`, rendered through the
model's chat template; save with `save_compressed=True`. AWQ is also available in llm-compressor
(see its `examples/awq`) **[VERIFY exact recipe class on your installed version]**.

**Calibration data caveats** (from the vLLM/llm-compressor guidance plus common sense):
- Use varied text that looks like your real traffic, in the model's chat template.
  If you fine-tuned the model, sample from your training data.
- Start at 512 samples, raise if accuracy drops. Too narrow a set overfits the quant to one use case.
- Calibration text that is English-only can quietly hurt other languages; code-heavy
  workloads need code in the set.
- Never calibrate on private data you will not be allowed to leak: calibration affects the
  weights, and the weights may be shared.
- Always compare against the unquantized model on your golden set afterwards, including
  tool calls and long inputs; and note `add_bos_token` sensitivity when scoring with lm-eval.

Serve the result: `vllm serve ./Model-FP8-Dynamic --max-model-len 32768`.

## 6. Context length and the KV cache

Every token you keep in context stores a K and V vector per layer. Formula (section 3):

```
bytes_per_token = 2 * layers * kv_heads * head_dim * bytes_per_element
```

Worked example with an illustrative shape (32 layers, 8 KV heads, head_dim 128, f16 = 2 bytes):
2 * 32 * 8 * 128 * 2 = 131,072 bytes per token; 8,192 tokens = 1.07 GB (exactly 1 GiB);
128k tokens = 17.2 GB per sequence. With 4 concurrent sequences, multiply by 4.

Levers, in order of how little quality they cost: shorter `max-model-len` for what you actually need;
fewer concurrent sequences; KV cache at 8 bit (`-ctk q8_0 -ctv q8_0`, `--kv-cache-dtype fp8`,
`OLLAMA_KV_CACHE_TYPE=q8_0`); then 4-bit KV (`q4_0`), which hurts more at long context; sliding-window/
linear-attention models, which need less. Prefill time grows with prompt length: a long prompt can
take minutes before the first token even on good hardware.

## 7. CPU + GPU offload

- llama.cpp: lower `-ngl` until it fits; layers on CPU run at RAM bandwidth, so throughput falls
  sharply with every layer moved. For MoE use `--n-cpu-moe`/`--cpu-moe` instead: attention stays on GPU
  and only the (sparsely used) experts sit in RAM, which usually costs much less than moving dense layers.
- Memory bandwidth is the speed limit for token generation, not core count. Dual-channel desktop RAM
  is slow versus VRAM; unified-memory machines are in between.
- Ollama does the split automatically; check with `ollama ps` how much is on GPU.
- vLLM offload options exist (`--cpu-offload-gb`) **[VERIFY flag on your version]**; prefer a smaller
  quant or tensor parallel first.

## 8. Troubleshooting memory

| Symptom | Likely cause |
|---|---|
| Loads, then OOM on first long prompt | KV cache or prefill buffer not counted; lower context or batch |
| vLLM refuses to start: no KV space | weights plus `--max-model-len` too big for `--gpu-memory-utilization` |
| `nvidia-smi` shows card full | engine preallocation, not a leak |
| Gets slower after raising `-c` | KV cache spilling or more layers moved to CPU |
| Fine alone, fails in the team | concurrency: KV cache scales with simultaneous sequences |

## 9. Measure properly: five questions before you trust a speed number

1. **One request or server throughput?** Single-stream tokens/second and aggregate throughput under many
   concurrent users are different numbers. State which, and the concurrency.
2. **Cold or warm?** First request pays model load, kernel compilation, graph capture and cache fill.
   Discard warm-up; report separately. Prefix caching makes repeats look free.
3. **Did answers get cut off at the token cap?** A fast run that stops at `max_tokens` produced less
   work. Count finish reasons; compare only runs that ended naturally.
4. **Did the baseline drift between runs?** Re-run the old configuration in the same session. Clocks,
   thermals, other jobs on the GPU, driver and engine updates move numbers.
5. **Same engine and same quantisation?** Comparing llama.cpp Q4 against vLLM FP8 compares two
   differences at once. Change one thing at a time, and report engine version, quant, context, batch,
   sampling settings.

For quality: keep a golden set of your own tasks (20-100 prompts with checkable outputs), run it on the
unquantized or reference model and on each candidate, use temperature 0 where you can, and include
tool-calling and long-context cases. Public leaderboards do not know your task. Record hardware, driver,
engine version and the exact model revision hash with every result.

## 10. Pitfalls

- **Licences.** Check before you download, quantize or share. Some models are gated (accept terms on
  Hugging Face with your account); some use custom licences with acceptable-use clauses, user-count or
  revenue thresholds, or "local use only" terms. Derived works (quantizations, fine-tunes, merges) usually
  inherit the licence: if the licence forbids publishing derivatives, do not upload your GGUF.
  Keep a copy of the licence text with the weights.
- **`trust_remote_code=True`** executes Python from the model repo on your machine. Read the code files at
  the pinned revision first, or run in an isolated environment. Prefer models supported natively by your
  engine version.
- **Chat templates.** A wrong template quietly wrecks quality (no error, just worse answers). Use the
  model's own template (`--jinja`, `apply_chat_template`). Ollama `TEMPLATE` must be set correctly for
  imported GGUFs. Special-token and BOS handling differs between engines.
- **Tokenizer mismatches.** Use the tokenizer that ships with the exact model revision; a "compatible"
  one gives subtly wrong counts and outputs.
- **Reasoning models** spend output tokens thinking: raise the token cap and read the reasoning-format
  options of your server, or answers will be cut off (question 3 above).
- **Tool calling is the first thing quantization breaks.** A quant can pass a chat eval and still emit
  malformed JSON or choose the wrong tool. Test tool calls, nested arguments and long contexts on every
  quant you adopt; do not infer it from perplexity.
- **Small quants of small models** (below Q4 on 7-8B) lose more than the same quant on a 70B.
- **Unverified files.** Prefer publishers you can name; record sha256; pin revisions. Treat downloaded
  weights as untrusted data until hashed. `safetensors` and GGUF do not execute code on load; pickle-based
  `.bin`/`.pt` files can.

## 11. What we run (facts read from our own notes, 2026-12-10)

We publish no tokens/second or benchmark numbers in this guide; the notes carry quality scores from our own task
suite that we have not independently reproduced, so we do not repeat them. Measured and reported numbers with
their labels are in the companion repository, https://github.com/BeeatriceAI/genesis-recipes (see `CLAIMS-AND-EVIDENCE.md`).

- **Box:** one Linux machine with two NVIDIA RTX PRO 6000 Blackwell Max-Q cards, 96 GB each (recorded in
  our hardware prep notes), 256 GB RAM. NVIDIA driver 580.196.07 (CUDA 13.0) as of this week; a newer driver
  branch for vLLM 0.35 is planned and untested (our vLLM 0.35 canary failed with a PTX/toolchain error on 580).
- **Main driver:** Qwen4 (35B-A3B MoE, per our own cutover notes) served **today by llama.cpp** from a GGUF at
  Q8_0 with a 4-bit n-gram table, flash attention, q8_0 KV cache, an MTP draft model for speculative decoding,
  and a 1,048,576-token context pool shared by 4 parallel slots (`-c 1048576 --parallel 4 --kv-unified`), on one
  GPU (GPU 0, about 62 GiB held by that process per `nvidia-smi` on 2026-12-11; llama.cpp build 12977;
  model card licence: Apache-2.0; MTP draft depth 3; a vision projector is loaded too).
  The previous driver, Qwen 3.8, ran under vLLM and remains installed as the rollback. An FP8 + vLLM
  deployment of Qwen4 was the "original target" in our notes, waiting on a driver upgrade; we found no record
  of it running, and no record of tensor parallel 2 for Qwen4. **Correction to an earlier summary we
  received: "Qwen4 on vLLM, FP8, TP2" is not what our notes say is running.** Check live state before repeating it.
- **Second GPU:** shared lane for local image and video generation under an exclusive lease, plus small
  helper models; it cannot also host a large LLM at the same time.
- **Images:** Qwen-Image-2512 (local image generation).
- **Video/image:** MiniMax H3, under a licence we treat as **local use only; derived weights are never
  published**.
- **Known open items from our own notes:** throughput of the llama.cpp server with more than one request in
  flight is unmeasured (it is configured with 4 slots); quality deltas of Q8_0 vs FP8/BF16 are unmeasured; tool-call pass-through is only
  lightly tested. We list them because they are exactly the questions in sections 9 and 10.

Metadata block for the serving setup above (status: REPORTED; see `CLAIMS-AND-EVIDENCE.md` C2; command, commit
and file hashes are in the companion repository's recipe 028):

```yaml
recipe: qwen4-35b-a3b-q8_0-llamacpp
status: REPORTED          # numbers read from our notes and one nvidia-smi reading; no raw log in this repo
date: 2026-12-11
hardware: 2x NVIDIA RTX PRO 6000 Blackwell Max-Q 96 GB, 256 GB RAM; this model on one card
driver: 580.196.07 (CUDA 13.0)
engine: llama.cpp build 12977
model: Qwen4-35B-A3B, GGUF Q8_0, 3 shards, about 49 GB on disk (n-gram table at 4-bit class)
kv_cache: q8_0
context: 1048576 tokens, one unified pool shared by 4 slots
speculative: MTP draft model, depth 3
vram: about 62 GiB held by the server process (63,444 MiB, nvidia-smi, GPU 0)
throughput: UNKNOWN       # no tokens/s published here; see genesis-recipes 028 RESULTS.md
command: https://github.com/BeeatriceAI/genesis-recipes/blob/main/recipes/028-qwen4-35b-a3b-llamacpp/CONFIG.md
```

## 12. Order of operations (checklist)

1. Pick the smallest model class that plausibly fits the task (section 2). Read its licence.
2. Download a pinned revision; record the hash (section 4).
3. Size it with `vram_calc.py` for your context and concurrency.
4. Run it on one engine, at Q4_K_M or FP8, with the correct chat template.
5. Run your golden set, including tool calls. If it fails, go up one quant or one size, not both.
6. Measure speed with the five questions. Write down engine version, quant, context, batch.
7. Only then consider quantizing yourself or serving to others.

## Sources (checked 2026-12-10)

- llama.cpp quantize README: https://github.com/ggml-org/llama.cpp/blob/master/tools/quantize/README.md
- llama.cpp server README: https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md
- Ollama Modelfile: https://docs.ollama.com/modelfile ; import and FAQ in the ollama/ollama repo docs
- vLLM quantization docs (FP8, AWQ, quantized KV cache, online quantization), parallelism docs
- llm-compressor: https://github.com/vllm-project/llm-compressor
- Hugging Face CLI guide: https://huggingface.co/docs/huggingface_hub/guides/cli
