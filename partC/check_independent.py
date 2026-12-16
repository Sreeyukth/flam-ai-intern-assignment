"""Independent second route for the Part C headline numbers (protocol section 4.1).

Shares no code with calculations.py. Where calculations.py searches or composes, this file uses
different methods:
- Binomial tails: log-space terms from math.lgamma (calculations.py uses math.comb).
- Win thresholds: closed-form score-test inversion. The Wilson lower bound exceeds b exactly when
  k/n - b > z * sqrt(b(1-b)/n), so the threshold is floor(n*b + z*sqrt(n*b*(1-b))) + 1.
- Minimum n for a Wilson bound on a fractional rate: n > z^2 b (1-b) / (p-b)^2.
- Whole-count n: scan downward for the last failing n (calculations.py scans upward with a window).
- Two-stage screen: full enumeration of (stage-1 wins, stage-2 wins) and of (stage-1 flags, stage-2
  flags) pairs (calculations.py sums conditional tails).
- Schedule: per-tier arithmetic written out, not a generic block placer.
- LoRA parameters: summed over an explicit list of adapted matrix shapes; memory from element counts.
- KV pool re-derived from the spec inputs, not read from the Part B result.
- Bench ITL: parsed by splitting lines, not with the csv module.
- C-FIX-002 (VER-011 corrections): pass probability over n by a downward scan for the last failing n;
  the day-1 language-selection effect by enumerating both languages' win counts as pairs
  (calculations.py uses the distribution of the maximum); the week-1 spot-check rate in exact fractions;
  one-sided exact sample sizes by a downward scan; the G5 output test with math.comb-free log terms.
- VER-013 corrections: within-gate correlation by a beta-binomial pmf built from the term ratio
  recursion (calculations.py uses log-beta functions); round(n/9) repeats in exact fractions; the
  full-tier rows, the n = 299 knife edge and the end-to-end product from this file's own tier plan,
  enumeration and complete metric.
Inputs are read from the same config and result files; only the arithmetic differs.

Run from the starter_kit root:
    python submission/partC/check_independent.py
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from fractions import Fraction
from pathlib import Path

Z = 1.959963984540054
Z2 = Z ** 2


def log_pmf(k: int, n: int, p: float) -> float:
    """log P(X = k) via lgamma."""
    return (math.lgamma(n + 1) - math.lgamma(k + 1) - math.lgamma(n - k + 1)
            + k * math.log(p) + (n - k) * math.log1p(-p))


def tail_le(k: int, n: int, p: float) -> float:
    """P(X <= k) by summing exp(log terms)."""
    if k < 0:
        return 0.0
    return min(1.0, sum(math.exp(log_pmf(i, n, p)) for i in range(0, min(k, n) + 1)))


def tail_ge(k: int, n: int, p: float) -> float:
    """P(X >= k) by summing the upper terms directly."""
    if k <= 0:
        return 1.0
    return min(1.0, sum(math.exp(log_pmf(i, n, p)) for i in range(k, n + 1)))


def win_threshold(n: int, b: float) -> int:
    """Smallest k with Wilson lower bound > b (score-test inversion)."""
    return math.floor(n * b + Z * math.sqrt(n * b * (1 - b))) + 1


def n_crossing(p: float, b: float) -> int:
    """Smallest integer n with n > z^2 b(1-b)/(p-b)^2 (score-test inversion)."""
    return int(Z2 * b * (1 - b) / (p - b) ** 2) + 1


def wilson_upper(k: int, n: int) -> float:
    """Wilson upper bound, written from the quadratic's larger root."""
    a = n + Z2
    bq = -(2 * k + Z2)
    c = k * k / n
    return (-bq + math.sqrt(bq * bq - 4 * a * c)) / (2 * a)


def whole_count_n(rate: float, cap: float, n_hi: int = 3000) -> int:
    """One more than the largest n <= n_hi at which ceil(rate*n) flags miss the Wilson bound."""
    for n in range(n_hi, 0, -1):
        if wilson_upper(math.ceil(rate * n - 1e-9), n) >= cap:
            return n + 1
    return 1


