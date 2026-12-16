#!/usr/bin/env python3
"""Independent route for A3-EXP-004 (protocol section 4.1): re-derive the benchmark by other code paths.

What differs from a3_benchmark.py / a3_bootstrap.py:
- text: variants that include NFC start from the A1 nfc/ files (a second data path) instead of raw/ + NFC;
  CSV decoding, trimming, space collapsing and ZWSP removal are re-implemented here with regexes, not
  imported from preprocess.py; every rebuilt variant must hash to the audit's variant_sha256;
- tokens: tiktoken encode_ordinary_batch (batch API) and XLM-R through the raw `tokenizers` library
  (Tokenizer.from_file on the pinned tokenizer.json, encode_batch without specials), not transformers;
- denominators: bytes from the joined file length, words from regex \\S+ (graphemes reuse `regex` \\X:
  no second grapheme implementation is installed, so graphemes are not independently checked);
- bootstrap: replicate sums by gathering the drawn articles (A[idx].sum) instead of weights @ A, and
  percentiles by a hand-written linear interpolation instead of numpy.percentile. Same seed and the same
  draw order, so the intervals must agree to rounding. A second seed shows the Monte Carlo error.

Usage (from starter_kit/):
  TIKTOKEN_CACHE_DIR=submission/.cache/tiktoken HF_HUB_OFFLINE=1 submission/.venv/bin/python \
    submission/partA/scripts/a3_crosscheck.py --spec submission/partA/config/a3_spec.json \
    --corpus submission/partA/data/flores200 --audit submission/partA/results/A3-EXP-003/audit/audit.json \
    --bench submission/partA/results/A3-EXP-004a/bench --boot submission/partA/results/A3-EXP-004b/boot/bootstrap.json \
    --out /tmp/a3_cross
"""

from __future__ import annotations

import argparse
import hashlib
import json
import logging
import math
import re
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
import regex

LOG = logging.getLogger("a3_crosscheck")
QUOTED = re.compile(r'"((?:[^"]|"")*)"', re.S)
GRAPHEME = regex.compile(r"\X")


def dec_csv(s: str) -> str:
    """Undo at most two RFC-4180 layers: whole line quoted, inner quotes doubled, at least one pair."""
    for _ in range(2):
        m = QUOTED.fullmatch(s)
        if not (m and '""' in m.group(1)):
            break
        s = m.group(1).replace('""', '"')
    return s


OPS = {"csv_decode": dec_csv,
       "trim_edges": lambda s: re.sub(r"^ +| +$", "", s),
       "collapse_spaces": lambda s: re.sub(r" +", " ", s),
       "remove_zwsp": lambda s: "".join(c for c in s if c != "\u200b")}


def read_lines(path: Path) -> list[str]:
    """LF-separated UTF-8 lines without the final newline."""
    return path.read_bytes().decode("utf-8").split("\n")[:-1]


def rebuild(corpus: Path, lang: str, ops: list[str]) -> list[str]:
    """Variant text from nfc/ when the variant includes nfc (else raw/), applying the other ops in spec order."""
    src = "nfc" if "nfc" in ops else "raw"
    lines = read_lines(corpus / src / f"{lang}.devtest")
    for op in ops:
        if op != "nfc":
            lines = [OPS[op](s) for s in lines]
    return lines


def sha(lines: list[str]) -> str:
    """SHA-256 of the lines as an LF-terminated UTF-8 file."""
    return hashlib.sha256(("\n".join(lines) + "\n").encode("utf-8")).hexdigest()


