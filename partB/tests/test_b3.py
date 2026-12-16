"""B3 tests: what reported_tok_s counts, goodput by two independent routes, and the corrected comparisons."""

from __future__ import annotations

import csv
import importlib.util
import json
from decimal import Decimal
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


gp = load("submission/partB/scripts/goodput.py", "goodput_route_a")
gc = load("submission/partB/calculations/goodput_check.py", "goodput_route_b")
ROWS = gp.load_rows(CSV)
ROW24 = next(r for r in ROWS if r["batch_size"] == 24 and r["prompt_len"] == 3584)


def by(bs: int, prompt: int) -> dict:
    return next(r for r in ROWS if r["batch_size"] == bs and r["prompt_len"] == prompt)


# --- which column was misread, and what it counts ----------------------------------------------------
def test_B3_counter_is_prompt_plus_gen_over_wall():
    right = gp.fit(ROWS, gp.CANDIDATES["(prompt+gen)*N/wall"])
    assert right["rows_within_rounding"] == 13 and right["max_abs_residual"] < 0.2


@pytest.mark.parametrize("wrong", ["gen*N/wall (goodput)", "prompt*N/wall", "(prompt+gen)*N/e2e_p95",
                                   "N/itl (decode rate)"])
def test_B3_wrong_counter_formulas_fit_no_run(wrong):
    assert gp.fit(ROWS, gp.CANDIDATES[wrong])["rows_within_rounding"] == 0


def test_B3_hand_checked_counter_row24():
    assert (3584 + 512) * 24 / 61.16 == pytest.approx(1607.4, abs=0.1)   # 98,304 tokens / 61.16 s


# --- goodput, batch-24 long-prompt row ----------------------------------------------------------------
def test_B3_goodput_route_a_wall_clock():
    assert gp.goodput(ROW24) == pytest.approx(24 * 512 / 61.16)            # 12,288 / 61.16
    assert round(gp.goodput(ROW24), 1) == 200.9


def test_B3_goodput_route_b_counter():
    g = gc.goodput_from_counter(Decimal("1607.4"), 3584, 512)
    assert g == Decimal("200.925")                                          # 1607.4 * 512 / 4096, exact
    assert round(float(g), 1) == 200.9


def test_B3_routes_agree_on_every_run_within_rounding():
    for r in ROWS:
        a = gp.goodput(r)
        b = float(gc.goodput_from_counter(Decimal(str(r["reported_tok_s"])), int(r["prompt_len"]), int(r["gen_len"])))
        share = r["gen_len"] / (r["prompt_len"] + r["gen_len"])
        tol = 0.05 * share + a * 0.005 / r["wall_clock_s"]                   # reported +-0.05, wall +-0.005 s
        assert abs(a - b) <= tol, (r, a, b)


def test_B3_route_b_never_reads_wall_clock(tmp_path):
    """Scramble wall_clock_s (and the other unused columns): route B's output must not change."""
    assert "wall_clock_s" not in gc.USED
    scrambled = tmp_path / "scrambled.csv"
    with CSV.open(encoding="utf-8", newline="") as src, scrambled.open("w", encoding="utf-8", newline="") as dst:
        reader = csv.DictReader(src)
        writer = csv.DictWriter(dst, fieldnames=reader.fieldnames)
        writer.writeheader()
        for r in reader:
            writer.writerow({k: (v if k in gc.USED else "999") for k, v in r.items()})
    out1, out2 = tmp_path / "a.json", tmp_path / "b.json"
    gc.main(["--csv", str(CSV), "--out", str(out1)])
    gc.main(["--csv", str(scrambled), "--out", str(out2)])
    assert json.loads(out1.read_text())["runs"] == json.loads(out2.read_text())["runs"]


@pytest.mark.parametrize("name,formula,wrong_value", [
    ("counter taken as goodput", lambda r: r["reported_tok_s"], 1607.4),
    ("prompt tokens instead of generated", lambda r: r["num_requests"] * r["prompt_len"] / r["wall_clock_s"], 1406.5),
    ("p95 latency instead of wall clock", lambda r: r["num_requests"] * r["gen_len"] / (r["e2e_ms_p95"] / 1000), 177.5),
    ("decode rate N/ITL", lambda r: r["num_requests"] / (r["itl_ms_p50"] / 1000), 249.8),
    ("per-request rate, not aggregate", lambda r: r["gen_len"] / r["wall_clock_s"], 8.4),
])
def test_B3_incorrect_goodput_variants_are_rejected(name, formula, wrong_value):
    v = formula(ROW24)
    assert v == pytest.approx(wrong_value, abs=0.1), name
    assert abs(v - gp.goodput(ROW24)) > 5, name                            # far outside rounding


def test_B3_decode_rate_is_not_a_bound_at_bs1():
    """N/ITL was planned as an upper bound; at bs1 short it is below goodput (latency columns vs wall)."""
    r = by(1, 512)
    assert r["num_requests"] / (r["itl_ms_p50"] / 1000) < gp.goodput(r)    # 23.0 < 23.4
    assert r["ttft_ms_p50"] / 1000 + (r["gen_len"] - 1) * r["itl_ms_p50"] / 1000 > r["wall_clock_s"]  # 11.16 > 10.94


def test_B3_boundaries():
    with pytest.raises(ValueError):
        gp.goodput({**ROW24, "wall_clock_s": 0.0})
    with pytest.raises(ValueError):
        gc.goodput_from_counter(Decimal("1"), 0, 0)


# --- the corrected comparisons ------------------------------------------------------------------------
def test_B3_long_prompts_give_lower_goodput_at_every_shared_batch_size():
    for bs in (4, 8, 16, 32):
        short, long_ = by(bs, 512), by(bs, 3584)
        assert long_["reported_tok_s"] > short["reported_tok_s"] or bs == 32   # the counter favours long (bs 4-16)
        assert gp.goodput(long_) < gp.goodput(short)                            # goodput does not
    assert (round(gp.goodput(by(16, 512)), 1), round(gp.goodput(by(16, 3584)), 1)) == (294.5, 163.9)
    assert (by(16, 512)["reported_tok_s"], by(16, 3584)["reported_tok_s"]) == (883.2, 1311.4)


def test_B3_batch48_is_not_3200():
    r = by(48, 3584)
    assert 1600 * 48 / 24 == 3200                                           # REPORT_v0's linear scaling
    assert r["reported_tok_s"] == 1298.5                                    # even the counter fell
    assert round(gp.goodput(r), 1) == 162.3                                 # useful output
    assert gp.goodput(r) < gp.goodput(ROW24)


def test_B3_stored_results_match():
    a = json.loads((RESULTS / "B3-CALC-001/goodput/goodput.json").read_text(encoding="utf-8"))
    assert a["formula_fits"]["(prompt+gen)*N/wall"]["rows_within_rounding"] == 13
    assert sum(v["rows_within_rounding"] for k, v in a["formula_fits"].items() if k != "(prompt+gen)*N/wall") == 0
    r24 = next(x for x in a["runs"] if x["batch_size"] == 24)
    assert r24["goodput_tok_s"] == pytest.approx(200.916, abs=1e-3)
    b = json.loads((RESULTS / "B3-CALC-002/goodput_check/goodput_check.json").read_text(encoding="utf-8"))
    assert "wall_clock_s" not in b["columns_read"]
    assert next(x for x in b["runs"] if x["batch_size"] == 24)["goodput_tok_s"] == "200.925"
