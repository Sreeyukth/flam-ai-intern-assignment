"""answers.md: every key number is recomputed from stored results or the CSV; cited ledger IDs and statuses match."""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[3]
ANS_RAW = (REPO / "submission/partB/answers.md").read_text(encoding="utf-8")
ANS = " ".join(ANS_RAW.split())                     # line-wrapping in the markdown must not matter
LEDGER = (REPO / "submission/reports/EVIDENCE_LEDGER.md").read_text(encoding="utf-8")
R = REPO / "submission/partB/results"


def j(rel: str) -> dict:
    return json.loads((R / rel).read_text(encoding="utf-8"))


CAP = j("B1-CALC-001/capacity/capacity.json")
IND = j("B1-CALC-002/independent/independent.json")
B2 = j("B2-CALC-001/check/b2_check.json")
B3 = j("B3-CALC-001/goodput/goodput.json")
B4 = j("B4-CALC-001-r2/b4/b4.json")


def fmt(x: float, nd: int = 1) -> str:
    return f"{x:,.{nd}f}"


def present(s: str) -> None:
    assert s in ANS, f"{s!r} not in answers.md"


def test_answers_B1_numbers():
    res = CAP["result"]
    present(f"{res['kv_bytes_per_token']:,}")                       # 114,688
    present(f"{CAP['no_gqa_bytes_per_token']:,}")                   # 344,064
    present(f"{res['kv_pool_bytes'] / 1e9:.2f} GB")                  # 12.08 GB
    present(f"{res['token_capacity']:,} tokens")                    # 105,329 tokens
    present(f"{res['sequences_exact']:.1f}")                        # 25.7
    present(f"{res['block_capacity']:,} blocks")                    # 6,583 blocks
    s = CAP["sensitivity"]
    present(f"{s['params_4.25B']['sequences_exact']:.1f}–{s['params_4.15B']['sequences_exact']:.1f}")  # 25.5–25.9
    present(f"{s['binary_GiB']['token_capacity']:,} tokens ({s['binary_GiB']['sequences_exact']:.1f}")
    lo, hi = IND["log_only_capacity_tokens"]["lo"], IND["log_only_capacity_tokens"]["hi"]
    present(f"{lo:,.0f}–{hi:,.0f}")                                  # 105,138–105,703
    present(f"{24 * 4096 / res['token_capacity']:.3f}")              # 0.933
    present(f"{25 * 4096 / res['token_capacity']:.3f}")              # 0.972


def test_answers_B2_numbers():
    g = B2["goodput"]
    for n in ("16", "24", "32", "48"):
        present(f"{g[n]:.1f}")
    for k in ("16->24", "24->32", "32->48"):
        present(f"{B2['marginal_s_per_request'][k]:.2f} s")
    fit = B2["itl_fit"]
    present(f"{fit['intercept']:.2f} + {fit['slope']:.3f} N ms")
    present(f"{fit['if_all_ran']['32']:.1f}")
    present(f"{fit['if_all_ran']['48']:.1f}")
    present(f"{fit['implied_running']['32']:.1f} and {fit['implied_running']['48']:.1f} running")
    tw = B2["two_wave_at_capacity"]
    present(f"= {tw['N32_s']:.2f} s")                                # 97.03
    present(f"= {tw['N48_s']:.2f} s")                                # 122.32
    present(f"+{tw['N48_unexplained_s']:.2f} s")                     # +29.09
    c = B2["cap24"]
    present(f"+{c['N48_gain'] * 100:.1f}%")                          # +23.8%
    present(f"{c['N32_goodput']:.1f} tok/s")                         # 168.1
    present(f"−{abs(c['N32_gain']) * 100:.1f}%")                     # −2.8%
    present(f"{c['N32_s']:.2f} s")                                   # 97.46


def test_answers_B3_numbers():
    fits = B3["formula_fits"]["(prompt+gen)*N/wall"]
    assert fits["rows_within_rounding"] == 13
    present(f"residual {fits['max_abs_residual']:.2f} tok/s")       # 0.19
    runs = {(r["batch_size"], r["prompt_len"]): r for r in B3["runs"]}
    present(f"{24 * 512 / 61.16:.2f})")                              # route A 200.92
    present(f"{1607.4 * 512 / 4096:.2f})")                           # route B 200.93
    for bs, line_s, line_l in ((4, 4, 9), (8, 5, 10), (16, 6, 11), (32, 7, 13)):
        present(f"{runs[(bs, 512)]['goodput_tok_s']:.1f}")
        present(f"{runs[(bs, 3584)]['goodput_tok_s']:.1f}")
        present(f"(line {line_s})")
        present(f"(line {line_l})")
    present(f"{runs[(48, 3584)]['goodput_tok_s']:.1f} tok/s goodput")  # 162.3
    short16 = runs[(16, 512)]["goodput_tok_s"]
    present(f"164 vs {short16:.0f} tok/s")                           # 294 (VER: 295 was a double rounding)


