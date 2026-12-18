# Recipes: run a model on your own machine

Everything here runs **locally**: your prompts and files never leave your computer
once the model file is downloaded. Good for privacy, flights, and curiosity.

Commands were checked against upstream docs on 2026-12-11. Flags change between
releases: run `<tool> --help`. Items marked **[VERIFY]** we could not confirm.
No speed claims: measure your own machine. The sizes in the table below are calculator estimates, not measurements. A measured setup with a metadata block is in [`LOCAL-MODELS-101.md`](LOCAL-MODELS-101.md) section 11.
New to the jargon? Read [`WHAT-THE-NAMES-MEAN.md`](WHAT-THE-NAMES-MEAN.md) first (5 minutes).

## 0. Which model fits my machine?

Estimates from `tools/vram_calc.py` (weights + 8k-token context + 15% overhead).
Shapes assumed: 8 KV heads x 128 head-dim, layers 28 / 32 / 40 / 64. Real models vary:
read `config.json` and re-run the tool.

| Model size | Q4_K_M | Q8_0 | Comfortable on |
|---|---|---|---|
| ~3B | 3.2 GB | 4.8 GB | Any laptop with 8 GB RAM, CPU only is fine |
| ~8B | 6.9 GB | 11.0 GB | 16 GB RAM laptop, or an 8 GB+ GPU at Q4 |
| ~14B | 11.4 GB | 18.7 GB | 16 GB RAM laptop (tight), 12 to 16 GB GPU |
| ~32B | 25.0 GB | 41.6 GB | 32 GB RAM, or a 24 GB GPU with a smaller context |

Rule of thumb **[approx]**: Q4_K_M needs about 0.6 GB per billion parameters plus
a couple of GB for context. On a laptop without a GPU, the model uses system RAM:
leave 4 to 6 GB for the operating system.

```bash
python tools/vram_calc.py --params 8 --quant q4_k_m --context 8192 \
  --layers 32 --kv-heads 8 --head-dim 128 --vram 12
```

