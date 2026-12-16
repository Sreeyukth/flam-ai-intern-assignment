#!/usr/bin/env python3
"""B2 route 1: the long-prompt throughput anomaly, tested against the B1 KV-capacity hypothesis.

Measured (straight from bench_log.csv, P=3584 runs): wall time, generated tokens, goodput, kv_cache_util,
preempted_seqs, TTFT p50, ITL p50. The log has no running/waiting-request columns.
Calculated from the log (labelled as such): marginal wall time per added request; a single-wave lower bound
per request (TTFT + (G-1) * ITL, medians); a linear ITL(N) fit on the unpreempted runs and the batch size
the observed ITL implies; a two-wave model; concurrency-cap and fp8-KV predictions.
Theory inputs come from B1 (capacity.json): KV capacity in tokens and blocks, bytes per token, weights.

Usage (from starter_kit/):
  submission/.venv/bin/python submission/partB/scripts/b2_anomaly.py --csv bench/bench_log.csv \
    --capacity submission/partB/results/B1-CALC-001/capacity/capacity.json --out <dir>/b2.json
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import sys
from pathlib import Path

PROMPT, GEN = 3584, 512
BANDWIDTH = 300e9          # B/s, model_spec "memory bandwidth (peak)"
BLOCK = 16                 # tokens per paged block (ASSUMED, as in B1)


def long_rows(path: Path) -> dict[int, dict[str, float]]:
    """P=3584 runs keyed by num_requests."""
    with path.open(encoding="utf-8", newline="") as fh:
        rows = {int(r["num_requests"]): {k: float(v) for k, v in r.items()}
                for r in csv.DictReader(fh) if int(r["prompt_len"]) == PROMPT}
    if not rows:
        raise ValueError("no prompt_len=3584 rows")
    return rows


def goodput(r: dict[str, float]) -> float:
    """Generated tokens per wall-clock second (B3 definition)."""
    return r["num_requests"] * r["gen_len"] / r["wall_clock_s"]


def single_wave_bound(r: dict[str, float]) -> float:
    """Seconds one median request needs if it never waits: TTFT + (G-1) * ITL (both p50)."""
    return r["ttft_ms_p50"] / 1000 + (r["gen_len"] - 1) * r["itl_ms_p50"] / 1000


def linear_fit(xs: list[float], ys: list[float]) -> tuple[float, float]:
    """Ordinary least squares y = a + b x (closed form)."""
    n = len(xs)
    if n < 2:
        raise ValueError("need at least two points")
    mx, my = sum(xs) / n, sum(ys) / n
    b = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sum((x - mx) ** 2 for x in xs)
    return my - b * mx, b


MAX_EXTRAPOLATION = 1      # requests beyond the largest unpreempted run (24) we allow, flagged as extrapolated


def interp_wall(rows: dict[int, dict[str, float]], n: int) -> float:
    """Wall time of an unpreempted run of n requests: measured, or linear between measured unpreempted runs;
    up to MAX_EXTRAPOLATION requests past the largest one, the last segment is extended (extrapolated)."""
    pts = sorted((k, r["wall_clock_s"]) for k, r in rows.items() if r["preempted_seqs"] == 0)
    if n in dict(pts):
        return dict(pts)[n]
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        if x0 < n < x1:
            return y0 + (y1 - y0) * (n - x0) / (x1 - x0)
    (x0, y0), (x1, y1) = pts[-2], pts[-1]
    if x1 < n <= x1 + MAX_EXTRAPOLATION:
        return y1 + (y1 - y0) * (n - x1) / (x1 - x0)
    raise ValueError(f"{n} outside the measured unpreempted range {pts[0][0]}..{pts[-1][0]} (+{MAX_EXTRAPOLATION})")


def uses_extrapolation(rows: dict[int, dict[str, float]], n: int, cap: int) -> bool:
    """True when a wave is larger than every measured unpreempted run."""
    largest = max(k for k, r in rows.items() if r["preempted_seqs"] == 0)
    return any(w > largest for w in waves(n, cap))


def waves(n: int, cap: int) -> list[int]:
    """Requests per wave when at most `cap` run at once and identical requests finish together."""
    if cap <= 0:
        raise ValueError("cap must be positive")
    return [cap] * (n // cap) + ([n % cap] if n % cap else [])


def wave_time(rows: dict[int, dict[str, float]], n: int, cap: int) -> float:
    """Predicted completion time: sum of the (interpolated) unpreempted wall time of each wave."""
    return sum(interp_wall(rows, w) for w in waves(n, cap))


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--csv", type=Path, required=True)
    ap.add_argument("--capacity", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args(argv)
    if args.out.exists():
        ap.error(f"{args.out} exists; refusing to overwrite")
    cap_json = json.loads(args.capacity.read_text(encoding="utf-8"))
    res = cap_json["result"]
    tokens, blocks, bpt = res["token_capacity"], res["block_capacity"], res["kv_bytes_per_token"]
    concurrency = tokens // (PROMPT + GEN)                                   # 25 (B1)
    rows = long_rows(args.csv)
    ns = sorted(rows)

    measured = [{"N": n, "wall_s": rows[n]["wall_clock_s"], "generated_tokens": n * GEN,
                 "goodput": round(goodput(rows[n]), 2), "kv_cache_util": rows[n]["kv_cache_util"],
                 "preempted_seqs": int(rows[n]["preempted_seqs"]), "ttft_p50_ms": rows[n]["ttft_ms_p50"],
                 "itl_p50_ms": rows[n]["itl_ms_p50"], "e2e_p95_s": rows[n]["e2e_ms_p95"] / 1000} for n in ns]
    marginal = [{"from": a, "to": b, "s_per_added_request": round((rows[b]["wall_clock_s"] - rows[a]["wall_clock_s"]) / (b - a), 3)}
                for a, b in zip(ns, ns[1:])]
    bound = [{"N": n, "single_wave_s": round(single_wave_bound(rows[n]), 2),
              "wall_over_bound": round(rows[n]["wall_clock_s"] / single_wave_bound(rows[n]), 2)} for n in ns]

    unpre = [n for n in ns if rows[n]["preempted_seqs"] == 0]
    a, b = linear_fit(unpre, [rows[n]["itl_ms_p50"] for n in unpre])
    itl = {"fit_on": unpre, "intercept_ms": round(a, 3), "slope_ms_per_seq": round(b, 4),
           "predicted_if_all_ran": {n: round(a + b * n, 1) for n in (25, 32, 48)},
           "observed": {n: rows[n]["itl_ms_p50"] for n in ns if rows[n]["preempted_seqs"] > 0},
           "implied_running": {n: round((rows[n]["itl_ms_p50"] - a) / b, 1) for n in ns if rows[n]["preempted_seqs"] > 0}}
    # memory-bandwidth reading of the fit (CALCULATED): weights read once per step, KV of each sequence per step
    avg_ctx = PROMPT + GEN / 2
    ideal = {"weights_ms": res["weight_bytes"] / BANDWIDTH * 1e3,
             "kv_ms_per_seq": avg_ctx * bpt / BANDWIDTH * 1e3}
    ideal["efficiency_intercept"] = round(ideal["weights_ms"] / a, 3)
    ideal["efficiency_slope"] = round(ideal["kv_ms_per_seq"] / b, 3)

    two_wave = {n: {"waves": waves(n, concurrency), "predicted_s": round(wave_time(rows, n, concurrency), 2),
                    "observed_s": rows[n]["wall_clock_s"], "extrapolated": uses_extrapolation(rows, n, concurrency)} for n in ns if rows[n]["preempted_seqs"] > 0}
    for n, d in two_wave.items():
        d["unexplained_s"] = round(d["observed_s"] - d["predicted_s"], 2)
        d["unexplained_frac"] = round(d["unexplained_s"] / d["observed_s"], 3)

    cap_pred = {}
    for c in (24, 25):
        for n in (32, 48):
            t = wave_time(rows, n, c)
            cap_pred[f"cap{c}_N{n}"] = {"waves": waves(n, c), "predicted_s": round(t, 2),
                                        "extrapolated": uses_extrapolation(rows, n, c),
                                        "predicted_goodput": round(n * GEN / t, 2),
                                        "observed_goodput": round(goodput(rows[n]), 2),
                                        "change_vs_observed": round((n * GEN / t) / goodput(rows[n]) - 1, 4)}

    # fp8 KV (CALCULATED, low confidence): KV bytes halve, so the KV part of the ITL slope halves; prefill
    # and other non-decode time per request taken from the N=24 run and scaled linearly with N.
    other_per_req = (rows[24]["wall_clock_s"] - (GEN - 1) * rows[24]["itl_ms_p50"] / 1000) / 24
    itl_fp8_48 = a + (b / 2) * 48
    t_fp8 = 48 * other_per_req + (GEN - 1) * itl_fp8_48 / 1000
    fp8 = {"capacity_tokens": cap_json["sensitivity"]["kv_fp8"]["token_capacity"],
           "concurrency": cap_json["sensitivity"]["kv_fp8"]["token_capacity"] // (PROMPT + GEN),
           "itl_48_ms": round(itl_fp8_48, 1), "non_decode_s_per_request": round(other_per_req, 3),
           "predicted_s_N48": round(t_fp8, 1), "predicted_goodput_N48": round(48 * GEN / t_fp8, 1),
           "change_vs_observed": round((48 * GEN / t_fp8) / goodput(rows[48]) - 1, 3)}

    seq_blocks = math.ceil((PROMPT + GEN) / BLOCK)
    util = {"blocks_total": blocks, "blocks_per_full_seq": seq_blocks, "blocks_per_prompt": math.ceil(PROMPT / BLOCK),
            "full_seqs": blocks // seq_blocks, "util_25_full": round(25 * seq_blocks / blocks, 4),
            "free_blocks_at_25_full": blocks - 25 * seq_blocks,
            "util_right_after_preempting_one_seq": [round(1 - m / blocks, 4) for m in (math.ceil(PROMPT / BLOCK), seq_blocks)]}

    out = {"rows_used": "bench_log.csv file lines 9-14 (P=3584); focus N=16, 24, 32, 48",
           "theory": {"token_capacity": tokens, "full_seq_concurrency": concurrency, "block_capacity": blocks},
           "measured": measured, "calculated": {"marginal_wall": marginal, "single_wave_bound": bound,
           "itl_fit": itl, "bandwidth_reading": ideal, "two_wave_model": two_wave, "cap_predictions": cap_pred,
           "fp8_prediction": fp8, "utilisation_blocks": util}}
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")

    print("MEASURED (P=3584)\n   N  wall_s  gen_tok  goodput  util  preempt  ttft_ms  itl_ms  e2e_p95_s")
    for m in measured:
        print(f"  {m['N']:2d} {m['wall_s']:7.2f} {m['generated_tokens']:8d} {m['goodput']:8.1f}  {m['kv_cache_util']:.2f}"
              f"  {m['preempted_seqs']:6d}  {m['ttft_p50_ms']:7.1f} {m['itl_p50_ms']:7.2f}  {m['e2e_p95_s']:8.2f}")
    print("\nCALCULATED from the log")
    for d in marginal:
        print(f"  wall per added request {d['from']:2d}->{d['to']:2d}: {d['s_per_added_request']:.2f} s")
    for d in bound:
        print(f"  N={d['N']:2d} single-wave bound {d['single_wave_s']:6.2f} s; wall/bound {d['wall_over_bound']:.2f}")
    print(f"  ITL fit on N={unpre}: {a:.2f} + {b:.3f}*N ms; if all ran: {itl['predicted_if_all_ran']}; "
          f"observed {itl['observed']}; implied running {itl['implied_running']}")
    print(f"  bandwidth reading: weights {ideal['weights_ms']:.1f} ms/step (fit {a:.1f}, eff {ideal['efficiency_intercept']}); "
          f"KV {ideal['kv_ms_per_seq']:.3f} ms/seq (fit {b:.3f}, eff {ideal['efficiency_slope']})")
    for n, d in two_wave.items():
        print(f"  two-wave model N={n}: waves {d['waves']} -> {d['predicted_s']} s vs observed {d['observed_s']} s "
              f"(unexplained {d['unexplained_s']} s, {d['unexplained_frac']:.1%})")
    for k, d in cap_pred.items():
        print(f"  {k}: waves {d['waves']} -> {d['predicted_s']} s, goodput {d['predicted_goodput']} vs observed "
              f"{d['observed_goodput']} ({d['change_vs_observed']:+.1%})")
    print(f"  fp8 KV N=48: concurrency {fp8['concurrency']}, ITL {fp8['itl_48_ms']} ms, {fp8['predicted_s_N48']} s, "
          f"goodput {fp8['predicted_goodput_N48']} ({fp8['change_vs_observed']:+.1%})  [low confidence]")
    print(f"  blocks: {util}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
