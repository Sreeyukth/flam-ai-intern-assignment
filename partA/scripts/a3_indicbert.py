#!/usr/bin/env python3
"""A3 extension (experimental): IndicBERT as a fourth tokenizer on the frozen A3 benchmark.

a3_benchmark.py, preprocess.py and a3_spec.json are used unchanged: the variant text is rebuilt and
hash-checked by a3_benchmark.build_variants, counted by a3_benchmark.count_all (one sentence per call,
content tokens = special tokens disabled), and summed by a3_benchmark.totals. This script adds only:
- an IndicBERT loader with the settings pre-registered in a3_spec.json (keep_accents=true, default
  lowercasing), pinned to the spec revision, offline, with file hashes;
- a length check against config.json max_position_embeddings (the repository sets no
  model_max_length, so the frozen check would otherwise be vacuous);
- a settings comparison on the primary variant: content tokens and combining marks (Unicode Mn and Mc:
  vowel signs, virama, anusvara, nukta) under keep_accents=True and under the library defaults;
- ZWNJ (U+200C) and ZWJ (U+200D): occurrences, what the tokenizer's normalizer does with each, and the
  token change when they are removed before tokenizing;
- round trip on the primary variant: decode(ids) == text exactly, or == the tokenizer's own normalized
  text with whitespace collapsed, or neither. Token counts are not evidence that text is preserved;
- a merged per_sentence.csv: the base benchmark's rows plus an "indic-bert" column, after checking that
  every key and denominator matches row for row, so a3_bootstrap.py can run unchanged on four tokenizers.

Usage (from starter_kit/):
  HF_HUB_OFFLINE=1 submission/.venv/bin/python submission/partA/scripts/a3_indicbert.py \
    --spec submission/partA/config/a3_spec.json --corpus submission/partA/data/flores200 \
    --audit submission/partA/results/A3-EXP-003/audit/audit.json \
    --base-per-sentence submission/partA/results/A3-EXP-004a/bench/per_sentence.csv --out /tmp/a3_indic
"""

from __future__ import annotations

import argparse
import csv
import difflib
import importlib.metadata
import json
import logging
import sys
import unicodedata
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import a3_benchmark as ab  # noqa: E402
import preprocess as pp  # noqa: E402

LOG = logging.getLogger("a3_indicbert")
NAME = "indic-bert"
ZW = {"U+200C": "‌", "U+200D": "‍"}  # ZWNJ, ZWJ


def combining_marks(s: str) -> dict[str, int]:
    """Count of nonspacing (Mn) and spacing (Mc) combining marks in a string."""
    c = Counter(unicodedata.category(ch) for ch in s)
    return {"Mn": c["Mn"], "Mc": c["Mc"]}


def summarize_normalizer(desc: str) -> str:
    """Normalizer repr with the embedded precompiled_charsmap blob replaced by its SHA-256."""
    import hashlib
    import re
    return re.sub(r'precompiled_charsmap="([^"]*)"',
                  lambda m: f'precompiled_charsmap=<sha256 {hashlib.sha256(m.group(1).encode()).hexdigest()}>', desc)


