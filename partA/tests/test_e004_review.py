"""E-004: the starter samples are not parallel line by line (human review, RECON-005).

Pins the tally of the user's filled review sheet and checks that the reviewed text is the corpus.
"""

from __future__ import annotations

import pytest

from conftest import REPO, load

TALLY = load(REPO / "submission" / "recon" / "tally_e004_review.py", "tally_e004_review")
SHEET = REPO / "submission" / "reports" / "human_review" / "E-004_review_sheet.csv"
HIN = REPO / "corpus_sample" / "hin_sample.txt"
ENG = REPO / "corpus_sample" / "eng_sample.txt"


def _row(rid: str, a1: str, a2: str, claimed: str) -> dict[str, str]:
    return {"id": rid, "A1_same_line_judgment": a1, "A2_counterpart_eng_line": a2,
            "B_claude_claimed_match": claimed, "B1_gloss_judgment": "correct"}


def test_E004_counterpart_parsing() -> None:
    assert TALLY.counterpart_lines("E3 (partly)") == [3]
    assert TALLY.counterpart_lines("none") == []
    assert TALLY.claimed_lines("line 3 (partial; eng has extra content)") == [3]
    assert TALLY.claimed_lines("none") == []


def test_E004_tally_minimal() -> None:
    rows = [_row("S01", "questionable", "E1 (partly)", "line 1"),
            _row("S02", "incorrect", "E3", "line 3"),
            _row("S03", "incorrect", "none", "line 2")]
    result = TALLY.tally(rows)
    assert result["same_index_match"] == ["S01"]
    assert result["off_index_counterpart"] == ["S02"]
    assert result["no_counterpart"] == ["S03"]
    assert result["ai_no_counterpart"] == []
    assert result["user_vs_ai_differ"] == ["S03"]


def test_E004_unknown_label_fails() -> None:
    with pytest.raises(ValueError):
        TALLY.tally([_row("S01", "not same", "none", "none")])


def test_E004_sheet_text_is_the_corpus() -> None:
    TALLY.check_text(TALLY.read_review(SHEET), TALLY.read_lines(HIN), TALLY.read_lines(ENG))


def test_E004_user_review_tally() -> None:
    result = TALLY.tally(TALLY.read_review(SHEET))
    assert result["rows"] == 10
    assert result["same_index_match"] == ["S03"]
    assert result["off_index_counterpart"] == ["S04", "S06", "S07"]
    assert result["no_counterpart"] == ["S01", "S02", "S05", "S08", "S09", "S10"]
    assert result["ai_no_counterpart"] == ["S01", "S02", "S05", "S08", "S09"]
    assert result["user_vs_ai_differ"] == ["S10"]
    assert result["gloss_judgments"] == ["correct"]
