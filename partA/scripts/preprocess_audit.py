"""A3-EXP-001: audit each preprocessing operation on the FLORES devtest corpus, before any tokenizer runs.

For every operation it measures (1) its effect alone on the raw text and (2) its marginal effect where
it acts in the design (this is what the sensitivity experiment compares):
  csv_decode, nfc, trim_edges : the variant without the operation  -> P_primary
  (csv_decode also split into pure decoding, S6 -> S3, and the whitespace that decoding exposes)
  collapse_spaces, remove_zwsp: P_primary -> P_primary plus the operation
and reports, per language: sentences changed, net code-point change, code points touched (removed +
inserted), UTF-8 byte, grapheme and whitespace-word changes, and example before/after pairs with
sentence IDs. It also records the evidence used to classify each operation (CSV escaping, edge
spaces, zero-width characters, repeated spaces), the article clusters, an operation-order
(commutation) check, and the SHA-256 of every variant's text.

Usage (from starter_kit/):
  python submission/partA/scripts/preprocess_audit.py --spec submission/partA/config/a3_spec.json \
      --corpus submission/partA/data/flores200 --out <new-dir>
"""

from __future__ import annotations

import argparse
import csv
import difflib
import itertools
import json
import logging
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path

import regex

sys.path.insert(0, str(Path(__file__).resolve().parent))
import preprocess as pp  # noqa: E402

LOG = logging.getLogger("preprocess_audit")
N_EXAMPLES = 2
WINDOW = 30  # code points of context on each side of a change in examples


def sid(i: int) -> str:
    """Sentence ID for 0-based line index i."""
    return f"devtest-{i + 1:04d}"


def touched(a: str, b: str) -> int:
    """Code points removed plus code points inserted to turn a into b (difflib opcodes)."""
    m = difflib.SequenceMatcher(None, a, b, autojunk=False)
    return sum((i2 - i1) + (j2 - j1) for tag, i1, i2, j1, j2 in m.get_opcodes() if tag != "equal")


def render(s: str) -> list[str]:
    """One display string per code point: edge spaces and spaces in runs of 2+ as '␠', ZWSP/ZWNJ/ZWJ as tags."""
    tags = {"\u200b": "⟨ZWSP⟩", "\u200c": "⟨ZWNJ⟩", "\u200d": "⟨ZWJ⟩"}
    marked = set(range(len(s) - len(s.lstrip(" ")))) | set(range(len(s.rstrip(" ")), len(s)))
    for m in re.finditer(r" {2,}", s):
        marked |= set(range(m.start(), m.end()))
    return ["␠" if i in marked else tags.get(c, c) for i, c in enumerate(s)]


def excerpt(s: str, lo: int, hi: int) -> str:
    """s[lo:hi] rendered with render(), with '…' where the sentence continues."""
    return ("…" if lo > 0 else "") + "".join(render(s)[lo:hi]) + ("…" if hi < len(s) else "")


def example(i: int, a: str, b: str) -> dict:
    """Before/after excerpt around the first change, with the code points of the changed span."""
    m = difflib.SequenceMatcher(None, a, b, autojunk=False)
    ops = [o for o in m.get_opcodes() if o[0] != "equal"]
    _, i1, i2, j1, j2 = ops[0]
    lo_a, lo_b = max(0, i1 - WINDOW), max(0, j1 - WINDOW)
    return {
        "id": sid(i),
        "before": excerpt(a, lo_a, i2 + WINDOW),
        "after": excerpt(b, lo_b, j2 + WINDOW),
        "first_change": " ".join(f"U+{ord(c):04X}" for c in a[i1:i2]) + " -> "
                        + (" ".join(f"U+{ord(c):04X}" for c in b[j1:j2]) or "(deleted)"),
        "changes_in_sentence": len(ops),
    }


