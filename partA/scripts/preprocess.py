"""A3 preprocessing: named single-purpose sentence operations and the variants that compose them.

Each operation maps one sentence (a str without its newline) to one sentence. Raw corpus files are
read, never written. A variant is a set of operation names (from config/a3_spec.json); its
operations always run in OP_ORDER, so a variant is defined by *which* operations it uses, never by
their order. preprocess_audit.py checks on the corpus that the primary operations commute.

Operations (see submission/partA/A3_DESIGN.md for the evidence behind each):
  csv_decode       undo RFC-4180 quote escaping, at most MAX_CSV_DEPTH (2) strictly validated layers
  nfc              Unicode NFC (canonically equivalent text; rendering equivalence not tested)
  trim_edges       remove ASCII spaces at both ends of the sentence
  collapse_spaces  turn every run of 2+ ASCII spaces into one space
  remove_zwsp      delete U+200B ZERO WIDTH SPACE only (ZWNJ U+200C and ZWJ U+200D are kept)

Usage (from starter_kit/):
  python submission/partA/scripts/preprocess.py --spec submission/partA/config/a3_spec.json \
      --corpus submission/partA/data/flores200 --out <new-dir>
writes one JSON with the SHA-256 of every variant x language text (no corpus files are written).
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import logging
import re
import sys
import unicodedata
from pathlib import Path
from typing import Callable

LOG = logging.getLogger("preprocess")

ZWSP = "\u200b"
MULTI_SPACE = re.compile(r" {2,}")


def is_csv_escaped(line: str) -> bool:
    """True if the line is an RFC-4180 quoted field: wrapped in '"', inner quotes only as '""' pairs, at least one pair.

    A sentence that is itself a quotation ('"He said so."') has no '""' and is not matched.
    """
    if len(line) < 2 or line[0] != '"' or line[-1] != '"':
        return False
    inner = line[1:-1]
    return '""' in inner and '"' not in inner.replace('""', "")


MAX_CSV_DEPTH = 2  # deepest layering found and verified in FLORES devtest (E-036); deeper input is refused
UNIT_SEP = "\x1f"  # delimiter for the strict csv cross-check; must not occur in the text


def csv_layer(line: str) -> str:
    """Decode exactly one RFC-4180 layer of an escaped line, validated by two independent parsers.

    Raises ValueError if the line is not escaped, contains U+001F, or Python's csv module (strict=True)
    does not return the same single field as the manual rule.
    """
    if not is_csv_escaped(line):
        raise ValueError(f"not an RFC-4180 escaped field: {line[:60]!r}")
    if UNIT_SEP in line:
        raise ValueError("line contains U+001F; strict csv cross-check impossible")
    inner = line[1:-1].replace('""', '"')
    parsed = next(csv.reader([line], delimiter=UNIT_SEP, strict=True))
    if parsed != [inner]:
        raise ValueError(f"csv module disagrees with the manual decode: {line[:60]!r}")
    return inner


def csv_depth(line: str) -> int:
    """How many escaped layers the line has (0 = not escaped). Diagnostic only: counts, never caps."""
    depth = 0
    while is_csv_escaped(line):
        line = line[1:-1].replace('""', '"')
        depth += 1
    return depth


def csv_decode(line: str) -> str:
    """Undo up to MAX_CSV_DEPTH strictly validated RFC-4180 layers; lines that are not escaped are returned unchanged.

    Two layers because 23 devtest lines (ben 5, tam 1, tel 17) were escaped twice (E-036). A line still
    escaped after MAX_CSV_DEPTH layers raises ValueError instead of being decoded further.
    """
    for _ in range(MAX_CSV_DEPTH):
        if not is_csv_escaped(line):
            return line
        line = csv_layer(line)
    if is_csv_escaped(line):
        raise ValueError(f"escaped deeper than MAX_CSV_DEPTH={MAX_CSV_DEPTH}: {line[:60]!r}")
    return line


def nfc(line: str) -> str:
    """Unicode NFC: canonically equivalent text in one standard representation (rendering equivalence untested)."""
    return unicodedata.normalize("NFC", line)


def trim_edges(line: str) -> str:
    """Remove ASCII spaces (U+0020 only) at the start and end."""
    return line.strip(" ")


def collapse_spaces(line: str) -> str:
    """Replace each run of 2+ ASCII spaces by a single space (other whitespace untouched)."""
    return MULTI_SPACE.sub(" ", line)


def remove_zwsp(line: str) -> str:
    """Delete U+200B ZERO WIDTH SPACE; ZWNJ/ZWJ, which shape Indic conjuncts, are kept."""
    return line.replace(ZWSP, "")


OPS: dict[str, Callable[[str], str]] = {
    "csv_decode": csv_decode,
    "nfc": nfc,
    "trim_edges": trim_edges,
    "collapse_spaces": collapse_spaces,
    "remove_zwsp": remove_zwsp,
}
OP_ORDER: tuple[str, ...] = tuple(OPS)  # csv_decode first: it reverses how the line was stored

OP_CLASS: dict[str, str] = {
    "csv_decode": "serialization correction",
    "nfc": "Unicode normalization (canonical equivalence)",
    "trim_edges": "whitespace normalization",
    "collapse_spaces": "whitespace normalization",
    "remove_zwsp": "invisible-character removal",
}


def check_ops(ops: list[str]) -> None:
    """Raise ValueError on an unknown or repeated operation name."""
    unknown = [o for o in ops if o not in OPS]
    if unknown:
        raise ValueError(f"unknown operation(s) {unknown}; known: {list(OP_ORDER)}")
    if len(set(ops)) != len(ops):
        raise ValueError(f"repeated operation in {ops}")


def apply_ops(line: str, ops: list[str]) -> str:
    """Apply the named operations to one sentence, in OP_ORDER whatever order `ops` lists them."""
    check_ops(ops)
    for name in OP_ORDER:
        if name in ops:
            line = OPS[name](line)
    return line


def apply_variant(lines: list[str], ops: list[str]) -> list[str]:
    """Apply a variant to every sentence; the sentence count and order never change."""
    return [apply_ops(s, ops) for s in lines]


def read_sentences(path: Path) -> list[str]:
    """Read a FLORES devtest file: UTF-8, one sentence per LF-terminated line; refuses CR or a missing final LF."""
    text = path.read_bytes().decode("utf-8")  # not read_text(): its universal newlines would hide CR
    if "\r" in text:
        raise ValueError(f"{path}: contains CR")
    if not text.endswith("\n"):
        raise ValueError(f"{path}: no final newline")
    return text[:-1].split("\n")


def text_sha256(lines: list[str]) -> str:
    """SHA-256 of the sentences joined as an LF-terminated UTF-8 file (the identity of a variant's text)."""
    return hashlib.sha256(("\n".join(lines) + "\n").encode("utf-8")).hexdigest()


def load_spec(path: Path) -> dict:
    """Load the A3 spec and check every variant's operation list."""
    spec = json.loads(path.read_text(encoding="utf-8"))
    for name, v in spec["variants"].items():
        try:
            check_ops(v["ops"])
        except ValueError as e:
            raise ValueError(f"variant {name}: {e}") from None
    if spec["primary_variant"] not in spec["variants"]:
        raise ValueError(f"primary_variant {spec['primary_variant']!r} is not a variant")
    return spec


def variant_hashes(spec: dict, corpus: Path) -> dict[str, dict[str, str]]:
    """SHA-256 of each variant's text for each language: {variant: {lang: sha256}}."""
    raw = {lang: read_sentences(corpus / "raw" / f"{lang}.devtest") for lang in spec["languages"]}
    return {name: {lang: text_sha256(apply_variant(raw[lang], v["ops"])) for lang in spec["languages"]}
            for name, v in sorted(spec["variants"].items())}


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--spec", type=Path, required=True)
    p.add_argument("--corpus", type=Path, required=True, help="directory holding raw/<lang>.devtest")
    p.add_argument("--out", type=Path, required=True, help="new directory for variant_hashes.json")
    args = p.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s", stream=sys.stderr)
    if args.out.exists():
        p.error(f"{args.out} exists; results directories are never overwritten")
    spec = load_spec(args.spec)
    hashes = variant_hashes(spec, args.corpus)
    args.out.mkdir(parents=True)
    (args.out / "variant_hashes.json").write_bytes(
        (json.dumps({"op_order": list(OP_ORDER), "variants": hashes}, indent=2) + "\n").encode("utf-8"))
    for name, h in hashes.items():
        print(f"{name:18s} " + " ".join(f"{lang[:3]}={d[:8]}" for lang, d in h.items()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
