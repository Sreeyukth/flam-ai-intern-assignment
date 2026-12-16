"""Tests pinning the VER-008 corrections to B1/B2/B3 (re-derived by the lead), without changing B1/B3 code."""

from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[3]
CSV = REPO / "bench/bench_log.csv"


def load(rel: str, name: str):
    spec = importlib.util.spec_from_file_location(name, REPO / rel)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


b2 = load("submission/partB/scripts/b2_anomaly.py", "b2_anomaly_v8")
lc = load("submission/partB/scripts/log_check.py", "log_check_v8")
LONG = b2.long_rows(CSV)
ALL = lc.load_bench(CSV)
SEQ = 4096                       # prompt 3584 + gen 512 tokens per long request
POOL_TOKENS = 105_329            # B1 decimal-GB capacity (E-047)
BLOCKS = 6_583                   # B1 capacity in 16-token blocks


def preemption_hits(capacity: int) -> int:
    """Rows where 'demand > capacity' agrees with 'preempted_seqs > 0'."""
    return sum(((r["num_requests"] * (r["prompt_len"] + r["gen_len"]) > capacity) == (r["preempted_seqs"] > 0))
               for r in ALL)


# --- E-048 corrections ----------------------------------------------------------------------------------
@pytest.mark.parametrize("capacity", [98_304, POOL_TOKENS, 113_096, 118_497, 131_071])
def test_E048_preemption_match_does_not_discriminate(capacity):
    assert preemption_hits(capacity) == 13           # every capacity in [98,304, 131,071] scores 13/13


@pytest.mark.parametrize("capacity", [98_303, 131_072])
def test_E048_preemption_match_edges(capacity):
    assert preemption_hits(capacity) < 13


def test_E048_what_does_discriminate_is_resident_count():
    resident = {n: LONG[n]["num_requests"] - LONG[n]["preempted_seqs"] for n in (32, 48)}
    assert resident == {32: 25, 48: 25}
    assert POOL_TOKENS // SEQ == 25
    assert 113_096 // SEQ == 27 and 118_497 // SEQ == 28   # both GiB readings predict 27-28, not 25


def test_E048_29_prompts_fit_so_true_peak_would_be_near_1():
    prompt_blocks = 3584 // 16
    assert BLOCKS // prompt_blocks == 29
    assert round(29 * prompt_blocks / BLOCKS, 4) == 0.9868
    assert round(25 * 256 / BLOCKS, 4) == 0.9722 and BLOCKS - 25 * 256 == 183 < prompt_blocks


# --- E-055 / E-056: the two-wave model explains N=32, not N=48 ------------------------------------------
def test_E055_two_wave_model_predicts_no_drop_at_48():
    t48 = b2.wave_time(LONG, 48, 25)
    assert round(t48, 2) == 122.32
    assert round(48 * 512 / t48, 1) == round(b2.goodput(LONG[24]), 1) == 200.9


def test_E056_preemption_cost_per_sequence_is_inconsistent():
    per32 = (LONG[32]["wall_clock_s"] - b2.wave_time(LONG, 32, 25)) / 7
    per48 = (LONG[48]["wall_clock_s"] - b2.wave_time(LONG, 48, 25)) / 23
    assert round(per32, 2) == -0.33 and round(per48, 2) == 1.26


# --- E-057: cap prediction range ------------------------------------------------------------------------
def test_E057_straight_line_wave_model_gives_22_4_percent():
    xs = [4, 8, 16, 24]
    a, b = b2.linear_fit([float(x) for x in xs], [LONG[x]["wall_clock_s"] for x in xs])
    assert (round(a, 2), round(b, 3)) == (23.15, 1.612)
    t = 2 * (a + b * 24)
    assert round(t, 2) == 123.66
    assert round((48 * 512 / t) / b2.goodput(LONG[48]) - 1, 3) == 0.224


def test_E057_cap_16_is_worse_than_cap_24():
    t16 = b2.wave_time(LONG, 48, 16)
    assert b2.waves(48, 16) == [16, 16, 16]
    assert round(48 * 512 / t16, 1) == 163.9


# --- E-058: fp8 range -----------------------------------------------------------------------------------
def non_decode_s_per_request(n: int) -> float:
    r = LONG[n]
    return (r["wall_clock_s"] - 511 * r["itl_ms_p50"] / 1000) / n


def test_E058_non_decode_time_varies_0_50_to_0_69():
    nd = {n: round(non_decode_s_per_request(n), 3) for n in (4, 8, 16, 24)}
    assert nd == {4: 0.688, 8: 0.561, 16: 0.658, 24: 0.503}


def test_E058_fp8_low_end_about_300():
    xs = [4, 8, 16, 24]
    c0, c1 = b2.linear_fit([float(x) for x in xs], [LONG[x]["itl_ms_p50"] for x in xs])
    itl_fp8 = c0 + c1 / 2 * 48                      # fp8 halves the KV bytes read per sequence
    t = 48 * non_decode_s_per_request(4) + 511 * itl_fp8 / 1000
    assert (round(t, 1), round(48 * 512 / t, 1)) == (81.9, 300.0)   # 299.9 if 0.688 is rounded first


# --- E-059: the e2e column looks generated --------------------------------------------------------------
def test_E059_e2e_p95_exactly_linear_in_n():
    for prompt, (a, b), tol in [(3584, (25_363.7, 1_827.4), 0.05), (512, (12_681.9, 181.9), 0.25)]:
        rows = [r for r in ALL if r["prompt_len"] == prompt and r["preempted_seqs"] == 0]
        assert len(rows) >= 4
        assert all(abs(r["e2e_ms_p95"] - (a + b * r["num_requests"])) <= tol for r in rows)


def test_E059_e2e_p95_exceeds_wall_clock_in_12_of_13_rows():
    assert sum(r["e2e_ms_p95"] / 1000 > r["wall_clock_s"] for r in ALL) == 12
