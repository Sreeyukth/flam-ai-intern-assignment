"""Tests for the experimental A3 IndicBERT extension (A3-EXP-005, ledger E-027, E-080, E-081, E-082).

Tokenizer-dependent tests skip cleanly when the gated IndicBERT files are not in the local Hugging Face
cache. Result-pinning tests skip when the A3-EXP-005 results are absent.
"""

from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
SCRIPTS = ROOT / "submission/partA/scripts"
sys.path.insert(0, str(SCRIPTS))
import a3_indicbert as ai  # noqa: E402
import a3_indicbert_crosscheck as ac  # noqa: E402

SPEC = json.loads((ROOT / "submission/partA/config/a3_spec.json").read_text(encoding="utf-8"))
RES = ROOT / "submission/partA/results"
BENCH = RES / "A3-EXP-005a-r2/bench/benchmark_indicbert.json"
BOOT = RES / "A3-EXP-005b/boot/bootstrap.json"
BOOT_BASE = RES / "A3-EXP-004b/boot/bootstrap.json"
CROSS = RES / "A3-EXP-005c/cross/crosscheck.json"


def _load(keep_accents: bool) -> dict:
    try:
        return ai.load_indicbert(SPEC, keep_accents=keep_accents)
    except Exception as exc:  # gated files not cached, or offline without them
        pytest.skip(f"IndicBERT tokenizer not cached: {exc}")


@pytest.fixture(scope="module")
def keep() -> dict:
    return _load(True)


@pytest.fixture(scope="module")
def default() -> dict:
    return _load(False)


@pytest.fixture(scope="module")
def sp():
    try:
        import sentencepiece as spm
        from huggingface_hub import hf_hub_download
        x = SPEC["tokenizers"]["indic-bert"]
        return spm.SentencePieceProcessor(model_file=hf_hub_download(x["id"], "spiece.model", revision=x["revision"],
                                                                     local_files_only=True))
    except Exception as exc:
        pytest.skip(f"IndicBERT spiece.model not cached: {exc}")


# --- pure functions, hand-checked --------------------------------------------------------------

def test_combining_marks_hand_checked():
    # भारत: one Mc (U+093E AA); क्: one Mn (U+094D virama); ಕನ್ನಡ ಭಾಷೆ: Mn virama, Mc AA, Mn E
    assert ai.combining_marks("भारत") == {"Mn": 0, "Mc": 1}
    assert ai.combining_marks("क्") == {"Mn": 1, "Mc": 0}
    assert ai.combining_marks("ಕನ್ನಡ ಭಾಷೆ") == {"Mn": 2, "Mc": 1}
    assert ai.combining_marks("") == {"Mn": 0, "Mc": 0}


def test_summarize_normalizer_hashes_blob():
    s = ai.summarize_normalizer('Lowercase(), Precompiled(precompiled_charsmap="QUJD")')
    assert "QUJD" not in s and "precompiled_charsmap=<sha256 " in s and s.startswith("Lowercase(), ")


def test_merge_rows_rejects_mismatched_denominators(tmp_path):
    base = tmp_path / "b.csv"
    base.write_text("variant,lang,sentence_id,article,bytes,graphemes,words,gpt2\nV,eng,devtest-0001,0,5,5,1,1\n",
                    encoding="utf-8")
    ok = [{"variant": "V", "lang": "eng", "sentence_id": "devtest-0001", "article": 0, "bytes": 5, "graphemes": 5,
           "words": 1, "indic-bert": 2}]
    assert ai.merge_rows(base, ok)[0]["indic-bert"] == 2
    bad = [dict(ok[0], bytes=6)]
    with pytest.raises(ValueError, match="bytes"):
        ai.merge_rows(base, bad)


def test_crosscheck_front_steps_hand_checked():
    assert ac.hf_front("``Delhi''") == '"delhi"'
    assert ac.strip_marks("भारत") == "भरत"


# --- tokenizer behaviour (skips if not cached) ------------------------------------------------

def test_E027_default_settings_delete_vowel_signs_original_vs_fixed(keep, default):
    s = "भारत में विकास"
    assert default["decode"](default["content"](s)) == "भरत म वकस"  # library default: marks deleted
    assert keep["decode"](keep["content"](s)) == s                     # keep_accents=True: preserved
    k = "ಕನ್ನಡ ಭಾಷೆ"
    assert ai.combining_marks(default["decode"](default["content"](k))) == {"Mn": 0, "Mc": 0}
    assert keep["decode"](keep["content"](k)) == k


def test_special_tokens_add_cls_and_sep(keep):
    s = "தமிழ் மொழி"
    content, full = keep["content"](s), keep["with_specials"](s)
    assert len(full) - len(content) == 2 and full[1:-1] == content


