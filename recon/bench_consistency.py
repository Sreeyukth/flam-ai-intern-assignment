#!/usr/bin/env python3
"""RECON-003: internal-consistency check of bench/bench_log.csv.

Read-only. For every row, recomputes candidate definitions of throughput from
other columns so we can see which one the harness's `reported_tok_s` matches:

  all_tok_s  = (prompt_len + gen_len) * num_requests / wall_clock_s
  gen_tok_s  = gen_len * num_requests / wall_clock_s
  decode_est = (ttft_ms_p50 + (gen_len - 1) * itl_ms_p50) / 1000   [seconds]

and prints wall_clock_s next to e2e_ms_p95 (seconds) for comparison.
This is a reconnaissance check, not the B3 analysis. Standard library only.

Usage:
    python3 submission/recon/bench_consistency.py bench/bench_log.csv
"""

from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("csv_path", type=Path)
    args = ap.parse_args(argv)

    with args.csv_path.open(newline="") as f:
        rows = list(csv.DictReader(f))
    empty = sum(1 for r in rows for v in r.values() if v is None or v.strip() == "")
    print(f"rows={len(rows)} columns={len(rows[0])} empty_cells={empty}")
    print(f"{'bs':>3}{'P':>6}{'G':>5}{'reported':>10}{'all_tok_s':>11}{'gen_tok_s':>11}"
          f"{'decode_est_s':>14}{'wall_s':>8}{'e2e_p95_s':>11}")
    for r in rows:
        bs, p, g, n = (int(r[k]) for k in ("batch_size", "prompt_len", "gen_len", "num_requests"))
        wall = float(r["wall_clock_s"])
        est = (float(r["ttft_ms_p50"]) + (g - 1) * float(r["itl_ms_p50"])) / 1000
        print(f"{bs:>3}{p:>6}{g:>5}{float(r['reported_tok_s']):>10.1f}"
              f"{(p + g) * n / wall:>11.1f}{g * n / wall:>11.1f}"
              f"{est:>14.2f}{wall:>8.2f}{float(r['e2e_ms_p95']) / 1000:>11.2f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