def exact_flags_allowed(n: int, cap: float, alpha: float) -> int:
    """Largest c with P(X <= c | cap) <= alpha."""
    best = -1
    for c in range(0, n + 1):
        if tail_le(c, n, cap) <= alpha:
            best = c
        else:
            break
    return best


def kill_flags(n: int, q0: float, alpha: float) -> int:
    """Smallest k with P(X >= k | q0) <= alpha."""
    return next(k for k in range(n + 2) if tail_ge(k, n, q0) <= alpha)


def two_stage_enum(p: float, n1: int, go1: int, stop: int, go2: int,
                   q: float | None, kf1: int, kf2: int) -> float:
    """P(go) by enumerating both stages' win counts and flag counts."""
    pw = [math.exp(log_pmf(k, n1, p)) for k in range(n1 + 1)]
    if q is None:
        ok1, ok2 = 1.0, 1.0
    else:
        pf = [math.exp(log_pmf(f, n1, q)) for f in range(n1 + 1)]
        ok1 = sum(pf[f] for f in range(n1 + 1) if f < kf1)
        ok2 = sum(pf[f1] * pf[f2] for f1 in range(n1 + 1) for f2 in range(n1 + 1)
                  if f1 < kf1 and f1 + f2 < kf2)
    go = sum(pw[k] for k in range(go1, n1 + 1)) * ok1
    for k1 in range(stop + 1, go1):
        go += pw[k1] * sum(pw[k2] for k2 in range(n1 + 1) if k1 + k2 >= go2) * ok2
    return go


def power_n(q: float, cap: float, alpha: float, power: float) -> int:
    """Smallest n where a candidate at q passes the exact meaning bound with >= power."""
    n = 1
    while True:
        c = exact_flags_allowed(n, cap, alpha)
        if c >= 0 and tail_le(c, n, q) >= power:
            return n
        n += 1


def joint_pass(n: int, p: float, q: float, cap: float, alpha: float) -> float:
    """P(wins and meaning pass) at n with both thresholds for this n; 0 if no count can pass."""
    c = exact_flags_allowed(n, cap, alpha)
    w = win_threshold(n, 0.5)
    if c < 0 or w > n:
        return 0.0
    return tail_ge(w, n, p) * tail_le(c, n, q)


def whole_repeats(n: int, dup: float, rule: str = "floor") -> int:
    """Blind repeats for n unique items, in exact fractions: floor (or round) of n * dup / (1 - dup)."""
    d = Fraction(str(dup))
    x = Fraction(n) * d / (1 - d)
    return math.floor(x + Fraction(1, 2)) if rule == "round" else math.floor(x)


def bb_pmfs(n: int, m: float, rho: float) -> list[float]:
    """Beta-binomial pmf for k = 0..n (mean m, intra-class correlation rho) by the term-ratio recursion."""
    if rho == 0:
        return [math.exp(log_pmf(k, n, m)) for k in range(n + 1)]
    a = m * (1 - rho) / rho
    b = (1 - m) * (1 - rho) / rho
    terms = [1.0]
    for k in range(n):
        terms.append(terms[-1] * (n - k) / (k + 1) * (k + a) / (n - k - 1 + b))
    z = sum(terms)
    return [x / z for x in terms]


def complete_metric(n: int, v: dict, p: float, q: float, a: float, s: float) -> dict:
    """All four day-19 gates at n: probabilities, their product and the Bonferroni lower bound."""
    c = exact_flags_allowed(n, v["capm"], v["alpha"])
    w = win_threshold(n, 0.5)
    reps = whole_repeats(n, v["dup"], v.get("rule", "floor"))
    if c < 0 or w > n or reps == 0:
        return {"product": 0.0, "bound": 0.0}
    need = math.ceil(Fraction(str(v["agree_min"])) * reps)
    errs = math.floor((1 - Fraction(str(v["script_min"]))) * v["script_n"])
    probs = [tail_ge(w, n, p), tail_le(c, n, q), tail_ge(need, reps, a), tail_le(errs, v["script_n"], 1 - s)]
    prod = 1.0
    for x in probs:
        prod *= x
    return {"wins": w, "flags": c, "repeats": reps, "agree_need": need, "script_errs": errs,
            "parts": probs, "product": prod, "bound": max(0.0, 1 - sum(1 - x for x in probs))}


