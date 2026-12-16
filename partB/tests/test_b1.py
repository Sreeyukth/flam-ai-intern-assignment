"""B1 tests: KV bytes/token, pool and capacity (route 1), the log comparison, and route 2 (exact, log-only)."""

from __future__ import annotations

import importlib.util
import json
from fractions import Fraction
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[3]
SPEC = REPO / "bench/model_spec.md"
CSV = REPO / "bench/bench_log.csv"
RESULTS = REPO / "submission/partB/results"


def load(rel: str, name: str):
    spec = importlib.util.spec_from_file_location(name, REPO / rel)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


cap = load("submission/partB/scripts/capacity.py", "capacity")
lc = load("submission/partB/scripts/log_check.py", "log_check")
ind = load("submission/partB/calculations/independent_check.py", "independent_check")


# --- B1a: bytes per token -------------------------------------------------------------------------
def test_B1_kv_bytes_per_token_hand_checked():
    assert 2 * 28 * 8 * 128 * 2 == 114_688                    # K and V, 28 layers, 8 KV heads, 128 dims, 2 B
    assert cap.kv_bytes_per_token(28, 8, 128, 2) == 114_688
    assert cap.kv_bytes_per_token(28, 24, 128, 2) == 344_064  # if every Q head had its own K/V (no GQA)
    assert cap.kv_bytes_per_token(28, 8, 128, 1) == 57_344    # fp8 KV


def test_B1_spec_parsed_from_file():
    inp = cap.spec_inputs(cap.parse_spec(SPEC))
    assert (inp["layers"], inp["kv_heads"], inp["q_heads"], inp["head_dim"], inp["d_model"]) == (28, 8, 24, 128, 3072)
    assert (inp["params"], inp["gpu_gb"], inp["gpu_memory_utilization"], inp["overhead_gb"]) == (4.2e9, 24, 0.92, 1.6)
    assert (inp["weight_bytes_per_param"], inp["kv_bytes_per_elem"], inp["max_model_len"]) == (2, 2, 4096)
    assert inp["q_heads"] * inp["head_dim"] == inp["d_model"]


def test_B1_spec_missing_row_fails_loudly(tmp_path):
    bad = tmp_path / "spec.md"
    bad.write_text(SPEC.read_text(encoding="utf-8").replace("| layers | 28 |\n", ""), encoding="utf-8")
    with pytest.raises(KeyError):
        cap.spec_inputs(cap.parse_spec(bad))


# --- B1b: pool and capacity -----------------------------------------------------------------------
def test_B1_capacity_decimal_gb():
    r = cap.theoretical(cap.spec_inputs(cap.parse_spec(SPEC)))
    assert r["engine_budget_bytes"] == pytest.approx(22.08e9)
    assert r["kv_pool_bytes"] == pytest.approx(12.08e9)       # 22.08 - 8.4 - 1.6 GB
    assert r["token_capacity"] == 105_329                     # floor(12.08e9 / 114,688)
    assert r["sequences_exact"] == pytest.approx(25.715, abs=5e-4)
    assert r["full_sequences"] == 25 and r["full_sequences_by_blocks"] == 25
    assert r["block_capacity"] == 6_583                       # floor(12.08e9 / (16 * 114,688))


def test_B1_capacity_sensitivity():
    inp = cap.spec_inputs(cap.parse_spec(SPEC))
    assert cap.theoretical(inp, cap.GIB)["token_capacity"] == 118_497
    lo = cap.theoretical({**inp, "params": 4.25e9})["sequences_exact"]
    hi = cap.theoretical({**inp, "params": 4.15e9})["sequences_exact"]
    assert 25.4 < lo < 25.715 < hi < 26.0                     # rounding of '4.2 B' moves it by ~0.2 sequence


