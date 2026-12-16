#!/usr/bin/env python3
"""A1-EXP-002: extract, preserve and validate the FLORES-200 devtest corpus for the A1 languages.

Inputs: the original Meta tarball (SHA-256 checked against --expected-sha256) and a list of
FLORES language codes. Outputs, under --outdir (refuses to overwrite):
  raw/<code>.devtest, raw/metadata_devtest.tsv, raw/README   byte-for-byte tar members, read-only
  working/<code>.devtest                                     byte-identical copies used downstream, read-only
                                                             (not committed; `--rebuild-working DIR` restores it)
  nfc/<code>.devtest                                         NFC of each line (a separate variant), read-only
  manifest.json      provenance, sizes, SHA-256 of every file, tool versions
  validation.json    every check with its result; normalization_report.json: what NFC changed
No step modifies the raw text. The only normalization is NFC, and it is written to nfc/ only.
All generated text is written as UTF-8 bytes with '\n' line endings (no platform newline translation).

Usage (from the starter_kit/ root):
    submission/.venv/bin/python submission/partA/scripts/prepare_flores.py \
        --tarball submission/partA/data/downloads/flores200_dataset.tar.gz \
        --expected-sha256 b8b0b76783024b85797e5cc75064eb83fc5288b41e9654dabc7be6ae944011f6 \
        --langs eng_Latn hin_Deva mar_Deva ben_Beng kan_Knda tam_Taml tel_Telu mal_Mlym \
        --expected-count 1012 --outdir submission/partA/data/flores200
    submission/.venv/bin/python submission/partA/scripts/prepare_flores.py \
        --rebuild-working submission/partA/data/flores200
The second form, for a fresh clone: checks raw/ and nfc/ against manifest.json, makes them read-only again
(git does not keep that permission) and regenerates working/. Safe to run more than once.
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import logging
import math
import platform
import re
import stat
import sys
import tarfile
import unicodedata
from collections import Counter
from pathlib import Path

import regex

log = logging.getLogger("prepare_flores")

SOURCE_URL = "https://dl.fbaipublicfiles.com/nllb/flores200_dataset.tar.gz"
TAR_PREFIX = "./flores200_dataset"
SPLIT = "devtest"
METADATA_COLUMNS = ["URL", "domain", "topic", "has_image", "has_hyperlink"]
# Expected script block per language (ISO 15924 suffix of the FLORES code -> Unicode block).
SCRIPT_BLOCKS: dict[str, tuple[int, int]] = {
    "Latn": (0x0000, 0x024F), "Deva": (0x0900, 0x097F), "Beng": (0x0980, 0x09FF),
    "Taml": (0x0B80, 0x0BFF), "Telu": (0x0C00, 0x0C7F), "Knda": (0x0C80, 0x0CFF),
    "Mlym": (0x0D00, 0x0D7F),
}
DIGIT_RUN = re.compile(r"\d+")  # \d matches any Unicode decimal digit (Nd), incl. Indic digits


# ---------- small pure helpers (unit-tested) ----------

def sha256_bytes(data: bytes) -> str:
    """Hex SHA-256 of a byte string."""
    return hashlib.sha256(data).hexdigest()


def split_lines(text: str) -> list[str]:
    """Lines of a '\\n'-terminated text without the terminator; a missing final '\\n' raises."""
    if not text.endswith("\n"):
        raise ValueError("file does not end with a newline")
    return text[:-1].split("\n")


def line_issues(line: str) -> list[str]:
    """Structural problems in one sentence line (empty list = clean)."""
    issues = []
    if line.strip() == "":
        issues.append("blank")
    if line != line.strip():
        issues.append("edge_whitespace")
    if "\r" in line:
        issues.append("carriage_return")
    if "\t" in line:
        issues.append("tab")
    if "\ufeff" in line:  # U+FEFF: BOM / zero-width no-break space
        issues.append("bom_or_zwnbsp")
    for ch in line:
        cat = unicodedata.category(ch)
        if cat == "Cc":
            issues.append("control_char")
        elif cat == "Cn":
            issues.append("unassigned_codepoint")
        elif cat == "Co":
            issues.append("private_use")
        elif cat == "Cs":
            issues.append("surrogate")
    return sorted(set(issues))


def script_fraction(line: str, block: tuple[int, int]) -> float:
    """Share of letters and marks (L*, M*) whose codepoint lies in `block`; 1.0 if none."""
    lo, hi = block
    letters = [ch for ch in line if unicodedata.category(ch)[0] in "LM"]
    if not letters:
        return 1.0
    return sum(lo <= ord(ch) <= hi for ch in letters) / len(letters)


def digit_anchors(line: str) -> frozenset[str]:
    """Set of numbers in a line, with any script's decimal digits mapped to ASCII ('२०२२' -> '2022')."""
    return frozenset("".join(str(unicodedata.digit(c)) for c in run) for run in DIGIT_RUN.findall(line))


