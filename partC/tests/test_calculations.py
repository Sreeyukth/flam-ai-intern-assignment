"""Tests for submission/partC/calculations.py on hand-checked values."""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "submission" / "partC"))
import calculations as C  # noqa: E402

CONFIG = ROOT / "submission/partC/config/c_inputs.json"
CAPACITY = ROOT / "submission/partB/results/B1-CALC-001/capacity/capacity.json"
PARITY = ROOT / "submission/partA/results/A3-EXP-004b/boot/bootstrap.json"


def test_wilson_textbook_50_of_100():
    # Hand: centre 0.5; half = 1.96*sqrt(0.0025 + 3.8415/40000)/(1 + 3.8415/100) = 0.09617
    lo, hi = C.wilson_interval(0.5, 100)
    assert lo == pytest.approx(0.40383, abs=5e-5)
    assert hi == pytest.approx(0.59617, abs=5e-5)


def test_wilson_rejects_bad_input():
    with pytest.raises(ValueError):
        C.wilson_interval(0.5, 0)
    with pytest.raises(ValueError):
        C.wilson_interval(1.2, 10)


def test_min_n_lower_above_is_the_first_passing_n():
    n = C.min_n_lower_above(0.65, 0.5)
    assert C.wilson_interval(0.65, n)[0] > 0.5
    assert C.wilson_interval(0.65, n - 1)[0] <= 0.5


def test_min_n_upper_below_is_the_first_passing_n():
    n = C.min_n_upper_below(0.02, 0.05)
    assert C.wilson_interval(0.02, n)[1] < 0.05
    assert C.wilson_interval(0.02, n - 1)[1] >= 0.05


def test_reviewer_judgments_hand():
    # 25 h - 3 h calibration = 22 h; 22 * 60 = 1320; 10% repeats = 132; unique 1188
    r = C.reviewer_judgments(25, 60, 3, 0.1)
    assert r["total"] == pytest.approx(1320)
    assert r["unique"] == pytest.approx(1188)


def test_prompt_overhead_hand_kannada_medium():
    # 200 + 2 * 120 * 1.968 = 672.32
    assert C.prompt_overhead_tokens(200, 2, 120, 1.968) == pytest.approx(672.32)


def test_decode_floor_matches_part_b():
    # 8.4e9 B / 300e9 B/s = 28.0 ms (Part B memory-bound floor)
    assert C.decode_step_floor_s(8.4e9, 300e9) == pytest.approx(0.028)


def test_batched_decode_hand():
    # 0.5 * 32 * 2.039e12 / 8.4e9 = 32.624e12 / 8.4e9 = 3883.8095 tok/s
    assert C.batched_decode_tok_s(8.4e9, 2.039e12, 32, 0.5) == pytest.approx(3883.8095, rel=1e-6)


def test_training_flops_and_hours_hand():
    # 6 * 1e9 * 1e6 = 6e15 FLOP; at 312e12 * 0.3 = 9.36e13 FLOP/s -> 64.10 s -> 0.017806 h
    f = C.training_flops(1e9, 1e6, 6)
    assert f == pytest.approx(6e15)
    assert C.gpu_hours(f, 312e12, 0.3) == pytest.approx(6e15 / 9.36e13 / 3600)


def test_full_ft_state_bytes_zero_accounting():
    assert C.full_ft_state_bytes(4.2e9, 16) == pytest.approx(67.2e9)


def test_lora_params_tiny_hand():
    # d=4, q_out=2*2=4, kv_out=1*2=2, r=1: q 8 + k 6 + v 6 + o 8 = 28 per layer
    assert C.lora_params(1, 4, 2, 1, 2, d_ff=10, rank=1, include_mlp=False) == 28
    # with MLP: + 3 * (4 + 10) = 42 -> 70
    assert C.lora_params(1, 4, 2, 1, 2, d_ff=10, rank=1, include_mlp=True) == 70
    assert C.lora_params(3, 4, 2, 1, 2, d_ff=10, rank=2, include_mlp=False) == 3 * 2 * 28


def test_inferred_d_ff_round_trip():
    # Build a parameter count from a known MLP width and recover it.
    layers, d, qh, kvh, hd, vocab, dff = 2, 8, 2, 1, 4, 100, 20
    attn = d * qh * hd * 2 + d * kvh * hd * 2
    params = vocab * d + layers * (attn + 3 * d * dff)
    assert C.inferred_d_ff(params, layers, d, qh, kvh, hd, vocab, True) == pytest.approx(dff)


def test_checkpointed_activations_hand():
    # stored 2*3*1*4*2 = 48 B; live 3*1*4*34 = 408 B; total 456 B
    assert C.checkpointed_activation_bytes(2, 3, 1, 4, 34) == pytest.approx(456)


def test_logits_bytes_hand():
    # 1024 * 8 * 128000 * 4 B = 4,194,304,000 B
    assert C.logits_bytes(1024, 8, 128000, 4) == 4_194_304_000


def test_sequences_fitting_matches_part_b():
    assert C.sequences_fitting(12.08e9, 114688, 4096) == 25
    assert C.sequences_fitting(0, 114688, 4096) == 0


def test_rewriter_latency_first_visible_waits_for_whole_main_reply():
    r = C.rewriter_latency_s(100, 0.028, 0.004, 0.05)
    assert r["main_s"] == pytest.approx(2.8)
    assert r["first_visible_s"] == pytest.approx(2.85)
    assert r["total_s"] == pytest.approx(2.8 + 0.05 + 0.4)


def test_config_every_input_has_status_source_and_three_scenarios():
    cfg = json.loads(CONFIG.read_text(encoding="utf-8"))
    for name, entry in cfg["inputs"].items():
        assert entry.get("status"), name
        assert entry.get("source"), name
        if isinstance(entry["value"], dict):
            assert set(entry["value"]) == set(C.SCENARIOS), name


def test_given_inputs_match_assignment():
    inp = json.loads(CONFIG.read_text(encoding="utf-8"))["inputs"]
    assert inp["a100_days"]["value"] == 14
    assert inp["reviewer_hours_per_week"]["value"] == 10


def test_loaded_inputs_match_verified_results():
    cap = C.load_capacity(CAPACITY)
    assert cap["kv_bytes_per_token"] == 114688  # E-046
    assert cap["kv_pool_bytes"] == pytest.approx(12.08e9)  # E-047
    par = C.load_parity(PARITY, "o200k_base")
    assert par["hin_Deva"] == pytest.approx(1.5721, abs=1e-4)  # E-042
    assert par["tam_Taml"] == pytest.approx(1.9768, abs=1e-4)
    assert C.load_parity(PARITY, "xlm-roberta-base")["mar_Deva"] == pytest.approx(1.2091, abs=1e-4)


