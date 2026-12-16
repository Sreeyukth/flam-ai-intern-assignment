#!/usr/bin/env python3
"""Show how lowercasing changes tokenization, line by line (diagnostic for A2-EXP-003 / H2).

For each non-empty line (read exactly as fertility.py's `read_lines` does: strip, skip blank,
NFC), prints the token count and token pieces for the text as-is and after `.lower()`, and writes
a JSON record. Uses the original script's own `load_tokenizer` so the tokenizer is identical.

Usage (from the starter_kit/ root):
    submission/.venv/bin/python submission/partA/scripts/case_token_diff.py \
        --corpus corpus_sample/eng_sample.txt --tokenizer gpt2 --out <results-dir>/case_tokens.json
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from compare_variants import load_module  # noqa: E402


def pieces(token_ids: list[int], decode_one) -> list[str]:
    """Decode each token id separately so the split points are visible."""
    return [decode_one(t) for t in token_ids]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--original", type=Path, default=Path("fertility.py"))
    ap.add_argument("--corpus", type=Path, required=True)
    ap.add_argument("--tokenizer", default="gpt2")
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args(argv)
    if args.out.exists():
        ap.error(f"{args.out} exists; refusing to overwrite")
    if not args.tokenizer.startswith("hf:"):
        import tiktoken
        enc = tiktoken.get_encoding(args.tokenizer)
        decode_one = lambda t: enc.decode_single_token_bytes(t).decode("utf-8", "replace")  # noqa: E731
    else:
        from transformers import AutoTokenizer
        tok = AutoTokenizer.from_pretrained(args.tokenizer[3:])
        decode_one = lambda t: tok.convert_ids_to_tokens(t)  # noqa: E731

    orig = load_module(args.original, "fertility_original")
    encode = orig.load_tokenizer(args.tokenizer)
    lines = orig.read_lines(str(args.corpus))
    records, tot_cased, tot_lower = [], 0, 0
    for i, line in enumerate(lines, 1):
        c, lo = encode(line), encode(line.lower())
        tot_cased += len(c)
        tot_lower += len(lo)
        records.append({"line": i, "cased_tokens": len(c), "lower_tokens": len(lo),
                        "cased_pieces": pieces(c, decode_one), "lower_pieces": pieces(lo, decode_one)})
        flag = "" if len(c) == len(lo) else f"   Δ(lower−cased) = {len(lo) - len(c):+d}"
        print(f"line {i:>2}: cased={len(c):>3} lower={len(lo):>3}{flag}")
        if len(c) != len(lo):
            print(f"         cased: {'|'.join(pieces(c, decode_one))}")
            print(f"         lower: {'|'.join(pieces(lo, decode_one))}")
    print(f"TOTAL: cased={tot_cased} lower={tot_lower} Δ={tot_lower - tot_cased:+d}")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps({"corpus": str(args.corpus), "tokenizer": args.tokenizer,
                                    "total_cased": tot_cased, "total_lower": tot_lower,
                                    "lines": records}, indent=2, ensure_ascii=False) + "\n",
                        encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