def load_indicbert(spec: dict, keep_accents: bool) -> dict:
    """Tokenizer entry in a3_benchmark's format (content, with_specials, normalize, max_len, identity)."""
    from huggingface_hub import hf_hub_download
    from transformers import AutoTokenizer
    x = spec["tokenizers"][NAME]
    tok = AutoTokenizer.from_pretrained(x["id"], revision=x["revision"], keep_accents=keep_accents,
                                        local_files_only=True)
    files = {fn: ab.sha256_file(Path(hf_hub_download(x["id"], fn, revision=x["revision"], local_files_only=True)))
             for fn in ("config.json", "spiece.model")}
    cfg_path = Path(hf_hub_download(x["id"], "config.json", revision=x["revision"], local_files_only=True))
    max_pos = json.loads(cfg_path.read_text(encoding="utf-8"))["max_position_embeddings"]
    norm = tok.backend_tokenizer.normalizer
    norm_desc = summarize_normalizer(repr(norm))
    return {
        "content": lambda s, t=tok: t(s, add_special_tokens=False, truncation=False)["input_ids"],
        "with_specials": lambda s, t=tok: t(s, add_special_tokens=True, truncation=False)["input_ids"],
        "roundtrip": None,
        "normalize": lambda s, n=norm: n.normalize_str(s),
        "decode": lambda ids, t=tok: t.decode(ids),
        "max_len": max_pos,
        "identity": {"library": f"transformers {importlib.metadata.version('transformers')} / "
                                f"tokenizers {importlib.metadata.version('tokenizers')} / "
                                f"sentencepiece {importlib.metadata.version('sentencepiece')}",
                     "id": x["id"], "revision": x["revision"], "class": type(tok).__name__,
                     "is_fast": tok.is_fast, "vocab_size": tok.vocab_size,
                     "keep_accents": keep_accents, "do_lower_case": getattr(tok, "do_lower_case", None),
                     "model_max_length_reported": tok.model_max_length,
                     "length_check_against": f"config.json max_position_embeddings = {max_pos}",
                     "special_tokens": {"cls": tok.cls_token, "sep": tok.sep_token, "unk": tok.unk_token},
                     "unk_id": tok.unk_token_id, "normalizer": norm_desc, "file_sha256": files,
                     "content_call": "tok(text, add_special_tokens=False, truncation=False)"},
    }


def zw_effects(sents: list[str], t: dict) -> dict:
    """ZWNJ/ZWJ: occurrences, normalizer outcome per occurrence, and token change when removed first."""
    out = {}
    for cp, ch in ZW.items():
        occ = sum(s.count(ch) for s in sents)
        outcome: Counter = Counter()
        delta = 0
        for s in sents:
            if ch not in s:
                continue
            ns = t["normalize"](s)
            kept = ns.count(ch)
            outcome["kept"] += kept
            here: Counter = Counter()
            for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, s, ns, autojunk=False).get_opcodes():
                n = s[i1:i2].count(ch)
                if n and op == "delete":
                    here["deleted"] += n
                elif n and op == "replace":
                    here["to_space" if ns[j1:j2].strip() == "" else "to_other"] += n
            outcome.update(here)
            # occurrences neither kept nor matched by the diff (should be 0; recorded rather than assumed)
            outcome["unaccounted"] += s.count(ch) - kept - sum(here.values())
            delta += len(t["content"](s)) - len(t["content"](s.replace(ch, "")))
        out[cp] = {"occurrences": occ, "sentences": sum(ch in s for s in sents),
                   "normalizer_outcome": dict(sorted(outcome.items())),
                   "tokens_with_minus_without": delta}
    return out


def roundtrip(sents: list[str], t: dict) -> dict:
    """Decode check: exact, equal to the normalizer's output with whitespace collapsed, or other."""
    c: Counter = Counter()
    for s in sents:
        dec = t["decode"](t["content"](s))
        if dec == s:
            c["exact"] += 1
        elif dec == " ".join(t["normalize"](s).split()):
            c["equals_own_normalization"] += 1
        else:
            c["other"] += 1
    return {k: c[k] for k in ("exact", "equals_own_normalization", "other")}


def settings_comparison(sents: list[str], keep: dict, default: dict) -> dict:
    """Primary-variant comparison of keep_accents=True against library defaults for one language."""
    marks_in = Counter()
    res = {}
    for s in sents:
        marks_in.update(combining_marks(s))
    for name, t in (("keep_accents_true", keep), ("library_default", default)):
        toks, unk, marks_out = 0, 0, Counter()
        for s in sents:
            ids = t["content"](s)
            toks += len(ids)
            unk += ids.count(t["identity"]["unk_id"])
            marks_out.update(combining_marks(t["decode"](ids)))
        res[name] = {"content_tokens": toks, "unk_tokens": unk, "marks_after_decode": dict(marks_out),
                     "roundtrip": roundtrip(sents, t)}
    res["marks_in_text"] = dict(marks_in)
    return res