def test_empty_input(keep):
    assert keep["content"]("") == []
    assert len(keep["with_specials"]("")) == 2


def test_deterministic_across_calls_and_loads(keep):
    s = "ಬೆಂಗಳೂರು ಕರ್ನಾಟಕದ ರಾಜಧಾನಿ"
    again = ai.load_indicbert(SPEC, keep_accents=True)
    assert keep["content"](s) == keep["content"](s) == again["content"](s)


def test_E081_zwnj_and_zwj_become_spaces(keep):
    s = "ಕನ್\u200cನಡ"
    ns = keep["normalize"](s)
    assert "\u200c" not in ns and " " in ns
    z = ai.zw_effects([s, "മല\u200dയാളം"], keep)
    assert z["U+200C"]["normalizer_outcome"] == {"kept": 0, "to_space": 1, "unaccounted": 0}
    assert z["U+200D"]["normalizer_outcome"] == {"kept": 0, "to_space": 1, "unaccounted": 0}


def test_lowercasing_applies_to_latin_inside_indic_text(keep):
    assert keep["normalize"]("दिल्ली Delhi") == "दिल्ली delhi"


def test_roundtrip_categories(keep):
    rt = ai.roundtrip(["भारत", "Delhi", "ಕನ್\u200cನಡ"], keep)
    assert rt == {"exact": 1, "equals_own_normalization": 2, "other": 0}


def test_E082_split_vowel_sign_hf_vs_sentencepiece_original_vs_fixed(keep, sp):
    split, composed = "ಕೇಳಿ", "ಕೇಳಿ"  # ಕೇಳಿ, two forms
    assert len(keep["content"](split)) == 3 and len(sp.encode(split)) == 1   # HF leaves it split
    import unicodedata
    assert unicodedata.normalize("NFC", split) == composed
    assert len(keep["content"](unicodedata.normalize("NFC", split))) == 1    # NFC first: both agree


# --- stored results (skip if absent) -----------------------------------------------------------

def _json(path: Path) -> dict:
    if not path.exists():
        pytest.skip(f"{path.name} not present")
    return json.loads(path.read_text(encoding="utf-8"))


def test_E080_primary_totals_and_checks_pinned():
    b = _json(BENCH)
    want = {"eng_Latn": 30363, "hin_Deva": 32272, "mar_Deva": 28716, "ben_Beng": 27774, "kan_Knda": 27455,
            "tam_Taml": 28097, "tel_Telu": 27245, "mal_Mlym": 27682}
    assert {l: b["totals"]["P_primary"][l]["indic-bert"] for l in want} == want
    assert b["checks"] == {"roundtrip_failures": {}, "over_max_len": 0, "special_overhead_values": {"2": 64768}}
    assert b["tokenizer"]["keep_accents"] is True and b["tokenizer"]["revision"].startswith("4842dd25")


def test_E027_marks_preserved_with_keep_accents_and_deleted_by_default():
    b = _json(BENCH)
    for lang, sc in b["settings_comparison_primary"].items():
        assert sc["keep_accents_true"]["marks_after_decode"] == {k: v for k, v in sc["marks_in_text"].items() if v} \
            or sc["marks_in_text"] == {"Mn": 0, "Mc": 0}
        assert sum(sc["library_default"]["marks_after_decode"].values()) == 0


def test_E080_parity_points_pinned():
    m = _json(BOOT)["metrics"]
    want = {"hin_Deva": 1.063, "mar_Deva": 0.946, "ben_Beng": 0.915, "kan_Knda": 0.904, "tam_Taml": 0.925,
            "tel_Telu": 0.897, "mal_Mlym": 0.912}
    for lang, v in want.items():
        assert m[f"parity|P_primary|{lang}|indic-bert"]["point"] == pytest.approx(v, abs=5e-4)


def test_adding_indicbert_leaves_existing_bootstrap_unchanged():
    base, new = _json(BOOT_BASE)["metrics"], _json(BOOT)["metrics"]
    assert len(base) == 1752 and all(new[k] == v for k, v in base.items())


def test_E082_crosscheck_disagrees_only_on_variants_without_nfc():
    c = _json(CROSS)
    assert c["variant_text_hashes_match_audit"] and c["bootstrap_same_seed_ci_max_abs_diff"] == 0.0
    cells = {d["cell"].split("/")[0] for d in c["token_totals_differences"]}
    assert cells == {"V0_raw", "S1_no_nfc"} and len(c["token_totals_differences"]) == 10
    assert all(d["crosscheck"] < d["benchmark"] for d in c["token_totals_differences"])


# --- VER-014 corrections: behaviour reproduced on the frozen corpus (skip if not cached) -------

import preprocess as pp  # noqa: E402  (frozen A3 preprocessing; builds the variant texts)

