"""A1 corpus tests: helper functions on hand-made inputs, then integrity of the prepared FLORES-200
devtest corpus (skipped cleanly if the corpus has not been prepared or the tarball is absent).

Ledger: E-029 (integrity), E-030 (alignment), E-031 (NFC), E-032 (edge whitespace), E-033 (domains).
"""

from __future__ import annotations

import hashlib
import json
import os
import stat
import sys
import tarfile
import unicodedata
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import prepare_flores as pf  # noqa: E402

REPO = Path(__file__).resolve().parents[3]
CORPUS = REPO / "submission/partA/data/flores200"
TARBALL = REPO / "submission/partA/data/downloads/flores200_dataset.tar.gz"
LANGS = ["eng_Latn", "hin_Deva", "mar_Deva", "ben_Beng", "kan_Knda", "tam_Taml", "tel_Telu", "mal_Mlym"]
EXPECTED_COUNT = 1012  # HF card facebook/flores@71abf77d: devtest num_examples 1012


# ---------- helpers on hand-checked inputs ----------

def test_split_lines_requires_final_newline():
    assert pf.split_lines("a\nb\n") == ["a", "b"]
    with pytest.raises(ValueError):
        pf.split_lines("a\nb")


@pytest.mark.parametrize("line, issues", [
    ("ಕನ್ನಡ ಭಾಷೆ", []),                       # Kannada, clean
    ("", ["blank"]),
    ("हिन्दी ", ["edge_whitespace"]),           # trailing space
    ("a\rb", ["carriage_return", "control_char"]),  # CR and TAB are also category Cc
    ("a\tb", ["control_char", "tab"]),
    ("\ufeffதமிழ்", ["bom_or_zwnbsp"]),
    ("a\x07b", ["control_char"]),
    ("ab", ["private_use"]),
])
def test_line_issues(line, issues):
    assert pf.line_issues(line) == issues


def test_line_issues_keeps_zwj_zwnj():
    # ZWNJ/ZWJ (Cf) carry meaning inside Indic words and must not be flagged.
    assert pf.line_issues("क्\u200dष क्\u200cष") == []


def test_script_fraction_devanagari_and_tamil():
    deva = pf.SCRIPT_BLOCKS["Deva"]
    assert pf.script_fraction("हिन्दी", deva) == 1.0
    assert pf.script_fraction("हि GPU", deva) == pytest.approx(2 / 5)  # ह ि | G P U; space ignored
    assert pf.script_fraction("2022.", pf.SCRIPT_BLOCKS["Taml"]) == 1.0  # no letters


def test_digit_anchors_map_indic_digits():
    assert pf.digit_anchors("in २०२२ and 5") == frozenset({"2022", "5"})
    assert pf.digit_anchors("১৯৭১ সালে") == frozenset({"1971"})  # Bengali digits
    assert pf.digit_anchors("no numbers") == frozenset()


def test_anchor_match_rate_detects_shift():
    src = ["a 1", "b 2", "c 3", "d"]
    assert pf.anchor_match_rate(src, ["x 1", "y 2", "z 3", "w"], 0) == (1.0, 3)
    assert pf.anchor_match_rate(src, ["w", "x 1", "y 2", "z 3"], 0)[0] == 0.0


def test_pearson_hand_checked():
    assert pf.pearson([1, 2, 3], [2, 4, 6]) == pytest.approx(1.0)
    assert pf.pearson([1, 2, 3], [3, 2, 1]) == pytest.approx(-1.0)
    assert pf.pearson([2, 2], [1, 5]) != pf.pearson([2, 2], [1, 5])  # zero variance -> NaN


def test_nfc_report_both_directions():
    # Hindi: precomposed U+095B (ZA) is a composition exclusion -> NFC decomposes (+1 codepoint).
    # Tamil: TA + E + AA -> TA + O (U+0BCA) -> NFC composes (-1 codepoint).
    rep = pf.nfc_report(["\u095b", "தொ", "clean"])
    assert rep["lines_changed"] == 2 and rep["line_ids"] == [1, 2]
    assert (rep["codepoints_before"], rep["codepoints_after"]) == (4, 4)  # 1->2 and 3->2
    assert "U+095B -> U+091C U+093C" in rep["sequences"]


