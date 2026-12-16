#!/usr/bin/env python3
"""B3 route A: identify what `reported_tok_s` counts, and compute goodput from the run duration.

Formula identification: each candidate formula for the harness counter is evaluated on all 13 runs and its
residual against `reported_tok_s` is compared with the residual that rounding alone allows (the log gives
wall_clock_s to 2 decimals and reported_tok_s to 1, so |residual| <= 0.05 + value * 0.005 / wall).

Goodput (definition ASSUMED, see partB/PLAN.md and NOTEBOOK B3-CALC-001): generated tokens per second of
wall clock, num_requests * gen_len / wall_clock_s. Under the load-test protocol every request generates
exactly gen_len tokens (no early stopping), so every generated token counts; no latency SLO is applied.

Usage (from starter_kit/):
  submission/.venv/bin/python submission/partB/scripts/goodput.py --csv bench/bench_log.csv --out <dir>/goodput.json
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path
from typing import Callable

Row = dict[str, float]

# Candidate meanings of the harness counter; only one should fit every run within rounding.
CANDIDATES: dict[str, Callable[[Row], float]] = {
    "(prompt+gen)*N/wall": lambda r: (r["prompt_len"] + r["gen_len"]) * r["num_requests"] / r["wall_clock_s"],
    "gen*N/wall (goodput)": lambda r: r["gen_len"] * r["num_requests"] / r["wall_clock_s"],
    "prompt*N/wall": lambda r: r["prompt_len"] * r["num_requests"] / r["wall_clock_s"],
    "(prompt+gen)*N/e2e_p95": lambda r: (r["prompt_len"] + r["gen_len"]) * r["num_requests"] / (r["e2e_ms_p95"] / 1000),
    "N/itl (decode rate)": lambda r: r["num_requests"] / (r["itl_ms_p50"] / 1000),
}


def load_rows(path: Path) -> list[Row]:
    """bench_log.csv as numbers; fails loudly on an empty file."""
    with path.open(encoding="utf-8", newline="") as fh:
        rows = [{k: float(v) for k, v in r.items()} for r in csv.DictReader(fh)]
    if not rows:
        raise ValueError(f"{path}: no rows")
    return rows


def goodput(row: Row) -> float:
    """Generated tokens per second of wall clock: N * gen_len / wall_clock_s."""
    if row["wall_clock_s"] <= 0:
        raise ValueError("wall_clock_s must be positive")
    return row["num_requests"] * row["gen_len"] / row["wall_clock_s"]


def rounding_tolerance(row: Row, value: float) -> float:
    """Largest |reported - formula| explained by the log's rounding (reported: 0.05; wall: +-0.005 s)."""
    return 0.05 + value * 0.005 / row["wall_clock_s"]


def fit(rows: list[Row], formula: Callable[[Row], float]) -> dict:
    """Residuals of one candidate formula on every run, and whether each is within rounding."""
    res = []
    for r in rows:
        v = formula(r)
        res.append({"value": v, "residual": r["reported_tok_s"] - v,
                    "within_rounding": abs(r["reported_tok_s"] - v) <= rounding_tolerance(r, v)})
    return {"rows_within_rounding": sum(x["within_rounding"] for x in res),
            "max_abs_residual": max(abs(x["residual"]) for x in res), "per_row": res}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--csv", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args(argv)
    if args.out.exists():
        ap.error(f"{args.out} exists; refusing to overwrite")
    rows = load_rows(args.csv)
    fits = {name: fit(rows, f) for name, f in CANDIDATES.items()}
    per_run = [{"batch_size": int(r["batch_size"]), "prompt_len": int(r["prompt_len"]), "gen_len": int(r["gen_len"]),
                "wall_clock_s": r["wall_clock_s"], "reported_tok_s": r["reported_tok_s"],
                "goodput_tok_s": round(goodput(r), 3),
                "prompt_share_of_counter": r["prompt_len"] / (r["prompt_len"] + r["gen_len"]),
                "decode_rate_bound_tok_s": round(r["num_requests"] / (r["itl_ms_p50"] / 1000), 1)}
               for r in rows]
    out = {"goodput_definition": "num_requests * gen_len / wall_clock_s (ASSUMED; no SLO filter)",
           "formula_fits": {k: {kk: vv for kk, vv in v.items() if kk != "per_row"} for k, v in fits.items()},
           "formula_residuals": {k: [round(x["residual"], 3) for x in v["per_row"]] for k, v in fits.items()},
           "runs": per_run}
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    print("candidate formula for reported_tok_s     runs within rounding   max |residual| tok/s")
    for k, v in fits.items():
        print(f"  {k:36s}  {v['rows_within_rounding']:2d}/13                {v['max_abs_residual']:10.2f}")
    print("\n bs     P    G   wall_s  reported  goodput  prompt_share  N/ITL_bound")
    for p in per_run:
        print(f"{p['batch_size']:3d} {p['prompt_len']:5d} {p['gen_len']:4d} {p['wall_clock_s']:8.2f} {p['reported_tok_s']:9.1f}"
              f" {p['goodput_tok_s']:8.1f}       {p['prompt_share_of_counter']:.3f}       {p['decode_rate_bound_tok_s']:7.1f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