def test_main_refuses_existing_output(tmp_path):
    assert C.main(["--out", str(tmp_path)]) == 2


BENCH = ROOT / "bench/bench_log.csv"
C3 = ROOT / "submission/partC/results/C-CALC-009/calc/calculations.json"  # name kept; C-FIX-004 run
C4 = ROOT / "submission/partC/results/C-CALC-010/stdout.txt"  # name kept; C-FIX-004 independent route


_CACHE: dict = {}


def _compute() -> dict:
    """The full model on the repository inputs, computed once per session; each caller gets a copy."""
    if "res" not in _CACHE:
        cfg = json.loads(CONFIG.read_text(encoding="utf-8"))
        _CACHE["res"] = json.dumps(C.compute(cfg, C.load_capacity(CAPACITY),
                                             {"low": C.load_parity(PARITY, "xlm-roberta-base"),
                                              "medium": C.load_parity(PARITY, "o200k_base")},
                                             C.load_itl_range_ms(BENCH)))
    return json.loads(_CACHE["res"])


def test_compute_runs_and_is_monotone_in_reviewer_burden():
    res = _compute()
    u = [res["scenarios"][s]["reviewer"]["unique"] for s in C.SCENARIOS]
    assert u[0] > u[1] > u[2]
    assert all(math.isfinite(res["scenarios"][s]["sft"]["lora_train_gpu_hours"]) for s in C.SCENARIOS)


def test_stored_run_matches_current_code():
    stored = json.loads(C3.read_text(encoding="utf-8"))
    fresh = _compute()
    assert fresh["decision_rules"] == stored["decision_rules"]
    assert fresh["scenarios"] == stored["scenarios"]


# ---------- binomial and threshold helpers, hand-checked ----------

def test_binomial_hand():
    # Bin(4, 0.5): P(2) = 6/16; P(<= 1) = 5/16; P(>= 3) = 5/16
    assert C.binom_pmf(2, 4, 0.5) == pytest.approx(0.375)
    assert C.binom_cdf(1, 4, 0.5) == pytest.approx(5 / 16)
    assert C.binom_sf(3, 4, 0.5) == pytest.approx(5 / 16)
    assert C.binom_cdf(-1, 4, 0.5) == 0.0 and C.binom_sf(0, 4, 0.5) == pytest.approx(1.0)


def test_exact_meaning_threshold_hand():
    # n = 100, cap 5%: P(X <= 1) = 0.95^100 + 100*0.05*0.95^99 = 0.0371 <= 0.05; P(X <= 2) = 0.1183 > 0.05
    assert C.binom_cdf(1, 100, 0.05) == pytest.approx(0.0371, abs=1e-4)
    assert C.max_flags_exact_upper_below(100, 0.05, 0.05) == 1
    assert C.max_flags_exact_upper_below(10, 0.05, 0.05) == -1  # 0 of 10 cannot show < 5%


def test_screen_kill_flags_hand():
    # n = 81, q0 = 2%: P(X >= 5) = 0.0234 <= 0.05; P(X >= 4) = 0.0796 > 0.05
    # (hand-summed with math.comb outside the module; an earlier typed constant 0.0226 was wrong)
    assert C.binom_sf(5, 81, 0.02) == pytest.approx(0.0234, abs=1e-4)
    assert C.binom_sf(4, 81, 0.02) > 0.05
    assert C.min_flags_rejecting(81, 0.02, 0.05) == 5


def test_win_thresholds():
    assert C.min_wins_lower_above(81, 0.5) == 50
    assert C.min_wins_lower_above(162, 0.5) == 94
    assert C.min_wins_lower_above(100, 0.35) == 45
    assert C.min_wins_lower_above(324, 0.5) == 180


def test_two_stage_screen_tiny_hand():
    # n1 = 2, go at 2, stop at 0, pooled go at 3, p = 0.5: stage-1 go 0.25; stage 2 after k1 = 1
    # (prob 0.5) needs k2 = 2 (prob 0.25): 0.125. Total 0.375.
    r = C.two_stage_screen(0.5, 2, 2, 0, 3)
    assert r["p_go"] == pytest.approx(0.375)
    assert r["p_stage2"] == pytest.approx(0.5)


def test_block_hours_hand():
    # 162 unique items, 10% of all judgments repeated: 180 judgments at 60/h = 3.0 h
    assert C.block_hours(162, 60, 0.1) == pytest.approx(3.0)


# ---------- regression tests for the VER-010 / quality-review corrections ----------

def test_E065_whole_count_sample_sizes():
    # VER-010 E-065 (a): fractional flags gave 203 / 457 / 115; whole counts give 257 / 539 / 142.
    assert C.min_n_upper_below(0.02, 0.05) == 203  # original behaviour (fractional 4.06 flags)
    assert C.min_n_whole_flags_below(0.02, 0.05) == 257
    assert C.min_n_whole_flags_below(0.03, 0.05) == 539
    assert C.min_n_whole_flags_below(0.01, 0.05) == 142
    # VER-011 D13: 142 / 257 / 539 use the superseded two-sided Wilson bound; the final rule's one-sided
    # exact test gives 124 / 208 / 410 at observed 1 / 2 / 3%.
    assert [C.min_n_whole_flags_exact(x, 0.05, 0.05) for x in (0.01, 0.02, 0.03)] == [124, 208, 410]


def test_E065_reviewer_budget_30_hours():
    res = _compute()["scenarios"]
    assert [round(res[s]["reviewer"]["unique"]) for s in C.SCENARIOS] == [2268, 1458, 702]


def test_E066_lora_memory_with_corrected_logits():
    m = _compute()["scenarios"]
    assert C.logits_bytes(1024, 8, 128000, 10) / 1e9 == pytest.approx(10.48576)
    assert round(m["medium"]["memory_gb"]["lora_total"], 1) == 21.6
    assert round(m["high"]["memory_gb"]["lora_total"], 1) == 78.3
    assert round(m["low"]["memory_gb"]["lora_base_weights"], 2) == 3.33  # embeddings kept in bf16
    assert round(m["medium"]["sft"]["lora_train_gpu_hours"], 2) == 0.40  # recompute counted