def op_effect(before: list[str], after: list[str]) -> dict:
    """Counts of what changed between two aligned sentence lists, plus examples."""
    changed = [i for i, (a, b) in enumerate(zip(before, after)) if a != b]
    g = lambda s: len(regex.findall(r"\X", s))  # noqa: E731
    return {
        "sentences_changed": len(changed),
        "codepoints_net": sum(len(after[i]) - len(before[i]) for i in changed),
        "codepoints_touched": sum(touched(before[i], after[i]) for i in changed),
        "utf8_bytes_net": sum(len(after[i].encode()) - len(before[i].encode()) for i in changed),
        "graphemes_net": sum(g(after[i]) - g(before[i]) for i in changed),
        "whitespace_words_net": sum(len(after[i].split()) - len(before[i].split()) for i in changed),
        "examples": [example(i, before[i], after[i]) for i in changed[:N_EXAMPLES]],
    }


MARGINAL = {  # operation: (variant before, variant after)
    "csv_decode": ("S2_no_csv_decode", "P_primary"),
    "nfc": ("S1_no_nfc", "P_primary"),
    "trim_edges": ("S3_edges_kept", "P_primary"),
    "collapse_spaces": ("P_primary", "S4_spaces_collapsed"),
    "remove_zwsp": ("P_primary", "S5_zwsp_removed"),
}


def serialization_decomposition(variants: dict[str, dict[str, list[str]]], raw: dict[str, list[str]]) -> dict:
    """Split the S2 -> P effect into pure decoding (S6 -> S3, no trimming) and exposed whitespace.

    Exposed whitespace = edge spaces that sit inside CSV quotes, counted directly on the escaped raw
    lines after decoding: an independent route that must equal combined minus pure.
    """
    out = {}
    for lang in raw:
        comb = op_effect(variants["S2_no_csv_decode"][lang], variants["P_primary"][lang])
        pure = op_effect(variants["S6_serialized_untrimmed"][lang], variants["S3_edges_kept"][lang])
        hidden = [len(d) - len(d.strip(" ")) for d in (pp.nfc(pp.csv_decode(s)) for s in raw[lang] if pp.is_csv_escaped(s))]
        exposed_cp = sum(hidden)
        if comb["codepoints_net"] - pure["codepoints_net"] != -exposed_cp:
            raise AssertionError(f"{lang}: decomposition does not add up")
        out[lang] = {
            "combined_S2_to_P": {k: comb[k] for k in ("sentences_changed", "codepoints_net", "utf8_bytes_net",
                                                      "whitespace_words_net")},
            "pure_decode_S6_to_S3": {k: pure[k] for k in ("sentences_changed", "codepoints_net", "utf8_bytes_net",
                                                          "whitespace_words_net")},
            "exposed_whitespace": {"sentences": sum(h > 0 for h in hidden), "codepoints": -exposed_cp},
            "pure_examples": pure["examples"],
        }
    return out


def csv_evidence(raw: dict[str, list[str]], ref: str) -> dict:
    """Is the quoting a serialization artifact? Compare escaped lines with the reference language's quotes."""
    q = '"'
    ref_q = {i for i, s in enumerate(raw[ref]) if q in s}
    out = {}
    for lang, lines in raw.items():
        has_q = {i for i, s in enumerate(lines) if q in s}
        esc = [i for i, s in enumerate(lines) if pp.is_csv_escaped(s)]
        module = sum(next(csv.reader([lines[i]], delimiter="\t")) == [lines[i][1:-1].replace('""', '"')] for i in esc)
        # what a blind csv-module decode would do to lines this rule leaves alone
        blind_changes = [sid(i) for i, s in enumerate(lines)
                         if i not in set(esc) and next(csv.reader([s], delimiter="\t"), [""]) != [s]]
        once = lambda s: s[1:-1].replace('""', '"')  # noqa: E731  (a single decode, for comparison)
        dec_eq = sum(pp.csv_decode(lines[i]).count(q) == raw[ref][i].count(q) for i in esc)
        once_eq = sum(once(lines[i]).count(q) == raw[ref][i].count(q) for i in esc)
        depth2 = [i for i in esc if pp.csv_depth(lines[i]) >= 2]
        raw_eq = sum(lines[i].count(q) == raw[ref][i].count(q) for i in esc)
        out[lang] = {
            "lines_with_ascii_quote": len(has_q),
            "lines_csv_escaped": len(esc),
            "every_quote_line_escaped": bool(has_q) and len(esc) == len(has_q),
            "quote_lines_shared_with_reference": len(has_q & ref_q),
            "escape_depth_distribution": dict(sorted(Counter(pp.csv_depth(s) for s in lines).items())),
            "python_csv_module_agrees_with_one_decode_step": module,
            "escaped_lines_quote_count_equals_reference_after_one_decode": once_eq,
            "escaped_lines_quote_count_equals_reference_after_full_decode": dec_eq,
            "depth2_lines": [sid(i) for i in depth2],
            "depth2_quote_count_equals_reference_after_one_decode": sum(
                once(lines[i]).count(q) == raw[ref][i].count(q) for i in depth2),
            "depth2_quote_count_equals_reference_after_full_decode": sum(
                pp.csv_decode(lines[i]).count(q) == raw[ref][i].count(q) for i in depth2),
            "escaped_lines_quote_count_equals_reference_before_decode": raw_eq,
            "lines_a_blind_csv_decode_would_change_wrongly": blind_changes,
        }
    return out


