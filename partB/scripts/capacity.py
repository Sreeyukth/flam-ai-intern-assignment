#!/usr/bin/env python3
"""B1 route 1: KV-cache bytes per token and theoretical concurrent-sequence capacity, from the model spec.

Reads bench/model_spec.md directly (markdown tables) so a changed spec changes the answer. Decimal units:
1 GB = 1e9 bytes (ASSUMED, approved by the user; see partB/PLAN.md A1). Theoretical capacity only: no
benchmark data is read here (the log comparison is log_check.py).

Usage (from starter_kit/):
  submission/.venv/bin/python submission/partB/scripts/capacity.py --spec bench/model_spec.md --out <dir>/capacity.json
"""

from __future__ import annotations

import argparse
import json
import logging
import math
import re
import sys
from pathlib import Path

LOG = logging.getLogger("capacity")
BYTES_PER_ELEM = {"fp16": 2, "bf16": 2, "fp8": 1, "fp32": 4}
GB = 10**9                      # decimal gigabyte (ASSUMED)
GIB = 2**30                     # shown only in the sensitivity table
BLOCK_TOKENS = 16               # vLLM default paged-block size (ASSUMED; spec does not state it)


def parse_spec(path: Path) -> dict[str, str]:
    """Every `| property | value |` row of the spec, keyed by property (lower-cased, backticks removed)."""
    rows = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        m = re.fullmatch(r"\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|", line.strip())
        if m and not set(m.group(1)) <= set("-") and m.group(1) != "property":
            rows[m.group(1).replace("`", "").lower()] = m.group(2)
    return rows


def number(text: str) -> float:
    """First number in a spec value: '4.2 B' -> 4.2, '1× NVIDIA L4 (24 GB)' -> 1, '~1.6 GB' -> 1.6."""
    m = re.search(r"\d+(?:\.\d+)?", text)
    if m is None:
        raise ValueError(f"no number in spec value {text!r}")
    return float(m.group())


def spec_inputs(rows: dict[str, str]) -> dict[str, float]:
    """The B1 inputs, each from its spec row; fails loudly when a row is missing."""
    def get(key: str) -> str:
        if key not in rows:
            raise KeyError(f"model_spec.md has no row {key!r}")
        return rows[key]
    gpu = re.search(r"\((\d+(?:\.\d+)?)\s*GB\)", get("gpu"))
    if gpu is None:
        raise ValueError(f"GPU memory not found in {get('gpu')!r}")
    overhead_key = next(k for k in rows if k.startswith("non-kv runtime overhead"))
    return {
        "params": number(get("parameters")) * 1e9,
        "layers": int(number(get("layers"))),
        "q_heads": int(number(get("attention heads (q)"))),
        "kv_heads": int(number(get("kv heads (gqa)"))),
        "head_dim": int(number(get("head_dim"))),
        "d_model": int(number(get("d_model"))),
        "weight_bytes_per_param": BYTES_PER_ELEM[get("weights precision").strip()],
        "kv_bytes_per_elem": BYTES_PER_ELEM[get("kv cache precision").strip()],
        "gpu_gb": float(gpu.group(1)),
        "gpu_memory_utilization": number(get("gpu_memory_utilization")),
        "overhead_gb": number(rows[overhead_key]),
        "max_model_len": int(number(get("max_model_len"))),
    }


def kv_bytes_per_token(layers: int, kv_heads: int, head_dim: int, bytes_per_elem: int) -> int:
    """Bytes of K and V cached per token across all layers: 2 * layers * kv_heads * head_dim * bytes."""
    return 2 * layers * kv_heads * head_dim * bytes_per_elem


def kv_pool_bytes(gpu_bytes: float, utilization: float, weight_bytes: float, overhead_bytes: float) -> float:
    """Memory left for the KV cache inside the engine's budget; raises if nothing is left."""
    pool = gpu_bytes * utilization - weight_bytes - overhead_bytes
    if pool <= 0:
        raise ValueError(f"no memory left for the KV cache (pool = {pool:.3e} B)")
    return pool


