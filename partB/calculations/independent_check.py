#!/usr/bin/env python3
"""B1 route 2, written separately from scripts/capacity.py and scripts/log_check.py (imports neither).

Part 1, exact arithmetic: reads the spec with its own regexes and redoes B1 in fractions.Fraction, so no
floating-point rounding enters (decimal GB, ASSUMED).
Part 2, log only: infers the KV token capacity from bench_log.csv without any spec value. Each run without
preemption logs kv_cache_util rounded to 2 decimals, so demand / capacity lies in [u - 0.005, u + 0.005)
and capacity lies in (demand / (u + 0.005), demand / (u - 0.005)]. The intersection over runs is the
capacity range the log allows. Runs with u < 0.05 are skipped (rounding swamps them).
Part 3 combines part 2 with spec values to back out the non-KV overhead the log implies.

Usage (from starter_kit/):
  submission/.venv/bin/python submission/partB/calculations/independent_check.py \
    --spec bench/model_spec.md --csv bench/bench_log.csv --out <dir>/independent.json
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from fractions import Fraction as F
from pathlib import Path


def field(text: str, pattern: str) -> F:
    """The number captured by `pattern` in the spec text, as an exact Fraction."""
    m = re.search(pattern, text)
    if m is None:
        raise ValueError(f"spec pattern not found: {pattern}")
    return F(m.group(1))


def exact_b1(spec_text: str) -> dict[str, F]:
    """B1 in exact rational arithmetic."""
    layers = field(spec_text, r"\|\s*layers\s*\|\s*(\d+)")
    kv_heads = field(spec_text, r"KV heads \(GQA\)\s*\|\s*(\d+)")
    head_dim = field(spec_text, r"head_dim\s*\|\s*(\d+)")
    params = field(spec_text, r"parameters\s*\|\s*([\d.]+)\s*B") * 10**9
    gpu = field(spec_text, r"L4 \(([\d.]+) GB\)") * 10**9
    util = field(spec_text, r"gpu_memory_utilization`\s*\|\s*([\d.]+)")
    overhead = field(spec_text, r"overhead[^|]*\|\s*assume ~([\d.]+) GB") * 10**9
    ctx = field(spec_text, r"max_model_len`\s*\|\s*(\d+)")
    if "KV cache precision | fp16" not in spec_text or "weights precision | fp16" not in spec_text:
        raise ValueError("expected fp16 weights and KV cache")
    per_token = 2 * layers * kv_heads * head_dim * 2
    pool = gpu * util - params * 2 - overhead
    return {"kv_bytes_per_token": per_token, "pool_bytes": pool, "tokens": pool / per_token,
            "sequences": pool / per_token / ctx, "max_model_len": ctx, "gpu_bytes": gpu, "util": util,
            "weight_bytes": params * 2}


def log_capacity_interval(csv_path: Path, min_util: float = 0.05) -> dict:
    """Capacity range (tokens) consistent with every unpreempted run's rounded kv_cache_util."""
    lo, hi, used = F(0), None, []
    with csv_path.open(encoding="utf-8", newline="") as fh:
        for r in csv.DictReader(fh):
            if int(r["preempted_seqs"]) > 0 or float(r["kv_cache_util"]) < min_util:
                continue
            demand = F(int(r["num_requests"]) * (int(r["prompt_len"]) + int(r["gen_len"])))
            u = F(r["kv_cache_util"])
            row_lo, row_hi = demand / (u + F(1, 200)), demand / (u - F(1, 200))
            used.append({"bs": int(r["batch_size"]), "P": int(r["prompt_len"]), "util": float(u),
                         "lo": float(row_lo), "hi": float(row_hi)})
            lo = max(lo, row_lo)
            hi = row_hi if hi is None else min(hi, row_hi)
    if hi is None or lo >= hi:
        raise ValueError("no capacity is consistent with every run")
    return {"lo": lo, "hi": hi, "rows": used}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--spec", type=Path, required=True)
    ap.add_argument("--csv", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args(argv)
    if args.out.exists():
        ap.error(f"{args.out} exists; refusing to overwrite")
    b1 = exact_b1(args.spec.read_text(encoding="utf-8"))
    iv = log_capacity_interval(args.csv)
    per_tok = b1["kv_bytes_per_token"]
    # part 3: overhead implied by the log-only capacity range (uses spec memory, weights, bytes/token)
    oh_hi = b1["gpu_bytes"] * b1["util"] - b1["weight_bytes"] - iv["lo"] * per_tok
    oh_lo = b1["gpu_bytes"] * b1["util"] - b1["weight_bytes"] - iv["hi"] * per_tok
    # GiB reading applies to the quantities quoted in GB (GPU memory, overhead); weights are a byte count
    gib_tokens = (b1["gpu_bytes"] / 10**9 * 2**30 * b1["util"] - b1["weight_bytes"]
                  - (b1["gpu_bytes"] * b1["util"] - b1["weight_bytes"] - b1["pool_bytes"]) / 10**9 * 2**30) / per_tok
    out = {"exact": {k: str(v) for k, v in b1.items()},
           "exact_float": {k: float(v) for k, v in b1.items()},
           "log_only_capacity_tokens": {"lo": float(iv["lo"]), "hi": float(iv["hi"]), "rows": iv["rows"]},
           "spec_capacity_inside_log_range": bool(iv["lo"] <= b1["tokens"] <= iv["hi"]),
           "gib_capacity_tokens": float(gib_tokens),
           "gib_capacity_inside_log_range": bool(iv["lo"] <= gib_tokens <= iv["hi"]),
           "implied_overhead_gb": {"lo": float(oh_lo / 10**9), "hi": float(oh_hi / 10**9)}}
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    e = out["exact_float"]
    print(f"exact: {b1['kv_bytes_per_token']} B/token; pool {b1['pool_bytes']} B; tokens {b1['tokens']} "
          f"= {e['tokens']:.4f}; sequences {e['sequences']:.4f}")
    print(f"log-only capacity range: {float(iv['lo']):,.1f} .. {float(iv['hi']):,.1f} tokens "
          f"(from {len(iv['rows'])} runs)")
    for r in iv["rows"]:
        print(f"   bs {r['bs']:3d} P {r['P']:4d} util {r['util']:.2f}: {r['lo']:,.0f} .. {r['hi']:,.0f}")
    print(f"spec capacity {e['tokens']:,.1f} inside: {out['spec_capacity_inside_log_range']}; "
          f"GiB capacity {float(gib_tokens):,.1f} inside: {out['gib_capacity_inside_log_range']}")
    print(f"implied non-KV overhead: {out['implied_overhead_gb']['lo']:.4f} .. "
          f"{out['implied_overhead_gb']['hi']:.4f} GB (spec: ~1.6)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
