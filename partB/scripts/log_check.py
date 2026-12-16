#!/usr/bin/env python3
"""B1 'check your prediction against the log': predicted peak KV utilisation and preemption vs all 13 runs.

Theory (from capacity.py's output) and observation (bench_log.csv) are kept in separate columns. The
prediction for a run of N identical requests (prompt P, generation G, all finishing together) is
demand = N*(P+G) tokens at the last step; predicted peak utilisation = min(1, demand / capacity);
preemption is predicted when demand > capacity. For runs that preempt, the log implies a running set of
N - preempted_seqs; its peak utilisation is compared with (running * (P+G)) / capacity.

Usage (from starter_kit/):
  submission/.venv/bin/python submission/partB/scripts/log_check.py --csv bench/bench_log.csv \
    --capacity <B1-CALC-001>/capacity/capacity.json --out <dir>/log_check.json
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

EXPECTED_COLUMNS = ["batch_size", "prompt_len", "gen_len", "num_requests", "wall_clock_s", "reported_tok_s",
                    "ttft_ms_p50", "itl_ms_p50", "e2e_ms_p95", "preempted_seqs", "kv_cache_util"]


def load_bench(path: Path) -> list[dict[str, float]]:
    """Rows of bench_log.csv as numbers; fails on a changed header or an empty file."""
    with path.open(encoding="utf-8", newline="") as fh:
        reader = csv.DictReader(fh)
        if reader.fieldnames != EXPECTED_COLUMNS:
            raise ValueError(f"unexpected columns: {reader.fieldnames}")
        rows = [{k: float(v) for k, v in r.items()} for r in reader]
    if not rows:
        raise ValueError(f"{path}: no rows")
    return rows


def predicted_util(n: int, prompt: int, gen: int, capacity_tokens: int) -> float:
    """Peak KV utilisation if all n sequences reach prompt+gen tokens together, capped at 1."""
    if capacity_tokens <= 0:
        raise ValueError("capacity must be positive")
    return min(1.0, n * (prompt + gen) / capacity_tokens)


def check_row(row: dict[str, float], capacity_tokens: int) -> dict:
    """Prediction vs observation for one run."""
    n, p, g = int(row["num_requests"]), int(row["prompt_len"]), int(row["gen_len"])
    demand = n * (p + g)
    pred = predicted_util(n, p, g, capacity_tokens)
    obs = row["kv_cache_util"]
    pre = int(row["preempted_seqs"])
    out = {"batch_size": n, "prompt_len": p, "gen_len": g, "demand_tokens": demand,
           "predicted_util": round(pred, 4), "logged_util": obs,
           "predicted_rounds_to_logged": round(pred, 2) == obs,
           "predicted_preemption": demand > capacity_tokens, "logged_preempted_seqs": pre,
           "preemption_prediction_correct": (demand > capacity_tokens) == (pre > 0)}
    if pre > 0:
        running = n - pre
        out["implied_running"] = running
        out["running_set_util"] = round(running * (p + g) / capacity_tokens, 4)
        out["running_set_util_rounds_to_logged"] = round(running * (p + g) / capacity_tokens, 2) == obs
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--csv", type=Path, required=True)
    ap.add_argument("--capacity", type=Path, required=True, help="capacity.json from capacity.py")
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args(argv)
    if args.out.exists():
        ap.error(f"{args.out} exists; refusing to overwrite")
    cap = json.loads(args.capacity.read_text(encoding="utf-8"))
    rows = load_bench(args.csv)
    result = {}
    for conv in ("decimal_GB", "binary_GiB"):
        tokens = cap["sensitivity"][conv]["token_capacity"]
        checks = [check_row(r, tokens) for r in rows]
        result[conv] = {"capacity_tokens": tokens, "rows": checks,
                        "util_matches": sum(c["predicted_rounds_to_logged"] for c in checks if not c["logged_preempted_seqs"]),
                        "unpreempted_rows": sum(1 for c in checks if not c["logged_preempted_seqs"]),
                        "preemption_predictions_correct": sum(c["preemption_prediction_correct"] for c in checks)}
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    for conv, res in result.items():
        print(f"== {conv}: capacity {res['capacity_tokens']:,} tokens; util matches {res['util_matches']}/"
              f"{res['unpreempted_rows']} unpreempted rows; preemption predicted correctly "
              f"{res['preemption_predictions_correct']}/{len(res['rows'])}")
        print("   bs     P    G  demand  pred_util  logged  match  pred_preempt  preempted  running  run_util")
        for c in res["rows"]:
            print(f"  {c['batch_size']:3d} {c['prompt_len']:5d} {c['gen_len']:4d} {c['demand_tokens']:7d}"
                  f"   {c['predicted_util']:.4f}    {c['logged_util']:.2f}   {str(c['predicted_rounds_to_logged']):5s}"
                  f"  {str(c['predicted_preemption']):5s}         {c['logged_preempted_seqs']:3d}"
                  f"      {c.get('implied_running', '')!s:>3}   {c.get('running_set_util', '')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
