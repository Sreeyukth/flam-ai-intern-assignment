#!/usr/bin/env python3
"""A2-EXP-008 (F4) data prep: insert one empty line after line N of a corpus file.

Asserts that deleting the inserted line restores the input bytes exactly.

Usage (from the starter_kit/ root):
    submission/.venv/bin/python submission/partA/scripts/make_blankline_file.py \
        --input corpus_sample/hin_sample.txt --after 5 \
        --output submission/partA/data/synthetic/hin_sample_blankline.txt
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path


def insert_blank(text: str, after: int) -> str:
    """Return text with an empty line inserted after line `after` (1-based); lines end in '\\n'."""
    lines = text.splitlines(keepends=True)
    if not 1 <= after <= len(lines):
        raise ValueError(f"--after {after} outside 1..{len(lines)}")
    return "".join(lines[:after] + ["\n"] + lines[after:])


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--input", type=Path, required=True)
    ap.add_argument("--after", type=int, required=True)
    ap.add_argument("--output", type=Path, required=True)
    args = ap.parse_args(argv)
    if args.output.exists():
        ap.error(f"{args.output} exists; refusing to overwrite")
    src = args.input.read_text(encoding="utf-8")
    out = insert_blank(src, args.after)
    lines = out.splitlines(keepends=True)
    assert "".join(lines[: args.after] + lines[args.after + 1 :]) == src
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(out, encoding="utf-8")
    print(f"inserted 1 empty line after line {args.after}; lines {len(src.splitlines())} -> {len(lines)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
