"""Every number quoted in memo.md, recomputed from C-CALC-009 or from calculations.py; file, structure and
rendering checks (memo.pdf is the hand-in rendering, VER-011 D14)."""

from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "submission" / "partC"))
import calculations as C  # noqa: E402
import render_memo as R  # noqa: E402

PART = ROOT / "submission/partC"
MEMO = (PART / "memo.md").read_text(encoding="utf-8")
RESULT = json.loads((PART / "results/C-CALC-009/calc/calculations.json").read_text(encoding="utf-8"))
RES = RESULT["scenarios"]
MED, LOW, HIGH = RES["medium"], RES["low"], RES["high"]
DR = RESULT["decision_rules"]
T, OC = DR["thresholds"], DR["operating_characteristics"]
HAVE_RENDERER = all(shutil.which(t) for t in R.TOOLS)


def has(text: str) -> None:
    assert text in " ".join(MEMO.split()), text


def lacks(text: str) -> None:
    assert text not in " ".join(MEMO.split()), text


def test_memo_is_at_the_assignment_path_and_old_name_is_gone():
    assert (PART / "memo.md").is_file()
    assert not (PART / "one_page_memo.md").exists()


def test_required_labels_present():
    for label in ("**Decision.**", "**Assumptions**", "**Back-of-envelope arithmetic**", "**Success metric**",
                  "**Kill criterion**", "**Day-1 experiment.**"):
        assert label in MEMO, label


def test_states_that_nothing_was_run_and_the_status_of_its_numbers():
    has("Nothing has been prompted, trained or evaluated; all numbers are calculated.")
    assert "observed 2%" not in MEMO  # QR-02: the 2% is ASSUMED
    has("0.85 if independent, ≥ 0.84 under any dependence between gates, given independent judgments within "
        "each")  # V12-04, VER-013 F1: the bound's scope is stated
    has("Marathi typed under a Hindi setting gets it too")  # V12-17: routing risk named
    has("whole-reply rewriter ends streaming")  # V12-16: a design assumption, scoped
    has("repeat agreement 85% (unmeasured)")  # VER-013 F11: reviewer consistency not yet measured


def test_reviewer_schedule_numbers():
    assert MED["reviewer_hours"] == 30
    plan = DR["schedule"]["60"]
    assert plan["tier"] == "full" and plan["n_final_per_language"] == 324
    assert round(plan["total_hours"], 1) == 27.9
    hours = {b["block"]: 0.0 for b in plan["blocks"]}
    for b in plan["blocks"]:
        hours[b["block"]] += b["hours"]
    assert hours["calibration"] == 3
    assert hours["screen stage 1 (both languages)"] + hours["screen stage 2"] == pytest.approx(6)
    assert round(hours["teacher spot-check (fallback)"], 1) == 2.2
    assert round(hours["adapter gate"], 1) == 3.7
    assert hours["final evaluation"] == pytest.approx(12)
    mins = DR["min_rate_for_tier"]
    assert (mins["full"], mins["no_adapter"], mins["one_language"], mins["one_language_single_screen"]) == \
        (53, 44, 26, 22)  # C-FIX-003: complete metric, largest-feasible-n rule
    assert all(v == [] for v in DR["infeasible_rates_above_min"].values())
    has("10 h × 3 weeks = 30 h")
    has("calibration 3 + screens 6 + fallback 2.2 + adapter gate 3.7 + final 12 (324 per language) "
        "+ launch review 1 = 27.9 h")
    has("With 10% blind repeats: ≥ 53/h: full plan; 44–52/h: two languages, no adapter or fallback; 26–43/h: "
        "one language; 22–25/h: Hindi only, fixed in advance; < 22/h: nothing certified under this plan.")
    assert T["repeat_rule"] == "floor" and T["duplicate_fraction"] == 0.1  # VER-013 F2: the convention named
    lacks("< 22/h: none.")  # VER-013 F2: read as an absolute limit
    lacks("Below 40/h: one language (two fit at exactly 37/h)")  # C-FIX-002 wording, wins-and-flags only
    lacks("Below 52/h drop the adapter round")  # D2: the original wording