def test_answers_B4_numbers():
    p32, p48 = B4["predicted_metric"]["32"], B4["predicted_metric"]["48"]
    lo, hi = p32["peak_running_range"]
    present(f"{lo}–{hi}")                                            # 26–29
    present(f"| {p32['waiting_during_wave1_range'][0]}–{p32['waiting_during_wave1_range'][1]} |")   # 3–7
    present(f"| {p48['waiting_during_wave1_range'][0]}–{p48['waiting_during_wave1_range'][1]} |")   # 19–23
    w = [x["duration_s"] for x in p48["two_wave_phases_model"]]
    present(f"{w[0]} + {w[1]}")                                      # 62.56 + 59.76
    stairs = p48["staircase_wave1"]
    for s in stairs[1:-1]:
        present(f"up to step {s['last_step']}")


def ledger_status() -> dict[str, str]:
    out = {}
    for line in LEDGER.splitlines():
        cells = [c.strip() for c in line.split(" | ")]
        if re.match(r"\| E-0\d\d$", cells[0]):
            out[cells[0][2:]] = cells[2]
    return out


def test_answers_cited_ids_exist_in_ledger():
    cited = set(re.findall(r"E-0\d\d", ANS))
    assert len(cited) >= 15
    status = ledger_status()
    assert cited <= set(status), sorted(cited - set(status))


# each label used in answers.md, and the ledger status it must agree with
LABELS = {"VERIFIED, E-046": "VERIFIED", "VERIFIED, E-047": "VERIFIED", "VERIFIED, E-048": "VERIFIED",
          "VERIFIED, E-053": "VERIFIED", "VERIFIED as arithmetic, E-055": "VERIFIED",
          "VERIFIED, E-049": "VERIFIED", "VERIFIED, E-050": "VERIFIED", "VERIFIED, E-051": "VERIFIED",
          "inferred mechanism, not a controlled test), E-054": "CALCULATED (inferred", "UNRESOLVED, E-056": "UNRESOLVED",
          "CALCULATED (conditional prediction), E-057": "CALCULATED (prediction, conditional",
          "CALCULATED (low-confidence prediction), E-058": "CALCULATED (prediction, low confidence",
          "MEASURED, E-059": "MEASURED", "UNRESOLVED, E-013": "UNRESOLVED",
          "UNRESOLVED, E-064": "UNRESOLVED", "HYPOTHESIS, E-063": "HYPOTHESIS",
          "CALCULATED predictions, not observations, E-062": "CALCULATED (prediction"}


@pytest.mark.parametrize("label", sorted(LABELS))
def test_answers_status_labels_match_ledger(label):
    present(label)
    eid = re.search(r"E-0\d\d", label).group(0)
    assert ledger_status()[eid].startswith(LABELS[label]), (eid, ledger_status()[eid])


def test_answers_B2_bandwidth_and_itl_mixture():
    b2 = json.loads((R / "B2-EXP-001/b2/b2.json").read_text(encoding="utf-8"))["calculated"]["bandwidth_reading"]
    lo, hi = sorted((b2["efficiency_intercept"], b2["efficiency_slope"]))
    present(f"about {lo * 100:.0f}–{hi * 100:.0f}% of that floor")  # 65–67%
    present(f"{8.4e9 / 300e9 * 1e3:.1f} ms")                         # 28.0 ms
    present(f"{3840 * 114688 / 300e9 * 1e3:.3f} ms")                  # 1.468 ms
    present(f"about {25 / 32 * 100:.0f}% of ITL samples")            # 78%


def test_answers_no_unreproduced_numbers():
    # VER-008's overhead-ratio model (+30.6%, fp8 424) is not in the repo, so it must not be quoted
    for s in ("31%", "424", "30.6"):
        assert s not in ANS


@pytest.mark.parametrize("phrase", ["fully explains", "completely explains", "explains the batch-48",
                                    "explains the N = 48 drop", "will deliver 200", "observed gauge"])
def test_answers_no_overclaims(phrase):
    assert phrase not in ANS