def test_E066_high_case_configuration_and_headroom():
    """VER-011 D9/D10: the high case is 2,048-token sequences x 16 at 18 B/param, and does not fit."""
    inp = json.loads(CONFIG.read_text(encoding="utf-8"))["inputs"]
    assert inp["train_seq_len"]["value"]["high"] == 2048 and inp["train_micro_batch"]["value"]["high"] == 16
    assert inp["full_ft_bytes_per_param"]["value"]["high"] == 18
    hi = _compute()["scenarios"]["high"]["memory_gb"]
    assert round(hi["lora_adapter_states"], 2) == 2.12  # 117.8 M trainable params x 18 B
    # original-vs-fixed wording: at 16 B/param (what the ledger said) the total would be 78.07 GB
    assert round(hi["lora_total"] - hi["lora_trainable_params"] * 2 / 1e9, 2) == 78.07
    fit = hi["fit"]["lora_total"]
    assert round(fit["headroom_gb_vs_80e9"], 2) == 1.70
    assert round(fit["headroom_gb_vs_cuda_visible"], 1) == 6.9
    assert fit["fits_with_margin"] is False  # 1.7 GB < the 8 GB planning margin
    # chunked loss (bf16 logits only): 28.0 GB with 18 B/param states, 27.7 GB with 16
    ch = hi["fit"]["lora_total_chunked_loss"]
    assert round(ch["gb"], 1) == 28.0 and ch["fits_with_margin"] is True
    assert round(ch["gb"] - hi["lora_trainable_params"] * 2 / 1e9, 1) == 27.7


def test_E070_full_finetune_depends_on_optimizer():
    m = _compute()["scenarios"]
    assert C.full_ft_state_bytes(4.2e9, 12) / 1e9 == pytest.approx(50.4)
    assert round(m["medium"]["memory_gb"]["full_ft_total_lower_bound"], 1) == 80.0
    assert round(m["medium"]["memory_gb"]["full_ft_total_8bit_adam"], 1) == 63.2
    assert round(m["low"]["memory_gb"]["full_ft_total_lower_bound"], 1) == 69.4


def test_E070_full_finetune_is_conditional_not_8bit_only():
    """VER-011 D11: 'fits only with 8-bit Adam' is false; the verdict depends on optimizer and scenario."""
    fit = {s: _compute()["scenarios"][s]["memory_gb"]["fit"] for s in C.SCENARIOS}
    assert fit["low"]["full_ft_total_lower_bound"]["fits_with_margin"] is True  # AdamW 69.4 GB fits
    assert fit["medium"]["full_ft_total_lower_bound"]["fits_with_margin"] is False  # 80.0 GB, 0.05 GB left
    assert round(fit["medium"]["full_ft_total_lower_bound"]["headroom_gb_vs_80e9"], 2) == 0.05
    assert fit["high"]["full_ft_total_lower_bound"]["fits_with_margin"] is False  # 143.4 GB
    assert [round(fit[s]["full_ft_total_8bit_adam"]["gb"], 1) for s in C.SCENARIOS] == [52.6, 63.2, 118.2]
    ch = fit["medium"]["full_ft_total_lower_bound_chunked_loss"]
    assert round(ch["gb"], 1) == 71.6 and ch["fits_with_margin"] is True


def test_V12_11a_high_case_fit_row_original_vs_fixed():
    """VER-012 V12-11a: approach_comparison said the high case fits 'LoRA only with a chunked loss'.
    The fit record says full fine-tuning with 8-bit Adam and a chunked loss also fits (67.85 GB)."""
    hi = _compute()["scenarios"]["high"]["memory_gb"]["fit"]
    fits = sorted(k for k, v in hi.items() if v["fits_with_margin"])
    assert fits == ["full_ft_total_8bit_adam_chunked_loss", "lora_total_chunked_loss"]
    assert round(hi["full_ft_total_8bit_adam_chunked_loss"]["gb"], 2) == 67.85
    text = (ROOT / "submission/partC/approach_comparison.md").read_text(encoding="utf-8")
    assert "| LoRA only with a chunked loss |" not in text  # the original cell
    assert "8-bit Adam and a chunked loss (67.9 GB)" in text


def test_V12_11b_low_case_lora_rank_is_8():
    inp = json.loads(CONFIG.read_text(encoding="utf-8"))["inputs"]
    assert inp["lora_rank"]["value"] == {"low": 8, "medium": 16, "high": 64}
    assert _compute()["scenarios"]["low"]["memory_gb"]["lora_trainable_params"] == 4587520  # attention only, r = 8


def test_E067_rewriter_equal_settings_and_measured_latency():
    res = _compute()
    assert res["rewriter_equal_settings"] == {"Qwen2.5-0.5B-Instruct": 23, "gemma-3-1b-it": 20,
                                               "Qwen3-0.6B": 19}
    assert res["bench_itl_ms_range"] == [43.1, 101.79]
    lo, hi = res["scenarios"]["medium"]["rewriter"]["first_visible_at_bench_itl_s"]
    assert lo == pytest.approx(15.75, abs=0.01) and hi == pytest.approx(37.20, abs=0.01)


def test_E068_prompt_overhead_with_xlmr_proxy():
    po = _compute()["scenarios"]["medium"]["prompting"]
    toks = sorted(round(v["overhead_tokens_xlmr"]) for v in po.values())
    seqs = sorted(v["seqs_at_typical_after_xlmr"] for v in po.values())
    assert (toks[0], toks[-1]) == (490, 527)
    assert (seqs[0], seqs[-1]) == (51, 52)


def test_E075_deployment_options():
    d = _compute()["scenarios"]["medium"]["deployment"]
    assert round(d["adapter_mb_bf16"], 1) == 54.8
    assert d["full_seqs_with_unmerged_adapter"] == 25
    assert d["full_seqs_with_second_full_model"] == 7  # (12.08 - 8.4) GB / (114,688 B x 4096)
    # VER-011 D8: size depends on the inferred MLP shape; "keeps 25" has 336 MB of slack
    mb = d["adapter_mb_by_mlp_shape"].values()
    assert (round(min(mb), 1), round(max(mb), 1)) == (52.1, 58.9)
    assert round(d["slack_mb_before_losing_a_full_sequence"]) == 336
    assert C.sequences_fitting(12.08e9 - 337e6, 114688, 4096) == 24  # 337 MB more would cost a sequence


def test_D8_G5_routing_by_setting():
    """G5a: only certified settings get the adapter; the route follows the setting, not the text."""
    cert = ("hi", "kn")
    assert C.route_lora("hi", cert) == "casual-hi-kn" and C.route_lora("kn", cert) == "casual-hi-kn"
    for other in ("ta", "te", "bn", "mr", "en"):
        assert C.route_lora(other, cert) is None
    # documented gap: Marathi text typed under a Hindi setting is routed by the setting
    assert C.route_lora("hi", cert) is not None
    good = [{"setting": "hi", "lora_id": "casual-hi-kn"}, {"setting": "mr", "lora_id": None}]
    bad = good + [{"setting": "mr", "lora_id": "casual-hi-kn"}]
    assert C.g5_routing_ok(good, cert) is True
    assert C.g5_routing_ok(bad, cert) is False


