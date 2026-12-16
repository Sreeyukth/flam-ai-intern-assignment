"""Part C back-of-envelope model: SFT vs <=1B rewriter vs prompting, under the assignment's constraints.

Every input comes from `submission/partC/config/c_inputs.json`, where each value carries a status
(GIVEN, SOURCE-BACKED, ASSUMED) and a source. Three inputs are read from verified files instead of
being retyped: the L4 KV pool and bytes per token (Part B, E-046/E-047), the token parity of each
language vs English (Part A, E-042) and the bench log's measured inter-token latency.

Scenarios: each input has "low", "medium" and "high" values, where "low" is the least demanding
(most favourable) plausible value and "high" the most demanding. Outputs are computed per scenario.
The decision rules (screen, adapter gate, success metric) and the reviewer schedule are computed once,
with the schedule repeated over reviewer rates of 30-90 judgments per hour. A schedule tier is feasible
only if its final n gives the success metric a pass probability >= power_target (VER-011 D2). Gate G5's
routing and output checks are plain functions (route_lora, g5_routing_ok, g5_output_ok) so tests pin them.

Run from the starter_kit root (a new results directory each time):
    python submission/partC/calculations.py --out submission/partC/results/<new ID>/calc
"""

from __future__ import annotations

import argparse
import csv
import json
import logging
import math
import sys
from functools import lru_cache
from pathlib import Path

LOG = logging.getLogger("partC")
SCENARIOS = ("low", "medium", "high")
LANGS = ("hin_Deva", "kan_Knda", "tam_Taml", "tel_Telu", "ben_Beng", "mar_Deva")
Z95 = 1.959963984540054  # two-sided 95% normal quantile
RATES = (20, 22, 26, 30, 37, 40, 44, 45, 52, 53, 60, 90)  # reviewer judgments per hour, schedule sensitivity


# ---------- statistics ----------

def wilson_interval(p_hat: float, n: int, z: float = Z95) -> tuple[float, float]:
    """Wilson score interval for a proportion observed as p_hat over n trials (n >= 1)."""
    if n < 1:
        raise ValueError("n must be >= 1")
    if not 0.0 <= p_hat <= 1.0:
        raise ValueError("p_hat must be in [0, 1]")
    denom = 1 + z * z / n
    centre = (p_hat + z * z / (2 * n)) / denom
    half = z * math.sqrt(p_hat * (1 - p_hat) / n + z * z / (4 * n * n)) / denom
    return centre - half, centre + half


def min_n_lower_above(p_hat: float, bound: float, z: float = Z95, n_max: int = 100_000) -> int:
    """Smallest n at which an observed rate p_hat has a Wilson lower bound strictly above `bound`."""
    if p_hat <= bound:
        raise ValueError("p_hat must exceed the bound")
    for n in range(1, n_max + 1):
        if wilson_interval(p_hat, n, z)[0] > bound:
            return n
    raise ValueError("n_max too small")


def min_n_upper_below(p_hat: float, bound: float, z: float = Z95, n_max: int = 100_000) -> int:
    """Smallest n at which a FRACTIONAL rate p_hat has a Wilson upper bound below `bound` (C-CALC-001 method)."""
    if p_hat >= bound:
        raise ValueError("p_hat must be below the bound")
    for n in range(1, n_max + 1):
        if wilson_interval(p_hat, n, z)[1] < bound:
            return n
    raise ValueError("n_max too small")


def min_n_whole_flags_below(rate: float, bound: float, z: float = Z95, window: int = 200,
                            n_max: int = 20_000) -> int:
    """Smallest n from which ceil(rate*n) whole flags keep a Wilson upper bound below `bound`.

    Corrects min_n_upper_below (VER-010, E-065 a): a reviewer reports whole counts, so 2% of 203 is
    5 flags, not 4.06. "Keep" means for every n in [n, n + window).
    """
    ok = [wilson_interval(math.ceil(rate * n - 1e-9) / n, n, z)[1] < bound for n in range(1, n_max + 1)]
    for n in range(1, n_max - window + 1):
        if all(ok[n - 1:n - 1 + window]):
            return n
    raise ValueError("n_max too small")


def min_n_whole_flags_exact(rate: float, cap: float, alpha: float, window: int = 200,
                            n_max: int = 5_000) -> int:
    """Smallest n from which ceil(rate*n) whole flags keep the exact one-sided upper bound below `cap`.

    The final rule's test (P(X <= flags | cap) <= alpha); replaces the two-sided Wilson criterion of
    min_n_whole_flags_below for comparisons with the final rule (VER-011 D13). "Keep" as there.
    """
    ok = [binom_cdf(math.ceil(rate * n - 1e-9), n, cap) <= alpha for n in range(1, n_max + 1)]
    for n in range(1, n_max - window + 1):
        if all(ok[n - 1:n - 1 + window]):
            return n
    raise ValueError("n_max too small")


def binom_pmf(k: int, n: int, p: float) -> float:
    """P(X = k) for X ~ Binomial(n, p); 0 outside 0..n."""
    if k < 0 or k > n:
        return 0.0
    return math.comb(n, k) * p ** k * (1 - p) ** (n - k)


def binom_cdf(k: int, n: int, p: float) -> float:
    """P(X <= k); 0 for k < 0, 1 for k >= n."""
    return min(1.0, sum(binom_pmf(i, n, p) for i in range(0, min(k, n) + 1)))


def binom_sf(k: int, n: int, p: float) -> float:
    """P(X >= k)."""
    return max(0.0, 1.0 - binom_cdf(k - 1, n, p))


def min_wins_lower_above(n: int, bound: float, z: float = Z95) -> int:
    """Smallest win count whose Wilson lower bound is strictly above `bound`."""
    for k in range(n + 1):
        if wilson_interval(k / n, n, z)[0] > bound:
            return k
    raise ValueError("no win count reaches the bound")


def max_flags_exact_upper_below(n: int, cap: float, alpha: float) -> int:
    """Largest flag count c whose exact one-sided (1 - alpha) upper bound is below `cap`.

    Equivalent to P(X <= c | cap) <= alpha (Clopper-Pearson duality). Returns -1 if even 0 flags fail.
    """
    c = -1
    while c + 1 <= n and binom_cdf(c + 1, n, cap) <= alpha:
        c += 1
    return c


def min_flags_rejecting(n: int, q0: float, alpha: float) -> int:
    """Smallest flag count k with P(X >= k | q0) <= alpha: the screen's meaning kill threshold."""
    for k in range(n + 1):
        if binom_sf(k, n, q0) <= alpha:
            return k
    return n + 1


def n_for_meaning_power(q: float, cap: float, alpha: float, power: float, n_max: int = 5_000) -> int:
    """Smallest n at which a candidate with true rate q passes the exact meaning bound with >= power."""
    for n in range(1, n_max + 1):
        c = max_flags_exact_upper_below(n, cap, alpha)
        if c >= 0 and binom_cdf(c, n, q) >= power:
            return n
    raise ValueError("n_max too small")


def two_stage_screen(p: float, n1: int, go1: int, stop_max: int, go_pooled: int,
                     q: float | None = None, kill1: int | None = None,
                     kill_pooled: int | None = None) -> dict[str, float]:
    """Probability that the two-stage screen says go, and that stage 2 is needed.

    Stage 1: n1 items; go at >= go1 wins, stop at <= stop_max, else stage 2 with n1 more items and go
    at >= go_pooled pooled wins. If q is given, the screen is also killed when meaning flags reach
    kill1 at stage 1 or kill_pooled pooled (flags ASSUMED independent of wins).
    """
    def flag_ok_stage1() -> float:
        return 1.0 if q is None else binom_cdf(kill1 - 1, n1, q)

    def flag_ok_pooled() -> float:
        if q is None:
            return 1.0
        return sum(binom_pmf(f1, n1, q) * binom_cdf(kill_pooled - 1 - f1, n1, q)
                   for f1 in range(0, kill1))

    go = binom_sf(go1, n1, p) * flag_ok_stage1()
    mid = sum(binom_pmf(k, n1, p) for k in range(stop_max + 1, go1))
    go2 = sum(binom_pmf(k, n1, p) * binom_sf(go_pooled - k, n1, p)
              for k in range(stop_max + 1, go1)) * flag_ok_pooled()
    return {"p_go": go + go2, "p_stage2": mid}


def final_pass(n: int, p: float, q: float, wins_needed: int, flags_allowed: int) -> float:
    """P(final success metric) per language, naturalness and meaning ASSUMED independent."""
    return binom_sf(wins_needed, n, p) * binom_cdf(flags_allowed, n, q)


def final_pass_at_n(n: int, p: float, q: float, cap: float, alpha: float) -> float:
    """P(pass wins and meaning) at n items, with both thresholds recomputed for this n; 0 if n is too
    small for any count to pass either test."""
    c = max_flags_exact_upper_below(n, cap, alpha)
    if c < 0 or wilson_interval(1.0, n)[0] <= 0.5:
        return 0.0
    return final_pass(n, p, q, min_wins_lower_above(n, 0.5), c)


