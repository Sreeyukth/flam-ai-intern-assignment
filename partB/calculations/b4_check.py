#!/usr/bin/env python3
"""B4 route 2, separate from scripts/b4_metric.py (imports nothing from it, b2_anomaly.py or capacity.py).

Re-derives the expected running-gauge level before wave 1 ends, waiting count, phase durations and minimum preemption-counter
increase by other means: the concurrency limit from paged blocks (B1 route-2 exact token capacity, 16-token
blocks, ASSUMED as in B1) instead of tokens; its own CSV reading; exact Fractions for the wave-time
interpolation; and the waves found by simulating a FIFO queue instead of integer division.
Revised after VER-009: also the expected early peak (26 to the block-limited prompt count) and the block
staircase (sequences that fit as every sequence grows one token per step, counted in whole blocks).

Usage (from starter_kit/):
  submission/.venv/bin/python submission/partB/calculations/b4_check.py --csv bench/bench_log.csv \
    --independent submission/partB/results/B1-CALC-002/independent/independent.json --out <dir>/b4_check.json
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from fractions import Fraction as F
from pathlib import Path

BLOCK = 16
BLOCKS_PER_SEQ = (3584 + 512) // BLOCK       # 256
FOCUS = (16, 24, 32, 48)


def read_long(path: Path) -> dict[int, dict[str, str]]:
    """Raw string cells of the prompt_len == 3584 runs, keyed by batch_size."""
    with path.open(encoding="utf-8", newline="") as fh:
        return {int(r["batch_size"]): r for r in csv.DictReader(fh) if r["prompt_len"] == "3584"}


def queue_waves(n: int, limit: int) -> list[int]:
    """Admit FIFO up to `limit` at once; all admitted finish together; repeat until the queue is empty."""
    waiting, out = n, []
    while waiting:
        batch = min(limit, waiting)
        out.append(batch)
        waiting -= batch
    return out


def block_staircase(blocks: int, prompt: int = 3584, gen: int = 512) -> list[tuple[int, int, int]]:
    """(running, first_step, last_step): sequences that fit in whole 16-token blocks as all grow together."""
    out: list[tuple[int, int, int]] = []
    for t in range(gen + 1):
        k = blocks // -(-(prompt + t) // BLOCK)          # ceiling division for blocks per sequence
        if out and out[-1][0] == k:
            out[-1] = (k, out[-1][1], t)
        else:
            out.append((k, t, t))
    return out


def wall_at(points: list[tuple[int, F]], n: int) -> F:
    """Exact wall time for n unpreempted requests: a measured point, a chord between neighbours, or the last
    chord extended by at most one request."""
    d = dict(points)
    if n in d:
        return d[n]
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        if x0 < n < x1:
            return y0 + (y1 - y0) * F(n - x0, x1 - x0)
    (x0, y0), (x1, y1) = points[-2], points[-1]
    if n == x1 + 1:
        return y1 + (y1 - y0) / (x1 - x0)
    raise ValueError(f"no measured basis for {n} requests")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--csv", type=Path, required=True)
    ap.add_argument("--independent", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args(argv)
    if args.out.exists():
        ap.error(f"{args.out} exists; refusing to overwrite")
    tokens = F(json.loads(args.independent.read_text(encoding="utf-8"))["exact"]["tokens"])
    blocks = int(tokens // BLOCK)
    limit = blocks // BLOCKS_PER_SEQ
    rows = read_long(args.csv)
    points = sorted((n, F(r["wall_clock_s"])) for n, r in rows.items() if r["preempted_seqs"] == "0")

    prompt_fit = blocks // (3584 // BLOCK)
    stairs = block_staircase(blocks)
    out = {"blocks": blocks, "limit": limit, "prompt_fit": prompt_fit, "staircase": stairs, "runs": {}}
    for n in FOCUS:
        w = queue_waves(n, limit)
        durations = [wall_at(points, x) for x in w]
        peak = [n, n] if n <= limit else [limit + 1, min(n, prompt_fit)]
        out["runs"][n] = {
            "peak_running": peak, "running_before_wave1_ends": w[0],
            "waiting_during_wave1": [n - peak[1], n - w[0]], "waves": w,
            "phase_durations_s": [float(round(d, 2)) for d in durations],
            "predicted_end_s": float(round(sum(durations), 2)),
            "preemptions_at_least": n - w[0],
            "csv_preempted_seqs": int(rows[n]["preempted_seqs"]),
            "csv_wall_s": float(rows[n]["wall_clock_s"]),
            "gap_s": float(round(F(rows[n]["wall_clock_s"]) - sum(durations), 2)),
        }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    print(f"blocks {blocks}, limit {limit} sequences of {BLOCKS_PER_SEQ} blocks, {prompt_fit} prompts fit")
    print("block staircase:", stairs)
    for n, d in out["runs"].items():
        print(n, d)
    return 0


if __name__ == "__main__":
    sys.exit(main())