def test_validate_flags_count_and_blank():
    meta = "\t".join(pf.METADATA_COLUMNS) + "\nu\twikinews\tt\tno\tno\nu\twikinews\tt\tno\tno\n"
    good = pf.validate({"eng_Latn": "a 1\nb\n", "hin_Deva": "क 1\nख\n"}, meta, 2)
    assert good["passed"], good["failures"]
    bad = pf.validate({"eng_Latn": "a\n\n", "hin_Deva": "क\n"}, meta, 2)
    assert not bad["passed"]
    assert any("blank" in f for f in bad["failures"]) and any("hin_Deva: 1 lines" in f for f in bad["failures"])


# ---------- the prepared corpus ----------

needs_corpus = pytest.mark.skipif(not (CORPUS / "manifest.json").exists(),
                                  reason="FLORES corpus not prepared (run prepare_flores.py)")


@pytest.fixture(scope="module")
def manifest():
    return json.loads((CORPUS / "manifest.json").read_text(encoding="utf-8"))


def _lines(sub: str, code: str) -> list[str]:
    return pf.split_lines((CORPUS / sub / f"{code}.devtest").read_text(encoding="utf-8"))


@needs_corpus
def test_E029_manifest_hashes_match_files(manifest):
    for rel, info in manifest["files"].items():
        if rel.startswith("working/") and not (CORPUS / rel).exists():
            continue  # working/ is not committed; see test_rebuild_working_*
        assert hashlib.sha256((CORPUS / rel).read_bytes()).hexdigest() == info["sha256"], rel


@needs_corpus
def test_E029_counts_and_ids(manifest):
    assert manifest["expected_count"] == EXPECTED_COUNT
    for code in LANGS:
        assert len(_lines("raw", code)) == EXPECTED_COUNT, code
    meta = pf.split_lines((CORPUS / "raw/metadata_devtest.tsv").read_text(encoding="utf-8"))
    assert meta[0].split("\t") == pf.METADATA_COLUMNS
    assert len(meta) - 1 == EXPECTED_COUNT
    assert all(len(row.split("\t")) == 5 and row.split("\t")[0] for row in meta[1:])


@needs_corpus
def test_E029_encoding_and_structure():
    hard = {"blank", "carriage_return", "tab", "bom_or_zwnbsp", "control_char",
            "unassigned_codepoint", "private_use", "surrogate"}
    for code in LANGS:
        data = (CORPUS / "raw" / f"{code}.devtest").read_bytes()
        text = data.decode("utf-8")  # strict
        assert text.endswith("\n") and not data.startswith(b"\xef\xbb\xbf")
        found = {i for line in pf.split_lines(text) for i in pf.line_issues(line)}
        assert not (found & hard), (code, found & hard)
        assert len(set(pf.split_lines(text))) == EXPECTED_COUNT, f"{code}: duplicate sentences"


def _readonly(path: Path) -> bool:
    return not os.stat(path).st_mode & (stat.S_IWUSR | stat.S_IWGRP | stat.S_IWOTH)


@needs_corpus
def test_E029_raw_and_nfc_readonly_working_identical():
    for code in LANGS:
        raw = CORPUS / "raw" / f"{code}.devtest"
        assert _readonly(raw) and _readonly(CORPUS / "nfc" / f"{code}.devtest"), code
        working = CORPUS / "working" / f"{code}.devtest"
        if working.exists():  # present locally, not in git
            assert _readonly(working) and raw.read_bytes() == working.read_bytes(), code


@needs_corpus
def test_generated_text_files_have_lf_only():
    for path in [*(CORPUS / "nfc").iterdir(), *CORPUS.glob("*.json")]:
        assert b"\r" not in path.read_bytes(), path.name


def test_encode_lf_rejects_cr():
    assert pf.encode_lf("क\nख\n") == "क\nख\n".encode("utf-8")
    with pytest.raises(ValueError):
        pf.encode_lf("a\r\nb\n")