def test_D8_G5_output_check_separates_noise_from_a_real_change():
    """G5b: zero tolerance in batch-invariant mode; otherwise compare against a base-vs-base floor."""
    assert C.g5_output_ok(0, 0, batch_invariant=True) is True
    assert C.g5_output_ok(1, 0, batch_invariant=True) is False
    # equal non-determinism on both sides passes: a byte-identity rule would have failed this
    assert C.g5_output_ok(8, 8, batch_invariant=False) is True
    # 5 vs 0: P(X >= 5 | 5, 1/2) = 1/32 = 0.031 <= 0.05 -> fail; 4 vs 0: 1/16 = 0.0625 -> pass
    assert C.g5_output_ok(5, 0, batch_invariant=False) is False
    assert C.g5_output_ok(4, 0, batch_invariant=False) is True
    # 8 vs 3: P(X >= 8 | 11, 1/2) = (165 + 55 + 11 + 1) / 2048 = 0.113 -> pass
    assert C.binom_sf(8, 11, 0.5) == pytest.approx(232 / 2048)
    assert C.g5_output_ok(8, 3, batch_invariant=False) is True


# ---------- decision rules: the five candidate types ----------

def test_E073_decision_rules_on_five_candidates():
    tc = _compute()["decision_rules"]["test_cases"]
    c1 = tc["1_no_improvement"]
    assert c1["killed_by_day3_or_8"] > 0.95 and c1["old_rule_day3_kill"]["day3_kill_both"] < 0.02
    # VER-011 D5: 0.133 is per language; "in at least one language" is 0.249
    old = c1["old_rule_day3_kill"]
    assert round(old["day3_kill_one_language"], 3) == 0.133
    assert round(old["day3_kill_at_least_one_language"], 3) == 0.249
    k = C.binom_cdf(35, 81, 0.5)
    assert old["day3_kill_at_least_one_language"] == pytest.approx(2 * k - k * k)
    c2 = tc["2_natural_but_meaning_damaging"]
    assert c2["meaning_kill_stage1"] > 0.9 and c2["launch"] < 0.001
    c3 = tc["3_adapter_equal_quality_lower_cost"]
    assert c3["gate_pass"] > 0.85 and c3["old_rule_pass"] < 0.03
    assert c3["gate_pass_if_clearly_worse_0_35"] < 0.03 and c3["gate_pass_if_meaning_damaging_q_0_10"] < 0.06
    c4 = tc["4_better_but_too_expensive"]
    assert c4["prompt_concurrency_loss_no_cache"]["medium"] > c4["cost_budget_loss"]
    assert c4["prompt_concurrency_loss_no_cache"]["low"] < c4["cost_budget_loss"]
    # VER-011 D6: scenario 4 is conditional on G1, not computed
    assert c4["within_budget_without_cache"] == {"low": True, "medium": False, "high": False}
    assert c4["outcome"].startswith("asserted, not computed") and "UNKNOWN until G1" in c4["outcome"]
    c5 = tc["5_good_hindi_poor_kannada"]
    assert c5["kannada_killed"] > 0.95 and c5["old_rule_kannada_killed_day3"] < 0.001
    # launch uses the complete metric (VER-012 V12-04): 0.858 with wins and flags only, 0.827 complete
    assert round(c5["launch_hindi_only"], 3) == 0.827
    assert round(c3["then_final_pass_at_target"], 3) == 0.849


def test_E073_rules_do_not_contradict():
    r = C.rules_from_config(json.loads(CONFIG.read_text(encoding="utf-8"))["inputs"])
    # every go threshold is the same test (Wilson lower bound > 0.5), only n differs
    for n, k in ((81, r["screen_go1"]), (162, r["screen_go_pooled"]), (324, r["final_wins_needed"])):
        assert C.wilson_interval(k / n, n)[0] > 0.5 >= C.wilson_interval((k - 1) / n, n)[0]
    # a screen stop (<= 40/81) can never coexist with a stage-1 go (>= 50/81)
    assert r["screen_stop_max_wins"] < r["screen_go1"]
    # meaning screens are more lenient than the final bound: per item, the screen kill rate is above 5%
    assert r["screen_kill_flags1"] / 81 > 0.05 and r["final_flags_allowed"] / 324 < 0.05
    # the final n meets the power target on the COMPLETE metric (tested at n itself; VER-012 V12-04)
    assert r["n_final_min"] == 234
    assert C.full_metric_at_n(r["n_final_target"], r)["bound"] >= r["power_target"]


def test_E073_revision1_comparison_labels():
    """VER-011 D1: 0.405 belongs to the revision-1 memo's rule; the 216-item table variant gives 0.563."""
    oc = _compute()["decision_rules"]["operating_characteristics"]
    assert round(oc["old_rules_final_pass_at_target"], 3) == 0.405  # >= 120 of 200, <= 3 flags
    assert oc["old_rules_final_pass_at_target"] == pytest.approx(C.binom_sf(120, 200, 0.65) * C.binom_cdf(3, 200, 0.02))
    assert round(oc["old_rules_supporting_table_216_at_target"], 3) == 0.563  # >= 123 of 216, <= 4 flags
    assert C.min_wins_lower_above(216, 0.5) == 123


def test_E073_screen_go_with_and_without_meaning_kill():
    """VER-011 D7: 0.039 / 0.975 are wins only; with the meaning kill at q = 2% they are 0.037 / 0.946."""
    oc = _compute()["decision_rules"]["operating_characteristics"]
    assert (round(oc["screen_go"]["0.5"], 3), round(oc["screen_go"]["0.65"], 3)) == (0.039, 0.975)
    w = oc["screen_go_with_meaning_kill"]
    assert (round(w["0.5"], 4), round(w["0.65"], 3)) == (0.0375, 0.946)


def test_D2_pass_probability_is_sawtoothed_in_n():
    """VER-011 D2: n >= 234 does not guarantee 0.8; every n >= 286 does."""
    saw = _compute()["decision_rules"]["operating_characteristics"]["pass_probability_by_n"]
    assert saw["first_n"] == 234 and saw["always_from"] == 286
    assert saw["worst_n_in_range"] == 259 and round(saw["worst_value"], 3) == 0.735
    # VER-012 V12-19a: the band starts at 237, and the set is pinned exactly (not as a subset)
    assert set(saw["n_below_in_range"]) == set(range(237, 260)) | set(range(280, 286))
    assert C.final_pass_at_n(284, 0.65, 0.02, 0.05, 0.05) < 0.8 < C.final_pass_at_n(293, 0.65, 0.02, 0.05, 0.05)


