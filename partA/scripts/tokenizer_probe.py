"""A3-EXP-002: how each cached tokenizer reacts to each preprocessing operation (mechanism probe, not the benchmark).

Two inputs only:
  1. hand-made probe pairs (one per operation, plus ZWNJ as a control that the pipeline never removes);
  2. the first two sentences each operation changes per language (the audit's examples), before/after.
For each tokenizer it records content-token counts (no special tokens) and, for XLM-R, the text after
the tokenizer's own normalizer, so native normalization is visible. Corpus-level totals are left to the
approved benchmark. IndicBERT is gated and is reported as not run.

Usage (from starter_kit/), offline:
  TIKTOKEN_CACHE_DIR=submission/.cache/tiktoken HF_HUB_OFFLINE=1 \
  python submission/partA/scripts/tokenizer_probe.py --spec submission/partA/config/a3_spec.json \
      --corpus submission/partA/data/flores200 --out <new-dir>
"""

from __future__ import annotations

import argparse
import json
import logging
import sys
from pathlib import Path
from typing import Callable

sys.path.insert(0, str(Path(__file__).resolve().parent))
import preprocess as pp  # noqa: E402

LOG = logging.getLogger("tokenizer_probe")

PROBES: list[dict] = [  # before = text without the operation, after = with it
    {"op": "csv_decode", "lang": "tel", "before": '"""""""యూనిట్,"""" అని ఆయన అన్నారు."""', "after": '"యూనిట్," అని ఆయన అన్నారు.'},
    {"op": "nfc", "lang": "hin", "before": "दरवा\u095b\u0947", "after": "दरवा\u091c\u093c\u0947"},
    {"op": "nfc", "lang": "ben", "before": "ডা\u09dfাবেটিস", "after": "ডা\u09af\u09bcাবেটিস"},
    {"op": "trim_edges", "lang": "mar", "before": "संबध नाही. ", "after": "संबध नाही."},
    {"op": "trim_edges", "lang": "tel", "before": " సినిమా నుండి", "after": "సినిమా నుండి"},
    {"op": "collapse_spaces", "lang": "kan", "before": "ಆದರೆ ಈಗ  ಡಯಾಬೆಟಿಕ್", "after": "ಆದರೆ ಈಗ ಡಯಾಬೆಟಿಕ್"},
    {"op": "remove_zwsp", "lang": "tel", "before": "యూనిట్\u200bకు", "after": "యూనిట్కు"},
    {"op": "remove_zwsp", "lang": "tam", "before": "பயணத்தின்போது, \u200b\u200bஇவாசாகி", "after": "பயணத்தின்போது, இவாசாகி"},
    {"op": "control_zwnj_never_removed", "lang": "kan", "before": "ಗುಡ್\u200cಬೈ", "after": "ಗುಡ್ಬೈ"},
]


def load_tokenizers(spec: dict) -> dict[str, dict]:
    """Content-token counters (and an optional native-normalizer view) for every tokenizer that loads offline."""
    import tiktoken
    from transformers import AutoTokenizer

    out: dict[str, dict] = {}
    for name in ("gpt2", "o200k_base"):
        enc = tiktoken.get_encoding(name)
        out[name] = {"count": lambda s, e=enc: len(e.encode_ordinary(s)),
                     "pieces": lambda s, e=enc: [e.decode_single_token_bytes(t).decode("utf-8", "replace")
                                                 for t in e.encode_ordinary(s)],
                     "lossless": lambda s, e=enc: e.decode(e.encode_ordinary(s)) == s,
                     "normalized": None}
    x = spec["tokenizers"]["xlm-roberta-base"]
    tok = AutoTokenizer.from_pretrained(x["id"], revision=x["revision"], local_files_only=True)
    norm = tok.backend_tokenizer.normalizer
    out["xlm-roberta-base"] = {"count": lambda s, t=tok: len(t(s, add_special_tokens=False)["input_ids"]),
                               "pieces": lambda s, t=tok: t.tokenize(s),
                               "lossless": None,
                               "normalized": (lambda s, n=norm: n.normalize_str(s)) if norm else None}
    return out


def measure(toks: dict[str, dict], before: str, after: str) -> dict:
    """Token counts before/after per tokenizer, with pieces and the native-normalizer output."""
    row = {}
    for name, t in toks.items():
        r = {"before": t["count"](before), "after": t["count"](after)}
        r["delta"] = r["after"] - r["before"]
        r["pieces_before"], r["pieces_after"] = t["pieces"](before), t["pieces"](after)
        if t["lossless"]:
            r["round_trip_exact"] = t["lossless"](before) and t["lossless"](after)
        if t["normalized"]:
            nb, na = t["normalized"](before), t["normalized"](after)
            r["native_normalizer_changes_before"] = nb != before
            r["native_normalizer_changes_after"] = na != after
            r["native_normalizer_makes_pair_identical"] = nb == na
        row[name] = r
    return row


def corpus_examples(spec: dict, corpus: Path, n: int = 2) -> list[dict]:
    """The first n sentences each operation changes per language, as (before, after) at its design position."""
    from preprocess_audit import MARGINAL  # same comparison as the audit

    raw = {lang: pp.read_sentences(corpus / "raw" / f"{lang}.devtest") for lang in spec["languages"]}
    out = []
    for op, (va, vb) in MARGINAL.items():
        for lang in spec["languages"]:
            a = pp.apply_variant(raw[lang], spec["variants"][va]["ops"])
            b = pp.apply_variant(raw[lang], spec["variants"][vb]["ops"])
            idx = [i for i in range(len(a)) if a[i] != b[i]][:n]
            out += [{"op": op, "lang": lang, "id": f"devtest-{i + 1:04d}", "before": a[i], "after": b[i]} for i in idx]
    return out


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--spec", type=Path, required=True)
    p.add_argument("--corpus", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    args = p.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s", stream=sys.stderr)
    if args.out.exists():
        p.error(f"{args.out} exists; results directories are never overwritten")
    spec = pp.load_spec(args.spec)
    toks = load_tokenizers(spec)
    report = {
        "tokenizers_run": sorted(toks),
        "tokenizers_not_run": {"indic-bert": spec["tokenizers"]["indic-bert"]["status"]},
        "probes": [dict(pr, result=measure(toks, pr["before"], pr["after"])) for pr in PROBES],
        "corpus_examples": [dict(ex, result=measure(toks, ex["before"], ex["after"]))
                            for ex in corpus_examples(spec, args.corpus)],
    }
    args.out.mkdir(parents=True)
    (args.out / "probe.json").write_bytes((json.dumps(report, indent=2, ensure_ascii=False) + "\n").encode("utf-8"))
    names = report["tokenizers_run"]
    fmt: Callable[[dict], str] = lambda r: " ".join(  # noqa: E731
        f"{n}:{r[n]['before']}->{r[n]['after']}({r[n]['delta']:+d})" for n in names)
    print("== probes (before -> after = without -> with the operation)")
    for pr in report["probes"]:
        x = pr["result"]["xlm-roberta-base"]
        print(f"{pr['op']:27s} {pr['lang']} {fmt(pr['result'])}  xlmr_native_makes_identical={x.get('native_normalizer_makes_pair_identical')}")
    print("== corpus examples: content-token delta per tokenizer")
    for ex in report["corpus_examples"]:
        print(f"{ex['op']:16s} {ex['lang'][:3]} {ex['id']} {fmt(ex['result'])}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