CORPUS = ROOT / "submission/partA/data/flores200/raw"
AUDIT = RES / "A3-EXP-003/audit/audit.json"
LANGS = ["eng_Latn", "hin_Deva", "mar_Deva", "ben_Beng", "kan_Knda", "tam_Taml", "tel_Telu", "mal_Mlym"]


def _variant(name: str, lang: str) -> list[str]:
    """Variant text built with the frozen ops and checked against the A3-EXP-003 audit hash."""
    path = CORPUS / f"{lang}.devtest"
    if not path.exists() or not AUDIT.exists():
        pytest.skip("frozen corpus or audit not present")
    lines = pp.apply_variant(pp.read_sentences(path), SPEC["variants"][name]["ops"])
    assert pp.text_sha256(lines) == json.loads(AUDIT.read_text(encoding="utf-8"))["variant_sha256"][name][lang]
    return lines


def test_E082_quote_rewrite_changes_ids_not_counts_original_vs_fixed(keep, sp):
    # transformers rewrites '' and two backticks to "; SentencePiece keeps them (VER-014 correction 3)
    assert keep["normalize"]("``x''") == '"x"'
    assert len(keep["content"]("''x''")) == 3 and len(sp.encode("''x''")) == 3          # same count ...
    assert keep["content"]("''x''") != sp.encode("''x''")                               # ... different ids
    assert len(keep["content"]("``x``")) == 3 and len(sp.encode("``x``")) == 4          # counts can differ too
    # corpus: in P_primary (NFC) the ids differ in exactly 5 sentences, all with '' or ``, counts equal
    # (original claim "zero in every NFC variant" holds for counts only)
    differ = {}
    for lang in LANGS:
        for i, s in enumerate(_variant("P_primary", lang), start=1):
            hf, ref = keep["content"](s), sp.encode(s.lower())
            if hf != ref:
                differ[(lang, i)] = (len(hf), len(ref), "''" in s or "``" in s)
    assert sorted(differ) == [("mal_Mlym", 49), ("mal_Mlym", 520), ("mar_Deva", 334), ("mar_Deva", 344),
                              ("mar_Deva", 533)]
    assert all(h == r and quote for h, r, quote in differ.values())


def test_E082_unk_only_from_hf_on_non_nfc_text(keep, sp):
    # VER-014 correction 4: on non-NFC text transformers leaves U+09D7 / U+0C56 alone, which is <unk>;
    # SentencePiece joins them with the preceding sign into a known character
    unk = sp.unk_id()
    assert keep["content"]("কৌ")[-1] == unk and unk not in sp.encode("কৌ")
    assert keep["content"]("కై")[-1] == unk and unk not in sp.encode("కై")
    extra = {}
    for name in ("V0_raw", "S1_no_nfc", "P_primary"):
        for lang in LANGS:
            text = _variant(name, lang)
            n = sum(keep["content"](s).count(unk) - sp.encode(s.lower()).count(unk) for s in text)
            if n:
                extra[(name, lang)] = n
    assert extra == {("V0_raw", "ben_Beng"): 2, ("V0_raw", "tel_Telu"): 5,
                     ("S1_no_nfc", "ben_Beng"): 2, ("S1_no_nfc", "tel_Telu"): 5}


def test_E080_counts_assume_lowercasing(keep, sp):
    # The pre-registered setting lowercases (do_lower_case default True). SentencePiece's own nmt_nfkc does
    # not, so it matches transformers only on lowercased input; without it English differs.
    assert keep["normalize"]("Delhi") == "delhi" and sp.encode("Delhi") != sp.encode("delhi")
    eng = _variant("P_primary", "eng_Latn")
    hf = sum(len(keep["content"](s)) for s in eng)
    assert hf == 30363 == sum(len(sp.encode(s.lower())) for s in eng)
    assert sum(len(sp.encode(s)) for s in eng) == 29671


def test_E082_max_relative_difference_is_0_1008_percent_original_vs_fixed(keep, sp):
    # transformers minus SentencePiece (lowercased), relative to SentencePiece, per S1_no_nfc language
    rel = {}
    for lang in LANGS:
        text = _variant("S1_no_nfc", lang)
        hf = sum(len(keep["content"](s)) for s in text)
        ref = sum(len(sp.encode(s.lower())) for s in text)
        rel[lang] = (hf - ref, ref)
    lang = max(rel, key=lambda k: rel[k][0] / rel[k][1])
    diff, ref = rel[lang]
    assert (lang, diff, ref) == ("ben_Beng", 28, 27774)
    pct = 100 * diff / ref
    assert not pct <= 0.10                     # original wording "<= 0.10%" is false
    assert round(pct, 4) == 0.1008             # corrected wording