def power_sawtooth(p: float, q: float, cap: float, alpha: float, power: float,
                   n_lo: int, n_hi: int, n_check_to: int = 1_000) -> dict:
    """Pass probability over n: the first n reaching `power`, the n in [n_lo, n_hi] below it, and the
    smallest n from which every n up to n_check_to reaches it (whole-count thresholds jump; VER-011 D2)."""
    vals = {n: final_pass_at_n(n, p, q, cap, alpha) for n in range(1, n_check_to + 1)}
    first = next(n for n in sorted(vals) if vals[n] >= power)
    below = [n for n in range(n_lo, n_hi + 1) if vals[n] < power]
    last_fail = max(n for n in vals if vals[n] < power)
    worst = min(range(n_lo, n_hi + 1), key=lambda n: vals[n])
    return {"first_n": first, "n_below_in_range": below, "always_from": last_fail + 1,
            "worst_n_in_range": worst, "worst_value": vals[worst]}


def repeats_for(n: int, duplicate_fraction: float, rule: str = "floor") -> int:
    """Whole blind repeats added to n unique items when repeats are `duplicate_fraction` of all judgments.

    rule "floor" (the plan's convention, ASSUMED: floor(n/9) at 10%) or "round" (a sensitivity: VER-013
    showed it moves the two-language floor from 44/h to 43/h). Hours are charged on n/(1-dup) judgments,
    i.e. fractional repeats, which is conservative (VER-013 F4)."""
    x = n * duplicate_fraction / (1 - duplicate_fraction)
    if rule == "round":
        return math.floor(x + 0.5 + 1e-9)
    if rule != "floor":
        raise ValueError(f"unknown repeat rule {rule!r}")
    return math.floor(x + 1e-9)


@lru_cache(maxsize=None)
def _full_metric(n: int, p: float, q: float, cap: float, alpha: float, agree_min: float, dup: float,
                 script_min: float, script_n: int, a: float, s: float, rule: str = "floor") -> tuple:
    """Cached core of `full_metric_at_n`; returns its values as a tuple (see there)."""
    c = max_flags_exact_upper_below(n, cap, alpha)
    reps = repeats_for(n, dup, rule)
    if n <= 0 or c < 0 or wilson_interval(1.0, n)[0] <= 0.5 or reps == 0:
        return (0, 0, 0, 0, 0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0)
    wins = min_wins_lower_above(n, 0.5)
    agree = math.ceil(agree_min * reps - 1e-9)
    errors = math.floor((1 - script_min) * script_n + 1e-9)
    pw, pf = binom_sf(wins, n, p), binom_cdf(c, n, q)
    pr, ps = binom_sf(agree, reps, a), binom_cdf(errors, script_n, 1 - s)
    product = pw * pf * pr * ps
    bound = max(0.0, 1 - (1 - pw) - (1 - pf) - (1 - pr) - (1 - ps))
    return (wins, c, reps, agree, errors, pw, pf, pr, ps, product, bound)


def full_metric_at_n(n: int, r: dict, p: float | None = None, q: float | None = None,
                     a: float | None = None, s: float | None = None) -> dict:
    """Pass probability of the COMPLETE day-19 success metric at n final items per language.

    Gates: wins (Wilson lower bound > 0.5), meaning flags (exact upper bound < cap), repeat agreement
    (>= repeat_agreement_min of the whole blind repeats, true agreement `a`), language and script
    (<= (1 - language_script_min) x script_check_n wrong replies in an automatic check, true correctness
    `s`). Cost is a precondition measured at G1, not a probability. `product` assumes the four gates
    independent; `bound` = 1 - sum of their failure probabilities (Bonferroni) holds under any
    dependence BETWEEN the four gates, given each gate's own model: independent, identically distributed
    judgments within the gate (binomial) at the planning values. It is not robust to correlation WITHIN a
    gate (see `full_metric_icc`; VER-013 F1). Planning uses `bound` (VER-012 V12-04). Defaults: the
    planning values in `r`.
    """
    p = r["p_target"] if p is None else p
    q = r["q_target"] if q is None else q
    a = r["repeat_agreement_plan"] if a is None else a
    s = r["script_correct_plan"] if s is None else s
    v = _full_metric(n, p, q, r["meaning_cap"], r["meaning_cert_alpha"], r["repeat_agreement_min"],
                     r["duplicate_fraction"], r["language_script_min"], r["script_check_n"], a, s,
                     r.get("repeat_rule", "floor"))
    keys = ("wins_needed", "flags_allowed", "repeats", "repeat_agreement_needed", "script_errors_allowed",
            "p_wins", "p_flags", "p_repeat", "p_script", "product", "bound")
    return {"n": n, **dict(zip(keys, v))}


def beta_binom_pmf(k: int, n: int, mean: float, icc: float) -> float:
    """Beta-binomial P(X = k): n judgments with mean `mean` and intra-class correlation `icc` (0 = binomial)."""
    if icc == 0:
        return binom_pmf(k, n, mean)
    t = (1 - icc) / icc
    a, b = mean * t, (1 - mean) * t
    lbeta = lambda x, y: math.lgamma(x) + math.lgamma(y) - math.lgamma(x + y)  # noqa: E731
    return math.comb(n, k) * math.exp(lbeta(k + a, n - k + b) - lbeta(a, b))


def full_metric_icc(n: int, r: dict, icc: float) -> dict:
    """Complete-metric Bonferroni bound when judgments WITHIN the wins, flags and repeat gates correlate.

    Each of those gates becomes beta-binomial with the planning mean and intra-class correlation `icc`
    (e.g. reviewer drift, clustered prompts); the automatic language/script gate stays binomial. ICC 0
    reproduces `full_metric_at_n`. VER-013 F1: ICC 0.005 already takes the bound below 0.8."""
    fm = full_metric_at_n(n, r)
    pw = sum(beta_binom_pmf(k, n, r["p_target"], icc) for k in range(fm["wins_needed"], n + 1))
    pf = sum(beta_binom_pmf(k, n, r["q_target"], icc) for k in range(0, fm["flags_allowed"] + 1))
    reps = fm["repeats"]
    pr = sum(beta_binom_pmf(k, reps, r["repeat_agreement_plan"], icc)
             for k in range(fm["repeat_agreement_needed"], reps + 1))
    ps = fm["p_script"]
    return {"icc": icc, "p_wins": pw, "p_flags": pf, "p_repeat": pr, "p_script": ps,
            "bound": max(0.0, 1 - (1 - pw) - (1 - pf) - (1 - pr) - (1 - ps))}


def final_n_for_plan(n_affordable: int, r: dict) -> int:
    """Largest n <= n_affordable whose complete-metric bound reaches power_target; 0 if none.

    The choice depends only on the reviewer rate (known after day 1), never on outcomes, so it is not
    tuned on data; it skips the saw-tooth dips in n (VER-011 D2, VER-012). It picks the largest n, not
    the highest bound, so the planned bound is not monotone in the rate: 53/h plans 293 items (0.820),
    54-55/h plan 298 (0.802), 56/h 318 (0.821), 57/h and up 324 (0.844) (VER-013 F3, F9)."""
    for n in range(n_affordable, 0, -1):
        if full_metric_at_n(n, r)["bound"] >= r["power_target"]:
            return n
    return 0


def full_metric_sawtooth(r: dict, n_lo: int, n_hi: int, n_check_to: int = 600) -> dict:
    """Complete-metric bound over n: first n reaching power_target, the n in [n_lo, n_hi] below it, and
    the smallest n from which every n up to n_check_to reaches it."""
    vals = {n: full_metric_at_n(n, r)["bound"] for n in range(1, n_check_to + 1)}
    pw = r["power_target"]
    first = next(n for n in sorted(vals) if vals[n] >= pw)
    last_fail = max(n for n in vals if vals[n] < pw)
    return {"first_n": first, "n_below_in_range": [n for n in range(n_lo, n_hi + 1) if vals[n] < pw],
            "always_from": last_fail + 1}


def repeat_agreement_break_even(r: dict, n: int, key: str = "bound") -> float:
    """True repeat agreement at which the complete-metric `key` at n equals power_target (bisection)."""
    lo, hi = 0.5, 1.0
    for _ in range(60):
        mid = (lo + hi) / 2
        if full_metric_at_n(n, r, a=mid)[key] >= r["power_target"]:
            hi = mid
        else:
            lo = mid
    return hi


def selected_language_screen_go(r: dict, p: float, q: float | None) -> float:
    """P(screen go) for the language kept on day 1 when only the better of two is continued (30/h tier).

    Both languages run stage 1; the one with more wins is kept and its stage-1 data are reused, which
    inflates a null candidate's go probability (VER-011 D13). Flags ASSUMED independent of wins.
    """
    n1, go1, stop, go2 = r["n_screen"], r["screen_go1"], r["screen_stop_max_wins"], r["screen_go_pooled"]
    cdf = [binom_cdf(k, n1, p) for k in range(n1 + 1)]
    flag1 = 1.0 if q is None else binom_cdf(r["screen_kill_flags1"] - 1, n1, q)
    flag2 = 1.0 if q is None else sum(binom_pmf(f, n1, q) * binom_cdf(r["screen_kill_flags_pooled"] - 1 - f, n1, q)
                                      for f in range(r["screen_kill_flags1"]))
    go = 0.0
    for m in range(n1 + 1):
        p_max = cdf[m] ** 2 - (cdf[m - 1] ** 2 if m else 0.0)  # P(max of two wins = m)
        if m >= go1:
            go += p_max * flag1
        elif m > stop:
            go += p_max * binom_sf(go2 - m, n1, p) * flag2
    return go


