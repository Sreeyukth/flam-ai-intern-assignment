"""A4 memo checks: every quoted number comes from the results, and citations respect the admission rule."""

from __future__ import annotations

import re
import sys
from pathlib import Path

import pytest

PART_A = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PART_A / "scripts"))
import a4_memo_numbers as mn  # noqa: E402

MEMO = PART_A / "memo.md"
LEDGER = PART_A.parent / "reports" / "EVIDENCE_LEDGER.md"
RESULTS = PART_A / "results"


@pytest.fixture(scope="module")
def memo() -> str:
    return MEMO.read_text(encoding="utf-8")


def flat(text: str) -> str:
    """Collapse line wraps so a number split across lines still matches."""
    return " ".join(text.split())


@pytest.fixture(scope="module")
def nums() -> dict[str, str]:
    if not (RESULTS / "A3-EXP-004b" / "boot" / "bootstrap.json").exists():
        pytest.skip("A3 results not present")
    return mn.memo_numbers(RESULTS)


def ledger_status() -> dict[str, str]:
    """Ledger ID -> first word of its status cell (findings table only)."""
    out = {}
    for line in LEDGER.read_text(encoding="utf-8").splitlines():
        cells = [c.strip() for c in re.split(r"(?<!\\)\|", line)]
        if len(cells) >= 9 and re.fullmatch(r"E-\d{3}", cells[1]):
            out[cells[1]] = cells[3].split()[0].strip("*")
    return out


def test_A4_memo_quotes_the_computed_numbers(memo, nums):
    memo = flat(memo)
    for name in [k for k in nums if k.startswith("row_")]:
        assert nums[name] in memo, name                      # every table row, digit for digit
    for key in ("eng_tokens", "preproc_max", "tamil_capacity", "range", "gpt2_tok_per_byte",
                "hindi_span", "gpt2_summary", "vocab_sizes", "zwnj_max_share"):
        assert nums[key] in memo, key
    assert nums["word_Hindi"].startswith("-")                 # 'understates' Hindi ...
    assert f"understates Hindi by {nums['word_Hindi'].lstrip('-')}" in memo
    others = sorted(float(nums[f"word_{n}"].rstrip("%")) for n in
                    ("Marathi", "Bengali", "Kannada", "Tamil", "Telugu"))
    assert others[0] > 0                                      # ... and overstates the other five
    assert f"overstates the other five by {others[0]:.1f}% to {others[-1]:.1f}%" in memo


def test_A4_memo_numbers_from_other_findings_match_the_ledger(memo):
    memo = flat(memo)
    ledger = LEDGER.read_text(encoding="utf-8")
    assert "at most 3.13%" in memo and "+3.13% pooled" in ledger  # E-009 pooled, the largest of E-008/9/14
    assert "12 tokens" in memo and "deletion 12/8/8" in ledger  # E-044 bound under any repair
    assert "289 Kannada, 139 Telugu and 250 Malayalam" in memo and "kan 289, tel 139, mal 250" in ledger
    assert "1,012" in memo and "281" in memo


def test_A4_bracketed_citations_are_verified_and_others_carry_status(memo):
    status = ledger_status()
    cited = set()
    for group in re.findall(r"\[(E-[^\]]+)\]", memo):
        ids = re.findall(r"E-\d{3}", group)
        if " to " in group:                                  # a range such as 'E-017 to E-020'
            a, b = (int(x[2:]) for x in ids[:2])
            ids = [f"E-{n:03d}" for n in range(a, b + 1)]
        cited.update(ids)
    assert cited, "no bracketed citations found"
    for eid in sorted(cited):
        assert status.get(eid) == "VERIFIED", f"{eid} is {status.get(eid)}: bracketed = stated as fact"
    memo = flat(memo)
    for eid in re.findall(r"\((E-\d{3}),", memo):           # parenthetical citations must state status
        assert status[eid] != "VERIFIED"
        assert re.search(rf"\({eid},[^)]*(measured|calculated|hypothesis)", memo, re.I), eid
    assert "(calculated from E-042): Tamil under o200k_base, 1/1.977 = 0.51" in memo  # derived, not measured
    assert "10% (threshold assumed)" in memo                  # the alarm threshold is our choice
    assert "inherit the ratio (hypothesis)" in memo           # output tokens were not measured


def test_A4_memo_fits_one_page(memo):
    prose = [ln for ln in memo.splitlines() if not ln.startswith("|")]
    words = sum(len(ln.split()) for ln in prose)
    table_rows = sum(1 for ln in memo.splitlines() if ln.startswith("|"))
    assert words <= 500 and table_rows <= 8, (words, table_rows)  # rules: ~450 words + small table
    for part in ("Recommendation", "Corrected headline", "Biggest caveat", "Metric to monitor"):
        assert part in memo                                   # the four elements A4 asks for
