#!/usr/bin/env python3
"""B3 route B, separate from scripts/goodput.py (imports nothing from it) and blind to wall_clock_s.

If reported_tok_s counts prompt + generated tokens over the same interval, the generated share of it is
gen_len / (prompt_len + gen_len), so goodput = reported_tok_s * gen_len / (prompt_len + gen_len). This
route reads only the columns reported_tok_s, prompt_len, gen_len (and batch_size to label rows); it never
reads wall_clock_s, so agreement with route A is a second data path, not a recomputation.

Usage (from starter_kit/):
  submission/.venv/bin/python submission/partB/calculations/goodput_check.py --csv bench/bench_log.csv --out <dir>/goodput_check.json
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from decimal import Decimal
from pathlib import Path

USED = ("batch_size", "prompt_len", "gen_len", "reported_tok_s")


def goodput_from_counter(reported: Decimal, prompt: int, gen: int) -> Decimal:
    """Generated-token share of a prompt+gen throughput counter."""
    if prompt + gen <= 0:
        raise ValueError("prompt_len + gen_len must be positive")
    return reported * gen / (prompt + gen)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--csv", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args(argv)
    if args.out.exists():
        ap.error(f"{args.out} exists; refusing to overwrite")
    rows = []
    with args.csv.open(encoding="utf-8", newline="") as fh:
        for r in csv.DictReader(fh):
            sub = {k: r[k] for k in USED}                      # nothing else is read
            g = goodput_from_counter(Decimal(sub["reported_tok_s"]), int(sub["prompt_len"]), int(sub["gen_len"]))
            rows.append({"batch_size": int(sub["batch_size"]), "prompt_len": int(sub["prompt_len"]),
                         "gen_len": int(sub["gen_len"]), "reported_tok_s": sub["reported_tok_s"],
                         "goodput_tok_s": str(g)})
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps({"columns_read": list(USED), "runs": rows}, indent=2) + "\n", encoding="utf-8")
    for r in rows:
        print(f"bs {r['batch_size']:3d} P {r['prompt_len']:5d}  {r['reported_tok_s']:>7} * {r['gen_len']}/"
              f"{r['prompt_len'] + r['gen_len']} = {Decimal(r['goodput_tok_s']):.3f} tok/s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