def pearson(xs: list[float], ys: list[float]) -> float:
    """Pearson correlation of two equal-length sequences; NaN if either has zero variance."""
    n = len(xs)
    mx, my = sum(xs) / n, sum(ys) / n
    sxy = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    sxx = sum((x - mx) ** 2 for x in xs)
    syy = sum((y - my) ** 2 for y in ys)
    if sxx == 0 or syy == 0:
        return float("nan")
    return sxy / math.sqrt(sxx * syy)


def anchor_match_rate(src: list[str], tgt: list[str], offset: int) -> tuple[float, int]:
    """Share of src lines with numbers whose number set equals tgt's line at index i+offset."""
    pairs = [(digit_anchors(s), digit_anchors(tgt[i + offset]))
             for i, s in enumerate(src) if 0 <= i + offset < len(tgt) and digit_anchors(s)]
    if not pairs:
        return float("nan"), 0
    return sum(a == b for a, b in pairs) / len(pairs), len(pairs)


def nfc_report(lines: list[str]) -> dict:
    """Which lines NFC changes, and the codepoint sequences involved."""
    changed = [i for i, line in enumerate(lines, 1) if unicodedata.normalize("NFC", line) != line]
    before: Counter[str] = Counter()
    for i in changed:
        # Grapheme clusters (regex \X) whose NFC form differs, recorded as codepoint sequences.
        nfd_runs = [m for m in regex.findall(r"\X", lines[i - 1]) if unicodedata.normalize("NFC", m) != m]
        before.update(" ".join(f"U+{ord(c):04X}" for c in m) + " -> "
                      + " ".join(f"U+{ord(c):04X}" for c in unicodedata.normalize("NFC", m))
                      for m in nfd_runs)
    return {"lines_changed": len(changed), "line_ids": changed[:50],
            "codepoints_before": sum(len(lines[i - 1]) for i in changed),
            "codepoints_after": sum(len(unicodedata.normalize("NFC", lines[i - 1])) for i in changed),
            "sequences": dict(before.most_common())}


# ---------- extraction and validation ----------

def read_member(tar: tarfile.TarFile, name: str) -> bytes:
    """Bytes of a regular-file tar member; raises if missing or not a regular file."""
    member = tar.getmember(name)
    if not member.isfile():
        raise ValueError(f"{name} is not a regular file")
    handle = tar.extractfile(member)
    assert handle is not None
    return handle.read()


def write_readonly(path: Path, data: bytes) -> None:
    """Write bytes exactly (no newline translation) and drop write permission (0o444)."""
    path.write_bytes(data)
    path.chmod(stat.S_IRUSR | stat.S_IRGRP | stat.S_IROTH)


def encode_lf(text: str) -> bytes:
    """UTF-8 bytes of text whose line endings are '\n' only; raises if a CR is present."""
    if "\r" in text:
        raise ValueError("refusing to write text containing CR")
    return text.encode("utf-8")