def merge_rows(base_path: Path, rows: list[dict]) -> list[dict]:
    """Base benchmark rows plus the indic-bert column; keys and denominators must match row for row."""
    with base_path.open(encoding="utf-8", newline="") as f:
        base = list(csv.DictReader(f))
    if len(base) != len(rows):
        raise ValueError(f"base has {len(base)} rows, this run has {len(rows)}")
    out = []
    for b, r in zip(base, rows):
        for k in ("variant", "lang", "sentence_id", "article", "bytes", "graphemes", "words"):
            if str(r[k]) != b[k]:
                raise ValueError(f"row mismatch on {k}: {b['variant']}/{b['lang']}/{b['sentence_id']}")
        out.append({**b, NAME: r[NAME]})
    return out


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for a in ("--spec", "--corpus", "--audit", "--base-per-sentence", "--out"):
        p.add_argument(a, type=Path, required=True)
    args = p.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s", stream=sys.stderr)
    if args.out.exists():
        p.error(f"{args.out} exists; results directories are never overwritten")
    spec = pp.load_spec(args.spec)
    keep_setting = spec["tokenizers"][NAME]["settings"]["keep_accents"]
    if keep_setting is not True:
        raise ValueError("spec must pre-register keep_accents=true for indic-bert")
    audit = json.loads(args.audit.read_text(encoding="utf-8"))
    variants = ab.build_variants(spec, args.corpus, audit)
    LOG.info("input check passed: %d variants x %d languages match audit SHA-256", len(variants), len(spec["languages"]))
    articles = ab.article_index(args.corpus, spec["corpus"]["sentences_per_language"])
    keep = load_indicbert(spec, keep_accents=True)
    default = load_indicbert(spec, keep_accents=False)
    rows, checks = ab.count_all(variants, {NAME: keep}, articles)
    merged = merge_rows(args.base_per_sentence, rows)
    prim = spec["primary_variant"]
    record = {
        "status": "experimental extension on branch experiment/indicbert; not part of the frozen A3 result",
        "spec_version": spec["spec_version"], "spec_sha256": ab.sha256_file(args.spec),
        "spec_indic_bert_status_at_freeze": spec["tokenizers"][NAME]["status"],
        "audit_sha256": ab.sha256_file(args.audit),
        "base_per_sentence_sha256": ab.sha256_file(args.base_per_sentence),
        "versions": {m: importlib.metadata.version(m) for m in
                     ("numpy", "regex", "transformers", "tokenizers", "sentencepiece", "huggingface_hub")},
        "tokenizer": keep["identity"], "default_settings_identity": default["identity"],
        "input_check": {"variants": sorted(variants), "languages": spec["languages"],
                        "sentences_per_language": spec["corpus"]["sentences_per_language"],
                        "sha256_matches_audit": True, "articles": max(articles) + 1},
        "checks": checks[NAME],
        "normalizer_report_primary": ab.normalizer_report(variants, {NAME: keep}, prim)[NAME],
        "settings_comparison_primary": {l: settings_comparison(variants[prim][l], keep, default) for l in spec["languages"]},
        "zw_effects_primary": {l: zw_effects(variants[prim][l], keep) for l in spec["languages"]},
        "roundtrip_primary": {l: roundtrip(variants[prim][l], keep) for l in spec["languages"]},
        "totals": ab.totals(rows, ab.DENOMINATORS + (NAME,)),
    }
    args.out.mkdir(parents=True)
    ab.write_csv(merged, args.out / "per_sentence.csv")
    (args.out / "benchmark_indicbert.json").write_bytes((json.dumps(record, indent=2) + "\n").encode("utf-8"))
    ref = spec["reference_language"]
    tot = record["totals"][prim]
    print(f"{prim}: indic-bert content tokens (parity vs {ref}); keep_accents=True")
    for lang in spec["languages"]:
        sc = record["settings_comparison_primary"][lang]
        rt = record["roundtrip_primary"][lang]
        print(f"{lang:10s}{tot[lang][NAME]:>9d} ({tot[lang][NAME] / tot[ref][NAME]:6.3f})  default-settings "
              f"{sc['library_default']['content_tokens']:>7d}  roundtrip exact/own-norm/other "
              f"{rt['exact']}/{rt['equals_own_normalization']}/{rt['other']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