def pct(sorted_vals: list[float], q: float) -> float:
    """Linear-interpolation percentile (q in [0, 100]) of an already sorted list."""
    pos = (len(sorted_vals) - 1) * q / 100
    lo, hi = math.floor(pos), math.ceil(pos)
    return sorted_vals[lo] + (sorted_vals[hi] - sorted_vals[lo]) * (pos - lo)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for a in ("--spec", "--corpus", "--audit", "--bench", "--boot", "--out"):
        p.add_argument(a, type=Path, required=True)
    args = p.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s", stream=sys.stderr)
    if args.out.exists():
        p.error(f"{args.out} exists; results directories are never overwritten")
    spec = json.loads(args.spec.read_text(encoding="utf-8"))
    audit = json.loads(args.audit.read_text(encoding="utf-8"))
    bench = json.loads((args.bench / "benchmark.json").read_text(encoding="utf-8"))
    boot = json.loads(args.boot.read_text(encoding="utf-8"))
    langs, ref, prim = spec["languages"], spec["reference_language"], spec["primary_variant"]

    import tiktoken
    from huggingface_hub import hf_hub_download
    from tokenizers import Tokenizer
    x = spec["tokenizers"]["xlm-roberta-base"]
    xtok = Tokenizer.from_file(hf_hub_download(x["id"], "tokenizer.json", revision=x["revision"], local_files_only=True))
    encs = {n: tiktoken.get_encoding(n) for n in ("gpt2", "o200k_base")}

    def counts(lines: list[str]) -> dict[str, list[int]]:
        out = {n: [len(ids) for ids in e.encode_ordinary_batch(lines)] for n, e in encs.items()}
        out["xlm-roberta-base"] = [len(e.ids) for e in xtok.encode_batch(lines, add_special_tokens=False)]
        return out

    hash_ok, total_diffs, per_sentence = {}, [], {}
    for vname, v in sorted(spec["variants"].items()):
        for lang in langs:
            lines = rebuild(args.corpus, lang, v["ops"])
            hash_ok[f"{vname}/{lang}"] = sha(lines) == audit["variant_sha256"][vname][lang]
            c = counts(lines)
            mine = {t: sum(c[t]) for t in c}
            mine["bytes"] = len("\n".join(lines).encode("utf-8")) - (len(lines) - 1)
            mine["words"] = sum(len(re.findall(r"\S+", s)) for s in lines)
            for k, val in mine.items():
                theirs = bench["totals"][vname][lang][k]
                if val != theirs:
                    total_diffs.append({"cell": f"{vname}/{lang}/{k}", "crosscheck": val, "benchmark": theirs})
            if vname == prim:
                per_sentence[lang] = c

    # bootstrap re-derivation for the primary variant: totals and parity, all languages x tokenizers
    meta = read_lines(args.corpus / "raw" / "metadata_devtest.tsv")[1:]
    order: dict[str, int] = {}
    art = [order.setdefault(r.split("\t")[0], len(order)) for r in meta]
    n_art, toks = len(order), list(encs) + ["xlm-roberta-base"]
    cells = [(l, t) for l in langs for t in toks]
    A = np.zeros((n_art, len(cells)))
    for j, (l, t) in enumerate(cells):
        sums = defaultdict(int)
        for i, k in enumerate(per_sentence[l][t]):
            sums[art[i]] += k
        A[:, j] = [sums[a] for a in range(n_art)]
    u = spec["uncertainty"]

    def boot_ci(seed: int) -> dict[str, list[float]]:
        rng = np.random.default_rng(seed)
        idx = rng.integers(0, n_art, size=(u["replicates"], n_art))  # same first draw as a3_bootstrap.py
        S = np.stack([A[row].sum(axis=0) for row in idx])
        res = {}
        for j, (l, t) in enumerate(cells):
            jr = cells.index((ref, t))
            for name, vals in (("total", S[:, j]), ("parity", S[:, j] / S[:, jr])):
                sv = sorted(vals.tolist())
                res[f"{name}|{prim}|{l}|{t}"] = [pct(sv, 2.5), pct(sv, 97.5)]
        return res

    same_seed = boot_ci(u["seed"])
    other_seed = boot_ci(u["seed"] + 1)
    ci_diff = max(abs(a - b) for k, ci in same_seed.items() for a, b in zip(ci, boot["metrics"][k]["ci_cluster"]))
    mc = {k: max(abs(a - b) / max(abs(boot["metrics"][k]["point"]), 1e-12) for a, b in zip(ci, other_seed[k]))
          for k, ci in same_seed.items() if k.startswith("parity") and not f"|{ref}|" in k}
    point_diff = max(abs(sum(per_sentence[l][t]) / sum(per_sentence[ref][t]) - boot["metrics"][f"parity|{prim}|{l}|{t}"]["point"])
                     for l, t in cells)
    result = {
        "variant_text_hashes_match_audit": all(hash_ok.values()), "n_variant_cells": len(hash_ok),
        "hash_mismatches": [k for k, ok in hash_ok.items() if not ok],
        "totals_cells_compared": len(hash_ok) * 5, "totals_differences": total_diffs,
        "graphemes": "not independently checked (only the regex \\X implementation is installed)",
        "primary_parity_point_max_abs_diff": point_diff,
        "bootstrap_same_seed_ci_max_abs_diff": ci_diff,
        "bootstrap_other_seed": {"seed": u["seed"] + 1,
                                 "max_relative_endpoint_shift_parity": max(mc.values()),
                                 "cell": max(mc, key=mc.get)},
    }
    args.out.mkdir(parents=True)
    (args.out / "crosscheck.json").write_bytes((json.dumps(result, indent=2) + "\n").encode("utf-8"))
    print(json.dumps(result, indent=2))
    ok = result["variant_text_hashes_match_audit"] and not total_diffs and point_diff < 1e-12 and ci_diff < 1e-9
    print("CROSSCHECK", "PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
