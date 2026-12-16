#!/usr/bin/env python3
"""Compute every A3-derived number quoted in partA/memo.md from the committed result files.

Reads A3-EXP-004a/bench/benchmark.json and A3-EXP-004b/boot/bootstrap.json (no tokenizer needed) and
prints the memo's strings: the parity table cells, the per-word distortions, the preprocessing maximum,
the context-capacity example, the cross-tokenizer range, the vocabulary sizes and the ZWNJ share. tests/test_a4_memo.py checks that each
string appears verbatim in the memo.

Usage (from starter_kit/):
  submission/.venv/bin/python submission/partA/scripts/a4_memo_numbers.py \
    --results submission/partA/results
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

LANGS = {"hin_Deva": "Hindi", "mar_Deva": "Marathi", "ben_Beng": "Bengali", "kan_Knda": "Kannada",
         "tam_Taml": "Tamil", "tel_Telu": "Telugu"}  # the six languages the memo covers (Malayalam in a note)
TOKS = ("gpt2", "o200k_base", "xlm-roberta-base")
P = "P_primary"
# Change in XLM-R totals when ZWNJ/ZWJ are removed first (E-045, VER-006; no results file stores it).
# Recomputed live and pinned by tests/test_a3_benchmark.py::test_E044_E045_verifier_corrections_live.
ZW_REMOVAL_XLMR = {"kan_Knda": -78, "tel_Telu": -17, "mal_Mlym": -158}


def cell(m: dict, digits: int) -> str:
    """'point (lo–hi)' for one bootstrap metric, rounded to `digits` decimals."""
    lo, hi = m["ci_cluster"]
    return f"{m['point']:.{digits}f} ({lo:.{digits}f}–{hi:.{digits}f})"


def memo_numbers(results: Path) -> dict[str, str]:
    """Every A3-derived string the memo quotes, keyed by a short name."""
    boot = json.loads((results / "A3-EXP-004b" / "boot" / "bootstrap.json").read_text(encoding="utf-8"))["metrics"]
    tot = json.loads((results / "A3-EXP-004a" / "bench" / "benchmark.json").read_text(encoding="utf-8"))["totals"][P]
    out: dict[str, str] = {}
    for lang, name in LANGS.items():                         # the memo table drops gpt2 (quoted in prose)
        out[f"row_{name}"] = " | ".join([name] + [cell(boot[f"parity|{P}|{lang}|{t}"], 3) for t in TOKS[1:]])
    out["mal"] = " / ".join(f"{boot[f'parity|{P}|mal_Mlym|{t}']['point']:.{2 if t == 'gpt2' else 3}f}" for t in TOKS)
    out["eng_tokens"] = " / ".join(f"{tot['eng_Latn'][t]:,}" for t in TOKS)
    for lang, name in LANGS.items():
        e = tot["eng_Latn"]
        out[f"word_{name}"] = f"{(e['words'] / tot[lang]['words'] - 1) * 100:+.1f}%"
    rel = [abs(v["point"]) for k, v in boot.items() if k.startswith("delta_rel|")]
    out["preproc_max"] = f"{max(rel) * 100:.2f}%"
    tam_o = boot[f"parity|{P}|tam_Taml|o200k_base"]["point"]
    out["tamil_capacity"] = f"1/{tam_o:.3f} = {1 / tam_o:.2f}"
    six = [boot[f"parity|{P}|{lang}|{t}"]["point"] for lang in LANGS for t in TOKS]
    out["range"] = f"{min(six):.2f}× to {max(six):.2f}×"
    bpb = [tot[lang]["gpt2"] / tot[lang]["bytes"] for lang in ("kan_Knda", "tam_Taml", "tel_Telu", "mal_Mlym")]
    out["gpt2_tok_per_byte"] = f"{min(bpb):.2f}–{max(bpb):.2f}"
    hin = {t: boot[f"parity|{P}|hin_Deva|{t}"]["point"] for t in TOKS}
    out["hindi_span"] = f"{hin['xlm-roberta-base']:.2f}× or {hin['gpt2']:.2f}×"
    out["gpt2_summary"] = (f"Hindi at {hin['gpt2']:.2f} (REPORT_v0: 5.89) and Tamil at "
                           f"{boot[f'parity|{P}|tam_Taml|gpt2']['point']:.2f}")
    toks = json.loads((results / "A3-EXP-004a" / "bench" / "benchmark.json").read_text(encoding="utf-8"))["tokenizers"]
    out["vocab_sizes"] = " / ".join(f"{toks[t].get('n_vocab', toks[t].get('vocab_size')):,}" for t in TOKS)
    share = [abs(d) / tot[lang]["xlm-roberta-base"] for lang, d in ZW_REMOVAL_XLMR.items()]
    out["zwnj_max_share"] = f"{max(share) * 100:.2f}%"
    return out


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--results", type=Path, required=True)
    args = p.parse_args(argv)
    for k, v in memo_numbers(args.results).items():
        print(f"{k:20s} {v}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