def token_capacity(pool_bytes: float, bytes_per_token: int) -> int:
    """Whole tokens of KV that fit in the pool."""
    return math.floor(pool_bytes / bytes_per_token)


def block_capacity(pool_bytes: float, bytes_per_token: int, block_tokens: int = BLOCK_TOKENS) -> int:
    """Whole paged blocks that fit (how a paged engine allocates)."""
    return math.floor(pool_bytes / (bytes_per_token * block_tokens))


def theoretical(inp: dict[str, float], gb: int = GB) -> dict[str, float]:
    """All B1 quantities for one unit convention."""
    bpt = kv_bytes_per_token(inp["layers"], inp["kv_heads"], inp["head_dim"], inp["kv_bytes_per_elem"])
    weights = inp["params"] * inp["weight_bytes_per_param"]
    budget = inp["gpu_gb"] * gb * inp["gpu_memory_utilization"]
    pool = kv_pool_bytes(inp["gpu_gb"] * gb, inp["gpu_memory_utilization"], weights, inp["overhead_gb"] * gb)
    toks = token_capacity(pool, bpt)
    blocks = block_capacity(pool, bpt)
    seq_blocks = math.ceil(inp["max_model_len"] / BLOCK_TOKENS)
    return {"kv_bytes_per_token": bpt, "engine_budget_bytes": budget, "weight_bytes": weights,
            "overhead_bytes": inp["overhead_gb"] * gb, "kv_pool_bytes": pool, "token_capacity": toks,
            "sequences_exact": pool / bpt / inp["max_model_len"],
            "full_sequences": toks // inp["max_model_len"],
            "block_capacity": blocks, "full_sequences_by_blocks": blocks // seq_blocks}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--spec", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args(argv)
    if args.out.exists():
        ap.error(f"{args.out} exists; refusing to overwrite")
    logging.basicConfig(level=logging.INFO, format="%(message)s", stream=sys.stderr)
    inp = spec_inputs(parse_spec(args.spec))
    LOG.info("inputs: %s", inp)
    if inp["q_heads"] * inp["head_dim"] != inp["d_model"]:
        LOG.warning("q_heads * head_dim != d_model")
    main_result = theoretical(inp)
    no_gqa = kv_bytes_per_token(inp["layers"], inp["q_heads"], inp["head_dim"], inp["kv_bytes_per_elem"])
    sens = {"decimal_GB": main_result, "binary_GiB": theoretical(inp, GIB)}
    for dp in (-0.05, 0.05):                                  # the rounded '4.2 B' parameter count
        sens[f"params_{inp['params'] / 1e9 + dp:.2f}B"] = theoretical({**inp, "params": inp["params"] + dp * 1e9})
    sens["kv_fp8"] = theoretical({**inp, "kv_bytes_per_elem": 1})
    out = {"units": "1 GB = 1e9 B (ASSUMED)", "block_tokens_assumed": BLOCK_TOKENS, "inputs": inp,
           "result": main_result, "no_gqa_bytes_per_token": no_gqa, "sensitivity": sens}
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    r = main_result
    print(f"KV bytes/token      {r['kv_bytes_per_token']:,} B  (no GQA: {no_gqa:,} B)")
    print(f"engine budget       {r['engine_budget_bytes']:,.0f} B")
    print(f"weights             {r['weight_bytes']:,.0f} B")
    print(f"overhead            {r['overhead_bytes']:,.0f} B")
    print(f"KV pool             {r['kv_pool_bytes']:,.0f} B")
    print(f"token capacity      {r['token_capacity']:,}")
    print(f"sequences of {inp['max_model_len']}   {r['sequences_exact']:.3f} -> {r['full_sequences']} full")
    print(f"blocks of {BLOCK_TOKENS}        {r['block_capacity']:,} -> {r['full_sequences_by_blocks']} full sequences")
    for k, v in sens.items():
        print(f"  sensitivity {k:14s} tokens {v['token_capacity']:>7,}  sequences {v['sequences_exact']:.2f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
