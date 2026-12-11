# What the names mean: "Qwen4-35B-A3B" is not a Star Wars droid

Model names look like droid serial numbers. They are actually a compact label with
five or six parts. Once you can read them you can tell, in five seconds, whether a
model will fit on your machine.

> Facts here are from the cited docs. Rules of thumb are labelled **[approx]**.
> Run `python tools/vram_calc.py --help` for the arithmetic.

## Read a name like a label

Our own example is the model our lab runs: `Qwen4-35B-A3B-Q8_0.gguf`.
(Qwen3-30B-A3B, an earlier model from the same family, follows the identical pattern,
so you can practise on its [model card](https://huggingface.co/Qwen).)

| Piece | Meaning |
|---|---|
| `Qwen4` | The **family** (made by Alibaba's Qwen team) and its generation. |
| `35B` | **35 billion parameters in total.** This decides how much memory the file needs. |
| `A3B` | **Active 3 billion.** It is a *mixture of experts* (MoE): only about 3B of the 35B are used for each token. This decides how fast it runs. |
| `Q8_0` | The **quantization**: weights stored in about 8.5 bits (roughly 1 byte) each instead of 16. |
| `.gguf` | The **file format** used by llama.cpp, Ollama and LM Studio. |

So "35B-A3B" reads: *35 billion parameters in memory, roughly 3 billion doing the work
for each word*. Big library, short reading list per question.

**What does it cost?** On our lab machine the Q8_0 weights are split into 3 shard files that
add up to about 49 GB (45.6 GiB) on disk (measured from the shard sizes on 2026-12-11). The whole
download folder is about 51.6 GB (48.1 GiB), because it also holds a small vision-projector file (about 0.6 GB) and a
multi-token-prediction file (about 2 GB). Simple arithmetic (35e9 parameters x 8.5 bits / 8)
predicts about 37 GB. The gap has a reason in our own records: llama.cpp counts about 55.5 billion
parameters in this file, because the file also holds a roughly 20B-entry n-gram lookup table, which the
publisher stores at 4-bit class (IQ4_NL) rather than Q8_0. Rough arithmetic: 35e9 x 8.5 / 8 is about 37 GB,
plus 20e9 x 4.5 / 8 is about 11 GB, so about 48 GB, close to the 49 GB measured **[ESTIMATE]**. We have not
confirmed it with a tensor-type dump of the file, so **trust the file size on the download page, not the formula**.
Running adds memory on top of the weights: the KV cache and working buffers. With the
server we run (llama.cpp build 12977, Q8_0 weights, q8_0 KV cache, 4 parallel slots, a 1,048,576-token
context pool) the process holds about 62 GiB (63,444 MiB) of one GPU's memory, per `nvidia-smi` on 2026-12-11.
The model card says "35B MoE (3B active)", while llama.cpp reports about 55.5 billion parameters in the file,
because it also counts the roughly 20B-entry lookup table described above, which is lazy-loaded from disk rather than held in GPU memory. A Q4_K_M file of the same model would be
roughly half the Q8_0 size **[ESTIMATE]**.

Why run it anyway? Because of the `A3B`: only about 3B parameters are read per token, so
once it fits in memory it generates quickly compared with a dense 35B model **[approx]**.

## What is a parameter?

A parameter (also called a weight) is one number the model learned during training.
A model is a very large pile of these numbers. "7B" means seven billion of them.
More parameters generally means more capacity, and always means more memory.
**Analogy:** parameters are the notes in a huge sheet-music library. Training wrote
them; running the model plays through the relevant ones.

## Bytes per parameter (this is the whole memory story)

```
file size  ~  parameters x bits per weight / 8
```

| Format | Bits per weight | 7B model is about |
|---|---|---|
| fp32 | 32 | 28 GB |
| fp16 / bf16 | 16 | 14 GB |
| 8-bit (Q8_0 about 8.5) | ~8.5 | ~7.4 GB |
| Q4_K_M | ~4.9 | ~4.3 GB |
| Q2_K | ~3.2 | ~2.8 GB |

The 4-bit and 8-bit figures are measured effective bits per weight from the llama.cpp
quantize README; they vary by model **[approx]**. That is why a "4-bit" model is a few
tenths of a bit more than 4.0: the scale values stored beside the weights count too.

**Mixture of experts catch:** all 35B parameters must sit in memory, even
though only 3B are used per token. MoE saves *time*, not *memory*.

## What is a token?

Models do not read letters or words. They read **tokens**: chunks of text from a
fixed vocabulary, often a common word, a word piece, or punctuation.

- English averages about **0.75 words per token**, or about 4 characters per token
  (OpenAI's tokenizer help page gives these figures for English; other models differ).
- `unbelievable` might be 3 tokens (`un`, `believ`, `able`). `the` is 1.
- Code, numbers, emoji and non-English text split into **more** tokens, because the
  vocabulary was built mostly from common English text. The same sentence can cost
  noticeably more tokens in other languages **[approx]**.
- Token speed ("30 tokens per second") is roughly 20 to 25 words per second.
  You read at about 4 words per second, so 10 to 15 tokens per second feels fluent **[approx]**.

**Analogy:** tokens are Lego bricks. Common words are one big brick; rare words are
assembled from small ones.

### A tiny token estimator (approximation, no tokenizer needed)

`tools/token_estimate.py` guesses token counts using the 4-characters and 0.75-words
rules. It is **not** a real tokenizer and can be off by 20 percent or more, more for
code and non-English text. Use it for ballpark sizing only.

```bash
python tools/token_estimate.py "The quick brown fox jumps over the lazy dog."
echo "paste a whole file" | python tools/token_estimate.py -
```

For exact counts use the model's own tokenizer (`llama-tokenize` in llama.cpp, or
the model's Hugging Face tokenizer).

## Context window and KV cache

- **Context window:** how many tokens the model can hold in mind at once: your
  prompt, the history, and its answer. 8k tokens is about 6,000 words **[approx]**.
- **KV cache:** the model's short-term memory of the conversation so far. It grows
  linearly with context length and lives in (V)RAM next to the weights.
  A bigger context costs real memory: see the table in
  [`RECIPES.md`](RECIPES.md) and `vram_calc.py --context`.
- Quoting a model's "128k context" does not mean your machine can afford to use it.

## Quantization names, decoded

GGUF names look like `Q4_K_M`:

| Part | Meaning |
|---|---|
| `Q4` | About 4 bits per weight on average. |
| `K` | "K-quant": weights are grouped in blocks with their own scales; a newer, better scheme than the older `Q4_0`. |
| `S / M / L` | Small / Medium / Large: how many sensitive tensors keep extra precision. `M` is the usual default. |
| `IQ4_XS`, `IQ3_M` | "I-quants": smarter at very low bit widths, often built with an *importance matrix* (imatrix) so the bits go where they matter. |

**Pick by default:** `Q4_K_M` when memory is tight, `Q5_K_M` or `Q6_K` for a bit more
quality, `Q8_0` when you have room and want it nearly lossless **[approx]**.
Below about 3 bits per weight, quality drops noticeably.

## GGUF vs safetensors

| | `.safetensors` | `.gguf` |
|---|---|---|
| What | Weights stored in a safe tensor format (does not execute code, unlike Python pickle) | One self-contained file: weights + tokenizer + metadata |
| Used by | Hugging Face Transformers, vLLM | llama.cpp, Ollama, LM Studio |
| Typical | Full precision or GPU-server quantizations (AWQ, GPTQ, FP8) | Laptop-friendly quantizations |

## One-line cheat sheet

> **Parameters** decide memory. **Active parameters** decide speed. **Bits per weight**
> shrink the memory. **Context** adds memory on top. **Tokens** are what you pay in.

Sources: [llama.cpp quantize README](https://github.com/ggml-org/llama.cpp/blob/master/tools/quantize/README.md),
[OpenAI tokenizer help](https://help.openai.com/en/articles/4936856-what-are-tokens-and-how-to-count-them),
[Hugging Face GGUF docs](https://huggingface.co/docs/hub/gguf),
[safetensors](https://github.com/huggingface/safetensors),
[Qwen3 model cards](https://huggingface.co/Qwen).
