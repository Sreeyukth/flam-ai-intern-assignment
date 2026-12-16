#!/usr/bin/env python3
"""Independent route for A3-EXP-005 (IndicBERT extension), protocol section 4.1.

Shares no counting code with a3_indicbert.py / a3_benchmark.py / a3_bootstrap.py:
- text: rebuilt by the frozen independent route's own functions (a3_crosscheck.rebuild: nfc/ files as a
  second data path, regex re-implementations of the other operations); every variant must hash to the
  audit's variant_sha256;
- tokens: the raw `sentencepiece` library on the pinned spiece.model, not transformers/tokenizers. The
  Hugging Face normalizer steps that sit in front of the model are re-implemented by hand from their
  documented behaviour: "``" and "''" -> '"', then str.lower(); for the library-default comparison also
  NFKD and removal of every combining mark (categories Mn, Mc, Me). SentencePiece then applies the model's
  own nmt_nfkc map, whitespace collapsing and the dummy prefix;
- marks: Mn/Mc counts after sp.decode, independently of the HF decode;
- ZWNJ/ZWJ: what sp.normalize (the model's own map) turns each one into;
- bootstrap: replicate sums by gathering the drawn articles and a hand-written percentile, same seed and
  draw order as a3_bootstrap.py, so the intervals must agree to rounding; a second seed shows Monte Carlo error.

Usage (from starter_kit/):
  HF_HUB_OFFLINE=1 submission/.venv/bin/python submission/partA/scripts/a3_indicbert_crosscheck.py \
    --spec submission/partA/config/a3_spec.json --corpus submission/partA/data/flores200 \
    --audit submission/partA/results/A3-EXP-003/audit/audit.json \
    --bench submission/partA/results/A3-EXP-005a-r2/bench \
    --boot submission/partA/results/A3-EXP-005b/boot/bootstrap.json --out /tmp/a3_indic_cross
"""

from __future__ import annotations

import argparse
import json
import logging
import sys
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from a3_crosscheck import pct, read_lines, rebuild, sha  # noqa: E402  (the independent route's helpers)

LOG = logging.getLogger("a3_indicbert_crosscheck")
NAME = "indic-bert"
MARKS = ("Mn", "Mc", "Me")


def hf_front(s: str) -> str:
    """Hand re-implementation of the HF steps before the model map: quote replacement, then lowercase."""
    return s.replace("``", '"').replace("''", '"').lower()


def strip_marks(s: str) -> str:
    """Library-default accent stripping as documented: NFKD, then drop every combining mark."""
    return "".join(c for c in unicodedata.normalize("NFKD", s) if unicodedata.category(c) not in MARKS)


