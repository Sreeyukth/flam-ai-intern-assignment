#!/usr/bin/env python3
"""Compare the original fertility.py against a one-change variant, at full precision.

Both scripts are loaded as modules from their file paths and their own `read_lines` and
`analyze` functions are called, so the comparison exercises the real code, not a re-implementation.
The original file is only read, never modified. Per-line values come from calling `analyze` on a
single line, which is exactly the per-line term the original averages.

Usage (from the starter_kit/ root):
    submission/.venv/bin/python submission/partA/scripts/compare_variants.py \
        --original fertility.py \
        --variant submission/partA/experiments/A2-EXP-002/fertility_h1.py \
        --corpus eng=corpus_sample/eng_sample.txt --corpus hin=corpus_sample/hin_sample.txt \
        --tokenizer gpt2 --out submission/partA/results/A2-EXP-002/compare.json
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import logging
import sys
from pathlib import Path
from types import ModuleType

log = logging.getLogger("compare_variants")


def load_module(path: Path, name: str) -> ModuleType:
    """Import a Python file as a module under `name` without executing its `__main__` block."""
    if not path.is_file():
        raise FileNotFoundError(path)
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise ImportError(f"cannot load {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def evaluate(module: ModuleType, path: Path, encode) -> dict:
    """Corpus-level (fertility, tok/char) and the per-line terms, using the module's own code."""
    lines = module.read_lines(str(path))
    if not lines:
        raise ValueError(f"no non-empty lines in {path}")
    fert, tpc = module.analyze(lines, encode)
    per_line = [module.analyze([line], encode) for line in lines]
    return {"fertility": fert, "tok_per_char": tpc,
            "per_line_fertility": [p[0] for p in per_line],
            "per_line_tok_per_char": [p[1] for p in per_line]}


def main(argv: list[str] | None = None) -> int:
    logging.basicConfig(level=logging.INFO, format="%(name)s: %(message)s")
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--original", type=Path, required=True)
    ap.add_argument("--variant", type=Path, required=True)
    ap.add_argument("--corpus", action="append", required=True, metavar="LANG=PATH")
    ap.add_argument("--tokenizer", default="gpt2")
    ap.add_argument("--own-tokenizers", action="store_true",
                    help="each module builds its encoder with its OWN load_tokenizer (needed when the "
                         "variant changes load_tokenizer); default: both use the original's")
    ap.add_argument("--out", type=Path, required=True, help="JSON output (must not exist)")
    args = ap.parse_args(argv)
    if args.out.exists():
        ap.error(f"{args.out} exists; refusing to overwrite")

    orig = load_module(args.original, "fertility_original")
    var = load_module(args.variant, "fertility_variant")
    encode = orig.load_tokenizer(args.tokenizer)  # same tokenizer object for both (default)
    encode_var = var.load_tokenizer(args.tokenizer) if args.own_tokenizers else encode

    result: dict = {"original": str(args.original), "variant": str(args.variant),
                    "tokenizer": args.tokenizer, "own_tokenizers": args.own_tokenizers,
                    "languages": {}}
    print(f"{'lang':<6}{'metric':<12}{'original':>12}{'variant':>12}{'abs Δ':>11}{'rel Δ':>9}")
    for spec in args.corpus:
        lang, path_str = spec.split("=", 1)
        o, v = evaluate(orig, Path(path_str), encode), evaluate(var, Path(path_str), encode_var)
        changed = [i + 1 for i, (a, b) in enumerate(zip(o["per_line_fertility"],
                                                        v["per_line_fertility"])) if a != b]
        result["languages"][lang] = {"original": o, "variant": v, "changed_lines": changed}
        for key, label in (("fertility", "tok/word"), ("tok_per_char", "tok/char")):
            d = v[key] - o[key]
            print(f"{lang:<6}{label:<12}{o[key]:>12.6f}{v[key]:>12.6f}{d:>+11.6f}"
                  f"{d / o[key]:>+9.2%}")
        print(f"{'':<6}changed lines (1-based, non-empty): {changed}")

    langs = list(result["languages"])
    if len(langs) >= 2:
        base = langs[0]
        for lang in langs[1:]:
            ro = (result["languages"][lang]["original"]["fertility"]
                  / result["languages"][base]["original"]["fertility"])
            rv = (result["languages"][lang]["variant"]["fertility"]
                  / result["languages"][base]["variant"]["fertility"])
            result.setdefault("ratios", {})[f"{lang}/{base}"] = {"original": ro, "variant": rv}
            print(f"ratio {lang}/{base} fertility: original {ro:.4f}x  variant {rv:.4f}x  "
                  f"Δ {rv - ro:+.4f} ({(rv - ro) / ro:+.2%})")

    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    log.info("wrote %s", args.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
