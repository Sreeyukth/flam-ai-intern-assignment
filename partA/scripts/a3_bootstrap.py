#!/usr/bin/env python3
"""A3 statistics: pooled ratios with a paired article-level (cluster) bootstrap.

Implements partA/A3_DESIGN.md sections 6-7 (frozen at commit 6fc74c8) on per_sentence.csv from
a3_benchmark.py. Every estimator is pooled (sum of tokens / sum of denominator, E-014).

Resampling: one numpy Generator seeded with the spec seed. It first draws B x A article indices
(A = 281 articles, with replacement); each replicate's weight of an article = how often it was drawn,
and the same weights apply to every language, tokenizer and variant (paired). It then draws B x N
sentence indices (N = 1012) for the sentence-iid diagnostic. Intervals are percentile (numpy linear).

Metrics (each with point estimate from the full corpus, cluster CI and iid CI):
  total        content tokens T[variant, lang, tok]
  parity       T[v, lang, tok] / T[v, eng, tok]                  (primary metric)
  per_<denom>  T / sum of bytes | graphemes | words
  delta_vs_P   T[v] - T[P] (absolute and relative to T[P]) and parity[v] - parity[P]
  tok_diff     parity[P, lang, tok_a] - parity[P, lang, tok_b]
  e041         token split of S2 -> P into pure decoding (S6 -> S3) and exposed whitespace
  ranking      language order by parity vs by tokens per word (point, and share of replicates agreeing)

Usage (from starter_kit/):
  submission/.venv/bin/python submission/partA/scripts/a3_bootstrap.py \
    --spec submission/partA/config/a3_spec.json --per-sentence /tmp/a3_bench/per_sentence.csv --out /tmp/a3_boot
"""

from __future__ import annotations

import argparse
import csv
import json
import logging
import sys
from itertools import combinations
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import preprocess as pp  # noqa: E402

LOG = logging.getLogger("a3_bootstrap")
DENOMS = ("bytes", "graphemes", "words")