def test_D13_selection_effect_and_repeat_agreement_per_language():
    oc = _compute()["decision_rules"]["operating_characteristics"]
    sel = oc["selected_language_screen_go_null"]
    assert round(sel["wins_only"], 3) == 0.073 and round(sel["single_language_wins_only"], 3) == 0.039
    assert round(sel["with_meaning_kill"], 3) == 0.071  # VER-012 V12-19c
    # V12-08 context: both languages continuing independently, P(at least one go) = 1 - (1 - x)^2
    go = oc["screen_go"]["0.5"], oc["screen_go_with_meaning_kill"]["0.5"]
    assert [round(1 - (1 - x) ** 2, 3) for x in go] == [0.076, 0.074]
    # 324 items per language with 10% repeats -> 36 repeats; 75% -> 27 per language (54 was pooled)
    assert oc["repeat_agreement_needed_per_language"] == 27
    assert oc["repeat_agreement_pooled_two_languages"] == 54


def test_D12_policy_inputs_have_a_config_source():
    inp = json.loads(CONFIG.read_text(encoding="utf-8"))["inputs"]
    assert inp["language_script_min"]["value"] == 0.99
    assert inp["spot_check_deadline_day"]["value"] == 10
    assert inp["a100_memory_bytes"]["value"] == 80e9
    assert inp["memory_planning_margin_fraction"]["value"] == 0.1


def test_E074_schedule_sensitivity():
    res = _compute()["decision_rules"]
    s = res["schedule"]
    assert [s[k]["tier"] for k in ("30", "45", "60", "90")] == ["one_language", "no_adapter", "full", "full"]
    # 45/h affords 303 items, but 299-310 sit in a dip of the complete-metric bound: the plan uses 298
    assert (s["45"]["n_affordable"], s["45"]["n_final_per_language"]) == (303, 298)
    assert [s[k]["n_final_per_language"] for k in ("30", "60", "90")] == [324, 324, 324]
    for plan in s.values():
        if not plan["feasible"]:
            continue
        assert plan["total_hours"] <= 30 + 1e-9
        assert all(h <= 10 + 1e-9 for h in plan["hours_by_week"])
        assert plan["final_pass_probability"] >= 0.8  # complete-metric bound at the planning values
        assert plan["fallback_covered"] == (plan["tier"] == "full")  # D4
    assert s["20"]["feasible"] is False  # below 22/h no language can be certified
    # D13: thresholds at the reduced final n (298: >= 166 wins, <= 8 flags, >= 25 of 33 repeats)
    p45 = s["45"]
    assert (p45["final_wins_needed"], p45["final_flags_allowed"]) == (166, 8)
    assert (p45["final_repeats"], p45["final_repeat_agreement_needed"]) == (33, 25)
    assert round(p45["final_pass_probability"], 3) == 0.802
    # D3: the spot-check is in week 2; it would fit week 1 only from 71/h (11.2 h at 60/h)
    assert res["min_rate_spot_check_in_week1"] == 71
    spot = [b for b in s["60"]["blocks"] if b["block"] == "teacher spot-check (fallback)"]
    assert spot[0]["week"] == 2
    assert round(3 + C.block_hours(162, 60, 0.1) * 2 + C.block_hours(120, 60, 0.1), 1) == 11.2


def test_V12_04_tier_minimums_on_the_complete_metric_original_vs_fixed():
    """VER-012 V12-04: tiers were tested on wins and flags only; on the complete metric the minimum
    rates move from 53 / 37 (gaps 38-39) / 26 / 20 to 53 / 44 / 26 / 22 per hour."""
    res = _compute()["decision_rules"]
    assert res["min_rate_for_tier"] == {"full": 53, "no_adapter": 44, "one_language": 26,
                                        "one_language_single_screen": 22}
    assert all(v == [] for v in res["infeasible_rates_above_min"].values())  # largest-feasible-n rule
    s = res["schedule"]
    # two languages from 44/h; at 37 and 40/h one language (revision 3 said two at exactly 37/h)
    assert [s[k]["languages_after_day1"] for k in ("37", "40", "44", "52", "53")] == [1, 1, 2, 2, 2]
    assert s["22"]["tier"] == "one_language_single_screen" and s["26"]["tier"] == "one_language"
    # original behaviour: the wins-and-flags test accepted the no-adapter tier at 37/h (n 235)
    r = C.rules_from_config(json.loads(CONFIG.read_text(encoding="utf-8"))["inputs"])
    assert C.final_pass_at_n(235, 0.65, 0.02, 0.05, 0.05) >= 0.8
    assert C.full_metric_at_n(235, r)["bound"] < 0.8
    assert C.plan_tier("no_adapter", 37, r)["feasible"] is False


def test_V12_04_complete_success_metric_probability():
    """VER-012 V12-04: 0.881 covered wins and flags only. The complete metric at 324 items, planning
    values a = 0.85 agreement and s = 0.995 script correctness: product 0.849, bound 0.844."""
    oc = _compute()["decision_rules"]["operating_characteristics"]
    fm = oc["full_metric_at_target"]
    assert round(oc["final_pass_target"], 3) == 0.881  # original quoted figure: wins x flags
    assert (fm["repeats"], fm["repeat_agreement_needed"], fm["script_errors_allowed"]) == (36, 27, 20)
    assert (round(fm["p_wins"], 4), round(fm["p_flags"], 4)) == (0.9998, 0.8813)
    assert (round(fm["p_repeat"], 4), round(fm["p_script"], 4)) == (0.9649, 0.9985)
    assert (round(fm["product"], 3), round(fm["bound"], 3)) == (0.849, 0.844)
    assert fm["bound"] <= fm["product"] <= oc["final_pass_target"]  # Bonferroni <= independent <= 2 gates
    # hand check of the repeat gate: P(X >= 27 | 36, 0.80) = 0.832 -> joint 0.733 (VER-012's figure)
    assert round(C.binom_sf(27, 36, 0.80), 3) == 0.832
    sens = oc["full_metric_sensitivity"]
    assert round(sens["a=0.8"]["s=0.995"]["product"], 3) == 0.732
    assert round(sens["a=0.8"]["s=0.995"]["bound"], 3) == 0.712
    be = oc["repeat_agreement_break_even_at_target_n"]
    assert (round(be["bound"], 3), round(be["product"], 3)) == (0.827, 0.823)
    # checking script on 324 replies instead of 2,000 would pass a 99.5%-correct candidate only 0.919
    assert round(oc["full_metric_script_at_324_replies_s0995"], 3) == 0.919
    by_n = oc["full_metric_by_n"]
    assert (by_n["first_n"], by_n["always_from"]) == (288, 311)
    assert set(by_n["n_below_in_range"]) == set(range(234, 288)) | set(range(299, 311))
    assert round(oc["full_metric_at_p060"]["bound"], 3) == 0.798  # p = 0.60: just under the bar (0.79846)


