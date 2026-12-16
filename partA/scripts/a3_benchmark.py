#!/usr/bin/env python3
"""A3 benchmark: content-token counts per sentence for every tokenizer x variant x language.

Implements the measurement convention of partA/A3_DESIGN.md section 5 (frozen at commit 6fc74c8):
- every variant's text is rebuilt from raw/ with preprocess.py and its SHA-256 must equal the audit's
  variant_sha256 before anything is tokenized;
- one sentence per tokenizer call, no newline, no batching; content tokens = special tokens disabled;
- special-token overhead k = len(with specials) - len(without) is measured separately;
- no truncation: aborts if any sentence (with specials) exceeds the tokenizer's model_max_length;
- tiktoken must round-trip every sentence exactly; for XLM-R the changes its own normalizer makes are
  counted per language and code point (documented tokenizer behaviour, not our preprocessing).

Outputs (in a new --out directory):
  per_sentence.csv  one row per (variant, language, sentence): article index, bytes, graphemes,
                    whitespace words and the content-token count of each tokenizer
  benchmark.json    tokenizer identities/versions/file hashes, input checks, special-token overhead,
                    normalizer report, and full-corpus totals

Usage (from starter_kit/):
  TIKTOKEN_CACHE_DIR=submission/.cache/tiktoken HF_HUB_OFFLINE=1 submission/.venv/bin/python \
    submission/partA/scripts/a3_benchmark.py --spec submission/partA/config/a3_spec.json \
    --corpus submission/partA/data/flores200 \
    --audit submission/partA/results/A3-EXP-003/audit/audit.json --out /tmp/a3_bench
"""

from __future__ import annotations

import argparse
import csv
import difflib
import hashlib
import importlib.metadata
import io
import json
import logging
import os
import sys
from collections import Counter
from pathlib import Path
from typing import Callable

import regex

sys.path.insert(0, str(Path(__file__).resolve().parent))
import preprocess as pp  # noqa: E402

LOG = logging.getLogger("a3_benchmark")
TOKENIZERS = ("gpt2", "o200k_base", "xlm-roberta-base")  # IndicBERT excluded: gated, not inspected
DENOMINATORS = ("bytes", "graphemes", "words")
GRAPHEME = regex.compile(r"\X")


def utf8_bytes(s: str) -> int:
    """UTF-8 byte length of a sentence."""
    return len(s.encode("utf-8"))


def graphemes(s: str) -> int:
    """Extended grapheme clusters (regex \\X; Unicode version of the installed regex module)."""
    return len(GRAPHEME.findall(s))


def whitespace_words(s: str) -> int:
    """Whitespace-separated words (str.split(): runs of whitespace count once, edges ignored)."""
    return len(s.split())


def sha256_file(path: Path) -> str:
    """Hex SHA-256 of a file's bytes."""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def article_index(corpus: Path, n: int) -> list[int]:
    """0-based article (URL) index per sentence, numbered in order of first appearance; checks contiguity."""
    rows = pp.read_sentences(corpus / "raw" / "metadata_devtest.tsv")
    if rows[0].split("\t")[0] != "URL":
        raise ValueError("metadata_devtest.tsv: first column is not URL")
    urls = [r.split("\t")[0] for r in rows[1:]]
    if len(urls) != n:
        raise ValueError(f"metadata has {len(urls)} rows, corpus has {n} sentences")
    ids: dict[str, int] = {}
    out = [ids.setdefault(u, len(ids)) for u in urls]
    if any(b < a for a, b in zip(out, out[1:])) or any(b > a + 1 for a, b in zip(out, out[1:])):
        raise ValueError("articles are not contiguous runs of sentences")
    return out


