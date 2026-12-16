#!/usr/bin/env python3
"""A2-EXP-005 (F1): exact effect of counting k special tokens per line, from measured counts.

With `add_special_tokens=True`, an HF tokenizer adds a fixed k tokens to every sequence. Under the
original per-line-mean estimator, fertility becomes (1/N)·Σ (tᵢ + k)/wᵢ = M + k·mean(1/wᵢ), and
tok/char becomes M_c + k·mean(1/cᵢ). This script measures tᵢ, wᵢ, cᵢ with gpt2 and the ORIGINAL
preprocessing (strip, skip blank, NFC, lower(), split(" "), len()), then reports the result for each k.
Tokens tᵢ come from gpt2 so the k=0 row equals the reported baseline; the k-shift itself depends only on
word/char counts, not on the tokenizer.

Usage (from the starter_kit/ root):
    submission/.venv/bin/python submission/partA/scripts/special_token_effect.py \
        --corpus eng=corpus_sample/eng_sample.txt --corpus hin=corpus_sample/hin_sample.txt \
        --k 0 1 2 --out <results-dir>/special_tokens.json
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from aggregation_decomposition import original_preprocess  # noqa: E402


def with_specials(tokens: list[int], units: list[int], k: int) -> float:
    """Per-line-mean rate when k special tokens are added to every line."""
    return sum((t + k) / u for t, u in zip(tokens, units)) / len(units)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--corpus", action="append", required=True, metavar="LANG=PATH")
    ap.add_argument("--k", type=int, nargs="+", default=[0, 1, 2])
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args(argv)
    if args.out.exists():
        ap.error(f"{args.out} exists; refusing to overwrite")
    import tiktoken
    enc = tiktoken.get_encoding("gpt2")

    data = {}
    for spec in args.corpus:
        lang, path = spec.split("=", 1)
        lines = original_preprocess(Path(path))
        data[lang] = {"t": [len(enc.encode(s)) for s in lines],
                      "w": [len(s.split(" ")) for s in lines], "c": [len(s) for s in lines]}
    langs = list(data)
    result: dict = {"k": {}}
    print(f"{'k':>2} " + " ".join(f"{lang + ' tok/word':>14}{lang + ' tok/char':>14}" for lang in langs)
          + f"{'ratio/word':>12}{'ratio/char':>12}")
    for k in args.k:
        row = {lang: {"tok_per_word": with_specials(d["t"], d["w"], k),
                      "tok_per_char": with_specials(d["t"], d["c"], k)} for lang, d in data.items()}
        rw = row[langs[1]]["tok_per_word"] / row[langs[0]]["tok_per_word"]
        rc = row[langs[1]]["tok_per_char"] / row[langs[0]]["tok_per_char"]
        result["k"][str(k)] = {"rates": row, "ratio_word": rw, "ratio_char": rc}
        print(f"{k:>2} " + " ".join(f"{row[lang]['tok_per_word']:>14.6f}{row[lang]['tok_per_char']:>14.6f}"
                                    for lang in langs) + f"{rw:>11.4f}x{rc:>11.4f}x")
    base = result["k"][str(args.k[0])]
    for k in args.k[1:]:
        r = result["k"][str(k)]
        print(f"k={k} vs k={args.k[0]}: ratio/word {(r['ratio_word'] / base['ratio_word'] - 1):+.2%}, "
              f"ratio/char {(r['ratio_char'] / base['ratio_char'] - 1):+.2%}")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