def test_sft_and_memory_numbers():
    s, m = MED["sft"], MED["memory_gb"]
    assert s["pairs"] == 2000 and LOW["sft"]["pairs"] == 1000 and HIGH["sft"]["pairs"] == 9200
    assert round(s["generation_gpu_hours"], 1) == 0.2
    assert round(s["lora_train_gpu_hours"], 1) == 0.4
    assert round(m["lora_total"]) == 22
    hi = HIGH["memory_gb"]["fit"]
    assert round(hi["lora_total"]["gb"]) == 78 and not hi["lora_total"]["fits_with_margin"]
    assert round(hi["lora_total_chunked_loss"]["gb"]) == 28
    adamw = [RES[x]["memory_gb"]["fit"]["full_ft_total_lower_bound"] for x in C.SCENARIOS]
    assert [round(a["gb"]) for a in adamw] == [69, 80, 143]
    assert [a["fits_with_margin"] for a in adamw] == [True, False, False]  # "fits low only"
    assert [round(RES[x]["memory_gb"]["full_ft_total_8bit_adam"]) for x in C.SCENARIOS] == [53, 63, 118]
    cfg = json.loads((PART / "config/c_inputs.json").read_text(encoding="utf-8"))["inputs"]
    assert round(80 * (1 - cfg["memory_planning_margin_fraction"]["value"])) == 72
    assert hi["full_ft_total_8bit_adam_chunked_loss"]["fits_with_margin"]
    assert round(hi["full_ft_total_8bit_adam_chunked_loss"]["gb"]) == 68
    has("2,000 pairs (1,000–9,200); generation 0.2 A100-hours; LoRA 0.4 h, 22 GB (high case 78 GB, over the "
        "72 GB our assumed 10% margin allows; 28 GB with a chunked loss)")
    has("Full fine-tuning: 69 / 80 / 143 GB with AdamW, 53 / 63 / 118 GB with 8-bit Adam (68 GB at high with a "
        "chunked loss)")
    lacks("inside our assumed 10% margin")
    lacks("needs 80 GB with AdamW (63 GB with 8-bit Adam)")  # D11: the unconditional original
    assert "≥ 74 GB" not in MEMO  # QR-07


def test_serving_numbers():
    po = MED["prompting"]
    toks = sorted(round(v["overhead_tokens"]) for v in po.values())
    assert (toks[0], toks[-1]) == (577, 674)
    assert {v["seqs_at_typical_before"] for v in po.values()} == {70}
    after = sorted({v["seqs_at_typical_after"] for v in po.values()})
    assert (after[0], after[-1]) == (48, 50)
    d = MED["deployment"]
    mb = d["adapter_mb_by_mlp_shape"].values()
    assert (round(min(mb)), round(max(mb))) == (52, 59) and d["full_seqs_with_unmerged_adapter"] == 25
    rw = MED["rewriter"]
    assert (rw["main_full_seqs_before"], rw["main_full_seqs_after"]) == (25, 20)
    floors = [RES[x]["rewriter"]["latency_floor"]["first_visible_s"] for x in C.SCENARIOS]
    assert [round(f) for f in floors] == [6, 10, 18]
    lo, hi = rw["first_visible_at_bench_itl_s"]
    assert (round(lo), round(hi)) == (16, 37)
    has("add 577–674 tokens (proxy tokenizer): 70 → 48–50 sequences at 1,500 tokens unless prefix-cached "
        "(hypothesis: mostly recovered; load test G1)")
    has("A 52–59 MB unmerged adapter keeps all 25 full sequences")
    has("a 1B rewriter leaves 20 and delays first text about 10 s (6–18 s; 16–37 s measured ITL)")
    lacks("≥ 10 s")  # D12: not a bound
    lacks("likely recovered")  # D12: a hypothesis, now labelled
    assert "(about 10 s)" not in MEMO  # QR-08


def test_success_metric_numbers():
    assert T["n_final_target"] == 324
    assert T["final_wins_needed"] == 180 and T["final_flags_allowed"] == 9
    assert T["repeat_agreement_needed_per_language"] == 27 and round(T["final_repeats_per_language"]) == 36
    assert round(OC["final_pass_target"], 2) == 0.88  # wins and flags alone (in decision.md, not the memo)
    full = OC["full_metric_at_target"]
    assert (round(full["product"], 2), round(full["bound"], 2)) == (0.85, 0.84)
    assert (full["repeats"], full["repeat_agreement_needed"], full["script_errors_allowed"]) == (36, 27, 20)
    assert round(OC["repeat_agreement_break_even_at_target_n"]["bound"], 2) == 0.83
    assert OC["final_meaning_pass"]["0.05"] <= 0.04
    assert C.wilson_interval(180 / 324, 324)[0] > 0.5 > C.wilson_interval(179 / 324, 324)[0]
    assert C.binom_cdf(9, 324, 0.05) <= 0.05 < C.binom_cdf(10, 324, 0.05)
    assert T["language_script_min"] == 0.99  # D12: now a config input
    has("(per language, 324 items, day 19): ≥ 180 wins (two-sided 95% Wilson lower bound > 50%); ≤ 9 meaning "
        "flags (exact one-sided upper bound < 5%)")
    has("≥ 27 of 36 repeats agree; ≥ 99% correct language and script in 2,000 automatic checks; cost within "
        "budget (G1 precondition).")
    has("cost within budget (G1 precondition). Pass probability, four statistical gates: 0.85 if independent, "
        "≥ 0.84 under any dependence between gates, given independent judgments within each (0.73 at "
        "within-gate ICC 0.005); needs repeat agreement ≥ 83%.")
    assert round(OC["full_metric_within_gate_icc"]["0.005"], 2) == 0.73
    e2e = OC["end_to_end_good_candidate"]["product"]
    assert round(e2e, 3) == 0.798 and e2e < 0.8
    lacks("Pass probability, all gates")  # VER-013 F6: "all gates" read as including cost
    lacks("≥ 0.84 under any dependence (wins")  # VER-013 F1: the unqualified wording
    lacks("Pass probability: 0.88 at 65% wins")  # V12-04: wins-and-flags only