(In Windows PowerShell put it on one line, or end each line with a backtick instead of `\`.)

## 1. Ten-minute start with Ollama (easiest)

1. Install from [ollama.com](https://ollama.com/download) (Windows, macOS, Linux).
2. Run a small model:

```bash
ollama run llama3.2:3b
```

It downloads about 2 GB the first time, then you can chat in the terminal.
`/bye` exits. List what you have with `ollama list`. Other tags live in the
[Ollama library](https://ollama.com/library). Most default tags are 4-bit quantizations.

## 2. Point-and-click with LM Studio (no terminal)

1. Install [LM Studio](https://lmstudio.ai/).
2. Search for a model, choose a GGUF whose file size is under your free RAM minus about 4 GB.
3. Load it and chat. LM Studio can also expose a local OpenAI-compatible server
   (Developer tab) so your own scripts can talk to it.

## 3. The engine underneath: llama.cpp

```bash
# download a GGUF straight from Hugging Face and chat (flag names: [VERIFY] with --help)
llama-cli -hf ggml-org/gemma-3-1b-it-GGUF
# or serve an OpenAI-compatible API on http://localhost:8080
llama-server -hf ggml-org/gemma-3-1b-it-GGUF
```

Install options (Homebrew, winget, prebuilt binaries, build from source) are in the
[llama.cpp README](https://github.com/ggml-org/llama.cpp).

## 4. Pick a quantization

| You want | Choose |
|---|---|
| Smallest that still behaves | `Q4_K_M` (the default most people use) |
| Slightly better, a bit bigger | `Q5_K_M` or `Q6_K` |
| Near-original quality, room to spare | `Q8_0` |
| Squeeze a big model into little memory | `IQ3_M` / `IQ4_XS` (imatrix I-quants) |
| Avoid | Anything under about 3 bits for reasoning or code **[approx]** |

Try it: download `Q4_K_M` and `Q8_0` of the same model, ask both the same ten
questions (see recipe 9), compare. Quality loss shows first in math, code,
exact facts and other languages.

## 5. GPU or CPU?

- **CPU only:** works everywhere, slower. Fine for 3B to 8B for chat.
- **GPU:** much faster when the model fits in VRAM. If it does not fit, llama.cpp can
  split: `-ngl N` offloads N layers to the GPU and runs the rest on CPU **[VERIFY]**.
- **Apple Silicon:** unified memory, so the whole RAM pool counts. Good value for bigger models.

## 6. What a long context costs

KV cache grows linearly with context. For a typical 8B shape (32 layers, 8 KV heads,
128 head-dim, fp16 cache), measured by the calculator:

```bash
for c in 4096 16384 65536; do
  python tools/vram_calc.py --params 8 --quant q4_k_m --context $c \
    --layers 32 --kv-heads 8 --head-dim 128 | grep "KV cache"
done
```

Windows PowerShell (no `grep`, no `for ... in`, backtick instead of `\`):

```powershell
foreach ($c in 4096, 16384, 65536) {
  python tools/vram_calc.py --params 8 --quant q4_k_m --context $c `
    --layers 32 --kv-heads 8 --head-dim 128 | Select-String "KV cache" | ForEach-Object { $_.Line }
}
```

Both print the same three lines (run on 2026-12-18, Python 3.14.4, Windows 11, PowerShell 5.1):

```
KV cache        :     0.54 GB  (0.50 GiB)  [ctx 4096 x batch 1, 2 B/elem]
KV cache        :     2.15 GB  (2.00 GiB)  [ctx 16384 x batch 1, 2 B/elem]
KV cache        :     8.59 GB  (8.00 GiB)  [ctx 65536 x batch 1, 2 B/elem]
```

The POSIX form was not re-run on Windows (there is no bash in that shell); the cache sizes follow the formula in `tools/vram_calc.py`.

Each 4x of context is 4x the cache. A 128k "capable" model may not be usable at 128k
on your machine. Quantizing the cache (`--cache-type-k q8_0` in llama.cpp **[VERIFY]**)
halves it.

## 7. Estimate tokens before you paste a book

```bash
python tools/token_estimate.py - < myfile.txt
```

PowerShell has no `<` redirection; pipe the file in instead. Do not pass the file name as an argument: the tool would estimate the name itself as text.

```powershell
Get-Content -Raw myfile.txt | python tools/token_estimate.py -
```

Approximation only (see the guide), but enough to know whether it fits the context.

## 10 fun mini-projects (all offline, all copy-paste)

1. **Rubber-duck on a plane.** Run a 3B model, explain your bug to it. Free, private, no wifi.
2. **Roast my résumé locally.** Paste your CV; nothing leaves your machine.
3. **Meeting notes to action items.** Paste the transcript, ask for owners and dates.
4. **Explain this log.** `tail -n 200 app.log | ollama run llama3.2:3b "What went wrong?"` (PowerShell: `Get-Content app.log -Tail 200 | ollama run llama3.2:3b "What went wrong?"`; UNVERIFIED, not run)
5. **Commit message writer.** `git diff --staged | ollama run llama3.2:3b "Write a one-line commit message"`
6. **Quant taste test.** Same model, Q2_K vs Q4_K_M vs Q8_0, same ten prompts. Where does it break?
7. **Tokenizer zoo.** Run `token_estimate.py` on English, Spanish, Japanese and a code file. Which costs most?
8. **Context stress test.** Hide a fact in the middle of a long text; at what context size does it get lost?
9. **Speed vs smarts chart.** Run 3B, 8B and 14B on one prompt set; note tokens per second and your own quality score.
10. **Local helper script.** `llama-server` gives an OpenAI-style endpoint on localhost; write a 20-line Python script that calls it with the standard library (`urllib`).

## Safety and privacy notes

- A local model has no internet access by itself, but tools you attach to it may.
- Download GGUF or safetensors files from sources you trust; avoid pickle-based formats.
- Check the model's **licence** before using it at work: open-weight is not always
  commercial-friendly. See [`ENTERPRISE-OPEN-WEIGHTS.md`](ENTERPRISE-OPEN-WEIGHTS.md).

Want to go further (serve a team, quantize your own)? See [`LOCAL-MODELS-101.md`](LOCAL-MODELS-101.md).
