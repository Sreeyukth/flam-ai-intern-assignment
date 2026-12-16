"""B4 tests: expected values of the confirming serving metric (CALCULATED predictions), two routes."""

from __future__ import annotations

import csv
import importlib.util
import json
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[3]
CSV = REPO / "bench/bench_log.csv"
RESULTS = REPO / "submission/partB/results"
SOURCE = REPO / "submission/partB/sources/vllm_metrics_2026-12-14.md"


def load(rel: str, name: str):
    spec = importlib.util.spec_from_file_location(name, REPO / rel)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


b4 = load("submission/partB/scripts/b4_metric.py", "b4_metric")
chk = load("submission/partB/calculations/b4_check.py", "b4_check")
ROWS = b4.b2.long_rows(CSV)


# --- the CSV has no serving counter ---------------------------------------------------------------------
def test_B4_csv_has_no_running_or_preemption_counter():
    with CSV.open(encoding="utf-8", newline="") as fh:
        header = next(csv.reader(fh))
    assert not any("running" in h or "waiting" in h or "num_preemptions" in h for h in header)
    assert "preempted_seqs" in header            # sequences preempted at least once, not a count of events


# --- small functions, hand-checked ----------------------------------------------------------------------
def test_B4_wave1_floor_boundaries():
    assert [b4.wave1_floor(n, 25) for n in (1, 24, 25, 26, 48)] == [1, 24, 25, 25, 25]
    with pytest.raises(ValueError):
        b4.wave1_floor(10, 0)


def test_B4_preemption_needs_26_resident():
    # VER-009 correction: 25 full-length sequences never exhaust the pool, so any preemption means >= 26 ran
    assert 25 * 4096 <= 105_329 < 26 * 4096
    assert b4.peak_range(32, 25, 29) == [26, 29] and b4.peak_range(48, 25, 29) == [26, 29]
    assert b4.peak_range(27, 25, 29) == [26, 27] and b4.peak_range(24, 25, 29) == [24, 24]


def test_B4_staircase_token_route():
    s = [(x["running"], x["first_step"], x["last_step"]) for x in b4.staircase(105_329)]
    assert s == [(29, 0, 48), (28, 49, 177), (27, 178, 317), (26, 318, 467), (25, 468, 512)]
    assert b4.level_at_step(b4.staircase(105_329), 256) == 27       # median decode step


def test_B4_staircase_block_route_agrees_on_levels():
    s = chk.block_staircase(6583)
    assert s == [(29, 0, 48), (28, 49, 176), (27, 177, 304), (26, 305, 464), (25, 465, 512)]
    assert [x[0] for x in s] == [x["running"] for x in b4.staircase(105_329)]


def test_B4_min_preemptions_boundaries():
    assert [b4.min_preemption_events(n, 25) for n in (24, 25, 26, 32, 48)] == [0, 0, 1, 7, 23]


def test_B4_queue_waves_matches_integer_division():
    for n in range(1, 120):
        for cap in (7, 16, 24, 25):
            assert chk.queue_waves(n, cap) == b4.b2.waves(n, cap)


# --- expected values, route 1 ---------------------------------------------------------------------------
EXPECTED = {16: ([16, 16], 16, [0, 0], 0), 24: ([24, 24], 24, [0, 0], 0),
            32: ([26, 29], 25, [3, 7], 7), 48: ([26, 29], 25, [19, 23], 23)}   # peak, end-w1, waiting, preempt>=
STAIRS = b4.staircase(105_329)


@pytest.mark.parametrize("n", sorted(EXPECTED))
def test_B4_expected_values(n):
    d = b4.predict(ROWS, n, 25, 29, STAIRS)
    got = (d["peak_running_range"], d["running_before_wave1_ends"], d["waiting_during_wave1_range"],
           d["preemptions_total_increase_at_least_if_csv_is_engine_count"])
    assert got == EXPECTED[n]


def test_B4_phases_and_gap():
    d32, d48 = b4.predict(ROWS, 32, 25, 29, STAIRS), b4.predict(ROWS, 48, 25, 29, STAIRS)
    assert [(p["requests"], p["duration_s"]) for p in d32["two_wave_phases_model"]] == [(25, 62.56), (7, 34.47)]
    assert [(p["requests"], p["duration_s"]) for p in d48["two_wave_phases_model"]] == [(25, 62.56), (23, 59.76)]
    assert (d32["running_after_wave1"], d48["running_after_wave1"]) == (7, 23)
    assert round(ROWS[48]["wall_clock_s"] - d48["predicted_end_s"], 2) == 29.09
    assert round(ROWS[32]["wall_clock_s"] - d32["predicted_end_s"], 2) == -2.32


def test_B4_staircase_median_matches_itl_implied_running():
    # independent check: median decode step has 27 running; observed ITL implies 26.78 (N=32), 25.96 (N=48)
    d32, d48 = b4.predict(ROWS, 32, 25, 29, STAIRS), b4.predict(ROWS, 48, 25, 29, STAIRS)
    assert d32["running_at_median_decode_step"] == d48["running_at_median_decode_step"] == 27
    assert (d32["itl_implied_running"], d48["itl_implied_running"]) == (26.78, 25.96)


def test_B4_lower_bound_equals_csv_preempted_seqs():
    for n in (32, 48):
        assert b4.min_preemption_events(n, 25) == ROWS[n]["preempted_seqs"]


def test_B4_wrong_variant_flat_25_contradicts_csv():
    # the superseded prediction (flat 25 during wave 1) would never exhaust the pool, yet the CSV preempts
    for n in (32, 48):
        assert 25 * 4096 <= 105_329 and ROWS[n]["preempted_seqs"] > 0


def test_B4_wrong_variant_no_cap_is_refuted_by_csv():
    for n in (32, 48):
        assert b4.min_preemption_events(n, n) == 0 != ROWS[n]["preempted_seqs"]


# --- stored results: both routes agree ------------------------------------------------------------------
def test_B4_stored_routes_agree():
    r1 = json.loads((RESULTS / "B4-CALC-001-r2/b4/b4.json").read_text(encoding="utf-8"))
    r2 = json.loads((RESULTS / "B4-CALC-002-r2/check/b4_check.json").read_text(encoding="utf-8"))
    assert r1["concurrency"] == r2["limit"] == 25 and r1["prompt_fit"] == r2["prompt_fit"] == 29
    for n in ("16", "24", "32", "48"):
        p, q = r1["predicted_metric"][n], r2["runs"][n]
        assert p["peak_running_range"] == q["peak_running"]
        assert p["running_before_wave1_ends"] == q["running_before_wave1_ends"]
        assert p["waiting_during_wave1_range"] == q["waiting_during_wave1"]
        assert [x["duration_s"] for x in p["two_wave_phases_model"]] == q["phase_durations_s"]
        assert p["predicted_end_s"] == q["predicted_end_s"]
        assert p["preemptions_total_increase_at_least_if_csv_is_engine_count"] == q["preemptions_at_least"]
        assert p["gap_vs_observed_wall_s"] == q["gap_s"]


def test_B4_source_record_names():
    text = SOURCE.read_text(encoding="utf-8")
    for name in ("`vllm:num_requests_running`", "`vllm:num_preemptions`", "`vllm:num_preemptions_total`",
                 "`vllm:num_requests_waiting`", "v0.6.6"):
        assert name in text