def edge_evidence(raw: dict[str, list[str]]) -> dict:
    """Edge spaces before and after csv_decode: counts, run lengths, preceding character, padding test."""
    out = {}
    for lang, lines in raw.items():
        row = {}
        for stage, ss in (("raw", lines), ("after_csv_decode", [pp.csv_decode(s) for s in lines])):
            lead = [s for s in ss if s[:1] == " "]
            trail = [s for s in ss if s[-1:] == " "]
            row[stage] = {
                "leading": len(lead),
                "trailing": len(trail),
                "trailing_run_lengths": dict(sorted(Counter(len(s) - len(s.rstrip(" ")) for s in trail).items())),
                "char_before_trailing_space": dict(Counter(
                    unicodedata.name(s.rstrip(" ")[-1], "?") for s in trail if s.strip(" ")).most_common(4)),
                # fixed-width record padding would put padded lines at one or a few lengths
                "distinct_lengths_of_trailing_lines": len({len(s) for s in trail}),
                "non_ascii_edge_whitespace": sum(s.strip(" ") != s.strip(" ").strip() for s in ss),
            }
        out[lang] = row
    return out


def zero_width_evidence(raw: dict[str, list[str]]) -> dict:
    """Counts of U+200B/U+200C/U+200D, and where each U+200B sits."""
    out = {}
    for lang, lines in raw.items():
        ctx = Counter()
        for s in lines:
            for m in re.finditer("\u200b", s):
                a = s[m.start() - 1] if m.start() else "^"
                b = s[m.end()] if m.end() < len(s) else "$"
                kind = lambda c: "space" if c == " " else "edge" if c in "^$" else unicodedata.category(c)  # noqa: E731
                ctx[f"{kind(a)}|{kind(b)}"] += 1
        out[lang] = {"U+200B": sum(s.count("\u200b") for s in lines),
                     "U+200C": sum(s.count("\u200c") for s in lines),
                     "U+200D": sum(s.count("\u200d") for s in lines),
                     "U+200B_context(before|after)": dict(ctx)}
    return out


def multispace_evidence(primary: dict[str, list[str]]) -> dict:
    """Interior runs of 2+ ASCII spaces in the primary text (edges already trimmed)."""
    return {lang: {"sentences": sum(bool(pp.MULTI_SPACE.search(s)) for s in ss),
                   "runs": sum(len(pp.MULTI_SPACE.findall(s)) for s in ss),
                   "run_lengths": dict(sorted(Counter(len(r) for s in ss for r in pp.MULTI_SPACE.findall(s)).items()))}
            for lang, ss in primary.items()}


def commutation(raw: dict[str, list[str]]) -> dict:
    """Which operation pairs give a different text when swapped? Also: do the four non-CSV operations,
    run after csv_decode, give one text in all 24 orders? Applies OPS directly, bypassing OP_ORDER."""
    names = list(pp.OP_ORDER)
    pairs = {}
    for a, b in itertools.combinations(names, 2):
        diff = {lang: sum(pp.OPS[b](pp.OPS[a](s)) != pp.OPS[a](pp.OPS[b](s)) for s in lines)
                for lang, lines in raw.items()}
        if any(diff.values()):
            pairs[f"{a} x {b}"] = {k: v for k, v in diff.items() if v}
    rest = [n for n in names if n != "csv_decode"]
    distinct = {}
    for lang, lines in raw.items():
        decoded = [pp.csv_decode(s) for s in lines]
        outs = set()
        for perm in itertools.permutations(rest):
            text = []
            for s in decoded:
                for n in perm:
                    s = pp.OPS[n](s)
                text.append(s)
            outs.add(pp.text_sha256(text))
        distinct[lang] = len(outs)
    return {"non_commuting_pairs_sentences": pairs,
            "after_csv_decode_24_orders_distinct_outputs": distinct}