def rebuild_working(corpus: Path) -> list[str]:
    """Regenerate working/<code>.devtest from raw/ (read-only byte copies), checked against manifest.json.

    working/ is not committed (it duplicates raw/); this restores it deterministically. An existing
    working file is accepted only if it already equals raw/. Returns the files written.
    """
    manifest = json.loads((corpus / "manifest.json").read_text(encoding="utf-8"))
    working = corpus / "working"
    working.mkdir(exist_ok=True)
    written = []
    for rel, info in sorted(manifest["files"].items()):
        if not rel.startswith("working/"):
            continue
        name = rel.split("/", 1)[1]
        data = (corpus / "raw" / name).read_bytes()
        if sha256_bytes(data) != info["sha256"]:
            raise ValueError(f"raw/{name} does not match the manifest hash for {rel}")
        target = working / name
        if target.exists():
            if target.read_bytes() != data:
                raise ValueError(f"{target} exists and differs from raw/{name}")
            continue
        write_readonly(target, data)
        written.append(rel)
    return written


WRITE_BITS = stat.S_IWUSR | stat.S_IWGRP | stat.S_IWOTH


def restore_readonly(corpus: Path) -> list[str]:
    """Verify every raw/ and nfc/ file in manifest.json against its SHA-256, then drop write permission.

    Git does not keep read-only permissions, so a fresh clone has writable corpus files. All files are checked
    first; if any is missing or differs from its manifest hash, ValueError is raised and no permission is
    changed. File contents are never written. Returns the files made read-only (empty if all already were).
    """
    files = json.loads((corpus / "manifest.json").read_text(encoding="utf-8"))["files"]
    rels = sorted(rel for rel in files if rel.startswith(("raw/", "nfc/")))
    problems = []
    for rel in rels:
        path = corpus / rel
        if not path.is_file():
            problems.append(f"{rel} is missing")
        elif sha256_bytes(path.read_bytes()) != files[rel]["sha256"]:
            problems.append(f"{rel} does not match its SHA-256 in manifest.json")
    if problems:
        raise ValueError("corpus check failed, no permission changed: " + "; ".join(problems))
    changed = []
    for rel in rels:
        path = corpus / rel
        if path.stat().st_mode & WRITE_BITS:
            path.chmod(stat.S_IRUSR | stat.S_IRGRP | stat.S_IROTH)
            changed.append(rel)
    return changed