@needs_corpus
def test_rebuild_working_from_raw(tmp_path, manifest):
    """working/ is not committed; it must be regenerable byte-identically from raw/ + manifest."""
    import shutil
    shutil.copytree(CORPUS / "raw", tmp_path / "raw")
    shutil.copy(CORPUS / "manifest.json", tmp_path / "manifest.json")
    written = pf.rebuild_working(tmp_path)
    assert len(written) == len(LANGS)
    for code in LANGS:
        w = tmp_path / "working" / f"{code}.devtest"
        assert hashlib.sha256(w.read_bytes()).hexdigest() == manifest["files"][f"working/{code}.devtest"]["sha256"]
        assert _readonly(w)
    assert pf.rebuild_working(tmp_path) == []  # idempotent: existing identical files are kept


def test_rebuild_working_refuses_mismatch(tmp_path):
    (tmp_path / "raw").mkdir()
    (tmp_path / "raw" / "hin_Deva.devtest").write_bytes("क\n".encode("utf-8"))
    (tmp_path / "manifest.json").write_text(json.dumps(
        {"files": {"working/hin_Deva.devtest": {"sha256": "0" * 64}}}), encoding="utf-8")
    with pytest.raises(ValueError, match="manifest hash"):
        pf.rebuild_working(tmp_path)


TINY_FILES = {
    "raw/hin_Deva.devtest": "क\n".encode("utf-8"),
    "raw/README": b"readme\n",
    "nfc/hin_Deva.devtest": "क\n".encode("utf-8"),
}


def _tiny_corpus(root: Path) -> None:
    """A writable raw/ + nfc/ corpus with a matching manifest, as a fresh git clone would have it."""
    for rel, data in TINY_FILES.items():
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        (root / rel).write_bytes(data)
        (root / rel).chmod(0o644)
    files = {rel: {"sha256": hashlib.sha256(data).hexdigest()} for rel, data in TINY_FILES.items()}
    files["working/hin_Deva.devtest"] = files["raw/hin_Deva.devtest"]  # not on disk: must be ignored here
    (root / "manifest.json").write_text(json.dumps({"files": files}), encoding="utf-8")


def _modes(root: Path) -> dict[str, int]:
    return {rel: (root / rel).stat().st_mode for rel in TINY_FILES if (root / rel).exists()}


def test_E029_restore_readonly_on_writable_checkout(tmp_path):
    _tiny_corpus(tmp_path)
    assert pf.restore_readonly(tmp_path) == sorted(TINY_FILES)
    for rel, data in TINY_FILES.items():
        assert _readonly(tmp_path / rel) and (tmp_path / rel).read_bytes() == data, rel


def test_E029_restore_readonly_refuses_hash_mismatch(tmp_path):
    _tiny_corpus(tmp_path)
    (tmp_path / "nfc/hin_Deva.devtest").write_bytes("ख\n".encode("utf-8"))
    before = _modes(tmp_path)
    with pytest.raises(ValueError, match="nfc/hin_Deva.devtest does not match its SHA-256"):
        pf.restore_readonly(tmp_path)
    assert (tmp_path / "nfc/hin_Deva.devtest").read_bytes() == "ख\n".encode("utf-8")  # content untouched
    assert _modes(tmp_path) == before  # no permission changed, on any file


def test_E029_restore_readonly_refuses_missing_file(tmp_path):
    _tiny_corpus(tmp_path)
    (tmp_path / "raw/README").unlink()
    before = _modes(tmp_path)
    with pytest.raises(ValueError, match="raw/README is missing"):
        pf.restore_readonly(tmp_path)
    assert _modes(tmp_path) == before