def load_tokenizers(spec: dict, names: tuple[str, ...]) -> dict[str, dict]:
    """Content counter, with-specials counter, and checks for each requested tokenizer (offline only)."""
    out: dict[str, dict] = {}
    for name in names:
        if name in ("gpt2", "o200k_base"):
            import tiktoken
            enc = tiktoken.get_encoding(name)
            out[name] = {
                "content": lambda s, e=enc: e.encode_ordinary(s),
                # tiktoken never adds BOS/EOS; encode() differs from encode_ordinary() only if the text
                # contains a special-token string, which disallowed_special=() treats as ordinary text
                "with_specials": lambda s, e=enc: e.encode(s, disallowed_special=()),
                "roundtrip": lambda s, ids, e=enc: e.decode(ids) == s,
                "normalize": None, "max_len": None,
                "identity": {"library": f"tiktoken {importlib.metadata.version('tiktoken')}", "encoding": name,
                             "n_vocab": enc.n_vocab, "content_call": "encode_ordinary(text)"},
            }
        elif name == "xlm-roberta-base":
            from huggingface_hub import hf_hub_download
            from transformers import AutoTokenizer
            x = spec["tokenizers"][name]
            tok = AutoTokenizer.from_pretrained(x["id"], revision=x["revision"], local_files_only=True)
            files = {}
            for fn in ("tokenizer.json", "tokenizer_config.json", "config.json"):
                files[fn] = sha256_file(Path(hf_hub_download(x["id"], fn, revision=x["revision"],
                                                             local_files_only=True)))
            norm = tok.backend_tokenizer.normalizer
            out[name] = {
                "content": lambda s, t=tok: t(s, add_special_tokens=False, truncation=False)["input_ids"],
                "with_specials": lambda s, t=tok: t(s, add_special_tokens=True, truncation=False)["input_ids"],
                "roundtrip": None,
                "normalize": (lambda s, n=norm: n.normalize_str(s)) if norm else None,
                "max_len": tok.model_max_length,
                "identity": {"library": f"transformers {importlib.metadata.version('transformers')} / "
                                        f"tokenizers {importlib.metadata.version('tokenizers')}",
                             "id": x["id"], "revision": x["revision"], "class": type(tok).__name__,
                             "is_fast": tok.is_fast, "vocab_size": tok.vocab_size,
                             "model_max_length": tok.model_max_length, "file_sha256": files,
                             "content_call": "tok(text, add_special_tokens=False, truncation=False)"},
            }
        else:
            raise ValueError(f"tokenizer {name!r} is not enabled for this benchmark (IndicBERT is excluded)")
    return out


def normalizer_changes(before: str, after: str) -> Counter:
    """Code points the tokenizer's normalizer replaced or deleted, keyed 'U+XXXX'."""
    c: Counter = Counter()
    for op, i1, i2, _, _ in difflib.SequenceMatcher(None, before, after, autojunk=False).get_opcodes():
        if op in ("replace", "delete"):
            c.update(f"U+{ord(ch):04X}" for ch in before[i1:i2])
    return c


def build_variants(spec: dict, corpus: Path, audit: dict) -> dict[str, dict[str, list[str]]]:
    """Rebuild every variant from raw/ and refuse to continue unless each text hash equals the audit's."""
    langs, n = spec["languages"], spec["corpus"]["sentences_per_language"]
    raw = {lang: pp.read_sentences(corpus / "raw" / f"{lang}.devtest") for lang in langs}
    for lang, ss in raw.items():
        if len(ss) != n:
            raise ValueError(f"{lang}: {len(ss)} sentences, expected {n}")
    out: dict[str, dict[str, list[str]]] = {}
    for name, v in spec["variants"].items():
        out[name] = {}
        for lang in langs:
            text = pp.apply_variant(raw[lang], v["ops"])
            want = audit["variant_sha256"][name][lang]
            got = pp.text_sha256(text)
            if got != want:
                raise ValueError(f"{name}/{lang}: text SHA-256 {got[:12]} != audit {want[:12]}")
            out[name][lang] = text
    return out


def count_all(variants: dict[str, dict[str, list[str]]], toks: dict[str, dict],
              articles: list[int]) -> tuple[list[dict], dict]:
    """Per-sentence rows plus the checks (round-trip, max length, specials, normalizer) for the record."""
    rows: list[dict] = []
    checks: dict = {t: {"roundtrip_failures": {}, "over_max_len": 0, "special_overhead_values": Counter()}
                    for t in toks}
    for vname in sorted(variants):
        for lang, sents in variants[vname].items():
            for i, s in enumerate(sents):
                row = {"variant": vname, "lang": lang, "sentence_id": f"devtest-{i + 1:04d}",
                       "article": articles[i], "bytes": utf8_bytes(s), "graphemes": graphemes(s),
                       "words": whitespace_words(s)}
                for tname, t in toks.items():
                    ids = t["content"](s)
                    row[tname] = len(ids)
                    k = len(t["with_specials"](s)) - len(ids)
                    checks[tname]["special_overhead_values"][k] += 1
                    if t["max_len"] is not None and len(ids) + k > t["max_len"]:
                        checks[tname]["over_max_len"] += 1
                    if t["roundtrip"] is not None and not t["roundtrip"](s, ids):
                        key = f"{vname}/{lang}"
                        checks[tname]["roundtrip_failures"][key] = checks[tname]["roundtrip_failures"].get(key, 0) + 1
                rows.append(row)
    for tname, c in checks.items():
        c["special_overhead_values"] = {str(k): v for k, v in sorted(c["special_overhead_values"].items())}
        if c["over_max_len"]:
            raise RuntimeError(f"{tname}: {c['over_max_len']} sentences exceed model_max_length (no truncation)")
    return rows, checks


