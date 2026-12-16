#!/usr/bin/env python3
"""A1-EXP-003: inventory of text artifacts in the prepared FLORES-200 devtest that could bias A3, plus a
per-line alignment check. Reads raw/ only; changes nothing.

Per language it counts: lines wrapped in CSV-style quotes ("..." with internal "" doubling) and the
codepoints un-escaping would remove; lines with ASCII quotes that are not wrapped; format characters
(Cf: ZWSP, ZWNJ, ZWJ, ...); runs of 2+ spaces; edge spaces; lines identical to English.
Per-line alignment: a line is *anchor-confirmed* if its anchors (numbers with any-script digits mapped to
ASCII, plus Latin-script words of 2+ letters) are non-empty, all occur in English line i, and do not all
occur in English line i-1 or i+1. Metadata: distinct source URLs (sentences cluster by article).

Usage (from the starter_kit/ root):
    submission/.venv/bin/python submission/partA/scripts/corpus_artifacts.py \
        --corpus submission/partA/data/flores200 --out <results-dir>/artifacts.json
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path

LANGS = ["eng_Latn", "hin_Deva", "mar_Deva", "ben_Beng", "kan_Knda", "tam_Taml", "tel_Telu", "mal_Mlym"]
LATIN_WORD = re.compile(r"[A-Za-z]{2,}")
DIGITS = re.compile(r"\d+")
MULTI_SPACE = re.compile(r" {2,}")  # any run of 2+ ASCII spaces, edges included


def is_csv_wrapped(line: str) -> bool:
    """True if the line is RFC-4180 escaped: wrapped in '"', containing doubled '""', no lone inner quote.

    A sentence that is simply a quotation ("...") has no '""' and is not counted (eng has 3, kan 2).
    """
    if len(line) < 2 or not (line.startswith('"') and line.endswith('"')):
        return False
    inner = line[1:-1]
    return '""' in inner and '"' not in inner.replace('""', "")


def csv_unescape(line: str) -> str:
    """Undo RFC-4180 escaping of a wrapped line: drop the outer quotes, turn '""' into '"'."""
    return line[1:-1].replace('""', '"') if is_csv_wrapped(line) else line


def anchors(line: str) -> frozenset[str]:
    """Numbers (any-script digits -> ASCII) and lowercased Latin words of 2+ letters."""
    nums = {"".join(str(unicodedata.digit(c)) for c in run) for run in DIGITS.findall(line)}
    return frozenset(nums | {w.lower() for w in LATIN_WORD.findall(line)})


def anchor_confirmed(src: str, eng: list[str], i: int) -> bool:
    """Anchors of `src` all appear in eng[i] and not all in eng[i-1] / eng[i+1]."""
    a = anchors(src)
    if not a:
        return False
    def covers(j: int) -> bool:
        return 0 <= j < len(eng) and a <= anchors(eng[j])
    return covers(i) and not covers(i - 1) and not covers(i + 1)


def read(corpus: Path, code: str) -> list[str]:
    text = (corpus / "raw" / f"{code}.devtest").read_text(encoding="utf-8")
    return text[:-1].split("\n")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--corpus", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args(argv)
    if args.out.exists():
        ap.error(f"{args.out} exists; refusing to overwrite")

    eng = read(args.corpus, "eng_Latn")
    report: dict = {"languages": {}}
    for code in LANGS:
        lines = read(args.corpus, code)
        wrapped = [i for i, s in enumerate(lines, 1) if is_csv_wrapped(s)]
        cf = Counter(f"U+{ord(c):04X} {unicodedata.name(c, '?')}" for s in lines for c in s
                     if unicodedata.category(c) == "Cf")
        zwsp_lines = [i for i, s in enumerate(lines, 1) if "​" in s]
        report["languages"][code] = {
            "csv_wrapped_lines": len(wrapped),
            "csv_unescape_codepoints_removed": sum(len(lines[i - 1]) - len(csv_unescape(lines[i - 1]))
                                                   for i in wrapped),
            "quote_lines_not_wrapped": sum('"' in s and not is_csv_wrapped(s) for s in lines),
            "format_chars": dict(cf.most_common()),
            "zwsp_lines": zwsp_lines,
            "internal_multispace_lines": sum(bool(MULTI_SPACE.search(s)) for s in lines),
            "edge_space_lines": sum(s != s.strip(" ") for s in lines),
            "identical_to_english": 0 if code == "eng_Latn" else sum(a == b for a, b in zip(lines, eng)),
            "anchor_confirmed_lines": None if code == "eng_Latn" else
            sum(anchor_confirmed(s, eng, i) for i, s in enumerate(lines)),
        }
    meta = (args.corpus / "raw" / "metadata_devtest.tsv").read_text(encoding="utf-8")[:-1].split("\n")[1:]
    urls = Counter(row.split("\t")[0] for row in meta)
    report["metadata"] = {"rows": len(meta), "distinct_urls": len(urls),
                          "max_sentences_per_url": max(urls.values())}
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    print(f"{'lang':<10}{'csv-wrap':>9}{'cp removed':>11}{'quote unwrapped':>16}{'ZWSP (lines)':>14}"
          f"{'multi-sp':>9}{'edge-sp':>8}{'=eng':>5}{'anchor-ok':>10}")
    for code, r in report["languages"].items():
        zw = sum(v for k, v in r["format_chars"].items() if k.startswith("U+200B"))
        print(f"{code:<10}{r['csv_wrapped_lines']:>9}{r['csv_unescape_codepoints_removed']:>11}"
              f"{r['quote_lines_not_wrapped']:>16}{f'{zw} ({len(r['zwsp_lines'])})':>14}"
              f"{r['internal_multispace_lines']:>9}{r['edge_space_lines']:>8}{r['identical_to_english']:>5}"
              f"{str(r['anchor_confirmed_lines']):>10}")
    print("metadata:", report["metadata"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