def test_E029_rebuild_working_command_twice_is_safe(tmp_path, capsys):
    _tiny_corpus(tmp_path)
    assert pf.main(["--rebuild-working", str(tmp_path)]) == 0
    assert "made read-only: 3" in capsys.readouterr().out
    assert pf.main(["--rebuild-working", str(tmp_path)]) == 0
    assert "made read-only: 0" in capsys.readouterr().out
    for rel, data in TINY_FILES.items():
        assert _readonly(tmp_path / rel) and (tmp_path / rel).read_bytes() == data, rel
    assert (tmp_path / "working/hin_Deva.devtest").read_bytes() == TINY_FILES["raw/hin_Deva.devtest"]


def test_E029_rebuild_working_command_fails_clearly(tmp_path, caplog):
    _tiny_corpus(tmp_path)
    (tmp_path / "raw/hin_Deva.devtest").write_bytes(b"changed\n")
    assert pf.main(["--rebuild-working", str(tmp_path)]) == 1
    assert "raw/hin_Deva.devtest does not match its SHA-256" in caplog.text
    assert not (tmp_path / "working").exists()  # nothing rebuilt after a failed check
    assert pf.main(["--rebuild-working", str(tmp_path / "nowhere")]) == 1
    assert "no manifest.json" in caplog.text


@needs_corpus
def test_E029_fresh_clone_then_rebuild_passes_readonly_check(tmp_path):
    """A git clone has writable raw/ and nfc/ and no working/; the documented command restores both."""
    import shutil
    for sub in ("raw", "nfc"):
        shutil.copytree(CORPUS / sub, tmp_path / sub)
        for f in (tmp_path / sub).iterdir():
            f.chmod(0o644)
    shutil.copy(CORPUS / "manifest.json", tmp_path / "manifest.json")
    assert pf.main(["--rebuild-working", str(tmp_path)]) == 0
    for code in LANGS:
        raw = tmp_path / "raw" / f"{code}.devtest"
        working = tmp_path / "working" / f"{code}.devtest"
        assert _readonly(raw) and _readonly(tmp_path / "nfc" / f"{code}.devtest"), code
        assert _readonly(working) and raw.read_bytes() == working.read_bytes(), code


def _tiny_tarball(path: Path) -> None:
    """A two-language FLORES-shaped tarball (English + Hindi) for an end-to-end run."""
    files = {
        "flores200_dataset/devtest/eng_Latn.devtest": "In 1971 Dhaka.\nParis 2020.\n",
        "flores200_dataset/devtest/hin_Deva.devtest": "\u095b 1971 ढाका।\nपेरिस 2020.\n",  # precomposed ZA
        "flores200_dataset/metadata_devtest.tsv": "\t".join(pf.METADATA_COLUMNS) + "\nu1\twikinews\tt\tno\tno\nu2\twikinews\tt\tno\tno\n",
        "flores200_dataset/README": "same order\n",
    }
    import io
    with tarfile.open(path, "w:gz") as tar:
        for name, text in files.items():
            data = text.encode("utf-8")
            info = tarfile.TarInfo("./" + name)
            info.size = len(data)
            tar.addfile(info, io.BytesIO(data))


def test_end_to_end_on_tiny_tarball(tmp_path):
    tb = tmp_path / "t.tar.gz"
    _tiny_tarball(tb)
    out = tmp_path / "corpus"
    sha = hashlib.sha256(tb.read_bytes()).hexdigest()
    rc = pf.main(["--tarball", str(tb), "--expected-sha256", sha, "--langs", "eng_Latn", "hin_Deva",
                  "--expected-count", "2", "--outdir", str(out)])
    assert rc == 0
    for sub in ("raw", "working", "nfc"):
        for f in (out / sub).iterdir():
            assert _readonly(f) and b"\r" not in f.read_bytes(), f
    assert (out / "working/hin_Deva.devtest").read_bytes() == (out / "raw/hin_Deva.devtest").read_bytes()
    assert (out / "nfc/hin_Deva.devtest").read_text(encoding="utf-8").startswith("\u091c\u093c")  # NFC decomposed
    with pytest.raises(SystemExit):  # wrong checksum is refused
        pf.main(["--tarball", str(tb), "--expected-sha256", "0" * 64, "--langs", "eng_Latn",
                 "--expected-count", "2", "--outdir", str(tmp_path / "other")])