def good_ns(v: dict) -> list[int]:
    """Every n up to the target whose complete-metric bound at the planning values reaches the power target."""
    return [n for n in range(1, v["n_target"] + 1)
            if complete_metric(n, v, v["p"], v["q"], v["a_plan"], v["s_plan"])["bound"] >= v["power"]]


def tier_plan(tier: str, rate: float, v: dict) -> dict | None:
    """One tier at one rate, written out (worst case: every conditional round runs); None if infeasible."""
    def h(items: float) -> float:
        return items / (1 - v["dup"]) / rate
    langs = 1 if tier.startswith("one_language") else 2
    screened = 1 if tier == "one_language_single_screen" else 2
    w1 = v["calib"] + h(screened * v["n_screen"])
    if w1 > v["cap"] + 1e-9:
        return None
    s2 = h(langs * v["n_screen"])
    w2 = 0.0
    if w1 + s2 <= v["cap"] + 1e-9:
        w1 += s2
        day = 3
    else:
        w2 += s2
        day = 8
    if tier == "full":
        if h(2 * v["n_spot"]) > v["cap"] - w2 + 1e-9:
            return None
        w2 += h(2 * v["n_spot"])
        if h(2 * v["n_adapter"]) > v["cap"] - w2 + 1e-9:
            return None
        w2 += h(2 * v["n_adapter"])
    if w2 > v["cap"] + 1e-9:
        return None
    room = (v["cap"] - w2) + (v["cap"] - v["launch"])
    afford = min(v["n_target"], math.floor(room * rate * (1 - v["dup"]) / langs + 1e-9))
    usable = [m for m in v["good_ns"] if m <= afford]
    if not usable:
        return None
    n = usable[-1]
    pp = complete_metric(n, v, v["p"], v["q"], v["a_plan"], v["s_plan"])["bound"]
    total = w1 + w2 + h(langs * n) + v["launch"]
    return {"tier": tier, "n_afford": afford, "n_final": n, "wins": win_threshold(n, 0.5),
            "flags": exact_flags_allowed(n, v["capm"], v["alpha"]), "pass": round(pp, 4),
            "total_hours": round(total, 3), "stage2_day": day}


TIERS = ("full", "no_adapter", "one_language", "one_language_single_screen")


def schedule(rate: float, v: dict) -> dict:
    """First feasible tier at this rate."""
    for tier in TIERS:
        plan = tier_plan(tier, rate, v)
        if plan:
            return plan
    return {"tier": None}


def last_failing_n(pred, n_hi: int) -> int:
    """Largest n <= n_hi where pred(n) is False (0 if none): a downward scan."""
    for n in range(n_hi, 0, -1):
        if not pred(n):
            return n
    return 0


def selected_go_pairs(p: float, n1: int, go1: int, stop: int, go2: int) -> float:
    """P(screen go, wins only) for the better of two languages, enumerating both win counts as pairs."""
    pw = [math.exp(log_pmf(k, n1, p)) for k in range(n1 + 1)]
    sf = [sum(pw[j] for j in range(k, n1 + 1)) for k in range(n1 + 2)]
    total = 0.0
    for a in range(n1 + 1):
        for b in range(n1 + 1):
            m = max(a, b)
            if m >= go1:
                g = 1.0
            elif m > stop:
                need = go2 - m
                g = sf[need] if 0 <= need <= n1 else (1.0 if need < 0 else 0.0)
            else:
                g = 0.0
            total += pw[a] * pw[b] * g
    return total


def min_rate_spot_week1(v: dict) -> int:
    """Smallest whole rate with calibration + both screen stages + spot-check <= weekly cap (exact)."""
    judg = Fraction(4 * v["n_screen"] + 2 * v["n_spot"]) / (1 - Fraction(str(v["dup"])))
    r = 1
    while Fraction(v["calib"]) + judg / r > v["cap"]:
        r += 1
    return r