def normalizer_report(variants: dict[str, dict[str, list[str]]], toks: dict[str, dict], primary: str) -> dict:
    """Per language (primary variant): sentences the tokenizer's own normalizer changes, and which code points."""
    out: dict = {}
    for tname, t in toks.items():
        if t["normalize"] is None:
            continue
        out[tname] = {}
        for lang, sents in variants[primary].items():
            changed, cps = 0, Counter()
            for s in sents:
                ns = t["normalize"](s)
                if ns != s:
                    changed += 1
                    cps.update(normalizer_changes(s, ns))
            out[tname][lang] = {"sentences_changed": changed, "code_points": dict(sorted(cps.items()))}
    return out


def totals(rows: list[dict], cols: tuple[str, ...]) -> dict:
    """Full-corpus sums {variant: {lang: {col: sum}}}."""
    out: dict = {}
    for r in rows:
        d = out.setdefault(r["variant"], {}).setdefault(r["lang"], {c: 0 for c in cols})
        for c in cols:
            d[c] += r[c]
    return out


def write_csv(rows: list[dict], path: Path) -> None:
    """Write rows as LF-terminated UTF-8 CSV (deterministic bytes on every OS)."""
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=list(rows[0]), lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    path.write_bytes(buf.getvalue().encode("utf-8"))


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--spec", type=Path, required=True)
    p.add_argument("--corpus", type=Path, required=True)
    p.add_argument("--audit", type=Path, required=True, help="audit.json whose variant_sha256 the text must match")
    p.add_argument("--out", type=Path, required=True, help="new directory")
    p.add_argument("--tokenizers", default=",".join(TOKENIZERS))
    args = p.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s", stream=sys.stderr)
    if args.out.exists():
        p.error(f"{args.out} exists; results directories are never overwritten")
    spec = pp.load_spec(args.spec)
    names = tuple(args.tokenizers.split(","))
    audit = json.loads(args.audit.read_text(encoding="utf-8"))
    variants = build_variants(spec, args.corpus, audit)
    LOG.info("input check passed: %d variants x %d languages match audit SHA-256", len(variants), len(spec["languages"]))
    articles = article_index(args.corpus, spec["corpus"]["sentences_per_language"])
    toks = load_tokenizers(spec, names)
    rows, checks = count_all(variants, toks, articles)
    record = {
        "spec_version": spec["spec_version"], "spec_sha256": sha256_file(args.spec),
        "audit_sha256": sha256_file(args.audit),
        "tiktoken_cache_files": {f.name: sha256_file(f) for f in sorted(Path(os.environ["TIKTOKEN_CACHE_DIR"]).iterdir())}
        if os.environ.get("TIKTOKEN_CACHE_DIR") else None,
        "versions": {m: importlib.metadata.version(m) for m in ("numpy", "regex", "tiktoken", "transformers", "tokenizers")},
        "tokenizers": {t: v["identity"] for t, v in toks.items()},
        "excluded": {"indic-bert": spec["tokenizers"]["indic-bert"]["status"]},
        "input_check": {"variants": sorted(variants), "languages": spec["languages"],
                        "sentences_per_language": spec["corpus"]["sentences_per_language"],
                        "sha256_matches_audit": True, "articles": max(articles) + 1},
        "checks": checks,
        "normalizer_report_primary": normalizer_report(variants, toks, spec["primary_variant"]),
        "totals": totals(rows, DENOMINATORS + names),
    }
    args.out.mkdir(parents=True)
    write_csv(rows, args.out / "per_sentence.csv")
    (args.out / "benchmark.json").write_bytes((json.dumps(record, indent=2, sort_keys=False) + "\n").encode("utf-8"))
    prim, ref = spec["primary_variant"], spec["reference_language"]
    tot = record["totals"][prim]
    print(f"{prim}: content tokens (parity vs {ref})")
    print("lang      " + "".join(f"{t:>24s}" for t in names))
    for lang in spec["languages"]:
        print(f"{lang:10s}" + "".join(f"{tot[lang][t]:>14d} ({tot[lang][t] / tot[ref][t]:6.3f})" for t in names))
    return 0


if __name__ == "__main__":
    sys.exit(main())
