#!/usr/bin/env python3
"""A1-EXP-001 (feasibility): inspect candidate tokenizers before they are used on the corpus.

For each tokenizer it reports: vocabulary size, normalizer and pre-tokenizer (HF), how many special
tokens `add_special_tokens=True` adds, how many vocabulary entries contain each Indic script, and
whether decode(encode(text)) returns the text unchanged for a short probe word per language.
This is a property check of the tokenizers, not a fertility measurement (that is A3).

Usage (from the starter_kit/ root; offline, cached files only):
    TIKTOKEN_CACHE_DIR=submission/.cache/tiktoken HF_HUB_OFFLINE=1 \
    submission/.venv/bin/python submission/partA/scripts/inspect_tokenizers.py \
        --tiktoken gpt2 --tiktoken o200k_base \
        --hf FacebookAI/xlm-roberta-base@e73636d4f797dec63c3081bb6ed5c7b0bb3f2089 \
        --out <results-dir>/tokenizers.json
"""

from __future__ import annotations

import argparse
import json
import logging
import sys
from pathlib import Path
from typing import Callable

# Unicode blocks of the A1 scripts (Unicode 15 block ranges).
SCRIPTS: dict[str, tuple[int, int]] = {
    "Devanagari": (0x0900, 0x097F),
    "Bengali": (0x0980, 0x09FF),
    "Tamil": (0x0B80, 0x0BFF),
    "Telugu": (0x0C00, 0x0C7F),
    "Kannada": (0x0C80, 0x0CFF),
    "Malayalam": (0x0D00, 0x0D7F),
}
# One common word per language (the language's own name), used only as a round-trip probe.
PROBES: dict[str, str] = {
    "eng": "English", "hin": "हिन्दी", "mar": "मराठी", "ben": "বাংলা",
    "kan": "ಕನ್ನಡ", "tam": "தமிழ்", "tel": "తెలుగు", "mal": "മലയാളം",
}


def script_coverage(pieces: list[str]) -> dict[str, int]:
    """Number of vocabulary pieces containing at least one codepoint of each script block."""
    counts = {name: 0 for name in SCRIPTS}
    for piece in pieces:
        cps = {ord(c) for c in piece}
        for name, (lo, hi) in SCRIPTS.items():
            if any(lo <= cp <= hi for cp in cps):
                counts[name] += 1
    return counts


def round_trips(encode: Callable[[str], list[int]], decode: Callable[[list[int]], str]) -> dict[str, dict]:
    """Per probe word: token count and whether decoding returns the input exactly."""
    out = {}
    for lang, word in PROBES.items():
        ids = encode(word)
        back = decode(ids)
        out[lang] = {"word": word, "tokens": len(ids), "lossless": back == word, "decoded": back}
    return out


def inspect_tiktoken(name: str) -> dict:
    """Byte-level BPE via tiktoken: no normalizer, no specials added by encode()."""
    import tiktoken

    enc = tiktoken.get_encoding(name)
    # Decode each mergeable token's bytes leniently; byte fragments of a multi-byte char are dropped.
    pieces = []
    for i in range(enc.n_vocab):
        if i in enc._special_tokens.values():
            continue
        try:  # o200k_base has unused ids between its mergeable range and its specials
            pieces.append(enc.decode_single_token_bytes(i).decode("utf-8", errors="ignore"))
        except KeyError:
            continue
    return {
        "library": f"tiktoken {tiktoken.__version__}", "id": name, "n_vocab": enc.n_vocab,
        "normalizer": None, "specials_added_by_encode": 0,
        "special_tokens": sorted(enc._special_tokens),
        "script_coverage": script_coverage(pieces),
        "round_trip": round_trips(enc.encode, enc.decode),
    }


def inspect_hf(spec: str) -> dict:
    """HF tokenizer at a pinned revision (`repo@revision`), from the local cache only."""
    import transformers
    from transformers import AutoTokenizer

    repo, _, revision = spec.partition("@")
    tok = AutoTokenizer.from_pretrained(repo, revision=revision or None)
    backend = json.loads(tok.backend_tokenizer.to_str())
    probe = PROBES["hin"]
    k = len(tok.encode(probe, add_special_tokens=True)) - len(tok.encode(probe, add_special_tokens=False))
    return {
        "library": f"transformers {transformers.__version__}", "id": repo, "revision": revision,
        "class": type(tok).__name__, "n_vocab": len(tok),
        "normalizer": backend.get("normalizer"), "pre_tokenizer": backend.get("pre_tokenizer"),
        "specials_added_by_encode": k, "special_tokens": tok.all_special_tokens,
        "script_coverage": script_coverage(list(tok.get_vocab())),
        "round_trip": round_trips(lambda s: tok.encode(s, add_special_tokens=False),
                                  lambda ids: tok.decode(ids)),
    }


def main(argv: list[str] | None = None) -> int:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s", stream=sys.stderr)
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--tiktoken", action="append", default=[], metavar="NAME")
    ap.add_argument("--hf", action="append", default=[], metavar="REPO@REVISION")
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args(argv)
    if args.out.exists():
        ap.error(f"{args.out} exists; refusing to overwrite")

    report = [inspect_tiktoken(n) for n in args.tiktoken] + [inspect_hf(s) for s in args.hf]
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")

    langs = list(PROBES)
    print(f"{'tokenizer':<26}{'vocab':>8}{'k':>3}  " + "".join(f"{s[:5]:>7}" for s in SCRIPTS))
    for r in report:
        print(f"{r['id']:<26}{r['n_vocab']:>8}{r['specials_added_by_encode']:>3}  "
              + "".join(f"{r['script_coverage'][s]:>7}" for s in SCRIPTS))
    print("\nround-trip probe: tokens (✗ = decode differs from input)")
    print(f"{'tokenizer':<26}" + "".join(f"{lang:>6}" for lang in langs))
    for r in report:
        print(f"{r['id']:<26}" + "".join(
            f"{r['round_trip'][lang]['tokens']:>5}{'' if r['round_trip'][lang]['lossless'] else '✗'}"
            + (" " if r['round_trip'][lang]['lossless'] else "") for lang in langs))
    for r in report:
        print(f"\n{r['id']}: normalizer = {json.dumps(r['normalizer'])[:300]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