def test_B1_boundaries():
    with pytest.raises(ValueError):
        cap.kv_pool_bytes(10e9, 0.92, 8.4e9, 1.6e9)           # nothing left for KV
    assert 25 * 4096 <= 105_329 < 26 * 4096                   # 25 full sequences fit, 26 do not
    assert lc.predicted_util(26, 3584, 512, 105_329) == 1.0   # capped
    assert lc.predicted_util(1, 0, 0, 105_329) == 0.0
    with pytest.raises(ValueError):
        lc.predicted_util(1, 1, 1, 0)
    row = {"num_requests": 1, "prompt_len": 105_329, "gen_len": 0, "preempted_seqs": 0, "kv_cache_util": 1.0}
    assert lc.check_row(row, 105_329)["predicted_preemption"] is False   # demand == capacity still fits


# --- B1 check against the log ----------------------------------------------------------------------
def test_B1_log_check_all_13_runs():
    rows = lc.load_bench(CSV)
    assert len(rows) == 13
    checks = [lc.check_row(r, 105_329) for r in rows]
    unpreempted = [c for c in checks if not c["logged_preempted_seqs"]]
    assert len(unpreempted) == 11 and all(c["predicted_rounds_to_logged"] for c in unpreempted)
    assert all(c["preemption_prediction_correct"] for c in checks)
    pre = [c for c in checks if c["logged_preempted_seqs"]]
    assert [(c["batch_size"], c["implied_running"]) for c in pre] == [(32, 25), (48, 25)]
    assert all(c["running_set_util"] == 0.9722 and c["running_set_util_rounds_to_logged"] for c in pre)
    assert all(not c["predicted_rounds_to_logged"] for c in pre)  # the naive capped 1.00 does not match 0.97


def test_B1_gib_reading_fails_the_log():
    checks = [lc.check_row(r, 118_497) for r in lc.load_bench(CSV)]
    assert sum(c["predicted_rounds_to_logged"] for c in checks if not c["logged_preempted_seqs"]) == 3


def test_B1_bench_header_checked(tmp_path):
    bad = tmp_path / "b.csv"
    bad.write_text("a,b\n1,2\n", encoding="utf-8")
    with pytest.raises(ValueError):
        lc.load_bench(bad)


# --- route 2 --------------------------------------------------------------------------------------
def test_B1_route2_exact_agrees_with_route1():
    b1 = ind.exact_b1(SPEC.read_text(encoding="utf-8"))
    assert b1["kv_bytes_per_token"] == 114_688
    assert b1["pool_bytes"] == 12_080_000_000
    assert b1["tokens"] == Fraction(11_796_875, 112)          # 105,329.24...
    assert int(b1["tokens"]) == cap.theoretical(cap.spec_inputs(cap.parse_spec(SPEC)))["token_capacity"]


def test_B1_route2_log_only_capacity_range():
    iv = ind.log_capacity_interval(CSV)
    assert float(iv["lo"]) == pytest.approx(105_138.0, abs=0.1)   # bs24 long: 98,304 / 0.935
    assert float(iv["hi"]) == pytest.approx(105_703.2, abs=0.1)   # bs64 short and bs4 long: / 0.465, / 0.155
    assert iv["lo"] <= Fraction(11_796_875, 112) <= iv["hi"]      # spec capacity is inside
    assert not iv["lo"] <= 118_497 <= iv["hi"]                    # the GiB reading is outside
    assert len(iv["rows"]) == 8                                   # runs with util >= 0.05 and no preemption


def test_B1_stored_results_match():
    c = json.loads((RESULTS / "B1-CALC-001/capacity/capacity.json").read_text(encoding="utf-8"))
    assert c["result"]["token_capacity"] == 105_329 and c["result"]["kv_bytes_per_token"] == 114_688
    log = json.loads((RESULTS / "B1-EXP-001/log/log_check.json").read_text(encoding="utf-8"))
    assert log["decimal_GB"]["util_matches"] == 11 and log["decimal_GB"]["preemption_predictions_correct"] == 13
    assert log["binary_GiB"]["util_matches"] == 3
    i = json.loads((RESULTS / "B1-CALC-002/independent/independent.json").read_text(encoding="utf-8"))
    assert i["spec_capacity_inside_log_range"] and not i["gib_capacity_inside_log_range"]
    assert i["implied_overhead_gb"]["lo"] == pytest.approx(1.5571, abs=1e-4)
    assert i["implied_overhead_gb"]["hi"] == pytest.approx(1.6219, abs=1e-4)