def test_E074_52_per_hour_fails_the_power_test_original_vs_fixed():
    """Original rule (final n >= 234) accepted 52/h with n = 284; the fixed rule rejects it (0.788)."""
    r = C.rules_from_config(json.loads(CONFIG.read_text(encoding="utf-8"))["inputs"])
    plan = C.plan_tier("full", 52, r)
    assert plan["feasible"] is False and "284" in plan["reason"]
    assert 284 >= r["n_final_min"]  # what the original n-based test checked
    assert round(C.final_pass_at_n(284, 0.65, 0.02, 0.05, 0.05), 3) == 0.788
    ok = C.plan_tier("full", 53, r)
    assert ok["feasible"] and ok["n_final_per_language"] == 293


def test_two_routes_agree():
    """C-CALC-008 (check_independent.py) reproduces the shared C-CALC-007 values (VER-012 V12-19b)."""
    out = {}
    for line in C4.read_text(encoding="utf-8").splitlines():
        key, _, rest = line.partition(" ")
        out[key] = rest
    stored = json.loads(C3.read_text(encoding="utf-8"))
    for s in C.SCENARIOS:
        r2 = json.loads(out[s])
        r1 = stored["scenarios"][s]
        assert r2["unique_judgments"] == pytest.approx(r1["reviewer"]["unique"])
        assert r2["n_meaning_whole"] == r1["n_meaning_whole_counts"]
        assert r2["lora_total_gb"] == pytest.approx(r1["memory_gb"]["lora_total"], abs=1e-3)
        assert r2["full_ft_8bit_gb"] == pytest.approx(r1["memory_gb"]["full_ft_total_8bit_adam"], abs=1e-3)
        assert r2["seqs_after"] == r1["rewriter"]["main_full_seqs_after"]
        assert r2["seqs_second_full_model"] == r1["deployment"]["full_seqs_with_second_full_model"]
    rules = json.loads(out["rules"])
    t = stored["decision_rules"]["thresholds"]
    for k in ("screen_go1", "screen_go_pooled", "screen_kill_flags1", "screen_kill_flags_pooled",
              "final_wins_needed", "final_flags_allowed", "n_final_min", "adapter_noninferior_wins",
              "adapter_superior_wins", "adapter_kill_flags"):
        assert rules[k] == t[k], k
    oc = stored["decision_rules"]["operating_characteristics"]
    assert rules["final_pass_target"] == pytest.approx(oc["final_pass_target"], abs=1e-4)
    assert rules["case3_gate_pass"] == pytest.approx(
        stored["decision_rules"]["test_cases"]["3_adapter_equal_quality_lower_cost"]["gate_pass"], abs=1e-4)
    sched = json.loads(out["schedule"])
    for rate, plan in stored["decision_rules"]["schedule"].items():
        if not plan["feasible"]:
            assert sched[rate]["tier"] is None
            continue
        assert sched[rate]["tier"] == plan["tier"]
        assert sched[rate]["n_afford"] == plan["n_affordable"]
        assert sched[rate]["n_final"] == plan["n_final_per_language"]
        assert sched[rate]["total_hours"] == pytest.approx(plan["total_hours"], abs=1e-3)
        assert (sched[rate]["wins"], sched[rate]["flags"]) == (plan["final_wins_needed"], plan["final_flags_allowed"])
        assert sched[rate]["pass"] == pytest.approx(plan["final_pass_probability"], abs=1e-4)
    # C-FIX-002 quantities (VER-011 corrections)
    dr = stored["decision_rules"]
    tiers = json.loads(out["tiers"])
    assert {k: v["min"] for k, v in tiers.items() if k != "spot_week1_min"} == dr["min_rate_for_tier"]
    assert {k: v["gaps"] for k, v in tiers.items() if k != "spot_week1_min"} == dr["infeasible_rates_above_min"]
    assert tiers["spot_week1_min"] == dr["min_rate_spot_check_in_week1"]
    oc = dr["operating_characteristics"]
    saw = oc["pass_probability_by_n"]
    assert (rules["power_first_n"], rules["power_always_from"]) == (saw["first_n"], saw["always_from"])
    assert rules["power_below_234_324"] == saw["n_below_in_range"]
    assert rules["old_216_table_pass_target"] == pytest.approx(oc["old_rules_supporting_table_216_at_target"], abs=1e-4)
    assert rules["old_day3_kill_at_least_one_at_half"] == pytest.approx(
        dr["test_cases"]["1_no_improvement"]["old_rule_day3_kill"]["day3_kill_at_least_one_language"], abs=1e-4)
    assert rules["screen_go_with_meaning"]["0.65"] == pytest.approx(oc["screen_go_with_meaning_kill"]["0.65"], abs=1e-4)
    assert rules["selected_language_go_null"] == pytest.approx(oc["selected_language_screen_go_null"]["wins_only"], abs=1e-4)
    assert rules["repeat_needed_per_language"] == oc["repeat_agreement_needed_per_language"]
    for s in C.SCENARIOS:
        r2, m = json.loads(out[s]), stored["scenarios"][s]["memory_gb"]
        assert r2["n_meaning_whole_exact"] == stored["scenarios"][s]["n_meaning_whole_counts_exact"]
        assert r2["lora_chunked_gb"] == pytest.approx(m["lora_total_chunked_loss"], abs=1e-3)
        assert r2["full_ft_chunked_gb"] == pytest.approx(m["full_ft_total_lower_bound_chunked_loss"], abs=1e-3)
        assert r2["lora_headroom_80e9"] == pytest.approx(m["fit"]["lora_total"]["headroom_gb_vs_80e9"], abs=1e-3)
        assert r2["fits_margin"]["full_adamw"] == m["fit"]["full_ft_total_lower_bound"]["fits_with_margin"]
        assert r2["fits_margin"]["lora"] == m["fit"]["lora_total"]["fits_with_margin"]
        assert r2["fits_margin"]["full_8bit_chunked"] == m["fit"]["full_ft_total_8bit_adam_chunked_loss"]["fits_with_margin"]
        dep = stored["scenarios"][s]["deployment"]
        assert r2["adapter_mb_range"] == pytest.approx([min(dep["adapter_mb_by_mlp_shape"].values()),
                                                        max(dep["adapter_mb_by_mlp_shape"].values())], abs=1e-3)
        assert r2["slack_mb"] == pytest.approx(dep["slack_mb_before_losing_a_full_sequence"], abs=1e-3)
    # C-FIX-003: the complete success metric (VER-012 V12-04)
    comp = json.loads(out["complete"])
    fm = oc["full_metric_at_target"]
    assert comp["product"] == pytest.approx(fm["product"], abs=1e-4)
    assert comp["bound"] == pytest.approx(fm["bound"], abs=1e-4)
    assert (comp["repeats"], comp["agree_need"], comp["script_errs"]) == (
        fm["repeats"], fm["repeat_agreement_needed"], fm["script_errors_allowed"])
    assert rules["complete_break_even_a"] == pytest.approx(oc["repeat_agreement_break_even_at_target_n"]["bound"], abs=2e-4)
    assert rules["complete_first_n"] == oc["full_metric_by_n"]["first_n"]
    assert rules["complete_below_234_324"] == oc["full_metric_by_n"]["n_below_in_range"]
    assert rules["complete_324_p060_bound"] == pytest.approx(oc["full_metric_at_p060"]["bound"], abs=1e-4)
    assert rules["complete_324_a080_bound"] == pytest.approx(oc["full_metric_sensitivity"]["a=0.8"]["s=0.995"]["bound"], abs=1e-4)
    tc = dr["test_cases"]
    assert rules["case3_then_final"] == pytest.approx(tc["3_adapter_equal_quality_lower_cost"]["then_final_pass_at_target"], abs=1e-4)
    assert rules["case5_launch_hindi_only_complete"] == pytest.approx(tc["5_good_hindi_poor_kannada"]["launch_hindi_only"], abs=1e-4)
    # C-FIX-004: the VER-013 quantities
    v13 = json.loads(out["ver13"])
    assert {k: [n, round(b, 4)] for k, (n, b) in dr["full_tier_rows_53_58"].items()} == v13["full_rows"]
    assert v13["min_rates_round"] == dr["min_rate_for_tier_round_repeats"]
    assert v13["n299_bound"] == round(oc["knife_edge_n299"], 5)
    e2e = oc["end_to_end_good_candidate"]
    assert (v13["end_to_end"], v13["end_to_end_53"]) == (round(e2e["product"], 4), round(e2e["product_at_53_per_hour"], 4))
    assert {str(k): b for k, b in v13["icc_bound"].items()} == {
        k: round(b, 4) for k, b in oc["full_metric_within_gate_icc"].items() if k != "0.0"}
    assert v13["case5_bound"] == round(tc["5_good_hindi_poor_kannada"]["launch_hindi_only_bound"], 4)
    assert v13["case3_bound"] == round(tc["3_adapter_equal_quality_lower_cost"]["then_final_bound_at_target"], 4)
    assert {k: [s, c] for k, (s, c) in v13["day1_rule"].items()} == {
        k: [v["screen"], v["certifiable"]] for k, v in dr["day1_order_rule"].items()}
    g5 = json.loads(out["g5"])
    assert g5 == {"(0,0,False)": C.g5_output_ok(0, 0, False), "(4,0,False)": C.g5_output_ok(4, 0, False),
                  "(5,0,False)": C.g5_output_ok(5, 0, False), "(8,3,False)": C.g5_output_ok(8, 3, False),
                  "(1,0,True)": C.g5_output_ok(1, 0, True)}