def validate(texts: dict[str, str], metadata: str, expected_count: int) -> dict:
    """All A1 corpus checks. Hard checks go into `failures`; measurements are reported alongside."""
    failures: list[str] = []
    report: dict = {"expected_count": expected_count, "languages": {}}

    meta_lines = split_lines(metadata)
    header, rows = meta_lines[0].split("\t"), [r.split("\t") for r in meta_lines[1:]]
    report["metadata"] = {
        "header": header, "rows": len(rows),
        "rows_with_wrong_field_count": sum(len(r) != len(METADATA_COLUMNS) for r in rows),
        "domains": dict(Counter(r[1] for r in rows if len(r) > 1)),
        "empty_urls": sum(1 for r in rows if not r[0].strip()),
    }
    if header != METADATA_COLUMNS:
        failures.append(f"metadata header {header}")
    if len(rows) != expected_count:
        failures.append(f"metadata rows {len(rows)} != {expected_count}")
    if report["metadata"]["rows_with_wrong_field_count"] or report["metadata"]["empty_urls"]:
        failures.append("malformed metadata rows")

    lines_by_lang = {}
    for code, text in texts.items():
        lines = split_lines(text)
        lines_by_lang[code] = lines
        issues = Counter(issue for line in lines for issue in line_issues(line))
        dup = Counter(lines)
        block = SCRIPT_BLOCKS[code.split("_")[1]]
        fracs = sorted(script_fraction(line, block) for line in lines)
        lang = {
            "lines": len(lines), "ids": f"1..{len(lines)} (line index; tar README: same order in every file)",
            "issues": dict(issues),
            "duplicate_sentences": {"distinct_duplicated": sum(1 for c in dup.values() if c > 1),
                                    "extra_copies": sum(c - 1 for c in dup.values() if c > 1)},
            "nfc_stable_lines": sum(unicodedata.is_normalized("NFC", line) for line in lines),
            "nfkc_changes_lines": sum(unicodedata.normalize("NFKC", line) != line for line in lines),
            "script_fraction": {"min": round(fracs[0], 4), "median": round(fracs[len(fracs) // 2], 4),
                                "lines_below_0.5": sum(f < 0.5 for f in fracs)},
            "codepoints": sum(len(line) for line in lines),
            "utf8_bytes": len(text.encode("utf-8")),
        }
        report["languages"][code] = lang
        if len(lines) != expected_count:
            failures.append(f"{code}: {len(lines)} lines != {expected_count}")
        hard = {"blank", "carriage_return", "tab", "bom_or_zwnbsp", "control_char",
                "unassigned_codepoint", "private_use", "surrogate"}
        if hard & issues.keys():
            failures.append(f"{code}: {sorted(hard & issues.keys())}")

    # Alignment evidence against English: length correlation and number anchors, at offset 0 vs ±1.
    eng = lines_by_lang.get("eng_Latn")
    report["alignment_vs_eng"] = {}
    if eng is not None:
        for code, lines in lines_by_lang.items():
            if code == "eng_Latn" or len(lines) != len(eng):
                continue
            xs, ys = [len(s) for s in eng], [len(s) for s in lines]
            rate0, n0 = anchor_match_rate(eng, lines, 0)
            rate1, n1 = anchor_match_rate(eng, lines, 1)
            report["alignment_vs_eng"][code] = {
                "len_pearson_offset0": round(pearson(xs, ys), 4),
                "len_pearson_offset1": round(pearson(xs[:-1], ys[1:]), 4),
                "number_anchor_match_offset0": round(rate0, 4), "anchor_lines_offset0": n0,
                "number_anchor_match_offset1": round(rate1, 4), "anchor_lines_offset1": n1,
            }
    report["failures"] = failures
    report["passed"] = not failures
    return report


def main(argv: list[str] | None = None) -> int:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s", stream=sys.stderr)
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--rebuild-working", type=Path, metavar="CORPUS_DIR",
                    help="only regenerate CORPUS_DIR/working/ from raw/ (checked against manifest.json)")
    ap.add_argument("--tarball", type=Path)
    ap.add_argument("--expected-sha256")
    ap.add_argument("--langs", nargs="+")
    ap.add_argument("--expected-count", type=int)
    ap.add_argument("--outdir", type=Path)
    args = ap.parse_args(argv)
    if args.rebuild_working:
        corpus = args.rebuild_working
        if not (corpus / "manifest.json").is_file():
            logging.error("%s has no manifest.json; is this the prepared FLORES corpus directory?", corpus)
            return 1
        try:
            changed = restore_readonly(corpus)
            written = rebuild_working(corpus)
        except ValueError as err:
            logging.error("%s", err)
            return 1
        print(f"raw/, nfc/: all files match manifest.json; made read-only: {len(changed)}")
        print(f"working/: wrote {len(written)} file(s), all equal to raw/ and to manifest hashes")
        return 0
    missing = [f for f in ("tarball", "expected_sha256", "langs", "expected_count", "outdir")
               if getattr(args, f) is None]
    if missing:
        ap.error(f"missing required arguments: {missing}")
    if args.outdir.exists():
        ap.error(f"{args.outdir} exists; refusing to overwrite")
    unknown = [c for c in args.langs if c.split("_")[-1] not in SCRIPT_BLOCKS]
    if unknown:
        ap.error(f"no script block configured for {unknown}")

    tar_bytes = args.tarball.read_bytes()
    tar_sha = sha256_bytes(tar_bytes)
    if tar_sha != args.expected_sha256:
        raise SystemExit(f"tarball SHA-256 {tar_sha} != expected {args.expected_sha256}")

    with tarfile.open(fileobj=io.BytesIO(tar_bytes), mode="r:gz") as tar:
        members = {f"{code}.{SPLIT}": read_member(tar, f"{TAR_PREFIX}/{SPLIT}/{code}.{SPLIT}")
                   for code in args.langs}
        members[f"metadata_{SPLIT}.tsv"] = read_member(tar, f"{TAR_PREFIX}/metadata_{SPLIT}.tsv")
        members["README"] = read_member(tar, f"{TAR_PREFIX}/README")

    raw, working, nfc = (args.outdir / d for d in ("raw", "working", "nfc"))
    for d in (raw, working, nfc):
        d.mkdir(parents=True)
    texts: dict[str, str] = {}
    files: dict[str, dict] = {}
    for name, data in members.items():
        text = data.decode("utf-8")  # strict: invalid UTF-8 raises here
        write_readonly(raw / name, data)
        files[f"raw/{name}"] = {"sha256": sha256_bytes(data), "bytes": len(data)}
        if name.endswith(f".{SPLIT}"):
            code = name.rsplit(".", 1)[0]
            texts[code] = text
            files[f"raw/{name}"]["tar_member"] = f"{TAR_PREFIX}/{SPLIT}/{name}"
            write_readonly(working / name, data)  # byte copy of raw
            nfc_text = "\n".join(unicodedata.normalize("NFC", s) for s in split_lines(text)) + "\n"
            write_readonly(nfc / name, encode_lf(nfc_text))
            files[f"working/{name}"] = {"sha256": sha256_bytes((working / name).read_bytes()),
                                        "identical_to_raw": (working / name).read_bytes() == data}
            files[f"nfc/{name}"] = {"sha256": sha256_bytes(nfc_text.encode("utf-8")),
                                    "identical_to_raw": nfc_text.encode("utf-8") == data}
        else:
            files[f"raw/{name}"]["tar_member"] = f"{TAR_PREFIX}/{name}"

    report = validate(texts, members[f"metadata_{SPLIT}.tsv"].decode("utf-8"), args.expected_count)
    norm = {code: nfc_report(split_lines(text)) for code, text in texts.items()}
    manifest = {
        "dataset": "FLORES-200 (original NLLB release)", "licence": "CC-BY-SA 4.0",
        "source_url": SOURCE_URL, "split": SPLIT, "languages": args.langs,
        "tarball": {"path": str(args.tarball), "bytes": len(tar_bytes), "sha256": tar_sha},
        "expected_count": args.expected_count,
        "expected_count_source": "HF dataset card facebook/flores@71abf77d (devtest num_examples: 1012); "
                                 "cross-checked against metadata_devtest.tsv row count",
        "preprocessing": {"raw": "none (tar member bytes)",
                          "working": "none (byte copy of raw; not committed, rebuild with --rebuild-working)",
                          "nfc": "unicodedata.normalize('NFC', line) per line; nothing else"},
        "tools": {"python": sys.version.split()[0], "platform": platform.platform(),
                  "unicodedata_unidata_version": unicodedata.unidata_version,
                  "regex": regex.__version__},
        "files": files,
    }
    for name, payload in (("manifest.json", manifest), ("validation.json", report),
                          ("normalization_report.json", norm)):
        (args.outdir / name).write_bytes(encode_lf(json.dumps(payload, ensure_ascii=False, indent=1) + "\n"))

    print(f"tarball sha256 OK ({len(tar_bytes):,} B); extracted {len(members)} members")
    print(f"{'lang':<10}{'lines':>6}{'bytes':>9}{'NFC-unstable':>13}{'dups':>6}{'script min/med':>16}"
          f"{'r(len) 0/+1':>14}{'num-anchor 0/+1':>18}")
    for code, lang in report["languages"].items():
        al = report["alignment_vs_eng"].get(code)
        al_s = (f"{al['len_pearson_offset0']:.3f}/{al['len_pearson_offset1']:.3f}",
                f"{al['number_anchor_match_offset0']:.3f}/{al['number_anchor_match_offset1']:.3f}") \
            if al else ("—", "—")
        print(f"{code:<10}{lang['lines']:>6}{lang['utf8_bytes']:>9}{lang['lines'] - lang['nfc_stable_lines']:>13}"
              f"{lang['duplicate_sentences']['extra_copies']:>6}"
              f"{lang['script_fraction']['min']:>8.3f}/{lang['script_fraction']['median']:.3f}"
              f"{al_s[0]:>14}{al_s[1]:>18}")
    print(f"metadata: {report['metadata']['rows']} rows, domains {report['metadata']['domains']}")
    print("issues:", {c: lang["issues"] for c, lang in report["languages"].items() if lang["issues"]} or "none")
    print("VALIDATION", "PASSED" if report["passed"] else f"FAILED: {report['failures']}")
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