@needs_corpus
@pytest.mark.skipif(not TARBALL.exists(), reason="original tarball not present locally")
def test_E029_corpus_regenerates_byte_identically(tmp_path):
    out = tmp_path / "flores200"
    rc = pf.main(["--tarball", str(TARBALL),
                  "--expected-sha256", json.loads((CORPUS / "manifest.json").read_text())["tarball"]["sha256"],
                  "--langs", *LANGS, "--expected-count", str(EXPECTED_COUNT), "--outdir", str(out)])
    assert rc == 0
    existing = sorted(p.relative_to(CORPUS) for p in CORPUS.rglob("*") if p.is_file())
    for rel in existing:
        if rel.name == "manifest.json":
            continue  # records the tarball path as passed on the command line; compared below without it
        assert (out / rel).read_bytes() == (CORPUS / rel).read_bytes(), rel
    m_new = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
    m_old = json.loads((CORPUS / "manifest.json").read_text(encoding="utf-8"))
    m_new["tarball"].pop("path"); m_old["tarball"].pop("path")
    assert m_new == m_old


@needs_corpus
@pytest.mark.skipif(not TARBALL.exists(), reason="original tarball not present locally")
def test_E029_raw_equals_tar_members(manifest):
    assert hashlib.sha256(TARBALL.read_bytes()).hexdigest() == manifest["tarball"]["sha256"]
    with tarfile.open(TARBALL) as tar:
        for code in LANGS:
            member = tar.extractfile(f"./flores200_dataset/devtest/{code}.devtest")
            assert member.read() == (CORPUS / "raw" / f"{code}.devtest").read_bytes(), code


@needs_corpus
def test_E030_alignment_offset0_beats_offset1():
    eng = _lines("raw", "eng_Latn")
    for code in LANGS[1:]:
        other = _lines("raw", code)
        xs, ys = [len(s) for s in eng], [len(s) for s in other]
        assert pf.pearson(xs, ys) > 0.85 > 0.2 > pf.pearson(xs[:-1], ys[1:]), code
        rate0, _ = pf.anchor_match_rate(eng, other, 0)
        rate1, _ = pf.anchor_match_rate(eng, other, 1)
        assert rate0 > 0.85 and rate1 < 0.05, (code, rate0, rate1)


@needs_corpus
def test_E031_nfc_counts_and_files():
    expected = {"eng_Latn": 0, "hin_Deva": 93, "mar_Deva": 0, "ben_Beng": 609,
                "kan_Knda": 7, "tam_Taml": 2, "tel_Telu": 1, "mal_Mlym": 4}
    for code, n in expected.items():
        raw, nfc = _lines("raw", code), _lines("nfc", code)
        assert sum(unicodedata.normalize("NFC", s) != s for s in raw) == n, code
        assert nfc == [unicodedata.normalize("NFC", s) for s in raw], code


@needs_corpus
def test_E032_edge_whitespace_is_ascii_space_only():
    expected = {"eng_Latn": 0, "hin_Deva": 18, "mar_Deva": 184, "ben_Beng": 0,
                "kan_Knda": 83, "tam_Taml": 0, "tel_Telu": 30, "mal_Mlym": 0}
    for code, n in expected.items():
        lines = _lines("raw", code)
        edged = [s for s in lines if s != s.strip()]
        assert len(edged) == n, code
        edges = {c for s in edged for c in s[: len(s) - len(s.lstrip())] + s[len(s.rstrip()):]}
        assert edges <= {" "}, (code, edges)


@needs_corpus
def test_E033_metadata_domains():
    rows = [r.split("\t") for r in pf.split_lines(
        (CORPUS / "raw/metadata_devtest.tsv").read_text(encoding="utf-8"))[1:]]
    from collections import Counter
    assert Counter(r[1] for r in rows) == {"wikinews": 341, "wikibooks": 351, "wikivoyage": 320}


# ---------- A1-EXP-003: artifacts that could bias A3 (E-034 to E-036) ----------
import corpus_artifacts as ca  # noqa: E402