def test_V12_12_bench_itl_upper_end_is_the_preempted_32_request_run():
    """VER-012 V12-12: the 101.79 ms upper end of the measured ITL range comes from a preempted run; it is the
    32-request run (7 preempted), not the 48-request run (100.0 ms), and 96.07 ms is the slowest run without
    preemption. C-FIX-003 first attributed it to the 48-request run; this pins the bench rows."""
    import csv
    rows = list(csv.DictReader((ROOT / "bench/bench_log.csv").open(encoding="utf-8")))
    itl = [(float(r["itl_ms_p50"]), int(r["num_requests"]), int(r["preempted_seqs"])) for r in rows]
    assert max(itl) == (101.79, 32, 7)
    assert [x for x in itl if x[1] == 48] == [(100.0, 48, 23)]
    assert max(x[0] for x in itl if x[2] == 0) == 96.07
    assert min(x[0] for x in itl) == 43.1
    for doc in ("approach_comparison.md", "decision.md", "research_review.md"):
        text = " ".join((ROOT / "submission/partC" / doc).read_text(encoding="utf-8").split())
        assert "48-request run" not in text, doc
        assert "32-request run" in text, doc


def test_E068_other_request_lengths():
    """VER-012 V12-14b: E-068's limitation figures recomputed with the run's token-count method (medium
    prompt overhead, all six languages): 1,000 tokens 105 -> 62-66; 1,500 70 -> 48-50; 2,500 42 -> 33-34.
    The earlier '104 -> 62 / 41 -> 33' did not match this method."""
    cap = C.load_capacity(CAPACITY)
    po = _compute()["scenarios"]["medium"]["prompting"]
    ovs = [v["overhead_tokens"] for v in po.values()]
    fit = lambda n: C.sequences_fitting(cap["kv_pool_bytes"], cap["kv_bytes_per_token"], n)  # noqa: E731
    got = {L: (fit(L), min(fit(L + o) for o in ovs), max(fit(L + o) for o in ovs)) for L in (1000, 1500, 2500)}
    assert got == {1000: (105, 62, 66), 1500: (70, 48, 50), 2500: (42, 33, 34)}


# ---------- C-FIX-004: VER-013 corrections F1-F11 ----------

def _rules() -> dict:
    return C.rules_from_config(json.loads(CONFIG.read_text(encoding="utf-8"))["inputs"])