def clusters(corpus: Path) -> dict:
    """Article (URL) cluster sizes and whether each article's sentences are contiguous."""
    rows = pp.read_sentences(corpus / "raw" / "metadata_devtest.tsv")[1:]
    urls = [r.split("\t")[0] for r in rows]
    runs = [k for k, _ in itertools.groupby(urls)]
    return {"sentences": len(urls), "articles": len(set(urls)),
            "size_distribution": dict(sorted(Counter(Counter(urls).values()).items())),
            "each_article_contiguous": len(runs) == len(set(urls))}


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
    langs = spec["languages"]
    raw = {lang: pp.read_sentences(args.corpus / "raw" / f"{lang}.devtest") for lang in langs}
    for lang, ss in raw.items():
        if len(ss) != spec["corpus"]["sentences_per_language"]:
            raise ValueError(f"{lang}: {len(ss)} sentences")
    variants = {name: {lang: pp.apply_variant(raw[lang], v["ops"]) for lang in langs}
                for name, v in spec["variants"].items()}
    report = {
        "operations": {op: {"class": pp.OP_CLASS[op],
                            "alone_on_raw": {lang: op_effect(raw[lang], [pp.OPS[op](s) for s in raw[lang]])
                                             for lang in langs},
                            "in_design": {"compared": f"{a} -> {b}",
                                          "per_language": {lang: op_effect(variants[a][lang], variants[b][lang])
                                                           for lang in langs}}}
                       for op, (a, b) in MARGINAL.items()},
        "serialization_decomposition": serialization_decomposition(variants, raw),
        "csv_evidence": csv_evidence(raw, spec["reference_language"]),
        "edge_space_evidence": edge_evidence(raw),
        "zero_width_evidence": zero_width_evidence(raw),
        "repeated_space_evidence": multispace_evidence(variants[spec["primary_variant"]]),
        "commutation": commutation(raw),
        "clusters": clusters(args.corpus),
        "variant_sha256": {name: {lang: pp.text_sha256(v[lang]) for lang in langs} for name, v in variants.items()},
        "raw_equals_V0": all(variants["V0_raw"][lang] == raw[lang] for lang in langs),
    }
    args.out.mkdir(parents=True)
    (args.out / "audit.json").write_bytes((json.dumps(report, indent=2, ensure_ascii=False) + "\n").encode("utf-8"))
    print(f"{'operation':16s} " + " ".join(f"{lang[:3]:>12s}" for lang in langs) + "   (sentences changed / net code points)")
    for view in ("alone_on_raw", "in_design"):
        print(f"-- {view}")
        for op, r in report["operations"].items():
            per = r[view] if view == "alone_on_raw" else r[view]["per_language"]
            print(f"{op:16s} " + " ".join(f"{d['sentences_changed']:>5d}/{d['codepoints_net']:>+6d}" for d in per.values()))
    print("non-commuting pairs (sentences differing):", report["commutation"]["non_commuting_pairs_sentences"])
    print("after csv_decode, distinct outputs over 24 orders:", report["commutation"]["after_csv_decode_24_orders_distinct_outputs"])
    print("serialization: combined S2->P | pure S6->S3 | exposed whitespace  (sentences / net cp)")
    for lang, d in report["serialization_decomposition"].items():
        c, q, e = d["combined_S2_to_P"], d["pure_decode_S6_to_S3"], d["exposed_whitespace"]
        print(f"  {lang[:3]}  {c['sentences_changed']:>3d}/{c['codepoints_net']:>+5d} | "
              f"{q['sentences_changed']:>3d}/{q['codepoints_net']:>+5d} | {e['sentences']:>3d}/{e['codepoints']:>+4d}")
    print("clusters:", report["clusters"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