def test_E034_csv_escape_detection_hand_checked():
    assert ca.is_csv_wrapped('"ते ""घराघरातील नाव"" आहे."')          # Marathi, CSV-escaped
    assert not ca.is_csv_wrapped('"This is not going to be goodbye."')  # a plain quotation
    assert not ca.is_csv_wrapped('He said "hi".')
    assert ca.csv_unescape('"ते ""नाव"" आहे."') == 'ते "नाव" आहे.'


def test_E030_anchor_confirmation_hand_checked():
    eng = ["In 1971 Dhaka", "Paris 2020", "no anchors here"]
    assert ca.anchor_confirmed("১৯৭১ সালে Dhaka", eng, 0)       # Bengali digits + Latin name
    assert not ca.anchor_confirmed("১৯৭১ সালে Dhaka", eng, 1)
    assert not ca.anchor_confirmed("ಯಾವುದೇ ಸಂಖ್ಯೆ ಇಲ್ಲ", eng, 2)  # Kannada, no anchors


@needs_corpus
def test_E034_E035_artifact_counts():
    expected = {  # code: (csv-escaped lines, codepoints removed by un-escaping, ZWSP count, lines with 2+ spaces)
        "eng_Latn": (0, 0, 2, 0), "hin_Deva": (0, 0, 2, 6), "mar_Deva": (64, 269, 0, 67),
        "ben_Beng": (67, 312, 0, 71), "kan_Knda": (0, 0, 0, 213), "tam_Taml": (60, 255, 10, 75),
        "tel_Telu": (68, 367, 19, 136), "mal_Mlym": (58, 244, 0, 54),
    }
    for code, (wrapped, removed, zwsp, multi) in expected.items():
        lines = _lines("raw", code)
        w = [s for s in lines if ca.is_csv_wrapped(s)]
        assert len(w) == wrapped, code
        assert sum(len(s) - len(ca.csv_unescape(s)) for s in w) == removed, code
        assert sum(s.count("\u200b") for s in lines) == zwsp, code
        assert sum(bool(ca.MULTI_SPACE.search(s)) for s in lines) == multi, code


@needs_corpus
def test_E030_local_alignment_anchor_confirmed_lines():
    eng = _lines("raw", "eng_Latn")
    expected = {"hin_Deva": 198, "mar_Deva": 188, "ben_Beng": 202, "kan_Knda": 202,
                "tam_Taml": 209, "tel_Telu": 242, "mal_Mlym": 182}
    for code, n in expected.items():
        assert sum(ca.anchor_confirmed(s, eng, i) for i, s in enumerate(_lines("raw", code))) == n, code


@needs_corpus
def test_E030_known_blind_spot_adjacent_swap():
    """Documented limit (VER-004): global statistics do not detect an adjacent two-line swap."""
    eng, tam = _lines("raw", "eng_Latn"), _lines("raw", "tam_Taml")
    swapped = tam[:499] + [tam[500], tam[499]] + tam[501:]
    r = pf.pearson([len(s) for s in eng], [len(s) for s in tam])
    r_sw = pf.pearson([len(s) for s in eng], [len(s) for s in swapped])
    assert abs(r - r_sw) < 0.001


@needs_corpus
def test_E031_nfc_mechanisms():
    hin, ben = _lines("raw", "hin_Deva"), _lines("raw", "ben_Beng")
    changed = [s for s in hin if unicodedata.normalize("NFC", s) != s]
    assert sum(any(0x958 <= ord(c) <= 0x95F for c in s) for s in changed) == 92
    assert "फ़्" in hin[329]  # line 330: pha + virama + nukta, reordered by NFC
    assert sum(s.count(c) for s in ben for c in "ড়ঢ়\u09df") == 1373
    assert sum(s.count("ো") + s.count("ৌ") for s in ben) == 24


@needs_corpus
def test_E035_sentences_cluster_by_article():
    rows = pf.split_lines((CORPUS / "raw/metadata_devtest.tsv").read_text(encoding="utf-8"))[1:]
    assert len({r.split("\t")[0] for r in rows}) == 281
