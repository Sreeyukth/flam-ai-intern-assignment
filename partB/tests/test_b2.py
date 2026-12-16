"""B2 tests: the long-prompt anomaly (measured), the capacity/wave evidence (calculated) and the cap prediction."""

from __future__ import annotations

import importlib.util
import json
import math
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[3]
CSV = REPO / "bench/bench_log.csv"
RESULTS = REPO / "submission/partB/results"


def load(rel: str, name: str):
    spec = importlib.util.spec_from_file_location(name, REPO / rel)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


b2 = load("submission/partB/scripts/b2_anomaly.py", "b2_anomaly")
ROWS = b2.long_rows(CSV)


# --- measured facts (no model) ------------------------------------------------------------------------
def test_B2_rows_used_are_the_six_long_runs():
    assert sorted(ROWS) == [4, 8, 16, 24, 32, 48]
    assert all(r["prompt_len"] == 3584 and r["gen_len"] == 512 for r in ROWS.values())


def test_B2_goodput_peaks_at_24_then_falls():
    g = {n: round(b2.goodput(r), 1) for n, r in ROWS.items()}
    assert (g[16], g[24], g[32], g[48]) == (163.9, 200.9, 173.0, 162.3)
    assert [ROWS[n]["reported_tok_s"] for n in (24, 32, 48)] == [1607.4, 1384.0, 1298.5]   # counter falls too


def test_B2_preemption_and_saturation_only_after_24():
    assert [int(ROWS[n]["preempted_seqs"]) for n in (4, 8, 16, 24, 32, 48)] == [0, 0, 0, 0, 7, 23]
    assert ROWS[32]["kv_cache_util"] == ROWS[48]["kv_cache_util"] == 0.97


def test_B2_marginal_wall_time_triples_after_24():
    per = lambda a, b: (ROWS[b]["wall_clock_s"] - ROWS[a]["wall_clock_s"]) / (b - a)  # noqa: E731
    assert per(16, 24) == pytest.approx(1.39875)        # (61.16 - 49.97) / 8
    assert per(24, 32) == pytest.approx(4.19375)        # (94.71 - 61.16) / 8
    assert per(32, 48) == pytest.approx(3.54375)        # (151.41 - 94.71) / 16


# --- calculated evidence for the mechanism ------------------------------------------------------------
def test_B2_running_set_is_25_and_matches_capacity():
    assert [n - int(ROWS[n]["preempted_seqs"]) for n in (32, 48)] == [25, 25]
    assert 105_329 // 4096 == 25
    assert round(25 * 4096 / 105_329, 2) == 0.97


def test_B2_wall_exceeds_single_wave_bound_only_when_preempting():
    ratio = {n: ROWS[n]["wall_clock_s"] / b2.single_wave_bound(r) for n, r in ROWS.items()}
    assert max(ratio[n] for n in (4, 8, 16, 24)) < 1.26
    assert ratio[32] == pytest.approx(1.80, abs=0.01) and ratio[48] == pytest.approx(2.91, abs=0.01)
    assert b2.single_wave_bound(ROWS[24]) == pytest.approx(0.5005 + 511 * 0.09607)       # 49.59 s


def test_B2_itl_plateau_implies_about_25_running():
    unpre = [4, 8, 16, 24]
    a, b = b2.linear_fit(unpre, [ROWS[n]["itl_ms_p50"] for n in unpre])
    assert (round(a, 2), round(b, 3)) == (43.34, 2.183)
    assert a + b * 32 == pytest.approx(113.2, abs=0.1) and a + b * 48 == pytest.approx(148.1, abs=0.1)
    implied = [(ROWS[n]["itl_ms_p50"] - a) / b for n in (32, 48)]
    assert all(24 < x < 28 for x in implied)            # ~26-27, far from 32 and 48


def test_B2_linear_fit_hand_checked():
    a, b = b2.linear_fit([0, 1, 2], [1, 3, 5])
    assert (a, b) == (1, 2)
    with pytest.raises(ValueError):
        b2.linear_fit([1], [1])