def load_matrix(path: Path, variants: list[str], langs: list[str], toks: list[str]) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Return (X, articles, cols): X[n, cell] counts per sentence; cells = (variant, lang, measure)."""
    measures = list(DENOMS) + toks
    cols = [(v, l, m) for v in variants for l in langs for m in measures]
    index = {c: j for j, c in enumerate(cols)}
    with path.open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    n = len(rows) // (len(variants) * len(langs))
    if n * len(variants) * len(langs) != len(rows):
        raise ValueError(f"{len(rows)} rows is not variants x languages x sentences")
    X = np.zeros((n, len(cols)), dtype=np.int64)
    art = np.full(n, -1, dtype=np.int64)
    for r in rows:
        i = int(r["sentence_id"].split("-")[1]) - 1
        a = int(r["article"])
        if art[i] not in (-1, a):
            raise ValueError(f"{r['sentence_id']}: inconsistent article index")
        art[i] = a
        for m in measures:
            X[i, index[(r["variant"], r["lang"], m)]] = int(r[m])
    if (art < 0).any():
        raise ValueError("some sentences have no rows")
    return X, art, np.array(cols, dtype=object)


def article_sums(X: np.ndarray, art: np.ndarray) -> np.ndarray:
    """Sum the sentence rows of each article: shape (articles, cells)."""
    A = np.zeros((art.max() + 1, X.shape[1]), dtype=np.int64)
    np.add.at(A, art, X)
    return A


def draw_weights(rng: np.random.Generator, n_units: int, b: int) -> np.ndarray:
    """B x n_units matrix: how often each unit is drawn in each replicate (n_units draws with replacement)."""
    idx = rng.integers(0, n_units, size=(b, n_units))
    flat = (np.arange(b)[:, None] * n_units + idx).ravel()
    return np.bincount(flat, minlength=b * n_units).reshape(b, n_units).astype(np.float64)


def percentile_ci(samples: np.ndarray, level: float) -> tuple[np.ndarray, np.ndarray]:
    """Lower and upper percentile bounds over axis 0."""
    a = round((1 - level) / 2 * 100, 9)  # 0.95 -> 2.5 exactly (raw float arithmetic gives 2.5000000000000022)
    lo, hi = np.percentile(samples, [a, 100 - a], axis=0)
    return lo, hi


def compute_metrics(S: np.ndarray, cols: np.ndarray, variants: list[str], langs: list[str], toks: list[str],
                    ref: str, primary: str) -> dict[str, np.ndarray]:
    """All metrics for sums S (rows = replicates or a single full-corpus row): name -> 1-D array per row."""
    j = {tuple(c): k for k, c in enumerate(cols)}
    col = lambda v, l, m: S[:, j[(v, l, m)]]  # noqa: E731
    out: dict[str, np.ndarray] = {}
    for v in variants:
        for l in langs:
            for t in toks:
                out[f"total|{v}|{l}|{t}"] = col(v, l, t)
                out[f"parity|{v}|{l}|{t}"] = col(v, l, t) / col(v, ref, t)
                for d in DENOMS:
                    out[f"per_{d}|{v}|{l}|{t}"] = col(v, l, t) / col(v, l, d)
                if v != primary:
                    out[f"delta_abs|{v}|{l}|{t}"] = col(v, l, t) - col(primary, l, t)
                    out[f"delta_rel|{v}|{l}|{t}"] = (col(v, l, t) - col(primary, l, t)) / col(primary, l, t)
                    out[f"delta_parity|{v}|{l}|{t}"] = (col(v, l, t) / col(v, ref, t)
                                                        - col(primary, l, t) / col(primary, ref, t))
            for d in DENOMS:
                out[f"denom_{d}|{v}|{l}"] = col(v, l, d)
    for l in langs:
        for ta, tb in combinations(toks, 2):
            out[f"tok_diff|{primary}|{l}|{ta}-{tb}"] = (col(primary, l, ta) / col(primary, ref, ta)
                                                       - col(primary, l, tb) / col(primary, ref, tb))
        for t in toks:
            combined = col("P_primary", l, t) - col("S2_no_csv_decode", l, t)
            pure = col("S3_edges_kept", l, t) - col("S6_serialized_untrimmed", l, t)
            out[f"e041_combined|{l}|{t}"] = combined
            out[f"e041_pure_decode|{l}|{t}"] = pure
            out[f"e041_exposed_ws|{l}|{t}"] = combined - pure
    return out


def rankings(S: np.ndarray, cols: np.ndarray, langs: list[str], toks: list[str], primary: str) -> dict:
    """Language order by tokens per parallel sentence vs by tokens per word, for each tokenizer."""
    j = {tuple(c): k for k, c in enumerate(cols)}
    out = {}
    for t in toks:
        per_sent = np.stack([S[:, j[(primary, l, t)]] for l in langs], axis=1)
        per_word = np.stack([S[:, j[(primary, l, t)]] / S[:, j[(primary, l, "words")]] for l in langs], axis=1)
        rs, rw = np.argsort(-per_sent, axis=1, kind="stable"), np.argsort(-per_word, axis=1, kind="stable")
        out[t] = {"order_by_parallel_sentence": [langs[k] for k in rs[0]],
                  "order_by_whitespace_word": [langs[k] for k in rw[0]],
                  "same_order": bool((rs[0] == rw[0]).all())}
        out[t]["_agree"] = (rs == rw).all(axis=1)
    return out


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--spec", type=Path, required=True)
    p.add_argument("--per-sentence", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True, help="new directory")
    p.add_argument("--tokenizers", default="gpt2,o200k_base,xlm-roberta-base")
    p.add_argument("--replicates", type=int, default=None, help="default: the spec's value")
    args = p.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s", stream=sys.stderr)
    if args.out.exists():
        p.error(f"{args.out} exists; results directories are never overwritten")
    spec = pp.load_spec(args.spec)
    u = spec["uncertainty"]
    b, seed, level = args.replicates or u["replicates"], u["seed"], u["level"]
    variants, langs, toks = sorted(spec["variants"]), spec["languages"], args.tokenizers.split(",")
    ref, primary = spec["reference_language"], spec["primary_variant"]

    X, art, cols = load_matrix(args.per_sentence, variants, langs, toks)
    A = article_sums(X, art)
    LOG.info("%d sentences, %d articles, %d cells, B=%d, seed=%d", X.shape[0], A.shape[0], X.shape[1], b, seed)
    rng = np.random.default_rng(seed)
    Wc = draw_weights(rng, A.shape[0], b)   # cluster draws first
    Wi = draw_weights(rng, X.shape[0], b)   # then sentence-iid draws
    full = X.sum(axis=0, keepdims=True).astype(np.float64)
    Sc, Si = Wc @ A.astype(np.float64), Wi @ X.astype(np.float64)

    point = compute_metrics(full, cols, variants, langs, toks, ref, primary)
    mc = compute_metrics(Sc, cols, variants, langs, toks, ref, primary)
    mi = compute_metrics(Si, cols, variants, langs, toks, ref, primary)
    metrics = {}
    for name in point:
        clo, chi = percentile_ci(mc[name], level)
        ilo, ihi = percentile_ci(mi[name], level)
        wc, wi = float(chi - clo), float(ihi - ilo)
        metrics[name] = {"point": float(point[name][0]), "ci_cluster": [float(clo), float(chi)],
                         "ci_iid": [float(ilo), float(ihi)],
                         "width_ratio_cluster_over_iid": (wc / wi) if wi > 0 else None}
    rk_point = rankings(full, cols, langs, toks, primary)
    rk_boot = rankings(Sc, cols, langs, toks, primary)
    rank = {t: {k: v for k, v in rk_point[t].items() if k != "_agree"} |
            {"share_of_cluster_replicates_with_same_order": float(rk_boot[t]["_agree"].mean())} for t in toks}

    result = {"design": "A3_DESIGN.md sections 6-7, frozen at commit 6fc74c8",
              "estimator": spec["estimator"], "replicates": b, "seed": seed, "level": level,
              "rng": "numpy.random.default_rng(seed); cluster draws (B x articles) then iid draws (B x sentences)",
              "percentile_method": "numpy.percentile linear", "numpy": np.__version__,
              "sentences": int(X.shape[0]), "articles": int(A.shape[0]),
              "variants": variants, "languages": langs, "tokenizers": toks, "reference": ref, "primary": primary,
              "rankings": rank, "metrics": metrics}
    args.out.mkdir(parents=True)
    (args.out / "bootstrap.json").write_bytes((json.dumps(result, indent=1) + "\n").encode("utf-8"))

    print(f"{primary}: parity vs {ref} [95% article-bootstrap CI], B={b}, seed={seed}")
    for l in langs:
        cells = []
        for t in toks:
            m = metrics[f"parity|{primary}|{l}|{t}"]
            cells.append(f"{t}={m['point']:.3f} [{m['ci_cluster'][0]:.3f},{m['ci_cluster'][1]:.3f}]")
        print(f"{l:10s} " + "  ".join(cells))
    for t in toks:
        print(f"ranking {t}: same order by sentence and by word: {rank[t]['same_order']} "
              f"(cluster replicates agreeing: {rank[t]['share_of_cluster_replicates_with_same_order']:.3f})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
