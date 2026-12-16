#!/usr/bin/env python3
"""B4 route 1: expected values of the confirming serving metric, from the B1/B2 route-1 results.

Primary metric: the running-requests gauge (vLLM `vllm:num_requests_running`; engine ASSUMED vLLM).
Companion: the preemption counter (exposed as `vllm:num_preemptions_total`). Names are checked in
partB/sources/vllm_metrics_2026-12-14.md.

The output keeps two things apart:
- "observed_in_csv": values the benchmark log actually contains (it has no serving counter);
- "predicted_metric": what the gauge and counter would show if the B2 mechanism holds. These are
  CALCULATED predictions, not measurements. Revised after VER-009: the gauge is not flat at 25. Preemption
  needs at least 26 resident, so it peaks at 26-29 (29 full prompts fit), steps down as the KV grows, reaches
  25 just before wave 1 completes, then drops to N - 25.

Usage (from starter_kit/):
  submission/.venv/bin/python submission/partB/scripts/b4_metric.py --csv bench/bench_log.csv \
    --capacity submission/partB/results/B1-CALC-001/capacity/capacity.json --out <dir>/b4.json
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import sys
from pathlib import Path

SEQ_TOKENS = 3584 + 512          # prompt + generated tokens of one long request
FOCUS = (16, 24, 32, 48)         # runs B4 asks about


def _load_b2():
    path = Path(__file__).resolve().parent / "b2_anomaly.py"
    spec = importlib.util.spec_from_file_location("b2_anomaly_for_b4", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


b2 = _load_b2()


def wave1_floor(n: int, concurrency: int) -> int:
    """Running requests just before wave 1 completes: all n if they fit, else the full-length limit (25)."""
    if concurrency <= 0:
        raise ValueError("concurrency must be positive")
    return min(n, concurrency)


def peak_range(n: int, concurrency: int, prompt_fit: int) -> list[int]:
    """Expected early peak of the running gauge. If n > concurrency, preemption (seen in the CSV) needs at
    least concurrency + 1 resident, and memory holds at most prompt_fit full prompts. Else n."""
    if n <= concurrency:
        return [n, n]
    return [concurrency + 1, min(n, prompt_fit)]


def staircase(capacity_tokens: int, prompt: int = 3584, gen: int = 512) -> list[dict]:
    """How many sequences fit as all grow one token per decode step: [{running, first_step, last_step}]."""
    out: list[dict] = []
    for t in range(gen + 1):
        k = capacity_tokens // (prompt + t)
        if out and out[-1]["running"] == k:
            out[-1]["last_step"] = t
        else:
            out.append({"running": k, "first_step": t, "last_step": t})
    return out


def level_at_step(stairs: list[dict], step: int) -> int:
    """Running count at a given decode step of the staircase."""
    return next(s["running"] for s in stairs if s["first_step"] <= step <= s["last_step"])


def min_preemption_events(n: int, concurrency: int) -> int:
    """Lower bound on the counter's increase, IF the CSV's preempted_seqs counts engine preemptions: every
    request beyond the limit preempted at least once. A request can be preempted more than once."""
    return max(0, n - concurrency)


def itl_implied_running(rows: dict[int, dict[str, float]], n: int) -> float:
    """Running count implied by the observed ITL p50 through the unpreempted-run ITL fit (E-054)."""
    unpre = [k for k, r in rows.items() if r["preempted_seqs"] == 0]
    a, b = b2.linear_fit([float(k) for k in unpre], [rows[k]["itl_ms_p50"] for k in unpre])
    return (rows[n]["itl_ms_p50"] - a) / b


def predict(rows: dict[int, dict[str, float]], n: int, concurrency: int, prompt_fit: int,
            stairs: list[dict]) -> dict:
    """Predicted gauge shape and counter for one run of n identical long requests."""
    lo, hi = peak_range(n, concurrency, prompt_fit)
    ws = b2.waves(n, concurrency)
    phases = [{"wave": i + 1, "requests": w, "duration_s": round(b2.interp_wall(rows, w), 2)} for i, w in enumerate(ws)]
    out = {"kv_demand_tokens": n * SEQ_TOKENS, "fits": n <= concurrency, "peak_running_range": [lo, hi],
           "running_before_wave1_ends": wave1_floor(n, concurrency),
           "waiting_during_wave1_range": [n - hi, n - wave1_floor(n, concurrency)],
           "two_wave_phases_model": phases,
           "predicted_end_s": round(sum(ph["duration_s"] for ph in phases), 2),
           "preemptions_total_increase_at_least_if_csv_is_engine_count": min_preemption_events(n, concurrency)}
    if n > concurrency:
        out["staircase_wave1"] = stairs
        out["running_at_median_decode_step"] = level_at_step(stairs, 256)
        out["itl_implied_running"] = round(itl_implied_running(rows, n), 2)
        out["running_after_wave1"] = n - concurrency
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--csv", type=Path, required=True)
    ap.add_argument("--capacity", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args(argv)
    if args.out.exists():
        ap.error(f"{args.out} exists; refusing to overwrite")
    tokens = json.loads(args.capacity.read_text(encoding="utf-8"))["result"]["token_capacity"]
    concurrency = tokens // SEQ_TOKENS
    prompt_fit = tokens // 3584
    stairs = staircase(tokens)
    rows = b2.long_rows(args.csv)

    observed = {n: {"wall_clock_s": rows[n]["wall_clock_s"], "preempted_seqs": int(rows[n]["preempted_seqs"]),
                    "n_minus_preempted": int(n - rows[n]["preempted_seqs"]),
                    "kv_cache_util_peak": rows[n]["kv_cache_util"]} for n in FOCUS}
    predicted = {n: predict(rows, n, concurrency, prompt_fit, stairs) for n in FOCUS}
    for n in FOCUS:
        predicted[n]["gap_vs_observed_wall_s"] = round(rows[n]["wall_clock_s"] - predicted[n]["predicted_end_s"], 2)

    result = {"engine_assumption": "vLLM (spec names max_model_len, gpu_memory_utilization; engine not named)",
              "primary_metric": "vllm:num_requests_running (Gauge; same name in V0 and V1)",
              "companion_metric": "vllm:num_preemptions_total as scraped (V1 code name vllm:num_preemptions)",
              "token_capacity": tokens, "concurrency": concurrency, "prompt_fit": prompt_fit,
              "observed_in_csv": observed, "predicted_metric": predicted}
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")

    print("staircase (all sequences growing together):",
          ", ".join(f"{s['running']} for steps {s['first_step']}-{s['last_step']}" for s in stairs))
    print(f"{'N':>3} {'peak':>7} {'end-w1':>6} {'waiting w1':>10} {'after w1':>8} {'two-wave model s':>18} "
          f"{'end s':>7} {'wall s':>7} {'gap s':>6} {'preempt>=':>9} {'csv':>4}")
    for n in FOCUS:
        d = predicted[n]
        ph = " + ".join(f"{x['duration_s']}" for x in d["two_wave_phases_model"])
        print(f"{n:>3} {'-'.join(map(str, d['peak_running_range'])):>7} {d['running_before_wave1_ends']:>6} "
              f"{'-'.join(map(str, d['waiting_during_wave1_range'])):>10} {d.get('running_after_wave1', 0):>8} "
              f"{ph:>18} {d['predicted_end_s']:>7} {observed[n]['wall_clock_s']:>7} {d['gap_vs_observed_wall_s']:>6} "
              f"{d['preemptions_total_increase_at_least_if_csv_is_engine_count']:>9} {observed[n]['preempted_seqs']:>4}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
