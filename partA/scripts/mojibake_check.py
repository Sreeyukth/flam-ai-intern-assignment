#!/usr/bin/env python3
"""Scan the corpus for mojibake / U+FFFD and size its token effect (diagnostic; the corpus is not changed).

Mojibake = UTF-8 text decoded with the wrong code page (e.g. U+201C '“' -> 'â€œ'). For each hit line the
script reports the primary-variant token counts as distributed, and, for scale only, the counts after a
HYPOTHETICAL repair that replaces each damaged quote run with a plain ASCII '"'. The repair is a guess
about the original characters and is never applied to any measurement.

Usage (from starter_kit/):
  TIKTOKEN_CACHE_DIR=submission/.cache/tiktoken HF_HUB_OFFLINE=1 submission/.venv/bin/python \
    submission/partA/scripts/mojibake_check.py --spec submission/partA/config/a3_spec.json \
    --corpus submission/partA/data/flores200 --bench submission/partA/results/A3-EXP-004a/bench/benchmark.json \
    --out /tmp/mojibake
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import a3_benchmark as bm  # noqa: E402
import preprocess as pp  # noqa: E402

PATTERN = re.compile("\u00e2\u20ac|\u00c3[\u0080-\u00bf]|\u00c2[\u00a0-\u00bf]|\ufffd")
DAMAGED_QUOTE = re.compile("\u00e2\u20ac[\u0080-\u00ff\u0152\u0153\u0161\u017e\u2018-\u201e\u2122]?\ufffd?")


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for a in ("--spec", "--corpus", "--bench", "--out"):
        p.add_argument(a, type=Path, required=True)
    args = p.parse_args(argv)
    if args.out.exists():
        p.error(f"{args.out} exists; results directories are never overwritten")
    spec = pp.load_spec(args.spec)
    totals = json.loads(args.bench.read_text(encoding="utf-8"))["totals"][spec["primary_variant"]]
    toks = bm.load_tokenizers(spec, bm.TOKENIZERS)
    ops = spec["variants"][spec["primary_variant"]]["ops"]
    hits = []
    for lang in spec["languages"]:
        raw = pp.read_sentences(args.corpus / "raw" / f"{lang}.devtest")
        for i, s in enumerate(raw):
            found = PATTERN.findall(s)
            if not found:
                continue
            prim = pp.apply_ops(s, ops)
            repaired = DAMAGED_QUOTE.sub('"', prim)
            row = {"lang": lang, "sentence_id": f"devtest-{i + 1:04d}", "matches": found,
                   "code_points_suspect": [f"U+{ord(c):04X}" for c in prim if c in "\u00e2\u20ac\ufffd" or 0x80 <= ord(c) <= 0xFF],
                   "remaining_after_hypothetical_repair": PATTERN.findall(repaired)}
            for t, tk in toks.items():
                a, b = len(tk["content"](prim)), len(tk["content"](repaired))
                row[t] = {"as_distributed": a, "hypothetical_repair": b, "difference": a - b,
                          "share_of_language_total": (a - b) / totals[lang][t]}
            hits.append(row)
    args.out.mkdir(parents=True)
    (args.out / "mojibake.json").write_bytes((json.dumps({"hits": hits}, indent=2, ensure_ascii=False) + "\n").encode("utf-8"))
    print(json.dumps({"hits": hits}, indent=1, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