def test_B2_util_block_arithmetic():
    blocks = 6_583
    assert math.ceil(4096 / 16) == 256 and math.ceil(3584 / 16) == 224
    assert blocks - 25 * 256 == 183                     # free after 25 full sequences: < 224 (one prompt)
    assert round(25 * 256 / blocks, 4) == 0.9722
    assert [round(1 - m / blocks, 4) for m in (224, 256)] == [0.966, 0.9611]


# --- wave model and the cap prediction ----------------------------------------------------------------
def test_B2_waves():
    assert b2.waves(48, 24) == [24, 24] and b2.waves(32, 24) == [24, 8] and b2.waves(48, 25) == [25, 23]
    assert b2.waves(24, 24) == [24]
    with pytest.raises(ValueError):
        b2.waves(10, 0)


def test_B2_interpolation_and_extrapolation_limits():
    assert b2.interp_wall(ROWS, 24) == 61.16
    assert b2.interp_wall(ROWS, 20) == pytest.approx(49.97 + 4 * (61.16 - 49.97) / 8)
    assert b2.interp_wall(ROWS, 25) == pytest.approx(61.16 + (61.16 - 49.97) / 8)       # flagged extrapolation
    with pytest.raises(ValueError):
        b2.interp_wall(ROWS, 26)                        # beyond one step: refused
    assert not b2.uses_extrapolation(ROWS, 48, 24) and b2.uses_extrapolation(ROWS, 48, 25)


def test_B2_cap24_prediction_uses_measured_runs_only():
    t48 = b2.wave_time(ROWS, 48, 24)
    assert t48 == pytest.approx(2 * 61.16)
    assert 48 * 512 / t48 == pytest.approx(200.92, abs=0.01)
    assert (48 * 512 / t48) / b2.goodput(ROWS[48]) - 1 == pytest.approx(0.2378, abs=1e-4)
    t32 = b2.wave_time(ROWS, 32, 24)
    assert t32 == pytest.approx(61.16 + 36.30)
    assert (32 * 512 / t32) / b2.goodput(ROWS[32]) - 1 == pytest.approx(-0.0282, abs=1e-4)   # cap does not help at 32


def test_B2_two_wave_model_leaves_n48_partly_unexplained():
    assert b2.wave_time(ROWS, 32, 25) == pytest.approx(97.03, abs=0.01)
    assert b2.wave_time(ROWS, 48, 25) == pytest.approx(122.32, abs=0.01)
    assert ROWS[48]["wall_clock_s"] - b2.wave_time(ROWS, 48, 25) == pytest.approx(29.09, abs=0.01)


def test_B2_stored_results_and_routes_agree():
    r1 = json.loads((RESULTS / "B2-EXP-001/b2/b2.json").read_text(encoding="utf-8"))["calculated"]
    r2 = json.loads((RESULTS / "B2-CALC-001/check/b2_check.json").read_text(encoding="utf-8"))
    assert r1["cap_predictions"]["cap24_N48"]["predicted_s"] == pytest.approx(r2["cap24"]["N48_s"])
    assert r1["cap_predictions"]["cap24_N32"]["predicted_s"] == pytest.approx(r2["cap24"]["N32_s"])
    assert r1["itl_fit"]["slope_ms_per_seq"] == pytest.approx(r2["itl_fit"]["slope"], abs=1e-4)
    assert r1["itl_fit"]["intercept_ms"] == pytest.approx(r2["itl_fit"]["intercept"], abs=1e-3)
    assert r1["two_wave_model"]["48"]["unexplained_s"] == pytest.approx(r2["two_wave_at_capacity"]["N48_unexplained_s"])
    assert r1["utilisation_blocks"]["util_25_full"] == pytest.approx(r2["util"]["25_full"], abs=1e-4)
    assert r2["capacity_tokens_route2"] == 105_329 and r2["full_sequences"] == 25
    fp8 = r1["fp8_prediction"]
    assert fp8["concurrency"] == 51 and fp8["predicted_goodput_N48"] == pytest.approx(336.4, abs=0.1)
