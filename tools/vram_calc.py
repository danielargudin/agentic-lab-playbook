#!/usr/bin/env python3
"""vram_calc: back-of-envelope memory estimate for running an LLM locally.

Standard library only. This is an ESTIMATE of weights + KV cache + a
fudge factor. It does not model activations, CUDA graphs, vision towers,
speculative-decoding drafts, or engine-specific preallocation (vLLM, for
example, reserves a fraction of VRAM up front). Always confirm with the
real engine's startup log.

Units: GB means 10^9 bytes. GiB (2^30 bytes) is printed alongside.

Formulas
    weights_gb = params_b * bits_per_weight / 8
    kv_bytes   = 2 * layers * kv_heads * head_dim * kv_dtype_bytes * context * batch
                 (the 2 is K and V)
    total_gb   = (weights_gb + kv_gb) * overhead
    per_gpu_gb = total_gb / gpus     (assumes an even split, e.g. tensor parallel)

Example
    python vram_calc.py --params 8 --quant q4_k_m --context 8192 \
        --layers 32 --kv-heads 8 --head-dim 128 --vram 12
"""
import argparse
import sys

GIB = 2 ** 30

# Approximate effective bits per weight. Sources and caveats:
#  * GGUF names: figures measured on Llama-3.1-8B in the llama.cpp quantize
#    README (tools/quantize/README.md). They differ per model (embedding and
#    output tensors are kept at higher precision, MoE models differ).
#  * fp32/fp16/bf16/fp8/int8: nominal widths (scale tensors ignored).
#  * awq_int4 / gptq_int4: 4 bits plus roughly 0.25 bit for group-128
#    scales/zeros (16-bit scale per 128 weights = 0.125, plus zero point).
#    This is our own approximation, not a published figure. [VERIFY]
QUANT_BITS = {
    "fp32": 32.0,
    "fp16": 16.0,
    "bf16": 16.0,
    "fp8": 8.0,
    "int8": 8.0,
    "q8_0": 8.5008,
    "q6_k": 6.5633,
    "q5_k_m": 5.7036,
    "q5_k_s": 5.5704,
    "q4_k_m": 4.8944,
    "q4_k_s": 4.6672,
    "iq4_xs": 4.4597,
    "q3_k_m": 3.9960,
    "iq3_m": 3.7628,
    "q2_k": 3.1593,
    "iq2_m": 2.9294,
    "awq_int4": 4.25,
    "gptq_int4": 4.25,
}

# Bytes per KV-cache element.
KV_DTYPE_BYTES = {"f16": 2.0, "bf16": 2.0, "fp8": 1.0, "q8_0": 1.0625, "q4_0": 0.5625}
# q8_0 = 34 bytes per 32 values; q4_0 = 18 bytes per 32 values (ggml block layouts).

DEFAULT_OVERHEAD = 1.15  # rule of thumb, not a measurement


def weights_gb(params_b, bits):
    """Weight memory in GB (10^9 bytes) for params_b billion parameters."""
    return params_b * bits / 8.0


def kv_cache_gb(layers, kv_heads, head_dim, kv_bytes, context, batch=1):
    """KV cache in GB (10^9 bytes)."""
    return 2 * layers * kv_heads * head_dim * kv_bytes * context * batch / 1e9


def verdict(per_gpu_gb, vram_gb):
    """Plain-English fit verdict."""
    ratio = per_gpu_gb / vram_gb
    if ratio <= 0.80:
        return "FITS COMFORTABLY (%.0f%% of VRAM)" % (ratio * 100)
    if ratio <= 1.00:
        return ("TIGHT (%.0f%% of VRAM): it may load but fail under load or at "
                "longer context; shorten context, quantize the KV cache, or "
                "pick a smaller quant" % (ratio * 100))
    gap = per_gpu_gb - vram_gb
    return ("DOES NOT FIT (%.0f%% of VRAM, short by %s GB): use a smaller "
            "quant, shorter context, more GPUs, or CPU offload"
            % (ratio * 100, "%.1f" % gap if gap >= 0.05 else "less than 0.1"))