# ---------- gate G5: the four unreviewed languages stay unchanged ----------

def route_lora(language_setting: str, certified: tuple[str, ...]) -> str | None:
    """Adapter ID for a request, decided by the app's language setting only (never by script detection).

    A Marathi message sent under a Hindi setting gets the adapter: the route protects settings, not
    languages (VER-011 D8)."""
    return "casual-hi-kn" if language_setting in certified else None


def g5_routing_ok(request_log: list[dict], certified: tuple[str, ...]) -> bool:
    """G5a: no request whose setting is outside `certified` carries a LoRA ID in the serving log."""
    return all(row.get("lora_id") is None for row in request_log if row["setting"] not in certified)


def g5_output_ok(mismatches_adapter: int, mismatches_base: int, batch_invariant: bool,
                 alpha: float = 0.05) -> bool:
    """G5b: outputs on the four unreviewed languages are unchanged by loading the adapter.

    `mismatches_adapter`: prompts whose greedy output differs between the adapter-loaded server and a
    reference base run; `mismatches_base`: the same count between two base runs under the same batching
    (the engine's own non-determinism; vLLM does not guarantee reproducibility by default).
    With VLLM_BATCH_INVARIANT=1 any mismatch fails. Otherwise, with equal prompt counts, the adapter run
    fails if its excess is significant: P(X >= m_a | X ~ Bin(m_a + m_b, 0.5)) <= alpha.
    """
    if batch_invariant:
        return mismatches_adapter == 0
    total = mismatches_adapter + mismatches_base
    if total == 0:
        return True
    return binom_sf(mismatches_adapter, total, 0.5) > alpha


# ---------- reviewer budget and schedule ----------

def reviewer_judgments(hours: float, rate_per_hour: float, calibration_hours: float,
                       duplicate_fraction: float) -> dict[str, float]:
    """Judgments the reviewer can make: total, repeated (for consistency) and unique."""
    work = max(hours - calibration_hours, 0.0)
    total = work * rate_per_hour
    repeats = total * duplicate_fraction
    return {"work_hours": work, "total": total, "repeats": repeats, "unique": total - repeats}


def block_hours(unique_items: float, rate: float, duplicate_fraction: float) -> float:
    """Reviewer hours for a block of unique items plus its blind repeats."""
    return unique_items / (1 - duplicate_fraction) / rate


def plan_tier(tier: str, rate: float, r: dict) -> dict:
    """Place one tier's blocks into 3 weeks of `weekly_cap` hours; returns the plan or a failure reason.

    Tiers (worst-case path, every conditional round runs):
      full          both languages; screen stages 1-2, teacher spot-check, adapter gate, final.
      no_adapter    both languages; screen stages 1-2, final. No adapter, so no teacher spot-check.
      one_language  stage 1 in both languages, then only the stronger language; no adapter.
      one_language_single_screen  stage 1 in one language chosen before day 1; no adapter.
    Only `full` holds the fallback (teacher spot-check and adapter round): in every other tier a prompting
    kill means no casual launch. A tier is feasible only if some final n it can afford gives the COMPLETE
    success metric (wins, flags, repeat agreement, language/script) a Bonferroni pass bound >= power_target
    at the planning values; the plan uses the largest such n (`final_n_for_plan`). Whole-count thresholds
    make the bound saw-toothed in n, so a minimum n is not enough (VER-011 D2, VER-012 V12-04).
    """
    dup, cap = r["duplicate_fraction"], r["weekly_cap"]
    langs = 1 if tier.startswith("one_language") else 2
    screened = 1 if tier == "one_language_single_screen" else 2
    left = [cap, cap, cap]
    blocks: list[dict] = []

    def put(name: str, hours: float, weeks: tuple[int, ...]) -> bool:
        for w in weeks:
            if hours <= left[w] + 1e-9:
                left[w] -= hours
                blocks.append({"block": name, "hours": hours, "week": w + 1})
                return True
        return False

    if not put("calibration", r["calibration_hours"], (0,)):
        return {"tier": tier, "feasible": False, "reason": "calibration"}
    s1_name = "screen stage 1 (both languages)" if screened == 2 else "screen stage 1 (one language)"
    if not put(s1_name, block_hours(screened * r["n_screen"], rate, dup), (0,)):
        return {"tier": tier, "feasible": False, "reason": "stage 1 does not fit week 1"}
    if not put("screen stage 2", block_hours(langs * r["n_screen"], rate, dup), (0, 1)):
        return {"tier": tier, "feasible": False, "reason": "stage 2"}
    if tier == "full":
        if not put("teacher spot-check (fallback)", block_hours(2 * r["n_spot"], rate, dup), (1,)):
            return {"tier": tier, "feasible": False, "reason": "spot-check does not fit week 2"}
        if not put("adapter gate", block_hours(2 * r["n_adapter"], rate, dup), (1,)):
            return {"tier": tier, "feasible": False, "reason": "adapter gate does not fit week 2"}
    left[2] -= r["launch_review_hours"]
    capacity = left[1] + left[2]
    n_afford = min(r["n_final_target"], int(capacity * rate * (1 - dup) / langs + 1e-9))
    n_final = final_n_for_plan(n_afford, r) if n_afford > 0 else 0
    if n_final == 0:
        b = full_metric_at_n(n_afford, r)["bound"] if n_afford > 0 else 0.0
        return {"tier": tier, "feasible": False,
                "reason": f"final n {n_afford}: complete-metric bound {b:.3f} < {r['power_target']} "
                          f"at every n <= {n_afford}"}
    fm = full_metric_at_n(n_final, r)
    pass_p = fm["bound"]
    final_h = block_hours(langs * n_final, rate, dup)
    in_w2 = min(final_h, left[1])
    blocks.append({"block": "final evaluation", "hours": in_w2, "week": 2})
    blocks.append({"block": "final evaluation", "hours": final_h - in_w2, "week": 3})
    blocks.append({"block": "launch review (day 21)", "hours": r["launch_review_hours"], "week": 3})
    weeks = [sum(b["hours"] for b in blocks if b["week"] == w) for w in (1, 2, 3)]
    stage2_week = next(b["week"] for b in blocks if b["block"] == "screen stage 2")
    return {"tier": tier, "feasible": True, "rate": rate, "languages_after_day1": langs,
            "languages_screened_day1": screened, "fallback_covered": tier == "full",
            "n_affordable": n_afford, "n_final_per_language": n_final,
            "final_wins_needed": fm["wins_needed"], "final_flags_allowed": fm["flags_allowed"],
            "final_repeats": fm["repeats"], "final_repeat_agreement_needed": fm["repeat_agreement_needed"],
            "final_pass_probability": pass_p, "final_pass_product": fm["product"],
            "final_pass_wins_and_flags": final_pass_at_n(n_final, r["p_target"], r["q_target"],
                                                         r["meaning_cap"], r["meaning_cert_alpha"]),
            "final_hours": final_h, "blocks": blocks,
            "hours_by_week": weeks, "total_hours": sum(weeks),
            "stage2_day": 3 if stage2_week == 1 else 8}


TIERS = ("full", "no_adapter", "one_language", "one_language_single_screen")


def reviewer_schedule(rate: float, r: dict) -> dict:
    """First feasible tier at this reviewer rate, in the order of TIERS."""
    tried = []
    for tier in TIERS:
        plan = plan_tier(tier, rate, r)
        if plan["feasible"]:
            plan["tiers_rejected"] = tried
            return plan
        tried.append({"tier": tier, "reason": plan["reason"]})
    return {"rate": rate, "feasible": False, "tiers_rejected": tried}


def min_rate_for_tier(tier: str, r: dict, lo: int = 10, hi: int = 200) -> int | None:
    """Smallest whole judgments/hour at which `tier` is feasible."""
    for rate in range(lo, hi + 1):
        if plan_tier(tier, rate, r)["feasible"]:
            return rate
    return None


def infeasible_rates_above_min(tier: str, r: dict, hi: int = 120) -> list[int]:
    """Whole rates above the tier's minimum at which it is still infeasible (saw-toothed pass probability)."""
    lo = min_rate_for_tier(tier, r)
    if lo is None:
        return []
    return [rate for rate in range(lo, hi + 1) if not plan_tier(tier, rate, r)["feasible"]]


def day1_languages(measured_rate: float, r: dict) -> dict:
    """Day-1 order rule (VER-013 F7): the reviewer judges the pre-selected language (Hindi) first.

    The second language is screened only if the rate measured on those judgments reaches the
    one-language-both-screened minimum (26/h under the fixed 10% repeat convention). Below that the plan
    is the one-language tier with the language fixed before any outcome is seen; below the
    fixed-language minimum (22/h) no casual launch is certified. Depends on the rate only, never on wins."""
    first, second = r["day1_first_language"], r["day1_second_language"]
    both_min = min_rate_for_tier("one_language", r)
    single_min = min_rate_for_tier("one_language_single_screen", r)
    if measured_rate >= both_min:
        return {"screen": [first, second], "certifiable": True}
    return {"screen": [first], "certifiable": measured_rate >= single_min}