def test_kill_criterion_numbers():
    assert (T["screen_go1"], T["screen_stop_max_wins"], T["screen_go_pooled"]) == (50, 40, 94)
    assert (T["screen_kill_flags1"], T["screen_kill_flags_pooled"], T["adapter_kill_flags"]) == (5, 7, 6)
    assert (T["adapter_noninferior_wins"], T["adapter_superior_wins"], T["spot_go"]) == (45, 60, 38)
    assert round(1 - DR["test_cases"]["1_no_improvement"]["screen_go"], 2) == 0.96
    # stage 2 lands in week 1 only when 3 h + 360 judgments fit 10 h: rate >= 52
    assert DR["schedule"]["60"]["stage2_day"] == 3 and DR["schedule"]["45"]["stage2_day"] == 8
    assert C.plan_tier("no_adapter", 52, T)["stage2_day"] == 3
    assert C.plan_tier("no_adapter", 51, T)["stage2_day"] == 8  # week 1 full
    has("Prompting, day 1: go at ≥ 50 of 81 with ≤ 4 flags; kill at ≤ 40 wins or ≥ 5 flags; else judge 81 more.")
    has("Day 3 (day 8 if week 1 is full): go at ≥ 94 of 162 with ≤ 6 flags, else kill")
    has("(a no-effect prompt is killed 96%)")
    has("Below 53/h a kill means no launch; otherwise spot-check a larger open model on 60 pairs in week 2 "
        "(go at ≥ 38).")
    has("vs best prompt ≥ 45 of 100 if it saves cost, else ≥ 60; vs current replies ≥ 60; ≤ 5 flags")  # V12-20
    has("Nothing certified by day 19: no casual launch on day 21.")
    lacks("by day 5")  # D3


def test_day1_numbers():
    # 81 unique per language x 2 languages / (1 - 0.1 repeats) / 60 per hour = 3.0 h; 9 repeats each
    assert C.block_hours(2 * 81, 60, 0.1) == pytest.approx(3.0)
    assert 81 / 0.9 - 81 == pytest.approx(9)
    has("The reviewer judges 81 Hindi items plus 9 repeats first, then Kannada only if the measured rate is "
        "≥ 26/h (both: 3 hours at 60/h).")  # V12-13 speed-conditional; VER-013 F7 order rule
    assert DR["day1_order_rule"]["25"]["screen"] == ["hin"] and DR["day1_order_rule"]["26"]["screen"] == ["hin", "kan"]
    assert DR["min_rate_for_tier"]["one_language"] == 26
    assert C.block_hours(2 * 81, 30, 0.1) == pytest.approx(6.0)  # at 30/h the same day-1 work takes 6 h


@pytest.mark.skipif(not HAVE_RENDERER, reason="WeasyPrint/poppler not installed (system tools)")
def test_memo_renders_to_one_page_at_the_submission_setting(tmp_path):
    body = R.md_to_html_body(MEMO)
    res = R.render_weasyprint(body, *R.SUBMISSION, tmp_path)
    assert res["pages"] == 1
    assert res["last_page_body_fill"] <= 0.90  # keep >= 10% of the page body free for later edits


@pytest.mark.skipif(not HAVE_RENDERER, reason="WeasyPrint/poppler not installed (system tools)")
def test_memo_pdf_is_one_page_and_matches_memo_md(tmp_path):
    pdf = PART / "memo.pdf"
    assert pdf.is_file()
    assert R.pdf_pages_and_bottoms(pdf)[0] == 1
    fresh = R.render_weasyprint(R.md_to_html_body(MEMO), *R.SUBMISSION, tmp_path)["pdf"]
    assert R.pdf_text(pdf) == R.pdf_text(fresh)  # memo.pdf is not stale
