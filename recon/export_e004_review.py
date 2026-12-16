#!/usr/bin/env python3
"""Export the E-004 sentence pairs for human review (Markdown + CSV), copying text verbatim.

Sources, all read and never modified:
- corpus_sample/eng_sample.txt and corpus_sample/hin_sample.txt (starter files), line by line;
- the RECON-001 gloss table in submission/NOTEBOOK.md (AI-produced English glosses of the Hindi lines).
The script asserts that the notebook table has one row per sample line and that line numbers agree.

Usage (from the starter_kit/ root):
    python3 submission/recon/export_e004_review.py --outdir submission/reports/human_review
"""

from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

TABLE_HEADER = "| line | Hindi (gloss) | English at same line | content match in English |"


def read_lines(path: Path) -> list[str]:
    """Non-empty lines without the trailing newline, exactly as stored (no normalization)."""
    return [line.rstrip("\n") for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def gloss_table(notebook: Path) -> list[dict[str, str]]:
    """Rows of the RECON-001 gloss table, cells copied verbatim."""
    lines = notebook.read_text(encoding="utf-8").splitlines()
    start = lines.index(TABLE_HEADER) + 2  # skip header and separator
    rows = []
    for line in lines[start:]:
        if not line.startswith("|"):
            break
        cells = [c.strip() for c in line.strip("|").split("|")]
        rows.append(dict(zip(["line", "gloss", "eng_summary", "match"], cells)))
    return rows


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--outdir", type=Path, required=True)
    ap.add_argument("--notebook", type=Path, default=Path("submission/NOTEBOOK.md"))
    args = ap.parse_args(argv)

    eng = read_lines(Path("corpus_sample/eng_sample.txt"))
    hin = read_lines(Path("corpus_sample/hin_sample.txt"))
    glosses = gloss_table(args.notebook)
    assert len(eng) == len(hin) == len(glosses), (len(eng), len(hin), len(glosses))
    assert [g["line"] for g in glosses] == [str(i) for i in range(1, len(hin) + 1)]

    md_path, csv_path = args.outdir / "E-004_hin_eng_review.md", args.outdir / "E-004_hin_eng_review.csv"
    for p in (md_path, csv_path):
        if p.exists():
            ap.error(f"{p} exists; refusing to overwrite (it may hold your review)")
    args.outdir.mkdir(parents=True, exist_ok=True)

    review_cols = ["gloss_correct (Y/N)", "your_translation_if_wrong", "same_meaning_as_eng_line (N or none)"]
    with csv_path.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["id", "hin_original", "claude_gloss_of_hin", "eng_original_same_line",
                    "claude_claimed_match"] + review_cols)
        for i, (h, e, g) in enumerate(zip(hin, eng, glosses), 1):
            w.writerow([f"S{i:02d}", h, g["gloss"], e, g["match"]] + [""] * len(review_cols))

    out = ["# E-004 human review: are the starter samples parallel?", "",
           "Ledger claim E-004 (HYPOTHESIS): the samples are **not** parallel line by line. It rests on",
           "English glosses of the Hindi lines that **Claude produced** in RECON-001. Please check each gloss.",
           "", "- `hin_original` and `eng_original` are copied byte-for-byte from `corpus_sample/` (line N = id SN).",
           "- `Claude's gloss` and `claimed match` are copied verbatim from NOTEBOOK.md RECON-001; not edited.",
           "- Fill the review columns in the CSV (`E-004_hin_eng_review.csv`), or annotate here.", ""]
    for i, (h, e, g) in enumerate(zip(hin, eng, glosses), 1):
        out += [f"## S{i:02d}", "", f"- **Hindi (original):** {h}", f"- **Claude's gloss:** {g['gloss']}",
                f"- **English, same line (original):** {e}", f"- **Claude's claimed match:** {g['match']}",
                "- **Your review:** gloss correct? ☐ yes ☐ no · correct translation: ____ · "
                "same meaning as English line: ____", ""]
    md_path.write_text("\n".join(out), encoding="utf-8")
    print(f"wrote {md_path} and {csv_path}: {len(hin)} pairs")
    return 0


if __name__ == "__main__":
    sys.exit(main())