def estimate(params_b, bits, context=0, layers=0, kv_heads=0, head_dim=0,
             kv_bytes=2.0, batch=1, gpus=1, overhead=DEFAULT_OVERHEAD):
    w = weights_gb(params_b, bits)
    kv = kv_cache_gb(layers, kv_heads, head_dim, kv_bytes, context, batch) if context else 0.0
    total = (w + kv) * overhead
    return {"weights_gb": w, "kv_gb": kv, "total_gb": total,
            "per_gpu_gb": total / gpus, "gpus": gpus, "overhead": overhead}


def build_parser():
    p = argparse.ArgumentParser(description="Rough LLM memory estimate (weights + KV cache).")
    p.add_argument("--params", type=float, required=True, help="parameters in billions (total, not active, for MoE)")
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--bits", type=float, help="bits per weight")
    g.add_argument("--quant", help="quant name: " + ", ".join(sorted(QUANT_BITS)))
    p.add_argument("--context", type=int, default=0, help="context tokens (0 = skip KV cache)")
    p.add_argument("--layers", type=int, default=0, help="transformer layers that keep a KV cache")
    p.add_argument("--kv-heads", type=int, default=0, help="KV heads (GQA), not attention heads")
    p.add_argument("--head-dim", type=int, default=0, help="dimension per head")
    p.add_argument("--kv-dtype", default="f16", help="KV cache dtype name (%s) or a number of bytes" % ", ".join(KV_DTYPE_BYTES))
    p.add_argument("--batch", type=int, default=1, help="concurrent sequences, each holding the full context")
    p.add_argument("--gpus", type=int, default=1, help="GPU count (even split assumed)")
    p.add_argument("--overhead", type=float, default=DEFAULT_OVERHEAD, help="multiplier on weights+KV (default %(default)s)")
    p.add_argument("--vram", type=float, help="VRAM per GPU in GB, for a fit verdict")
    return p


def main(argv=None):
    a = build_parser().parse_args(argv)
    if a.quant:
        key = a.quant.lower()
        if key not in QUANT_BITS:
            print("unknown quant %r; known: %s" % (a.quant, ", ".join(sorted(QUANT_BITS))), file=sys.stderr)
            return 2
        bits = QUANT_BITS[key]
    else:
        bits = a.bits
    try:
        kv_bytes = KV_DTYPE_BYTES[a.kv_dtype.lower()] if a.kv_dtype.lower() in KV_DTYPE_BYTES else float(a.kv_dtype)
    except ValueError:
        print("bad --kv-dtype %r" % a.kv_dtype, file=sys.stderr)
        return 2
    if a.context and not (a.layers and a.kv_heads and a.head_dim):
        print("--context needs --layers, --kv-heads and --head-dim (read them from the model's config.json)", file=sys.stderr)
        return 2
    if a.params <= 0 or bits <= 0 or a.gpus < 1 or a.batch < 1 or a.overhead < 1.0:
        print("params, bits must be > 0; gpus, batch >= 1; overhead >= 1.0", file=sys.stderr)
        return 2
    r = estimate(a.params, bits, a.context, a.layers, a.kv_heads, a.head_dim, kv_bytes, a.batch, a.gpus, a.overhead)
    print("bits per weight : %.2f%s" % (bits, " (approximate, %s)" % a.quant if a.quant else ""))
    print("weights         : %8.2f GB  (%.2f GiB)" % (r["weights_gb"], r["weights_gb"] * 1e9 / GIB))
    print("KV cache        : %8.2f GB  (%.2f GiB)  [ctx %d x batch %d, %.4g B/elem]" % (
        r["kv_gb"], r["kv_gb"] * 1e9 / GIB, a.context, a.batch, kv_bytes))
    print("total x %.2f    : %8.2f GB  (%.2f GiB)" % (r["overhead"], r["total_gb"], r["total_gb"] * 1e9 / GIB))
    print("per GPU (/%d)    : %8.2f GB" % (a.gpus, r["per_gpu_gb"]))
    if a.vram:
        print("verdict         : " + verdict(r["per_gpu_gb"], a.vram))
    print("note: estimate only; confirm with the engine's own startup log.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