def mark_counts(s: str) -> Counter:
    """Mn and Mc counts of a string."""
    return Counter(c for c in map(unicodedata.category, s) if c in ("Mn", "Mc"))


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
    bench = json.loads((args.bench / "benchmark_indicbert.json").read_text(encoding="utf-8"))
    boot = json.loads(args.boot.read_text(encoding="utf-8"))
    langs, ref, prim = spec["languages"], spec["reference_language"], spec["primary_variant"]

    import sentencepiece as spm
    from huggingface_hub import hf_hub_download
    x = spec["tokenizers"][NAME]
    sp = spm.SentencePieceProcessor(model_file=hf_hub_download(x["id"], "spiece.model", revision=x["revision"],
                                                               local_files_only=True))

    hash_ok, total_diffs, per_sentence = {}, [], {}
    for vname, v in sorted(spec["variants"].items()):
        for lang in langs:
            lines = rebuild(args.corpus, lang, v["ops"])
            hash_ok[f"{vname}/{lang}"] = sha(lines) == audit["variant_sha256"][vname][lang]
            c = [len(ids) for ids in sp.encode([hf_front(s) for s in lines])]
            if sum(c) != bench["totals"][vname][lang][NAME]:
                total_diffs.append({"cell": f"{vname}/{lang}", "crosscheck": sum(c),
                                    "benchmark": bench["totals"][vname][lang][NAME]})
            if vname == prim:
                per_sentence[lang] = c

    settings, zw = {}, {}
    for lang in langs:
        lines = rebuild(args.corpus, lang, spec["variants"][prim]["ops"])
        m_in, m_keep, m_def = Counter(), Counter(), Counter()
        default_tokens = 0
        for s in lines:
            m_in.update(mark_counts(s))
            m_keep.update(mark_counts(sp.decode(sp.encode(hf_front(s)))))
            ids = sp.encode(hf_front(strip_marks(s)))
            default_tokens += len(ids)
            m_def.update(mark_counts(sp.decode(ids)))
        theirs = bench["settings_comparison_primary"][lang]
        settings[lang] = {
            "marks_in": dict(m_in), "marks_keep_decode": dict(m_keep), "marks_default_decode": dict(m_def),
            "default_tokens": default_tokens,
            "default_tokens_benchmark": theirs["library_default"]["content_tokens"],
            "marks_keep_match_benchmark": dict(m_keep) == {k: v for k, v in theirs["keep_accents_true"]["marks_after_decode"].items() if v},
            "marks_in_match_benchmark": dict(m_in) == {k: v for k, v in theirs["marks_in_text"].items() if v},
        }
        out = {}
        for cp, ch in (("U+200C", "‌"), ("U+200D", "‍")):
            outcome: Counter = Counter()
            for s in lines:
                if ch in s:
                    # the model's own map on the character alone: what one occurrence becomes
                    outcome["kept" if ch in sp.normalize(f"a{ch}b") else
                            ("to_space" if sp.normalize(f"a{ch}b") == "▁a▁b" else "other")] += s.count(ch)
            out[cp] = dict(outcome)
        zw[lang] = out

    # bootstrap re-derivation for indic-bert, primary variant: totals and parity
    meta = read_lines(args.corpus / "raw" / "metadata_devtest.tsv")[1:]
    order: dict[str, int] = {}
    art = [order.setdefault(r.split("\t")[0], len(order)) for r in meta]
    n_art = len(order)
    A = np.zeros((n_art, len(langs)))
    for j, lang in enumerate(langs):
        sums = defaultdict(int)
        for i, k in enumerate(per_sentence[lang]):
            sums[art[i]] += k
        A[:, j] = [sums[a] for a in range(n_art)]
    u = spec["uncertainty"]
    jr = langs.index(ref)

    def boot_ci(seed: int) -> dict[str, list[float]]:
        rng = np.random.default_rng(seed)
        idx = rng.integers(0, n_art, size=(u["replicates"], n_art))  # same first draw as a3_bootstrap.py
        S = np.stack([A[row].sum(axis=0) for row in idx])
        res = {}
        for j, lang in enumerate(langs):
            for name, vals in (("total", S[:, j]), ("parity", S[:, j] / S[:, jr])):
                sv = sorted(vals.tolist())
                res[f"{name}|{prim}|{lang}|{NAME}"] = [pct(sv, 2.5), pct(sv, 97.5)]
        return res

    same, other = boot_ci(u["seed"]), boot_ci(u["seed"] + 1)
    ci_diff = max(abs(a - b) for k, ci in same.items() for a, b in zip(ci, boot["metrics"][k]["ci_cluster"]))
    point_diff = max(abs(sum(per_sentence[l]) / sum(per_sentence[ref]) - boot["metrics"][f"parity|{prim}|{l}|{NAME}"]["point"])
                     for l in langs)
    mc = {k: max(abs(a - b) / boot["metrics"][k]["point"] for a, b in zip(ci, other[k]))
          for k, ci in same.items() if k.startswith("parity") and f"|{ref}|" not in k}
    result = {
        "variant_text_hashes_match_audit": all(hash_ok.values()), "n_variant_cells": len(hash_ok),
        "hash_mismatches": [k for k, ok in hash_ok.items() if not ok],
        "token_totals_cells_compared": len(hash_ok), "token_totals_differences": total_diffs,
        "settings_primary": settings, "zw_model_map_primary": zw,
        "primary_parity_point_max_abs_diff": point_diff,
        "bootstrap_same_seed_ci_max_abs_diff": ci_diff,
        "bootstrap_other_seed": {"seed": u["seed"] + 1, "max_relative_endpoint_shift_parity": max(mc.values()),
                                 "cell": max(mc, key=mc.get)},
    }
    args.out.mkdir(parents=True)
    (args.out / "crosscheck.json").write_bytes((json.dumps(result, indent=2) + "\n").encode("utf-8"))
    print(json.dumps({k: v for k, v in result.items() if k not in ("settings_primary", "zw_model_map_primary")}, indent=2))
    for lang in langs:
        s = settings[lang]
        print(f"{lang}: default tokens {s['default_tokens']} (benchmark {s['default_tokens_benchmark']}); "
              f"marks in {s['marks_in']} keep-decode {s['marks_keep_decode']} default-decode {s['marks_default_decode']}; "
              f"ZW {zw[lang]}")
    ok = (result["variant_text_hashes_match_audit"] and not total_diffs and point_diff < 1e-12 and ci_diff < 1e-9
          and all(s["marks_keep_match_benchmark"] and s["marks_in_match_benchmark"] for s in settings.values()))
    print("CROSSCHECK", "PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
