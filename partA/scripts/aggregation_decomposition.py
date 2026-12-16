#!/usr/bin/env python3
"""A2-EXP-004 (H3): per-line mean vs pooled aggregation, with the covariance identity.

Independent of fertility.py's code: reads each corpus, applies the ORIGINAL preprocessing written out
explicitly (strip, skip blank, NFC, lower(), split(" "), len()), counts tokens with raw tiktoken,
and computes for tokens/word and tokens/char:

    M = (1/N) * sum(t_i / u_i)                    per-line mean (what fertility.py reports)
    P = sum(t_i) / sum(u_i)                       pooled corpus rate
    P - M = Cov_pop(u, f) / mean(u)  where f_i = t_i / u_i     (algebraic identity)

so the measured gap can be checked against a separately computed covariance.

Usage (from the starter_kit/ root):
    submission/.venv/bin/python submission/partA/scripts/aggregation_decomposition.py \
        --corpus eng=corpus_sample/eng_sample.txt --corpus hin=corpus_sample/hin_sample.txt \
        --out <results-dir>/decomposition.json
"""

from __future__ import annotations

import argparse
import json
import sys
import unicodedata
from pathlib import Path


def original_preprocess(path: Path) -> list[str]:
    """fertility.py's read_lines + the lower() in analyze, re-implemented (no H1/H2 fixes)."""
    out = []
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if line:
            out.append(unicodedata.normalize("NFC", line).lower())
    if not out:
        raise ValueError(f"no non-empty lines in {path}")
    return out


def aggregate(tokens: list[int], units: list[int]) -> dict[str, float]:
    """Per-line mean M, pooled P, their gap, and the covariance prediction Cov_pop(u, f)/mean(u)."""
    if len(tokens) != len(units) or not units or min(units) <= 0:
        raise ValueError("tokens/units must be equal-length, non-empty, positive")
    n = len(units)
    f = [t / u for t, u in zip(tokens, units)]
    mean_u, mean_f = sum(units) / n, sum(f) / n
    cov = sum((u - mean_u) * (fi - mean_f) for u, fi in zip(units, f)) / n
    m, p = mean_f, sum(tokens) / sum(units)
    return {"per_line_mean": m, "pooled": p, "gap_P_minus_M": p - m,
            "cov_identity": cov / mean_u, "identity_residual": (p - m) - cov / mean_u,
            "rel_gap": (p - m) / m}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--corpus", action="append", required=True, metavar="LANG=PATH")
    ap.add_argument("--encoding", default="gpt2")
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args(argv)
    if args.out.exists():
        ap.error(f"{args.out} exists; refusing to overwrite")
    import tiktoken
    enc = tiktoken.get_encoding(args.encoding)

    result: dict = {"encoding": args.encoding, "preprocessing": "strip, skip blank, NFC, lower(), "
                    "split(' '), len() (original fertility.py, no H1/H2 fixes)", "languages": {}}
    for spec in args.corpus:
        lang, path = spec.split("=", 1)
        lines = original_preprocess(Path(path))
        t = [len(enc.encode(s)) for s in lines]
        w = [len(s.split(" ")) for s in lines]
        c = [len(s) for s in lines]
        result["languages"][lang] = {
            "per_line": {"tokens": t, "words": w, "chars": c},
            "totals": {"tokens": sum(t), "words": sum(w), "chars": sum(c), "lines": len(lines)},
            "tok_per_word": aggregate(t, w), "tok_per_char": aggregate(t, c)}
        print(f"[{lang}] lines={len(lines)} Σtokens={sum(t)} Σwords={sum(w)} Σchars={sum(c)}")
        print(f"   words/line: {w}")
        print(f"   tokens/line: {t}")
        for key in ("tok_per_word", "tok_per_char"):
            a = result["languages"][lang][key]
            print(f"   {key:12s} mean M={a['per_line_mean']:.6f}  pooled P={a['pooled']:.6f}  "
                  f"P−M={a['gap_P_minus_M']:+.6f} ({a['rel_gap']:+.2%})  "
                  f"Cov/ū={a['cov_identity']:+.6f}  residual={a['identity_residual']:+.1e}")
    langs = list(result["languages"])
    for lang in langs[1:]:
        for key in ("tok_per_word", "tok_per_char"):
            rm = (result["languages"][lang][key]["per_line_mean"]
                  / result["languages"][langs[0]][key]["per_line_mean"])
            rp = (result["languages"][lang][key]["pooled"]
                  / result["languages"][langs[0]][key]["pooled"])
            result.setdefault("ratios", {})[f"{lang}/{langs[0]} {key}"] = {"mean": rm, "pooled": rp}
            print(f"ratio {lang}/{langs[0]} {key}: mean {rm:.4f}x  pooled {rp:.4f}x  "
                  f"Δ {rp - rm:+.4f} ({(rp - rm) / rm:+.2%})")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
