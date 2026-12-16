#!/usr/bin/env python3
"""RECON-001: byte/codepoint-level inspection of the starter-kit corpus samples.

Read-only. Reports, per file: line/whitespace-word/codepoint/byte counts, every
non-ASCII codepoint with its Unicode name, NFC/NFD stability, lines containing
consecutive spaces, CR and BOM presence. Standard library only.

Usage:
    python3 submission/recon/inspect_corpus.py corpus_sample/eng_sample.txt corpus_sample/hin_sample.txt
"""

from __future__ import annotations

import argparse
import collections
import sys
import unicodedata
from pathlib import Path


def inspect(path: Path) -> None:
    """Print the inspection report for one UTF-8 text file."""
    raw = path.read_bytes()
    text = raw.decode("utf-8")
    lines = text.splitlines()
    print(f"== {path}")
    print(f"  lines={len(lines)} words(split())={len(text.split())} "
          f"codepoints={len(text)} bytes={len(raw)}")
    print(f"  CR present={'\r' in text}  BOM={text.startswith('﻿')}")
    print(f"  NFC-stable={unicodedata.normalize('NFC', text) == text}  "
          f"NFD-stable={unicodedata.normalize('NFD', text) == text}")
    print(f"  lines with consecutive spaces: "
          f"{[i + 1 for i, line in enumerate(lines) if '  ' in line]}")
    counts = collections.Counter(ch for ch in text if ord(ch) > 127)
    if counts:
        print("  non-ASCII codepoints:")
        for ch, n in sorted(counts.items()):
            print(f"    U+{ord(ch):04X} {unicodedata.name(ch, '?'):40s} x{n}")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("paths", nargs="+", type=Path)
    args = ap.parse_args(argv)
    for p in args.paths:
        inspect(p)
    return 0


if __name__ == "__main__":
    sys.exit(main())
