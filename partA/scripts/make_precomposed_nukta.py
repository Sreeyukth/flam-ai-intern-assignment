#!/usr/bin/env python3
"""A2-EXP-006 (F2) data prep: rewrite base + nukta (U+093C) as the precomposed letters U+0958–U+095F.

The output holds the same text as the input under canonical equivalence: the script asserts
NFC(output) == NFC(input) line by line, and that only the targeted sequences changed. The eight
precomposed letters are Unicode composition exclusions, so NFC maps them back to base + nukta.

Usage (from the starter_kit/ root):
    submission/.venv/bin/python submission/partA/scripts/make_precomposed_nukta.py \
        --input corpus_sample/hin_sample.txt \
        --output submission/partA/data/synthetic/hin_sample_precomposed.txt
"""

from __future__ import annotations

import argparse
import logging
import sys
import unicodedata
from pathlib import Path

NUKTA = "़"
# Built from the Unicode decompositions rather than typed by hand: base letter -> precomposed letter.
PRECOMPOSE: dict[str, str] = {
    unicodedata.normalize("NFD", chr(cp))[0]: chr(cp) for cp in range(0x0958, 0x0960)
}


def precompose_nukta(text: str) -> tuple[str, int]:
    """Replace each base + U+093C pair that has a precomposed form; return (text, replacements)."""
    out: list[str] = []
    replaced = 0
    i = 0
    while i < len(text):
        if i + 1 < len(text) and text[i + 1] == NUKTA and text[i] in PRECOMPOSE:
            out.append(PRECOMPOSE[text[i]])
            replaced += 1
            i += 2
        else:
            out.append(text[i])
            i += 1
    return "".join(out), replaced


def main(argv: list[str] | None = None) -> int:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s", stream=sys.stderr)
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--input", type=Path, required=True)
    ap.add_argument("--output", type=Path, required=True)
    args = ap.parse_args(argv)
    if args.output.exists():
        ap.error(f"{args.output} exists; refusing to overwrite")

    src = args.input.read_text(encoding="utf-8")
    dst, replaced = precompose_nukta(src)
    if replaced == 0:
        ap.error(f"{args.input} has no base + nukta sequence with a precomposed form")
    # Same text under canonical equivalence, and nothing else changed.
    assert unicodedata.normalize("NFC", dst) == unicodedata.normalize("NFC", src)
    assert len(src) - len(dst) == replaced
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(dst, encoding="utf-8")
    logging.info("replaced %d sequence(s); %d -> %d codepoints; wrote %s",
                 replaced, len(src), len(dst), args.output)
    print(f"replacements: {replaced}")
    print(f"codepoints: {len(src)} -> {len(dst)}")
    print(f"NFC(output) == NFC(input): True")
    return 0


if __name__ == "__main__":
    sys.exit(main())