def min_rate_spot_check_week1(r: dict) -> int:
    """Smallest whole rate at which calibration, both screen stages and the spot-check all fit week 1."""
    judg = (2 * r["n_screen"] + 2 * r["n_screen"] + 2 * r["n_spot"]) / (1 - r["duplicate_fraction"])
    return math.ceil(judg / (r["weekly_cap"] - r["calibration_hours"]) - 1e-9)


# ---------- tokens ----------

def lang_tokens(english_tokens: float, parity: float) -> float:
    """Tokens for content that would take `english_tokens` in English, at a given parity ratio."""
    return english_tokens * parity


def prompt_overhead_tokens(instruction_tokens: float, shots: int, shot_english_tokens: float,
                           parity: float, template_tokens: float = 0.0) -> float:
    """Extra prompt tokens: an English instruction (language-independent) plus k in-language examples."""
    return instruction_tokens + shots * lang_tokens(shot_english_tokens, parity) + template_tokens


# ---------- GPU arithmetic ----------

def decode_step_floor_s(weight_bytes: float, bandwidth_bytes_s: float) -> float:
    """Lower bound on one decode step: read every weight once at peak bandwidth (KV reads ignored)."""
    return weight_bytes / bandwidth_bytes_s


def batched_decode_tok_s(weight_bytes: float, bandwidth_bytes_s: float, batch: int,
                         efficiency: float) -> float:
    """Generated tokens/s for a batch that shares each weight read, scaled by an efficiency factor."""
    return efficiency * batch / decode_step_floor_s(weight_bytes, bandwidth_bytes_s)


def training_flops(params: float, tokens: float, flops_per_param_token: float) -> float:
    """Training compute: k * N * D (6 for full fine-tuning; see config for LoRA with recompute)."""
    return flops_per_param_token * params * tokens


def gpu_hours(flops: float, peak_flops_s: float, utilization: float) -> float:
    """Wall-clock GPU hours for `flops` at `utilization` of the peak rate."""
    return flops / (peak_flops_s * utilization) / 3600.0


def full_ft_state_bytes(params: float, bytes_per_param: float) -> float:
    """Weights + gradients + optimizer states for full fine-tuning (no activations)."""
    return params * bytes_per_param


def lora_params(layers: int, d_model: int, q_heads: int, kv_heads: int, head_dim: int,
                d_ff: float, rank: int, include_mlp: bool, mlp_matrices: int = 3) -> float:
    """Trainable LoRA parameters: r*(d_in + d_out) per adapted matrix, all layers.

    mlp_matrices: 3 for a gated MLP (gate, up, down), 2 for a plain one (up, down)."""
    q_out = q_heads * head_dim
    kv_out = kv_heads * head_dim
    per_layer = rank * ((d_model + q_out) + 2 * (d_model + kv_out) + (q_out + d_model))
    if include_mlp:
        per_layer += rank * mlp_matrices * (d_model + d_ff)
    return layers * per_layer


def embedding_params(vocab: int, d_model: int, tied: bool) -> float:
    """Input embedding plus output layer parameters (one matrix if tied)."""
    return vocab * d_model * (1 if tied else 2)


def inferred_d_ff(params: float, layers: int, d_model: int, q_heads: int, kv_heads: int,
                  head_dim: int, vocab: int, tied_embeddings: bool, mlp_matrices: int = 3) -> float:
    """MLP width implied by the parameter count, ASSUMING `mlp_matrices` MLP matrices and no biases."""
    attn = d_model * q_heads * head_dim * 2 + d_model * kv_heads * head_dim * 2
    emb = embedding_params(vocab, d_model, tied_embeddings)
    per_layer_mlp = (params - emb - layers * attn) / layers
    return per_layer_mlp / (mlp_matrices * d_model)


def checkpointed_activation_bytes(layers: int, seq: int, batch: int, d_model: int,
                                  per_layer_live_factor: float, bytes_per_act: int = 2) -> float:
    """Activation memory with full recomputation: stored layer inputs plus one layer's live activations.

    `per_layer_live_factor` is the per-token multiple of d_model held while one layer is recomputed
    (34 in Korthikanti et al. 2022 for 16-bit activations, without the attention-matrix term).
    """
    stored = layers * seq * batch * d_model * bytes_per_act
    live = seq * batch * d_model * per_layer_live_factor
    return stored + live


def logits_bytes(seq: int, batch: int, vocab: int, bytes_per_elem: float) -> float:
    """Output logits held for the loss: seq x batch x vocab elements (large for a 128k vocabulary)."""
    return seq * batch * vocab * bytes_per_elem


# ---------- serving on the production GPU ----------

