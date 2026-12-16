#!/usr/bin/env python3
"""Tally the filled E-004 review sheet (human language review) and check it against the corpus files.

Reads, never modifies:
- the filled review CSV (columns described in reports/human_review/E-004_review_sheet.md);
- corpus_sample/hin_sample.txt and corpus_sample/eng_sample.txt, to confirm the reviewed text is the corpus.

Writes tally.json into a new --out directory (refuses an existing one) and prints a summary table.

Usage (from the starter_kit/ root):
    python3 submission/recon/tally_e004_review.py \
        --csv submission/reports/human_review/E-004_review_sheet.csv \
        --hin corpus_sample/hin_sample.txt --eng corpus_sample/eng_sample.txt --out /tmp/e004_tally
"""

from __future__ import annotations

import argparse
import csv
import json
import logging
import re
import sys
from pathlib import Path

SAME_LINE_MATCH = {"acceptable", "questionable"}  # A1 labels that count as a (full or partial) same-index match
VALID_A1 = SAME_LINE_MATCH | {"incorrect", "unable to assess"}


def read_lines(path: Path) -> list[str]:
    """Lines of a UTF-8 file without the trailing newline, exactly as stored (no normalization)."""
    return path.read_text(encoding="utf-8").split("\n")[:-1]


def read_review(path: Path) -> list[dict[str, str]]:
    """Rows of the review CSV, cells as stored."""
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def counterpart_lines(cell: str) -> list[int]:
    """English line numbers named in an A2 cell, e.g. 'E3 (partly)' -> [3]; 'none' -> []."""
    return [int(n) for n in re.findall(r"E(\d+)", cell)]


def claimed_lines(cell: str) -> list[int]:
    """English line numbers in the AI's claimed-match column, e.g. 'line 3 (partial; ...)' -> [3]."""
    return [int(n) for n in re.findall(r"line (\d+)", cell)]


def check_text(rows: list[dict[str, str]], hin: list[str], eng: list[str]) -> None:
    """Fail unless the CSV's text columns equal the corpus files line by line."""
    if len(hin) != len(eng) or len(rows) != len(hin):
        raise ValueError(f"line counts differ: csv {len(rows)}, hin {len(hin)}, eng {len(eng)}")
    for i, row in enumerate(rows):
        if row["hin_line"] != hin[i] or row["eng_same_line"] != eng[i]:
            raise ValueError(f"row {row['id']}: text differs from corpus line {i + 1}")


def tally(rows: list[dict[str, str]]) -> dict[str, object]:
    """Counts of same-index matches, off-index counterparts and rows without a counterpart."""
    bad = [r["id"] for r in rows if r["A1_same_line_judgment"] not in VALID_A1]
    if bad:
        raise ValueError(f"unknown A1 label in rows {bad}")
    user = {r["id"]: counterpart_lines(r["A2_counterpart_eng_line"]) for r in rows}
    ai = {r["id"]: claimed_lines(r["B_claude_claimed_match"]) for r in rows}
    index = {r["id"]: i + 1 for i, r in enumerate(rows)}
    return {
        "rows": len(rows),
        "same_index_match": sorted(r["id"] for r in rows if r["A1_same_line_judgment"] in SAME_LINE_MATCH),
        "off_index_counterpart": sorted(k for k, v in user.items() if v and index[k] not in v),
        "no_counterpart": sorted(k for k, v in user.items() if not v),
        "ai_no_counterpart": sorted(k for k, v in ai.items() if not v),
        "user_vs_ai_differ": sorted(k for k in user if user[k] != ai[k]),
        "gloss_judgments": sorted({r["B1_gloss_judgment"] for r in rows}),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--csv", type=Path, required=True)
    parser.add_argument("--hin", type=Path, required=True)
    parser.add_argument("--eng", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    if args.out.exists():
        logging.error("output directory already exists: %s", args.out)
        return 1
    rows = read_review(args.csv)
    check_text(rows, read_lines(args.hin), read_lines(args.eng))
    result = tally(rows)
    args.out.mkdir(parents=True)
    (args.out / "tally.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    for key in sorted(result):
        value = result[key]
        print(f"{key:24} {len(value) if isinstance(value, list) else value:>3}  {value if isinstance(value, list) else ''}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
