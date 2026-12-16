#!/usr/bin/env python3
"""B2 route 2, separate from scripts/b2_anomaly.py (imports nothing from it or from capacity.py).

Re-derives the B2 numbers by other means: exact Fractions for wall-time arithmetic and wave predictions,
numpy.polyfit (not a hand-written least squares) for the ITL fit, its own CSV reading, and the KV capacity
from B1's *independent* route (B1-CALC-002 independent.json), not from route 1's capacity.json.

Usage (from starter_kit/):
  submission/.venv/bin/python submission/partB/calculations/b2_check.py --csv bench/bench_log.csv \
    --independent submission/partB/results/B1-CALC-002/independent/independent.json --out <dir>/b2_check.json
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from fractions import Fraction as F
from pathlib import Path

import numpy as np


def read_long(path: Path) -> dict[int, dict[str, str]]:
    """Raw string cells of the prompt_len == 3584 runs, keyed by batch_size."""
    with path.open(encoding="utf-8", newline="") as fh:
        return {int(r["batch_size"]): r for r in csv.DictReader(fh) if r["prompt_len"] == "3584"}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--csv", type=Path, required=True)
    ap.add_argument("--independent", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args(argv)
    if args.out.exists():
        ap.error(f"{args.out} exists; refusing to overwrite")
    rows = read_long(args.csv)
    wall = {n: F(r["wall_clock_s"]) for n, r in rows.items()}
    cap_tokens = int(F(json.loads(args.independent.read_text(encoding="utf-8"))["exact"]["tokens"]))
    full = cap_tokens // 4096

    out: dict = {"capacity_tokens_route2": cap_tokens, "full_sequences": full}
    out["goodput"] = {n: float(F(n * 512) / wall[n]) for n in sorted(rows)}
    out["marginal_s_per_request"] = {f"{a}->{b}": float((wall[b] - wall[a]) / (b - a))
                                     for a, b in [(16, 24), (24, 32), (32, 48)]}
    out["wall_over_single_wave"] = {
        n: float(wall[n] / (F(r["ttft_ms_p50"]) / 1000 + 511 * F(r["itl_ms_p50"]) / 1000)) for n, r in rows.items()}
    unpre = sorted(n for n, r in rows.items() if r["preempted_seqs"] == "0")
    slope, intercept = np.polyfit(unpre, [float(rows[n]["itl_ms_p50"]) for n in unpre], 1)
    out["itl_fit"] = {"intercept": float(intercept), "slope": float(slope),
                      "if_all_ran": {n: float(intercept + slope * n) for n in (32, 48)},
                      "implied_running": {n: float((float(rows[n]["itl_ms_p50"]) - intercept) / slope) for n in (32, 48)}}
    # cap of 24: waves use measured runs only (24 and 8)
    t32, t48 = wall[24] + wall[8], 2 * wall[24]
    out["cap24"] = {"N32_s": float(t32), "N32_goodput": float(F(32 * 512) / t32),
                    "N48_s": float(t48), "N48_goodput": float(F(48 * 512) / t48),
                    "N48_gain": float((F(48 * 512) / t48) / (F(48 * 512) / wall[48]) - 1),
                    "N32_gain": float((F(32 * 512) / t32) / (F(32 * 512) / wall[32]) - 1)}
    # two waves at the capacity of 25: T(25) extended from the 16->24 segment, T(23) and T(7) interpolated
    seg = (wall[24] - wall[16]) / 8
    t25, t23 = wall[24] + seg, wall[16] + 7 * seg
    t7 = wall[4] + 3 * (wall[8] - wall[4]) / 4
    out["two_wave_at_capacity"] = {"N32_s": float(t25 + t7), "N48_s": float(t25 + t23),
                                   "N48_unexplained_s": float(wall[48] - t25 - t23)}
    blocks = cap_tokens // 16                                                   # 16-token blocks
    out["util"] = {"blocks": blocks, "25_full": float(F(25 * 256, blocks)), "free_blocks": blocks - 25 * 256}
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