def g5_output_pass(m_adapter: int, m_base: int, batch_invariant: bool, alpha: float = 0.05) -> bool:
    """G5b: zero tolerance in batch-invariant mode; else exact conditional test of m_a vs m_b at 1/2."""
    if batch_invariant:
        return m_adapter == 0
    m = m_adapter + m_base
    return m == 0 or tail_ge(m_adapter, m, 0.5) > alpha


def pick(entry: dict, s: str) -> float:
    """Scenario value of a config entry."""
    v = entry["value"]
    return v[s] if isinstance(v, dict) else v


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--config", type=Path, default=Path("submission/partC/config/c_inputs.json"))
    ap.add_argument("--capacity", type=Path,
                    default=Path("submission/partB/results/B1-CALC-001/capacity/capacity.json"))
    ap.add_argument("--parity", type=Path,
                    default=Path("submission/partA/results/A3-EXP-004b/boot/bootstrap.json"))
    ap.add_argument("--bench", type=Path, default=Path("bench/bench_log.csv"))
    a = ap.parse_args(argv)
    cfg = json.loads(a.config.read_text(encoding="utf-8"))
    inp, arch = cfg["inputs"], cfg["main_arch"]
    cap = json.loads(a.capacity.read_text(encoding="utf-8"))["inputs"]
    m = json.loads(a.parity.read_text(encoding="utf-8"))["metrics"]
    langs = ["hin_Deva", "kan_Knda", "tam_Taml", "tel_Telu", "ben_Beng", "mar_Deva"]
    o200k = [m[f"parity|P_primary|{x}|o200k_base"]["point"] for x in langs]
    xlmr = [m[f"parity|P_primary|{x}|xlm-roberta-base"]["point"] for x in langs]
    lines = a.bench.read_text(encoding="utf-8").strip().splitlines()
    col = lines[0].split(",").index("itl_ms_p50")
    itl = [float(row.split(",")[col]) for row in lines[1:]]

    kv_tok = 2 * cap["layers"] * cap["kv_heads"] * cap["head_dim"] * cap["kv_bytes_per_elem"]
    pool = (cap["gpu_gb"] * cap["gpu_memory_utilization"] - cap["params"] * 2 / 1e9 - cap["overhead_gb"]) * 1e9
    weights = cap["params"] * 2
    N = inp["main_params"]["value"]
    out: dict = {}
    for s in ("low", "medium", "high"):
        r = {}
        hours = pick(inp["reviewer_hours_per_week"], s) * pick(inp["reviewer_weeks_before_review"], s)
        rate = pick(inp["judgments_per_hour"], s)
        dup = pick(inp["duplicate_fraction"], s)
        r["unique_judgments"] = (hours - pick(inp["calibration_hours"], s)) * rate * (1 - dup)
        r["n_win"] = n_crossing(pick(inp["target_win_rate"], s), 0.5)
        mc = pick(inp["meaning_change_assumed"], s)
        r["n_meaning_fractional"] = n_crossing(mc, pick(inp["meaning_cap"], s))
        r["n_meaning_whole"] = whole_count_n(mc, pick(inp["meaning_cap"], s))
        capm_s, a_c = pick(inp["meaning_cap"], s), inp["meaning_cert_alpha"]["value"]
        r["n_meaning_whole_exact"] = 1 + last_failing_n(
            lambda n: tail_le(math.ceil(mc * n - 1e-9), n, capm_s) <= a_c, 3000)

        reply = pick(inp["reply_english_tokens"], s) * sum(o200k) / len(o200k)
        train_tok = pick(inp["sft_pairs"], s) * (2 * reply + pick(inp["prompt_tokens_per_example"], s)) * pick(inp["epochs"], s)
        sec = (pick(inp["lora_flops_per_param_token"], s) * N * train_tok
               / (pick(inp["a100_bf16_dense_tflops"], s) * 1e12 * pick(inp["training_mfu"], s)))
        r["lora_train_gpu_h"] = sec / 3600
        gen_tok = pick(inp["sft_pairs"], s) * pick(inp["generation_oversample"], s) * reply
        step = N * 2 / (pick(inp["a100_bandwidth_gb_s"], s) * 1e9)
        r["generation_gpu_h"] = gen_tok * step / (pick(inp["generation_batch"], s) * pick(inp["generation_efficiency"], s)) / 3600

        tied = pick(inp["tied_embeddings"], s)
        d, L, V = arch["d_model"], arch["layers"], arch["vocab"]
        q_out, kv_out = arch["q_heads"] * arch["head_dim"], arch["kv_heads"] * arch["head_dim"]
        emb = V * d * (1 if tied else 2)
        d_ff = (N - emb - L * (2 * d * q_out + 2 * d * kv_out)) / (L * 3 * d)
        shapes = [(d, q_out), (d, kv_out), (d, kv_out), (q_out, d)]
        if pick(inp["lora_mlp"], s):
            shapes += [(d, d_ff), (d, d_ff), (d_ff, d)]
        r["lora_params"] = L * sum(pick(inp["lora_rank"], s) * (i + o) for i, o in shapes)

        seq, mb = pick(inp["train_seq_len"], s), pick(inp["train_micro_batch"], s)
        elems_stored = L * seq * mb * d
        elems_live = seq * mb * d * pick(inp["live_layer_factor"], s) / 2  # factor is bytes at 2 B/elem
        logit_elems = seq * mb * V
        act = 2 * (elems_stored + elems_live) + logit_elems * pick(inp["logits_bytes_per_elem"], s)
        r["full_ft_total_gb"] = (N * pick(inp["full_ft_bytes_per_param"], s) + act) / 1e9
        r["full_ft_8bit_gb"] = (N * pick(inp["full_ft_8bit_adam_bytes_per_param"], s) + act) / 1e9
        base = (N - emb) * pick(inp["base_weight_bytes_per_param"], s) + emb * pick(inp["embedding_weight_bytes_per_param"], s)
        r["lora_total_gb"] = (base + r["lora_params"] * pick(inp["full_ft_bytes_per_param"], s) + act) / 1e9
        # chunked loss: logits at the chunked-loss bytes per element; headroom against the device
        act_ch = 2 * (elems_stored + elems_live) + logit_elems * inp["chunked_loss_bytes_per_elem"]["value"]
        r["lora_chunked_gb"] = (base + r["lora_params"] * pick(inp["full_ft_bytes_per_param"], s) + act_ch) / 1e9
        r["full_ft_chunked_gb"] = (N * pick(inp["full_ft_bytes_per_param"], s) + act_ch) / 1e9
        r["full_ft_8bit_chunked_gb"] = (N * pick(inp["full_ft_8bit_adam_bytes_per_param"], s) + act_ch) / 1e9
        dev = inp["a100_memory_bytes"]["value"] / 1e9
        r["lora_headroom_80e9"] = dev - r["lora_total_gb"]
        r["lora_headroom_cuda"] = inp["a100_cuda_visible_bytes"]["value"] / 1e9 - r["lora_total_gb"]
        limit = dev * (1 - inp["memory_planning_margin_fraction"]["value"])
        r["fits_margin"] = {"lora": r["lora_total_gb"] <= limit, "lora_chunked": r["lora_chunked_gb"] <= limit,
                            "full_adamw": r["full_ft_total_gb"] <= limit, "full_8bit": r["full_ft_8bit_gb"] <= limit,
                            "full_adamw_chunked": r["full_ft_chunked_gb"] <= limit,
                            "full_8bit_chunked": r["full_ft_8bit_chunked_gb"] <= limit}
        r["adapter_mb"] = r["lora_params"] * 2 / 1e6
        shapes_mb = []
        for t_ in (0, 1):
            e_ = V * d * (2 - t_)
            for mats in (2, 3):
                dff = (N - e_ - L * (2 * d * q_out + 2 * d * kv_out)) / (L * mats * d)
                sh = [(d, q_out), (d, kv_out), (d, kv_out), (q_out, d)]
                if pick(inp["lora_mlp"], s):
                    sh += [(d, dff)] * (mats - 1) + [(dff, d)]
                shapes_mb.append(L * sum(pick(inp["lora_rank"], s) * (i + o) for i, o in sh) * 2 / 1e6)
        r["adapter_mb_range"] = [min(shapes_mb), max(shapes_mb)]
        r["slack_mb"] = (pool - (int(pool / kv_tok) // 4096) * 4096 * kv_tok) / 1e6
        r["seqs_second_full_model"] = int((pool - weights) / kv_tok) // 4096

        per_rewrite = reply * 2 + pick(inp["rewrite_instruction_tokens"], s)
        rw_bytes = (pick(inp["rewriter_params"], s) * 2
                    + pick(inp["rewriter_concurrent_rewrites"], s) * per_rewrite * pick(inp["rewriter_kv_bytes_per_token"], s))
        r["seqs_before"] = int(pool / kv_tok) // 4096
        r["seqs_after"] = int((pool - rw_bytes) / kv_tok) // 4096
        r["first_visible_bench_s"] = [reply * min(itl) / 1000, reply * max(itl) / 1000]
        out[s] = r

    # rewriter candidates at the medium settings
    reply_m = pick(inp["reply_english_tokens"], "medium") * sum(o200k) / len(o200k)
    each = 2 * reply_m + pick(inp["rewrite_instruction_tokens"], "medium")
    conc = pick(inp["rewriter_concurrent_rewrites"], "medium")
    equal = {}
    for s in ("low", "medium", "high"):
        used = pick(inp["rewriter_params"], s) * 2 + conc * each * pick(inp["rewriter_kv_bytes_per_token"], s)
        equal[s] = int((pool - used) / kv_tok) // 4096
    # prompting at medium with the XLM-R proxy
    k, shot, instr = (pick(inp["few_shot_k"], "medium"), pick(inp["shot_english_tokens"], "medium"),
                      pick(inp["instruction_tokens"], "medium"))
    typ = pick(inp["typical_request_tokens"], "medium")
    x_tok = [instr + k * shot * x for x in xlmr]
    x_seq = [int(pool // (kv_tok * (typ + t))) for t in x_tok]

    v = {"dup": inp["duplicate_fraction"]["value"], "calib": inp["calibration_hours_schedule"]["value"],
         "n_screen": inp["n_screen"]["value"], "n_spot": inp["n_spot"]["value"],
         "n_adapter": inp["n_adapter"]["value"], "n_target": inp["n_final_target"]["value"],
         "launch": inp["launch_review_hours"]["value"], "cap": inp["reviewer_hours_per_week"]["value"],
         "p": inp["p_target"]["value"], "q": inp["q_target"]["value"], "capm": inp["meaning_cap"]["value"],
         "alpha": inp["meaning_cert_alpha"]["value"], "power": inp["power_target"]["value"],
         "agree_min": inp["repeat_agreement_min"]["value"], "script_min": inp["language_script_min"]["value"],
         "script_n": inp["script_check_n"]["value"], "a_plan": inp["repeat_agreement_plan"]["value"],
         "s_plan": inp["script_correct_plan"]["value"]}
    v["good_ns"] = good_ns(v)
    qt, capm = inp["q_target"]["value"], inp["meaning_cap"]["value"]
    a_cert, a_scr = inp["meaning_cert_alpha"]["value"], inp["meaning_screen_alpha"]["value"]
    n1, nf, na = v["n_screen"], v["n_target"], v["n_adapter"]
    go1, go2 = win_threshold(n1, 0.5), win_threshold(2 * n1, 0.5)
    kf1, kf2 = kill_flags(n1, qt, a_scr), kill_flags(2 * n1, qt, a_scr)
    stop = inp["screen_stop_max_wins"]["value"]
    wf, cf = win_threshold(nf, 0.5), exact_flags_allowed(nf, capm, a_cert)
    n_min = power_n(qt, capm, a_cert, inp["power_target"]["value"])
    ani = win_threshold(na, inp["adapter_noninferiority_margin"]["value"])
    asu = win_threshold(na, 0.5)
    akf = kill_flags(na, qt, a_scr)
    rules = {
        "screen_go1": go1, "screen_go_pooled": go2, "screen_kill_flags1": kf1, "screen_kill_flags_pooled": kf2,
        "final_wins_needed": wf, "final_flags_allowed": cf, "n_final_min": n_min,
        "adapter_noninferior_wins": ani, "adapter_superior_wins": asu, "adapter_kill_flags": akf,
        "screen_go": {p: two_stage_enum(p, n1, go1, stop, go2, None, kf1, kf2) for p in (0.5, 0.6, 0.65)},
        "final_pass_target": tail_ge(wf, nf, inp["p_target"]["value"]) * tail_le(cf, nf, qt),
        "final_meaning_pass_q05": tail_le(cf, nf, 0.05),
        "case1_screen_go": two_stage_enum(0.5, n1, go1, stop, go2, qt, kf1, kf2),
        "case2_screen_go": two_stage_enum(0.70, n1, go1, stop, go2, 0.10, kf1, kf2),
        "case3_gate_pass": tail_ge(ani, na, 0.5) * tail_le(akf - 1, na, qt),
        "case5_launch_hindi_only": (two_stage_enum(0.70, n1, go1, stop, go2, qt, kf1, kf2)
                                    * tail_ge(wf, nf, 0.70) * tail_le(cf, nf, qt)
                                    * (1 - two_stage_enum(0.5, n1, go1, stop, go2, qt, kf1, kf2)
                                       * tail_ge(wf, nf, 0.5) * tail_le(cf, nf, qt))),
        "old_final_pass_target": tail_ge(120, 200, inp["p_target"]["value"]) * tail_le(3, 200, qt),
        "old_216_table_pass_target": tail_ge(123, 216, inp["p_target"]["value"]) * tail_le(4, 216, qt),
        "old_day3_kill_both_at_half": tail_le(35, 81, 0.5) ** 2,
        "old_day3_kill_at_least_one_at_half": 2 * tail_le(35, 81, 0.5) - tail_le(35, 81, 0.5) ** 2,
        "screen_go_with_meaning": {p: two_stage_enum(p, n1, go1, stop, go2, qt, kf1, kf2)
                                   for p in (0.5, 0.65)},
        "selected_language_go_null": selected_go_pairs(0.5, n1, go1, stop, go2),
        "repeat_needed_per_language": math.ceil(inp["repeat_agreement_min"]["value"] * nf
                                                * v["dup"] / (1 - v["dup"]) - 1e-9),
        "final303_wins": win_threshold(303, 0.5), "final303_flags": exact_flags_allowed(303, capm, a_cert),
        "final303_pass": joint_pass(303, v["p"], qt, capm, a_cert),
    }
    cm = complete_metric(nf, v, v["p"], qt, v["a_plan"], v["s_plan"])
    complete = {"parts": [round(x, 4) for x in cm["parts"]], "product": round(cm["product"], 4),
                "bound": round(cm["bound"], 4), "repeats": cm["repeats"], "agree_need": cm["agree_need"],
                "script_errs": cm["script_errs"]}
    rules["complete_324_p060_bound"] = complete_metric(nf, v, 0.60, qt, v["a_plan"], v["s_plan"])["bound"]
    rules["complete_324_a080_bound"] = complete_metric(nf, v, v["p"], qt, 0.80, v["s_plan"])["bound"]
    a_ = 0.75  # break-even by an upward scan in steps of 1e-4 (calculations.py bisects)
    while complete_metric(nf, v, v["p"], qt, a_, v["s_plan"])["bound"] < v["power"]:
        a_ += 1e-4
    rules["complete_break_even_a"] = a_
    rules["complete_first_n"] = v["good_ns"][0]
    rules["complete_below_234_324"] = [n for n in range(234, nf + 1) if n not in v["good_ns"]]
    pc = lambda pp_, qq_: complete_metric(nf, v, pp_, qq_, v["a_plan"], v["s_plan"])["product"]  # noqa: E731
    rules["case3_then_final"] = pc(inp["p_target"]["value"], qt)
    rules["case5_launch_hindi_only_complete"] = (
        two_stage_enum(0.70, n1, go1, stop, go2, qt, kf1, kf2) * pc(0.70, qt)
        * (1 - two_stage_enum(0.5, n1, go1, stop, go2, qt, kf1, kf2) * pc(0.5, qt)))
    pp = {n: joint_pass(n, v["p"], qt, capm, a_cert) for n in range(1, 1001)}
    rules["power_first_n"] = min(n for n in pp if pp[n] >= v["power"])
    rules["power_always_from"] = 1 + last_failing_n(lambda n: pp[n] >= v["power"], 1000)
    rules["power_below_234_324"] = [n for n in range(234, 325) if pp[n] < v["power"]]
    sched = {rate: schedule(rate, v) for rate in (20, 22, 26, 30, 37, 40, 44, 45, 52, 53, 60, 90)}
    tiers = {}
    for tier in TIERS:
        ok = [rate for rate in range(10, 121) if tier_plan(tier, rate, v)]
        tiers[tier] = {"min": ok[0], "gaps": [x for x in range(ok[0], 121) if x not in ok]}
    tiers["spot_week1_min"] = min_rate_spot_week1(v)
    ver13 = {"full_rows": {rate: [tier_plan("full", rate, v)["n_final"], tier_plan("full", rate, v)["pass"]]
                              for rate in range(53, 59)},
             "n299_bound": round(complete_metric(299, v, v["p"], qt, v["a_plan"], v["s_plan"])["bound"], 5)}
    v_round = {**v, "rule": "round"}
    v_round["good_ns"] = good_ns(v_round)
    ver13["min_rates_round"] = {tier: next(rate for rate in range(10, 121) if tier_plan(tier, rate, v_round))
                                for tier in TIERS}
    go_target = two_stage_enum(v["p"], n1, go1, stop, go2, qt, kf1, kf2)
    ver13["end_to_end"] = round(go_target * cm["bound"], 4)
    ver13["end_to_end_53"] = round(go_target * tier_plan("full", 53, v)["pass"], 4)
    icc = {}
    for rho in (0.005, 0.01, 0.02):
        pw = sum(bb_pmfs(nf, v["p"], rho)[cm["wins"]:])
        pf = sum(bb_pmfs(nf, qt, rho)[:cm["flags"] + 1])
        pr = sum(bb_pmfs(cm["repeats"], v["a_plan"], rho)[cm["agree_need"]:])
        icc[rho] = round(1 - (1 - pw) - (1 - pf) - (1 - pr) - (1 - cm["parts"][3]), 4)
    ver13["icc_bound"] = icc
    c70 = complete_metric(nf, v, 0.70, qt, v["a_plan"], v["s_plan"])
    c50 = complete_metric(nf, v, 0.50, qt, v["a_plan"], v["s_plan"])
    ver13["case5_bound"] = round(two_stage_enum(0.70, n1, go1, stop, go2, qt, kf1, kf2) * c70["bound"]
                                 * (1 - two_stage_enum(0.5, n1, go1, stop, go2, qt, kf1, kf2) * min(c50["parts"])), 4)
    ver13["case3_bound"] = round(cm["bound"], 4)
    lo_single, lo_both = tiers["one_language_single_screen"]["min"], tiers["one_language"]["min"]
    ver13["day1_rule"] = {rate: (["hin", "kan"] if rate >= lo_both else ["hin"], rate >= lo_single)
                          for rate in (20, 22, 25, 26, 44, 53)}
    g5 = {"(0,0,False)": g5_output_pass(0, 0, False), "(4,0,False)": g5_output_pass(4, 0, False),
          "(5,0,False)": g5_output_pass(5, 0, False), "(8,3,False)": g5_output_pass(8, 3, False),
          "(1,0,True)": g5_output_pass(1, 0, True)}

    for s, r in out.items():
        print(s, json.dumps({kk: (round(vv, 4) if isinstance(vv, float) else
                                  [round(x, 3) for x in vv] if isinstance(vv, list) else vv)
                             for kk, vv in r.items()}))
    print("rewriter_equal_settings", json.dumps(equal))
    print("prompting_xlmr_medium", [round(t) for t in x_tok], x_seq)
    print("rules", json.dumps({kk: ({str(p): round(x, 4) for p, x in vv.items()} if isinstance(vv, dict)
                                    else round(vv, 4) if isinstance(vv, float) else vv)
                               for kk, vv in rules.items()}))
    print("complete", json.dumps(complete))
    print("schedule", json.dumps(sched))
    print("tiers", json.dumps(tiers))
    print("g5", json.dumps(g5))
    print("ver13", json.dumps(ver13))
    return 0


if __name__ == "__main__":
    sys.exit(main())