def sequences_fitting(pool_bytes: float, kv_bytes_per_token: float, tokens_per_seq: float) -> int:
    """Whole sequences of a given length that fit in a KV pool."""
    if pool_bytes <= 0:
        return 0
    return int(pool_bytes // (kv_bytes_per_token * tokens_per_seq))


def rewriter_pool_bytes(pool_bytes: float, rewriter_weight_bytes: float,
                        rewriter_kv_reserve_bytes: float) -> float:
    """Main-model KV pool left after a co-located rewriter's weights and its own KV reserve."""
    return pool_bytes - rewriter_weight_bytes - rewriter_kv_reserve_bytes


def rewriter_latency_s(reply_tokens: float, main_step_s: float, rw_step_s: float,
                       rw_prefill_s: float) -> dict[str, float]:
    """Latency for one reply: main generation, rewriter time, and time until the user sees text.

    ASSUMES whole-reply rewriting: the first visible token arrives only after the whole main reply.
    A sentence-chunked rewriter (not evaluated) would show text sooner.
    """
    main = reply_tokens * main_step_s
    rw = rw_prefill_s + reply_tokens * rw_step_s
    return {"main_s": main, "rewriter_s": rw, "first_visible_s": main + rw_prefill_s,
            "total_s": main + rw}


def rewriter_full_seqs(cap: dict, params: float, kv_per_tok: float, concurrent: float,
                       tokens_each: float) -> int:
    """Main-model 4096-token sequences left beside a rewriter with fp16 weights and its KV reserve."""
    pool = rewriter_pool_bytes(cap["kv_pool_bytes"], 2 * params, kv_per_tok * concurrent * tokens_each)
    return sequences_fitting(pool, cap["kv_bytes_per_token"], 4096)


# ---------- config and input handling ----------

def scenario_value(entry: dict, scenario: str) -> float:
    """Value of a config entry for a scenario; a scalar entry applies to every scenario."""
    v = entry["value"]
    return v[scenario] if isinstance(v, dict) else v


def load_parity(path: Path, tokenizer: str) -> dict[str, float]:
    """Primary-metric parity vs English per target language, from the A3 bootstrap output (E-042)."""
    metrics = json.loads(path.read_text(encoding="utf-8"))["metrics"]
    out = {}
    for lang in LANGS:
        key = f"parity|P_primary|{lang}|{tokenizer}"
        if key not in metrics:
            raise KeyError(f"{key} missing from {path}")
        out[lang] = metrics[key]["point"]
    return out


def load_capacity(path: Path) -> dict[str, float]:
    """KV pool bytes, KV bytes/token and weight bytes of FLM-4B on the L4 (Part B, E-046/E-047)."""
    r = json.loads(path.read_text(encoding="utf-8"))["result"]
    return {"kv_pool_bytes": r["kv_pool_bytes"], "kv_bytes_per_token": r["kv_bytes_per_token"],
            "weight_bytes": r["weight_bytes"], "full_sequences": r["full_sequences"]}


def load_itl_range_ms(path: Path) -> tuple[float, float]:
    """Smallest and largest measured median inter-token latency (ms) in bench_log.csv."""
    with path.open(encoding="utf-8", newline="") as fh:
        vals = [float(row["itl_ms_p50"]) for row in csv.DictReader(fh)]
    if not vals:
        raise ValueError(f"no rows in {path}")
    return min(vals), max(vals)


def rules_from_config(c: dict) -> dict:
    """Scalar decision-rule and schedule parameters, with the derived thresholds."""
    g = lambda name: c[name]["value"]  # noqa: E731
    r = {k: g(k) for k in ("n_screen", "screen_stop_max_wins", "meaning_screen_alpha", "meaning_cap",
                           "meaning_cert_alpha", "n_adapter", "adapter_noninferiority_margin",
                           "n_spot", "n_final_target", "power_target", "repeat_agreement_min",
                           "cost_budget_concurrency_loss", "capability_margin_points",
                           "launch_review_hours", "p_target", "q_target", "duplicate_fraction",
                           "language_script_min", "spot_check_deadline_day", "repeat_agreement_plan",
                           "script_correct_plan", "script_check_n", "repeat_rule",
                           "day1_first_language", "day1_second_language")}
    r["weekly_cap"] = g("reviewer_hours_per_week")
    r["calibration_hours"] = g("calibration_hours_schedule")
    n1 = r["n_screen"]
    r["screen_go1"] = min_wins_lower_above(n1, 0.5)
    r["screen_go_pooled"] = min_wins_lower_above(2 * n1, 0.5)
    r["screen_kill_flags1"] = min_flags_rejecting(n1, r["q_target"], r["meaning_screen_alpha"])
    r["screen_kill_flags_pooled"] = min_flags_rejecting(2 * n1, r["q_target"], r["meaning_screen_alpha"])
    r["spot_go"] = min_wins_lower_above(r["n_spot"], 0.5)
    r["adapter_noninferior_wins"] = min_wins_lower_above(r["n_adapter"], r["adapter_noninferiority_margin"])
    r["adapter_superior_wins"] = min_wins_lower_above(r["n_adapter"], 0.5)
    r["adapter_kill_flags"] = min_flags_rejecting(r["n_adapter"], r["q_target"], r["meaning_screen_alpha"])
    r["n_final_min"] = n_for_meaning_power(r["q_target"], r["meaning_cap"], r["meaning_cert_alpha"],
                                           r["power_target"])
    nf = r["n_final_target"]
    r["final_wins_needed"] = min_wins_lower_above(nf, 0.5)
    r["final_flags_allowed"] = max_flags_exact_upper_below(nf, r["meaning_cap"], r["meaning_cert_alpha"])
    r["final_repeats_per_language"] = repeats_for(nf, r["duplicate_fraction"])
    # per language, like every other rule (VER-011 D13: the pooled 54 of 72 mixed the two languages)
    r["repeat_agreement_needed_per_language"] = math.ceil(
        r["repeat_agreement_min"] * r["final_repeats_per_language"] - 1e-9)
    r["script_errors_allowed"] = math.floor((1 - r["language_script_min"]) * r["script_check_n"] + 1e-9)
    return r


# ---------- decision rules: operating characteristics ----------

def screen_oc(r: dict, p: float, q: float | None = None) -> dict[str, float]:
    """Two-stage screen probabilities for a candidate with win rate p (and flag rate q, if given)."""
    return two_stage_screen(p, r["n_screen"], r["screen_go1"], r["screen_stop_max_wins"],
                            r["screen_go_pooled"], q, r["screen_kill_flags1"],
                            r["screen_kill_flags_pooled"])


def final_oc(r: dict, n: int, p: float, q: float) -> float:
    """P(pass the final metric) at n per language, thresholds recomputed for this n."""
    w = min_wins_lower_above(n, 0.5)
    c = max_flags_exact_upper_below(n, r["meaning_cap"], r["meaning_cert_alpha"])
    return final_pass(n, p, q, w, c)


def adapter_oc(r: dict, p_vs_prompt: float, q: float, cost_benefit: bool) -> float:
    """P(adapter passes G2 quality and G3 meaning) per language; G1/G4/G5 are automatic checks."""
    need = r["adapter_noninferior_wins"] if cost_benefit else r["adapter_superior_wins"]
    return (binom_sf(need, r["n_adapter"], p_vs_prompt)
            * binom_cdf(r["adapter_kill_flags"] - 1, r["n_adapter"], q))


def old_rules_oc(p: float, q: float) -> dict[str, float]:
    """Revision 1's rules (NOTEBOOK C-DEC-001), for comparison.

    The revision-1 memo stated: day-3 kill at <= 35/81 in BOTH languages; adapter >= 60/100; final
    >= 120 of 200 wins with <= 3 meaning flags. Its supporting table used a 216-item, <= 4-flag variant
    (>= 123 wins), kept here under its own key (VER-011 D1).
    """
    kill_one = binom_cdf(35, 81, p)
    return {"day3_kill_both": kill_one ** 2, "day3_kill_one_language": kill_one,
            "day3_kill_at_least_one_language": 1 - (1 - kill_one) ** 2,
            "adapter_pass_vs_prompt": binom_sf(60, 100, p),
            "final_pass": binom_sf(120, 200, p) * binom_cdf(3, 200, q),
            "final_pass_supporting_table_216": binom_sf(123, 216, p) * binom_cdf(4, 216, q)}


def test_cases(r: dict, n_final: int, prompting_cost: dict) -> dict:
    """The five candidate types the user asked the rules to be tested against.

    Launch probabilities use the complete success metric at the planning values of repeat agreement and
    script correctness, with the gates taken as independent (product); the planning bound is lower.
    """
    pt, qt = r["p_target"], r["q_target"]

    def launch_pass(n: int, p: float, q: float) -> float:
        return full_metric_at_n(n, r, p=p, q=q)["product"]

    out = {}
    s = screen_oc(r, 0.5, qt)
    out["1_no_improvement"] = {
        "p": 0.5, "q": qt, "screen_go": s["p_go"], "killed_by_day3_or_8": 1 - s["p_go"],
        "launch": s["p_go"] * launch_pass(n_final, 0.5, qt), "old_rule_day3_kill": old_rules_oc(0.5, qt)}
    s = screen_oc(r, 0.70, 0.10)
    out["2_natural_but_meaning_damaging"] = {
        "p": 0.70, "q": 0.10, "screen_go": s["p_go"],
        "meaning_kill_stage1": binom_sf(r["screen_kill_flags1"], r["n_screen"], 0.10),
        "final_meaning_pass": binom_cdf(r["final_flags_allowed"], n_final, 0.10),
        "launch": s["p_go"] * launch_pass(n_final, 0.70, 0.10)}
    out["3_adapter_equal_quality_lower_cost"] = {
        "p_vs_prompt": 0.5, "q": qt, "gate_pass": adapter_oc(r, 0.5, qt, True),
        "gate_pass_if_clearly_worse_0_35": adapter_oc(r, 0.35, qt, True),
        "gate_pass_if_meaning_damaging_q_0_10": adapter_oc(r, 0.5, 0.10, True),
        "gate_pass_without_cost_benefit": adapter_oc(r, 0.5, qt, False),
        "old_rule_pass": old_rules_oc(0.5, qt)["adapter_pass_vs_prompt"],
        "then_final_pass_at_target": launch_pass(n_final, pt, qt),
        "then_final_pass_basis": "product of the four gates (taken as independent)",
        "then_final_bound_at_target": full_metric_at_n(n_final, r)["bound"]}
    out["4_better_but_too_expensive"] = {
        "p": 0.70, "q": qt, "quality_screen_go": screen_oc(r, 0.70, qt)["p_go"],
        "cost_budget_loss": r["cost_budget_concurrency_loss"],
        "prompt_concurrency_loss_no_cache": prompting_cost,
        "within_budget_without_cache": {s: v <= r["cost_budget_concurrency_loss"]
                                        for s, v in prompting_cost.items()},
        "outcome_status": "ASSERTED",
        "outcome": "asserted, not computed: the cost budget is defined with prefix caching on, and that "
                   "loss is UNKNOWN until G1. If G1 measures >= 10%, the candidate fails the cost condition "
                   "and the cost motive opens the adapter gate at the non-inferiority bar; if not, it "
                   "launches on quality alone. The rewriter fails the no-streaming-loss condition by design"}
    hi, kn = screen_oc(r, 0.70, qt), screen_oc(r, 0.50, qt)
    f_hi = launch_pass(n_final, 0.70, qt)
    out["5_good_hindi_poor_kannada"] = {
        "p_hindi": 0.70, "p_kannada": 0.50, "hindi_screen_go": hi["p_go"],
        "kannada_killed": 1 - kn["p_go"],
        # Hindi launches AND Kannada does not (Hindi launches alone: hindi_screen_go x final pass)
        "launch_hindi_only": hi["p_go"] * f_hi * (1 - kn["p_go"] * launch_pass(n_final, 0.5, qt)),
        "launch_hindi_only_basis": "product of the four gates (taken as independent)",
        # conservative: Hindi's final by the Bonferroni bound, Kannada's launch by the Frechet upper bound
        "launch_hindi_only_bound": hi["p_go"] * full_metric_at_n(n_final, r, p=0.70)["bound"]
        * (1 - kn["p_go"] * min(v for k, v in full_metric_at_n(n_final, r, p=0.5).items()
                                 if k in ("p_wins", "p_flags", "p_repeat", "p_script"))),
        # the old rule killed only when BOTH languages scored <= 35/81, so a good Hindi result kept Kannada alive
        "old_rule_kannada_killed_day3": binom_cdf(35, 81, 0.5) * binom_cdf(35, 81, 0.70)}
    return out


def decision_rules(r: dict) -> dict:
    """Thresholds, operating characteristics and the schedule sensitivity."""
    nf = r["n_final_target"]
    oc = {
        "screen_go": {str(p): screen_oc(r, p)["p_go"] for p in (0.5, 0.55, 0.6, 0.65, 0.7)},
        "screen_stage2_needed": {str(p): screen_oc(r, p)["p_stage2"] for p in (0.5, 0.6, 0.65)},
        "screen_meaning_kill_81": {str(q): binom_sf(r["screen_kill_flags1"], r["n_screen"], q)
                                   for q in (0.02, 0.05, 0.10)},
        "spot_go": {str(p): binom_sf(r["spot_go"], r["n_spot"], p) for p in (0.5, 0.65, 0.7)},
        "adapter_noninferior_pass": {str(p): binom_sf(r["adapter_noninferior_wins"], r["n_adapter"], p)
                                     for p in (0.35, 0.4, 0.5, 0.55)},
        "adapter_superior_pass": {str(p): binom_sf(r["adapter_superior_wins"], r["n_adapter"], p)
                                  for p in (0.5, 0.6, 0.65)},
        "adapter_meaning_kill": {str(q): binom_sf(r["adapter_kill_flags"], r["n_adapter"], q)
                                 for q in (0.02, 0.05, 0.10)},
        "final_natural_pass": {str(p): binom_sf(r["final_wins_needed"], nf, p) for p in (0.5, 0.55, 0.6, 0.65)},
        "final_meaning_pass": {str(q): binom_cdf(r["final_flags_allowed"], nf, q) for q in (0.01, 0.02, 0.03, 0.05)},
        "final_pass_target": final_pass(nf, r["p_target"], r["q_target"], r["final_wins_needed"],
                                        r["final_flags_allowed"]),
        "final_pass_p060": final_pass(nf, 0.60, r["q_target"], r["final_wins_needed"], r["final_flags_allowed"]),
        "screen_go_with_meaning_kill": {str(p): screen_oc(r, p, r["q_target"])["p_go"]
                                        for p in (0.5, 0.55, 0.6, 0.65, 0.7)},
        "repeat_agreement_needed_per_language": r["repeat_agreement_needed_per_language"],
        "repeat_agreement_pooled_two_languages": math.ceil(
            r["repeat_agreement_min"] * r["final_repeats_per_language"] * 2 - 1e-9),
        "old_rules_final_pass_at_target": old_rules_oc(r["p_target"], r["q_target"])["final_pass"],
        "old_rules_supporting_table_216_at_target":
            old_rules_oc(r["p_target"], r["q_target"])["final_pass_supporting_table_216"],
        "pass_probability_by_n": power_sawtooth(r["p_target"], r["q_target"], r["meaning_cap"],
                                                r["meaning_cert_alpha"], r["power_target"],
                                                r["n_final_min"], nf),
        "full_metric_at_target": full_metric_at_n(nf, r),
        "full_metric_at_p060": full_metric_at_n(nf, r, p=0.60),
        "full_metric_sensitivity": {
            f"a={a}": {f"s={s}": {k: full_metric_at_n(nf, r, a=a, s=s)[k] for k in ("product", "bound")}
                       for s in (0.99, 0.995, 0.998)} for a in (0.75, 0.80, 0.85, 0.90)},
        "full_metric_script_at_324_replies_s0995": binom_cdf(
            math.floor((1 - r["language_script_min"]) * nf + 1e-9), nf, 1 - r["script_correct_plan"]),
        "repeat_agreement_break_even_at_target_n": {
            "bound": repeat_agreement_break_even(r, nf, "bound"),
            "product": repeat_agreement_break_even(r, nf, "product")},
        "full_metric_by_n": full_metric_sawtooth(r, r["n_final_min"], nf),
        "full_metric_within_gate_icc": {str(i): full_metric_icc(nf, r, i)["bound"]
                                         for i in (0.0, 0.005, 0.01, 0.02)},
        "end_to_end_good_candidate": {
            "screen_go": screen_oc(r, r["p_target"], r["q_target"])["p_go"],
            "final_bound_at_target": full_metric_at_n(nf, r)["bound"],
            "product": screen_oc(r, r["p_target"], r["q_target"])["p_go"] * full_metric_at_n(nf, r)["bound"],
            "product_at_53_per_hour": screen_oc(r, r["p_target"], r["q_target"])["p_go"]
            * plan_tier("full", 53, r)["final_pass_probability"]},
        "knife_edge_n299": full_metric_at_n(299, r)["bound"],
        "selected_language_screen_go_null": {
            "wins_only": selected_language_screen_go(r, 0.5, None),
            "with_meaning_kill": selected_language_screen_go(r, 0.5, r["q_target"]),
            "single_language_wins_only": screen_oc(r, 0.5)["p_go"]},
    }
    schedule = {str(rate): reviewer_schedule(rate, r) for rate in RATES}
    tiers = {t: min_rate_for_tier(t, r) for t in TIERS}
    gaps = {t: infeasible_rates_above_min(t, r) for t in TIERS}
    full_rows = {str(rate): [plan_tier("full", rate, r)["n_final_per_language"],
                             plan_tier("full", rate, r)["final_pass_probability"]] for rate in range(53, 59)}
    r_round = {**r, "repeat_rule": "round"}
    tiers_round = {t: min_rate_for_tier(t, r_round) for t in TIERS}
    return {"thresholds": dict(r), "operating_characteristics": oc, "schedule": schedule,
            "min_rate_for_tier": tiers, "infeasible_rates_above_min": gaps,
            "full_tier_rows_53_58": full_rows,
            "min_rate_for_tier_round_repeats": tiers_round,
            "day1_order_rule": {str(x): day1_languages(x, r) for x in (20, 22, 25, 26, 44, 53)},
            "min_rate_spot_check_in_week1": min_rate_spot_check_week1(r)}


# ---------- the model ----------

def compute(cfg: dict, cap: dict, parity: dict[str, dict[str, float]],
            itl_ms: tuple[float, float]) -> dict:
    """All Part C quantities for the three scenarios, plus the decision rules and schedule."""
    c = cfg["inputs"]
    g = lambda name, s: scenario_value(c[name], s)  # noqa: E731
    out: dict = {"scenarios": {}}
    for s in SCENARIOS:
        r: dict = {}
        days = g("a100_days", s)
        r["a100_wall_hours"] = days * 24
        r["a100_usable_hours"] = r["a100_wall_hours"] * g("a100_usable_fraction", s)

        hours = g("reviewer_hours_per_week", s) * g("reviewer_weeks_before_review", s)
        r["reviewer_hours"] = hours
        r["reviewer"] = reviewer_judgments(hours, g("judgments_per_hour", s), g("calibration_hours", s),
                                           g("duplicate_fraction", s))
        p = g("target_win_rate", s)
        mc = g("meaning_change_assumed", s)
        r["n_needed_lower_above_half_at_target"] = min_n_lower_above(p, 0.5)
        r["n_meaning_fractional_C_CALC_001"] = min_n_upper_below(mc, g("meaning_cap", s))
        r["n_meaning_whole_counts"] = min_n_whole_flags_below(mc, g("meaning_cap", s))  # two-sided Wilson
        r["n_meaning_whole_counts_exact"] = min_n_whole_flags_exact(mc, g("meaning_cap", s),
                                                                    c["meaning_cert_alpha"]["value"])

        # (a) SFT data and compute
        pairs = g("sft_pairs", s)
        reply_en = g("reply_english_tokens", s)
        mean_par = sum(parity["medium"].values()) / len(LANGS)
        tok_pair = 2 * lang_tokens(reply_en, mean_par) + g("prompt_tokens_per_example", s)
        gen_tokens = pairs * g("generation_oversample", s) * lang_tokens(reply_en, mean_par)
        a100_bw = g("a100_bandwidth_gb_s", s) * 1e9
        gen_rate = batched_decode_tok_s(cap["weight_bytes"], a100_bw, int(g("generation_batch", s)),
                                        g("generation_efficiency", s))
        r["sft"] = {"pairs": pairs, "tokens_per_example": tok_pair, "generated_tokens": gen_tokens,
                    "generation_tok_s": gen_rate, "generation_gpu_hours": gen_tokens / gen_rate / 3600,
                    "train_tokens": pairs * tok_pair * g("epochs", s)}
        params = c["main_params"]["value"]
        peak = g("a100_bf16_dense_tflops", s) * 1e12
        mfu = g("training_mfu", s)
        r["sft"]["lora_train_flops"] = training_flops(params, r["sft"]["train_tokens"],
                                                      g("lora_flops_per_param_token", s))
        r["sft"]["lora_train_gpu_hours"] = gpu_hours(r["sft"]["lora_train_flops"], peak, mfu)
        r["sft"]["full_train_gpu_hours"] = gpu_hours(
            training_flops(params, r["sft"]["train_tokens"], 6 + 2), peak, mfu)

        # memory on the A100
        arch = cfg["main_arch"]
        tied = bool(g("tied_embeddings", s))
        d_ff = inferred_d_ff(params, arch["layers"], arch["d_model"], arch["q_heads"],
                             arch["kv_heads"], arch["head_dim"], arch["vocab"], tied)
        lp = lora_params(arch["layers"], arch["d_model"], arch["q_heads"], arch["kv_heads"],
                         arch["head_dim"], d_ff, int(g("lora_rank", s)), bool(g("lora_mlp", s)))
        seq, mb = int(g("train_seq_len", s)), int(g("train_micro_batch", s))
        act = checkpointed_activation_bytes(arch["layers"], seq, mb, arch["d_model"], g("live_layer_factor", s))
        lg = logits_bytes(seq, mb, arch["vocab"], g("logits_bytes_per_elem", s))
        emb = embedding_params(arch["vocab"], arch["d_model"], tied)
        base_w = (params - emb) * g("base_weight_bytes_per_param", s) + emb * g("embedding_weight_bytes_per_param", s)
        m = {"inferred_d_ff": d_ff,
             "full_ft_states": full_ft_state_bytes(params, g("full_ft_bytes_per_param", s)) / 1e9,
             "full_ft_states_8bit_adam": full_ft_state_bytes(params, g("full_ft_8bit_adam_bytes_per_param", s)) / 1e9,
             "lora_trainable_params": lp, "lora_base_weights": base_w / 1e9,
             "lora_adapter_states": lp * g("full_ft_bytes_per_param", s) / 1e9,
             "activations_checkpointed": act / 1e9, "logits": lg / 1e9}
        m["activations_checkpointed_incl_logits"] = m["activations_checkpointed"] + m["logits"]
        m["lora_total"] = m["lora_base_weights"] + m["lora_adapter_states"] + m["activations_checkpointed_incl_logits"]
        m["full_ft_total_lower_bound"] = m["full_ft_states"] + m["activations_checkpointed_incl_logits"]
        m["full_ft_total_8bit_adam"] = m["full_ft_states_8bit_adam"] + m["activations_checkpointed_incl_logits"]
        # same totals with a chunked loss that keeps only bf16 logits (VER-011 D10, D11)
        lg_chunk = logits_bytes(seq, mb, arch["vocab"], c["chunked_loss_bytes_per_elem"]["value"]) / 1e9
        m["logits_chunked_loss"] = lg_chunk
        for key in ("lora_total", "full_ft_total_lower_bound", "full_ft_total_8bit_adam"):
            m[key + "_chunked_loss"] = m[key] - m["logits"] + lg_chunk
        dev, vis = c["a100_memory_bytes"]["value"] / 1e9, c["a100_cuda_visible_bytes"]["value"] / 1e9
        usable = dev * (1 - c["memory_planning_margin_fraction"]["value"])
        m["fit"] = {key: {"gb": m[key], "headroom_gb_vs_80e9": dev - m[key],
                          "headroom_gb_vs_cuda_visible": vis - m[key], "fits_with_margin": m[key] <= usable}
                    for key in ("lora_total", "lora_total_chunked_loss", "full_ft_total_lower_bound",
                                "full_ft_total_lower_bound_chunked_loss", "full_ft_total_8bit_adam",
                                "full_ft_total_8bit_adam_chunked_loss")}
        r["memory_gb"] = m

        # deployment on the (ASSUMED) L4: adapter served unmerged vs a second full model
        adapter_b = lp * 2
        shapes = {}
        for tie in (False, True):
            for mats in (2, 3):
                dff = inferred_d_ff(params, arch["layers"], arch["d_model"], arch["q_heads"],
                                    arch["kv_heads"], arch["head_dim"], arch["vocab"], tie, mats)
                shapes[f"tied={int(tie)},mlp_matrices={mats}"] = 2 * lora_params(
                    arch["layers"], arch["d_model"], arch["q_heads"], arch["kv_heads"], arch["head_dim"],
                    dff, int(g("lora_rank", s)), bool(g("lora_mlp", s)), mats) / 1e6
        seq_bytes = cap["kv_bytes_per_token"] * 4096
        r["deployment"] = {
            "adapter_mb_bf16": adapter_b / 1e6,
            "adapter_mb_by_mlp_shape": shapes,
            "slack_mb_before_losing_a_full_sequence":
                (cap["kv_pool_bytes"] - sequences_fitting(cap["kv_pool_bytes"], cap["kv_bytes_per_token"], 4096)
                 * seq_bytes) / 1e6,
            "full_seqs_with_unmerged_adapter": sequences_fitting(cap["kv_pool_bytes"] - adapter_b,
                                                                 cap["kv_bytes_per_token"], 4096),
            "full_seqs_with_second_full_model": sequences_fitting(cap["kv_pool_bytes"] - cap["weight_bytes"],
                                                                  cap["kv_bytes_per_token"], 4096)}

        # (b) rewriter on the production L4 (ASSUMED serving GPU)
        rw_params = g("rewriter_params", s)
        rw_w = rw_params * 2
        reply_tok = lang_tokens(reply_en, mean_par)
        rw_tokens_each = 2 * reply_tok + g("rewrite_instruction_tokens", s)
        rw_reserve = g("rewriter_kv_bytes_per_token", s) * g("rewriter_concurrent_rewrites", s) * rw_tokens_each
        pool_after = rewriter_pool_bytes(cap["kv_pool_bytes"], rw_w, rw_reserve)
        l4_bw = c["l4_bandwidth_gb_s"]["value"] * 1e9
        main_step = decode_step_floor_s(cap["weight_bytes"], l4_bw)
        rw_step = decode_step_floor_s(rw_w, l4_bw)
        rw_prefill = 2 * rw_params * reply_tok / (c["l4_fp16_dense_tflops"]["value"] * 1e12 * g("prefill_mfu", s))
        r["rewriter"] = {
            "tokens_per_rewrite": rw_tokens_each, "weight_gb": rw_w / 1e9, "kv_reserve_gb": rw_reserve / 1e9,
            "main_pool_gb_before": cap["kv_pool_bytes"] / 1e9, "main_pool_gb_after": pool_after / 1e9,
            "main_full_seqs_before": sequences_fitting(cap["kv_pool_bytes"], cap["kv_bytes_per_token"], 4096),
            "main_full_seqs_after": sequences_fitting(pool_after, cap["kv_bytes_per_token"], 4096),
            "extra_weight_read_fraction": rw_w / cap["weight_bytes"], "reply_tokens": reply_tok,
            "latency_floor": rewriter_latency_s(reply_tok, main_step, rw_step, rw_prefill),
            "first_visible_at_bench_itl_s": [reply_tok * itl_ms[0] / 1000, reply_tok * itl_ms[1] / 1000]}

        # (c) prompting overhead: low uses XLM-R parity, medium/high o200k (both proxies, E-042)
        po = {}
        for lang in LANGS:
            par = parity["low"][lang] if s == "low" else parity["medium"][lang]
            ov = prompt_overhead_tokens(g("instruction_tokens", s), int(g("few_shot_k", s)),
                                        g("shot_english_tokens", s), par)
            ov_x = prompt_overhead_tokens(g("instruction_tokens", s), int(g("few_shot_k", s)),
                                          g("shot_english_tokens", s), parity["low"][lang])
            typical = g("typical_request_tokens", s)
            before = sequences_fitting(cap["kv_pool_bytes"], cap["kv_bytes_per_token"], typical)
            after = sequences_fitting(cap["kv_pool_bytes"], cap["kv_bytes_per_token"], typical + ov)
            po[lang] = {"parity_used": par, "overhead_tokens": ov, "share_of_4096": ov / 4096,
                        "kv_mb_per_request": ov * cap["kv_bytes_per_token"] / 1e6,
                        "seqs_at_typical_before": before, "seqs_at_typical_after": after,
                        "concurrency_loss": 1 - after / before,
                        "overhead_tokens_xlmr": ov_x,
                        "seqs_at_typical_after_xlmr": sequences_fitting(
                            cap["kv_pool_bytes"], cap["kv_bytes_per_token"], typical + ov_x)}
        r["prompting"] = po
        out["scenarios"][s] = r

    # rewriter candidates at equal settings (medium concurrency and reply length; VER-010 E-067 a)
    reply_med = lang_tokens(scenario_value(c["reply_english_tokens"], "medium"),
                            sum(parity["medium"].values()) / len(LANGS))
    each = 2 * reply_med + scenario_value(c["rewrite_instruction_tokens"], "medium")
    conc = scenario_value(c["rewriter_concurrent_rewrites"], "medium")
    names = {"low": "Qwen2.5-0.5B-Instruct", "medium": "gemma-3-1b-it", "high": "Qwen3-0.6B"}
    out["rewriter_equal_settings"] = {
        names[s]: rewriter_full_seqs(cap, scenario_value(c["rewriter_params"], s),
                                     scenario_value(c["rewriter_kv_bytes_per_token"], s), conc, each)
        for s in SCENARIOS}
    out["bench_itl_ms_range"] = list(itl_ms)
    rules = rules_from_config(c)
    out["decision_rules"] = decision_rules(rules)
    loss = {s: max(v["concurrency_loss"] for v in out["scenarios"][s]["prompting"].values()) for s in SCENARIOS}
    out["decision_rules"]["test_cases"] = test_cases(rules, rules["n_final_target"], loss)
    return out


def summary_lines(res: dict) -> list[str]:
    """Plain-text tables of the headline quantities."""
    sc = res["scenarios"]
    rows = [
        ("A100 usable hours", lambda r: f"{r['a100_usable_hours']:.0f}"),
        ("reviewer unique judgments (30 h)", lambda r: f"{r['reviewer']['unique']:.0f}"),
        ("n meaning <5%, whole counts, Wilson 2-s", lambda r: f"{r['n_meaning_whole_counts']}"),
        ("n meaning <5%, whole counts, exact 1-s", lambda r: f"{r['n_meaning_whole_counts_exact']}"),
        ("SFT pairs", lambda r: f"{r['sft']['pairs']:.0f}"),
        ("pair generation GPU-h", lambda r: f"{r['sft']['generation_gpu_hours']:.2f}"),
        ("LoRA train GPU-h (with recompute)", lambda r: f"{r['sft']['lora_train_gpu_hours']:.2f}"),
        ("LoRA total GB", lambda r: f"{r['memory_gb']['lora_total']:.1f}"),
        ("full FT GB, AdamW 16-18 B/param", lambda r: f"{r['memory_gb']['full_ft_total_lower_bound']:.1f}"),
        ("full FT GB, 8-bit Adam", lambda r: f"{r['memory_gb']['full_ft_total_8bit_adam']:.1f}"),
        ("LoRA GB, chunked loss", lambda r: f"{r['memory_gb']['lora_total_chunked_loss']:.1f}"),
        ("full FT AdamW GB, chunked loss", lambda r: f"{r['memory_gb']['full_ft_total_lower_bound_chunked_loss']:.1f}"),
        ("LoRA headroom vs 80e9 B (GB)", lambda r: f"{r['memory_gb']['fit']['lora_total']['headroom_gb_vs_80e9']:.1f}"),
        ("adapter MB (bf16, unmerged)", lambda r: f"{r['deployment']['adapter_mb_bf16']:.1f}"),
        ("main 4096-seqs with rewriter", lambda r: f"{r['rewriter']['main_full_seqs_before']} -> {r['rewriter']['main_full_seqs_after']}"),
        ("first visible text, floor (s)", lambda r: f"{r['rewriter']['latency_floor']['first_visible_s']:.1f}"),
        ("first visible text, bench ITL (s)", lambda r: "{:.1f}-{:.1f}".format(*r["rewriter"]["first_visible_at_bench_itl_s"])),
        ("prompt overhead tok (kan)", lambda r: f"{r['prompting']['kan_Knda']['overhead_tokens']:.0f}"),
    ]
    head = f"{'quantity':38s}" + "".join(f"{s:>16s}" for s in SCENARIOS)
    lines = [head, "-" * len(head)]
    for name, fn in rows:
        lines.append(f"{name:38s}" + "".join(f"{fn(sc[s]):>16s}" for s in SCENARIOS))
    d = res["decision_rules"]
    t, oc = d["thresholds"], d["operating_characteristics"]
    lines += ["", "decision rules (per language)",
              f"screen: go >= {t['screen_go1']}/81, stop <= {t['screen_stop_max_wins']}/81, else pooled go >= "
              f"{t['screen_go_pooled']}/162; meaning kill >= {t['screen_kill_flags1']}/81 or "
              f">= {t['screen_kill_flags_pooled']}/162",
              "screen P(go) by p: " + ", ".join(f"{p} {v:.3f}" for p, v in oc["screen_go"].items()),
              f"adapter: non-inferior >= {t['adapter_noninferior_wins']}/100, superior >= "
              f"{t['adapter_superior_wins']}/100, meaning kill >= {t['adapter_kill_flags']}/100",
              f"final n {t['n_final_target']}: wins >= {t['final_wins_needed']}, flags <= "
              f"{t['final_flags_allowed']}; min n for power {t['power_target']}: {t['n_final_min']}",
              f"final P(wins and flags) at p {t['p_target']}, q {t['q_target']}: {oc['final_pass_target']:.3f}; "
              f"revision-1 memo rule (200/120/<=3): {oc['old_rules_final_pass_at_target']:.3f}; "
              f"its 216/123/<=4 table variant: {oc['old_rules_supporting_table_216_at_target']:.3f}",
              "wins-and-flags probability by n: first n {first_n}, always from {always_from}, worst "
              "{worst_n_in_range} ({worst_value:.3f})".format(**oc["pass_probability_by_n"]),
              "complete metric at n {n} (planning values a {a}, s {s}): wins {p_wins:.4f}, flags {p_flags:.4f}, "
              "repeats {repeat_agreement_needed}/{repeats} {p_repeat:.4f}, script <= {script_errors_allowed} wrong "
              "{p_script:.4f}; product {product:.3f}, bound {bound:.3f}".format(
                  **oc["full_metric_at_target"], a=t["repeat_agreement_plan"], s=t["script_correct_plan"]),
              "complete-metric bound by n: first n {first_n}, always from {always_from}, below 0.8 in range: "
              "{n_below_in_range}".format(**oc["full_metric_by_n"]),
              "repeat agreement break-even at n {}: bound {:.3f}, product {:.3f}".format(
                  t["n_final_target"], oc["repeat_agreement_break_even_at_target_n"]["bound"],
                  oc["repeat_agreement_break_even_at_target_n"]["product"]),
              "screen P(go) with meaning kill: " + ", ".join(
                  f"{p} {v:.3f}" for p, v in oc["screen_go_with_meaning_kill"].items()),
              "", "reviewer schedule (worst-case path; P = complete-metric bound)"]
    for rate, plan in d["schedule"].items():
        if plan["feasible"]:
            lines.append(f"{rate:>3s}/h: tier {plan['tier']:12s} n_final {plan['n_final_per_language']:>3d} "
                         f"(>= {plan['final_wins_needed']} wins, <= {plan['final_flags_allowed']} flags, "
                         f"P {plan['final_pass_probability']:.3f}; affordable {plan['n_affordable']}) "
                         f"weeks {'/'.join(f'{h:.1f}' for h in plan['hours_by_week'])} = "
                         f"{plan['total_hours']:.1f} h; stage 2 by day {plan['stage2_day']}; "
                         f"fallback {'yes' if plan['fallback_covered'] else 'no'}")
        else:
            lines.append(f"{rate:>3s}/h: no feasible tier")
    lines.append("min rate per tier: " + ", ".join(f"{k} {v}" for k, v in d["min_rate_for_tier"].items()))
    lines.append("infeasible rates above the minimum: " + ", ".join(
        f"{k} {v}" for k, v in d["infeasible_rates_above_min"].items() if v))
    lines.append(f"spot-check fits week 1 from {d['min_rate_spot_check_in_week1']}/h")
    lines.append("min rate per tier with round(n/9) repeats (sensitivity): " + ", ".join(
        f"{k} {v}" for k, v in d["min_rate_for_tier_round_repeats"].items()))
    lines.append("full tier by rate (n, bound): " + ", ".join(
        f"{k}/h {v[0]} {v[1]:.4f}" for k, v in d["full_tier_rows_53_58"].items()))
    lines.append("day-1 order (rate -> languages screened, certifiable): " + ", ".join(
        f"{k}/h {'+'.join(v['screen'])} {'yes' if v['certifiable'] else 'no'}"
        for k, v in d["day1_order_rule"].items()))
    e2e = oc["end_to_end_good_candidate"]
    lines.append(f"end to end, good candidate: screen go {e2e['screen_go']:.4f} x final bound "
                 f"{e2e['final_bound_at_target']:.4f} = {e2e['product']:.4f} ({e2e['product_at_53_per_hour']:.4f} at 53/h)")
    lines.append("within-gate ICC -> complete-metric bound at the target n: " + ", ".join(
        f"{k} {v:.4f}" for k, v in oc["full_metric_within_gate_icc"].items()))
    lines.append(f"knife edge: bound at n 299 = {oc['knife_edge_n299']:.5f}")
    eq = res["rewriter_equal_settings"]
    lines.append("rewriter at equal settings: " + ", ".join(f"{k} {v}" for k, v in eq.items()))
    return lines


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--config", type=Path, default=Path("submission/partC/config/c_inputs.json"))
    ap.add_argument("--capacity", type=Path,
                    default=Path("submission/partB/results/B1-CALC-001/capacity/capacity.json"))
    ap.add_argument("--parity", type=Path,
                    default=Path("submission/partA/results/A3-EXP-004b/boot/bootstrap.json"))
    ap.add_argument("--bench", type=Path, default=Path("bench/bench_log.csv"))
    ap.add_argument("--out", type=Path, help="results directory to create (must not exist)")
    args = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s", stream=sys.stderr)

    if args.out and args.out.exists():
        LOG.error("output directory %s already exists; use a new ID", args.out)
        return 2
    cfg = json.loads(args.config.read_text(encoding="utf-8"))
    cap = load_capacity(args.capacity)
    parity = {"low": load_parity(args.parity, "xlm-roberta-base"),
              "medium": load_parity(args.parity, "o200k_base")}
    itl = load_itl_range_ms(args.bench)
    res = compute(cfg, cap, parity, itl)
    res["inputs_used"] = {"capacity": cap, "parity": parity, "config": cfg}
    print("\n".join(summary_lines(res)))
    if args.out:
        args.out.mkdir(parents=True)
        (args.out / "calculations.json").write_text(json.dumps(res, indent=1, sort_keys=True) + "\n",
                                                   encoding="utf-8")
        LOG.info("wrote %s", args.out / "calculations.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