def test_E079_full_tier_rows_53_to_58_original_vs_fixed():
    """VER-013 F3: final_correction_report.md said "324 from 54/h (0.844)". The largest affordable n
    with bound >= 0.8 is 293 at 53/h, 298 at 54-55/h, 318 at 56/h and 324 only from 57/h."""
    rows = _compute()["decision_rules"]["full_tier_rows_53_58"]
    got = {int(k): (n, round(b, 4)) for k, (n, b) in rows.items()}
    assert got == {53: (293, 0.8201), 54: (298, 0.8021), 55: (298, 0.8021), 56: (318, 0.8206),
                   57: (324, 0.8444), 58: (324, 0.8444)}
    assert got[54][0] != 324  # the original claim
    assert min(k for k, (n, _) in got.items() if n == 324) == 57
    r = _rules()  # the hours quoted in approach_comparison.md section 3
    hours = {x: C.plan_tier("full", x, r) for x in (54, 55, 56, 57)}
    assert {x: round(h["total_hours"], 1) for x, h in hours.items()} == {54: 29.5, 55: 29.1, 56: 29.4, 57: 29.2}
    assert all(max(h["hours_by_week"]) <= 10 + 1e-9 for h in hours.values())
    assert (hours[56]["final_wins_needed"], hours[56]["final_flags_allowed"]) == (177, 9)


def test_E074_non_monotone_plan_and_n299_knife_edge():
    """VER-013 F9: the largest-n rule is not monotone in the rate (53/h 0.820 > 54-55/h 0.802), and
    n = 299 misses the 0.8 bound by 6e-5 (0.79994) while 298 passes (0.8021)."""
    r = _rules()
    b = {n: C.full_metric_at_n(n, r)["bound"] for n in (293, 298, 299, 318)}
    assert round(b[299], 5) == 0.79994 and b[299] < 0.8 <= b[298]
    assert b[293] > b[298] and b[318] > b[298]
    assert C.final_n_for_plan(301, r) == 298 and C.final_n_for_plan(310, r) == 298


def test_E073_end_to_end_probability_vs_the_final_target():
    """VER-013 F8: 0.8 is the final-evaluation bound; end to end (screen go x final bound) a good
    candidate passes 0.9456 x 0.8444 = 0.7985, and 0.776 at 53/h (293 items)."""
    e = _compute()["decision_rules"]["operating_characteristics"]["end_to_end_good_candidate"]
    assert round(e["screen_go"], 4) == 0.9456 and round(e["final_bound_at_target"], 4) == 0.8444
    assert round(e["product"], 4) == 0.7985 and e["product"] < 0.8
    assert round(e["product_at_53_per_hour"], 3) == 0.775  # 0.77548


def test_E078_bound_holds_between_gates_not_within_original_vs_fixed():
    """VER-013 F1: 0.844 is the Bonferroni bound for any dependence BETWEEN the four gates, given i.i.d.
    judgments within each gate. Original wording ("under any dependence") fails once judgments within a
    gate correlate: ICC 0.005 -> 0.732, 0.01 -> 0.666."""
    r = _rules()
    fm = C.full_metric_at_n(324, r)
    icc = {i: C.full_metric_icc(324, r, i)["bound"] for i in (0.0, 0.005, 0.01, 0.02)}
    assert icc[0.0] == pytest.approx(fm["bound"], abs=1e-12)  # ICC 0 is the plan's model
    assert [round(icc[i], 4) for i in (0.005, 0.01, 0.02)] == [0.7316, 0.6662, 0.5782]
    assert icc[0.005] < r["power_target"] <= icc[0.0]  # the unqualified claim is false
    # between-gate range: Bonferroni (attained by disjoint failures) <= joint <= Frechet upper bound
    upper = min(fm[k] for k in ("p_wins", "p_flags", "p_repeat", "p_script"))
    assert fm["bound"] < fm["product"] < upper and round(upper, 3) == 0.881
    # hand check of the beta-binomial: ICC -> 0 approaches the binomial
    assert C.beta_binom_pmf(3, 10, 0.3, 1e-9) == pytest.approx(C.binom_pmf(3, 10, 0.3), rel=1e-6)


def test_E073_probability_labels_scenario5_candidate3_scenario4():
    """VER-013 F5: scenario 5's 0.827 and candidate 3's 0.849 are products of the four gates taken as
    independent; their conservative values are 0.822 and 0.844. Scenario 4 is asserted, not computed."""
    tc = _compute()["decision_rules"]["test_cases"]
    c3, c5 = tc["3_adapter_equal_quality_lower_cost"], tc["5_good_hindi_poor_kannada"]
    assert "product" in c3["then_final_pass_basis"] and "product" in c5["launch_hindi_only_basis"]
    assert (round(c3["then_final_pass_at_target"], 3), round(c3["then_final_bound_at_target"], 3)) == (0.849, 0.844)
    assert (round(c5["launch_hindi_only"], 3), round(c5["launch_hindi_only_bound"], 3)) == (0.827, 0.822)
    assert c5["launch_hindi_only_bound"] < c5["launch_hindi_only"]
    assert tc["4_better_but_too_expensive"]["outcome_status"] == "ASSERTED"


def test_E074_preselected_language_rule():
    """VER-013 F7: Hindi is judged first; Kannada is screened only if the measured rate reaches the
    one-language-both-screened minimum (26/h); 22-25/h certify Hindi alone; below 22/h nothing."""
    r = _rules()
    assert (r["day1_first_language"], r["day1_second_language"]) == ("hin", "kan")
    rule = {x: C.day1_languages(x, r) for x in (21, 22, 25, 26, 53)}
    assert rule[21] == {"screen": ["hin"], "certifiable": False}
    assert rule[22] == rule[25] == {"screen": ["hin"], "certifiable": True}
    assert rule[26]["screen"] == rule[53]["screen"] == ["hin", "kan"]
    import inspect
    assert list(inspect.signature(C.day1_languages).parameters) == ["measured_rate", "r"]  # no outcomes


def test_E074_fixed_10pct_repeat_convention_and_its_sensitivity():
    """VER-013 F2, F4: repeats are floor(n/9) (ASSUMED convention); hours charge n/0.9 judgments.
    Rounding instead moves the two-language floor from 44/h to 43/h; the other floors are unchanged."""
    r = _rules()
    assert r["repeat_rule"] == "floor" and r["duplicate_fraction"] == 0.1
    assert (C.repeats_for(324, 0.1), C.repeats_for(293, 0.1), C.repeats_for(293, 0.1, "round")) == (36, 32, 33)
    assert C.block_hours(293, 53, 0.1) == pytest.approx(293 / 0.9 / 53)  # 32.56 repeats charged
    with pytest.raises(ValueError):
        C.repeats_for(10, 0.1, "ceil")
    dr = _compute()["decision_rules"]
    assert dr["min_rate_for_tier"] == {"full": 53, "no_adapter": 44, "one_language": 26,
                                       "one_language_single_screen": 22}
    assert dr["min_rate_for_tier_round_repeats"] == {"full": 53, "no_adapter": 43, "one_language": 26,
                                                     "one_language_single_screen": 22}
