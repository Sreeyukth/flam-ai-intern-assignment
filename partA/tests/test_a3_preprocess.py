"""A3 preprocessing tests: each operation on hand-checked inputs, the variant machinery, and the corpus numbers
recorded in A3-EXP-001 (audit) and A3-EXP-002 (tokenizer probe). Corpus/tokenizer tests skip when absent."""

from __future__ import annotations

import csv
import json
import unicodedata

import pytest

from conftest import REPO, TIKTOKEN_CACHE, load

pp = load(REPO / "submission/partA/scripts/preprocess.py", "preprocess")
SPEC_PATH = REPO / "submission/partA/config/a3_spec.json"
CORPUS = REPO / "submission/partA/data/flores200"
AUDIT = REPO / "submission/partA/results/A3-EXP-003/audit/audit.json"
LANGS = ["eng_Latn", "hin_Deva", "mar_Deva", "ben_Beng", "kan_Knda", "tam_Taml", "tel_Telu", "mal_Mlym"]
needs_corpus = pytest.mark.skipif(not (CORPUS / "raw/eng_Latn.devtest").exists(), reason="corpus not present")


def raw(lang: str) -> list[str]:
    return pp.read_sentences(CORPUS / "raw" / f"{lang}.devtest")


# ---------- operations on hand-checked inputs ----------

def test_csv_escape_detection():
    assert pp.is_csv_escaped('"डॅनीयस म्हणाले, ""आत्ता."""')
    assert not pp.is_csv_escaped('"He said so."')          # a genuine quotation: no doubled quotes
    assert not pp.is_csv_escaped('"ಅವನು [ವೇಲ್ಸ್] ಹೇಳಿದನು."')  # kan devtest-0087 style, genuine
    assert not pp.is_csv_escaped('"a "b" c"')              # lone inner quote: not RFC-4180
    assert not pp.is_csv_escaped('""')
    assert not pp.is_csv_escaped('x')


def test_csv_decode_single_and_double():
    assert pp.csv_decode('"डॅनीयस म्हणाले, ""आत्ता."""') == 'डॅनीयस म्हणाले, "आत्ता."'
    double = '"""""""ఇప్పుడు,"""" అని ఆయన అన్నారు."""'      # tel devtest-0001 shape, escaped twice
    assert pp.csv_depth(double) == 2
    assert pp.csv_decode(double) == '"ఇప్పుడు," అని ఆయన అన్నారు.'
    assert pp.csv_depth("plain") == 0 and pp.csv_decode('"He said so."') == '"He said so."'


def test_csv_decode_depth_cap_and_strict_layers():
    once = '"x ""y"" z"'
    twice = '"' + once.replace('"', '""') + '"'
    thrice = '"' + twice.replace('"', '""') + '"'
    assert pp.csv_decode(twice) == 'x "y" z' and pp.csv_depth(thrice) == 3
    with pytest.raises(ValueError):
        pp.csv_decode(thrice)                     # deeper than MAX_CSV_DEPTH: refused, never decoded further
    with pytest.raises(ValueError):
        pp.csv_layer('"a ""b"" \x1f c"')            # strict cross-check impossible with U+001F present
    with pytest.raises(ValueError):
        pp.csv_layer('"He said so."')             # not an escaped field: a layer is never forced
    assert pp.MAX_CSV_DEPTH == 2


def test_csv_decode_one_step_matches_python_csv_module():
    line = '"""We now have mice,"" he added."'
    assert next(csv.reader([line], delimiter="\t")) == [line[1:-1].replace('""', '"')] == ['"We now have mice," he added.']


def test_nfc_hand_checked():
    assert pp.nfc("\u095b") == "\u091c\u093c"                 # Devanagari za: composition exclusion, NFC decomposes
    assert pp.nfc("\u0cc6\u0cc2\u0cd5") == "\u0ccb"           # Kannada two-part vowel sign composes
    s = "दरवा\u095b\u0947"
    assert pp.nfc(pp.nfc(s)) == pp.nfc(s)


def test_trim_edges_only_ascii_space():
    assert pp.trim_edges("  ಹಣದ.  ") == "ಹಣದ."
    assert pp.trim_edges("\u200bx\u200b") == "\u200bx\u200b"
    assert pp.trim_edges("\u00a0x\u00a0") == "\u00a0x\u00a0"


def test_collapse_spaces_only_ascii_runs():
    assert pp.collapse_spaces("ಆದರೆ ಈಗ  ಡಯಾ   x") == "ಆದರೆ ಈಗ ಡಯಾ x"
    assert pp.collapse_spaces("a \u200b\u200b b") == "a \u200b\u200b b"


def test_remove_zwsp_keeps_zwnj_zwj():
    assert pp.remove_zwsp("యూనిట్\u200bకు") == "యూనిట్కు"
    assert pp.remove_zwsp("ಗುಡ್\u200cಬೈ क्\u200d") == "ಗುಡ್\u200cಬೈ क्\u200d"


def test_apply_ops_uses_fixed_order_and_rejects_bad_names():
    s = '"""x"" said.  "'
    assert pp.apply_ops(s, ["trim_edges", "csv_decode"]) == pp.apply_ops(s, ["csv_decode", "trim_edges"]) == '"x" said.'
    assert pp.trim_edges(pp.csv_decode(s)) != pp.csv_decode(pp.trim_edges(s))  # why csv_decode runs first
    with pytest.raises(ValueError):
        pp.apply_ops("x", ["lowercase"])
    with pytest.raises(ValueError):
        pp.apply_ops("x", ["nfc", "nfc"])


def test_read_sentences_refuses_cr_and_missing_final_newline(tmp_path):
    (tmp_path / "a").write_bytes(b"x\r\ny\n")
    (tmp_path / "b").write_bytes(b"x\ny")
    for name in ("a", "b"):
        with pytest.raises(ValueError):
            pp.read_sentences(tmp_path / name)


def test_spec_variants_are_valid_and_one_factor():
    spec = pp.load_spec(SPEC_PATH)
    v = {k: set(x["ops"]) for k, x in spec["variants"].items()}
    primary = v[spec["primary_variant"]]
    assert primary == {"csv_decode", "nfc", "trim_edges"}
    for name in ("S1_no_nfc", "S2_no_csv_decode", "S3_edges_kept", "S4_spaces_collapsed", "S5_zwsp_removed"):
        assert len(v[name] ^ primary) == 1, name  # each sensitivity variant differs from P by one operation
    assert v["S3_edges_kept"] - v["S6_serialized_untrimmed"] == {"csv_decode"}  # pure serialization contrast
    assert v["S3_edges_kept"] ^ v["S6_serialized_untrimmed"] == {"csv_decode"}


def test_spec_rejects_unknown_op(tmp_path):
    spec = json.loads(SPEC_PATH.read_text(encoding="utf-8"))
    spec["variants"]["bad"] = {"ops": ["lowercase"]}
    (tmp_path / "s.json").write_text(json.dumps(spec), encoding="utf-8")
    with pytest.raises(ValueError):
        pp.load_spec(tmp_path / "s.json")


# ---------- corpus numbers (A3-EXP-001) ----------

@needs_corpus
def test_E036_double_csv_escaping():
    depth2 = {lang: sum(pp.csv_depth(s) == 2 for s in raw(lang)) for lang in LANGS}
    assert depth2 == {"eng_Latn": 0, "hin_Deva": 0, "mar_Deva": 0, "ben_Beng": 5, "kan_Knda": 0,
                      "tam_Taml": 1, "tel_Telu": 17, "mal_Mlym": 0}
    assert max(pp.csv_depth(s) for lang in LANGS for s in raw(lang)) == 2
    eng = raw("eng_Latn")
    once = full = n = 0
    for lang in ("ben_Beng", "tam_Taml", "tel_Telu"):
        for i, s in enumerate(raw(lang)):
            if pp.csv_depth(s) == 2:
                n += 1
                once += s[1:-1].replace('""', '"').count('"') == eng[i].count('"')
                full += pp.csv_decode(s).count('"') == eng[i].count('"')
    assert (n, once, full) == (23, 0, 20)


@needs_corpus
def test_E034_escaping_is_exactly_the_quote_bearing_lines():
    for lang in ("mar_Deva", "ben_Beng", "tam_Taml", "tel_Telu", "mal_Mlym"):
        lines = raw(lang)
        assert {i for i, s in enumerate(lines) if '"' in s} == {i for i, s in enumerate(lines) if pp.is_csv_escaped(s)}
    for lang in ("eng_Latn", "hin_Deva", "kan_Knda"):
        assert not any(pp.is_csv_escaped(s) for s in raw(lang))


@needs_corpus
def test_E034_blind_csv_module_decode_would_corrupt_genuine_quotes():
    """Figures depend on csv settings (VER-005): default strict=False and a delimiter absent from the text."""
    def wrongly_changed(lang, strict=False):
        changed = errors = 0
        for s in raw(lang):
            if pp.is_csv_escaped(s):
                continue
            try:
                changed += next(csv.reader([s], delimiter="\t", strict=strict)) != [s]
            except csv.Error:
                errors += 1
        return changed, errors
    assert (wrongly_changed("eng_Latn"), wrongly_changed("kan_Knda")) == ((7, 0), (12, 0))
    assert (wrongly_changed("eng_Latn", True), wrongly_changed("kan_Knda", True)) == ((3, 4), (2, 10))


@needs_corpus
def test_E037_edge_spaces_after_decoding():
    trailing = {lang: sum(pp.csv_decode(s).endswith(" ") for s in raw(lang)) for lang in LANGS}
    assert trailing == {"eng_Latn": 0, "hin_Deva": 16, "mar_Deva": 192, "ben_Beng": 15, "kan_Knda": 73,
                        "tam_Taml": 12, "tel_Telu": 24, "mal_Mlym": 6}
    for lang in LANGS:  # only ASCII spaces sit at the edges
        assert all(s.strip(" ") == s.strip(" ").strip() for s in raw(lang))


IN_DESIGN = {  # op: {lang: (sentences changed, net code points)} at the op's design position (A3-EXP-001)
    "csv_decode": {"mar_Deva": (64, -281), "ben_Beng": (67, -349), "tam_Taml": (60, -275),
                   "tel_Telu": (68, -436), "mal_Mlym": (58, -253)},
    "nfc": {"hin_Deva": (93, 122), "ben_Beng": (609, 1349), "kan_Knda": (7, -13), "tam_Taml": (2, -2),
            "tel_Telu": (1, -5), "mal_Mlym": (4, -4)},
    "trim_edges": {"hin_Deva": (18, -21), "mar_Deva": (194, -213), "ben_Beng": (15, -15), "kan_Knda": (83, -100),
                   "tam_Taml": (12, -14), "tel_Telu": (32, -38), "mal_Mlym": (6, -9)},
    "collapse_spaces": {"hin_Deva": (6, -6), "mar_Deva": (57, -79), "ben_Beng": (71, -80), "kan_Knda": (208, -377),
                        "tam_Taml": (74, -98), "tel_Telu": (136, -238), "mal_Mlym": (54, -68)},
    "remove_zwsp": {"eng_Latn": (1, -2), "hin_Deva": (1, -2), "tam_Taml": (5, -10), "tel_Telu": (17, -19)},
}
PAIRS = {"csv_decode": ("S2_no_csv_decode", "P_primary"), "nfc": ("S1_no_nfc", "P_primary"),
         "trim_edges": ("S3_edges_kept", "P_primary"), "collapse_spaces": ("P_primary", "S4_spaces_collapsed"),
         "remove_zwsp": ("P_primary", "S5_zwsp_removed")}


@needs_corpus
def test_per_operation_counts_at_design_position():
    spec = pp.load_spec(SPEC_PATH)
    for op, (va, vb) in PAIRS.items():
        for lang in LANGS:
            a = pp.apply_variant(raw(lang), spec["variants"][va]["ops"])
            b = pp.apply_variant(raw(lang), spec["variants"][vb]["ops"])
            changed = [i for i in range(len(a)) if a[i] != b[i]]
            got = (len(changed), sum(len(b[i]) - len(a[i]) for i in changed))
            assert got == IN_DESIGN[op].get(lang, (0, 0)), (op, lang)


@needs_corpus
def test_only_csv_decode_and_trim_edges_do_not_commute():
    names = list(pp.OP_ORDER)
    bad = set()
    for lang in LANGS:
        for i, a in enumerate(names):
            for b in names[i + 1:]:
                if any(pp.OPS[b](pp.OPS[a](s)) != pp.OPS[a](pp.OPS[b](s)) for s in raw(lang)):
                    bad.add((a, b))
    assert bad == {("csv_decode", "trim_edges")}


@needs_corpus
def test_variant_hashes_match_recorded_audit():
    """Pins every variant's text: any change to an operation or the spec changes a hash and fails here."""
    recorded = json.loads(AUDIT.read_text(encoding="utf-8"))["variant_sha256"]
    assert pp.variant_hashes(pp.load_spec(SPEC_PATH), CORPUS) == {k: recorded[k] for k in sorted(recorded)}
    assert recorded["V0_raw"]["eng_Latn"] == recorded["P_primary"]["eng_Latn"] != recorded["S5_zwsp_removed"]["eng_Latn"]


SERIALIZATION = {  # lang: (combined S2->P, pure decode S6->S3, exposed whitespace) as (sentences, net cp)
    "mar_Deva": ((64, -281), (64, -269), (10, -12)), "ben_Beng": ((67, -349), (67, -334), (15, -15)),
    "tam_Taml": ((60, -275), (60, -261), (12, -14)), "tel_Telu": ((68, -436), (68, -433), (2, -3)),
    "mal_Mlym": ((58, -253), (58, -244), (6, -9)),
}


@needs_corpus
def test_E041_serialization_vs_exposed_whitespace():
    spec = pp.load_spec(SPEC_PATH)

    def eff(va, vb, lang):
        a = pp.apply_variant(raw(lang), spec["variants"][va]["ops"])
        b = pp.apply_variant(raw(lang), spec["variants"][vb]["ops"])
        ch = [i for i in range(len(a)) if a[i] != b[i]]
        return len(ch), sum(len(b[i]) - len(a[i]) for i in ch)

    for lang in LANGS:
        comb, pure, exposed = SERIALIZATION.get(lang, ((0, 0), (0, 0), (0, 0)))
        assert eff("S2_no_csv_decode", "P_primary", lang) == comb, lang
        assert eff("S6_serialized_untrimmed", "S3_edges_kept", lang) == pure, lang
        # independent route: count the edge spaces hidden inside escaped lines directly
        hidden = [len(d) - len(d.strip(" ")) for d in (pp.csv_decode(s) for s in raw(lang) if pp.is_csv_escaped(s))]
        assert (sum(h > 0 for h in hidden), -sum(hidden)) == exposed, lang
        assert comb[1] == pure[1] + exposed[1], lang
    recorded = json.loads(AUDIT.read_text(encoding="utf-8"))["serialization_decomposition"]
    assert recorded["tel_Telu"]["exposed_whitespace"] == {"sentences": 2, "codepoints": -3}


@needs_corpus
def test_E035_article_clusters():
    a = json.loads(AUDIT.read_text(encoding="utf-8"))["clusters"]
    assert a == {"sentences": 1012, "articles": 281, "each_article_contiguous": True,
                 "size_distribution": {"1": 1, "2": 49, "3": 85, "4": 75, "5": 68, "6": 3}}


# ---------- tokenizer-native behaviour (A3-EXP-002), skipped when tokenizers are not cached ----------

def _xlmr():
    pytest.importorskip("transformers")
    from transformers import AutoTokenizer
    try:
        return AutoTokenizer.from_pretrained("FacebookAI/xlm-roberta-base",
                                             revision="e73636d4f797dec63c3081bb6ed5c7b0bb3f2089", local_files_only=True)
    except OSError:
        pytest.skip("xlm-roberta-base tokenizer not cached")


def test_E038_xlmr_native_normalization():
    tok = _xlmr()
    norm = tok.backend_tokenizer.normalizer
    assert norm.normalize_str("ಗುಡ್\u200cಬೈ") == "ಗುಡ್ ಬೈ"          # ZWNJ becomes a space
    assert norm.normalize_str("యూనిట్\u200bకు") == "యూనిట్ కు"        # ZWSP becomes a space
    assert norm.normalize_str("दरवा\u095b\u0947") == norm.normalize_str("दरवा\u091c\u093c\u0947")  # nukta forms unified
    n = lambda s: len(tok(s, add_special_tokens=False)["input_ids"])  # noqa: E731
    assert n(" సినిమా నుండి ") == n("సినిమా నుండి")                   # edge spaces: no effect
    assert n("ಆದರೆ ಈಗ  ಡಯಾ") == n("ಆದರೆ ಈಗ ಡಯಾ")                     # repeated spaces: no effect
    for c in ("\u200d", "\u00a0", "\t", "\ufeff"):                  # also mapped to a space (VER-005)
        assert norm.normalize_str("a" + c + "b") == "a b"
    if (CORPUS / "raw/tel_Telu.devtest").exists():                   # ZWSP removal is not neutral for XLM-R
        spec = pp.load_spec(SPEC_PATH)
        tel = raw("tel_Telu")
        p_ = pp.apply_variant(tel, spec["variants"]["P_primary"]["ops"])
        s5 = pp.apply_variant(tel, spec["variants"]["S5_zwsp_removed"]["ops"])
        assert sum(n(b) - n(a) for a, b in zip(p_, s5) if a != b) == -4


@pytest.mark.skipif(not TIKTOKEN_CACHE.exists(), reason="tiktoken cache missing")
def test_E039_byte_bpe_effects_have_both_signs(monkeypatch):
    monkeypatch.setenv("TIKTOKEN_CACHE_DIR", str(TIKTOKEN_CACHE))
    tiktoken = pytest.importorskip("tiktoken")
    o200k, gpt2 = tiktoken.get_encoding("o200k_base"), tiktoken.get_encoding("gpt2")
    n = lambda e, s: len(e.encode_ordinary(s))  # noqa: E731
    assert n(o200k, "సినిమా నుండి") - n(o200k, " సినిమా నుండి") == 3   # trimming a leading space adds tokens
    assert n(o200k, "संबध नाही.") - n(o200k, "संबध नाही. ") == -1      # trimming a trailing space removes one
    assert n(gpt2, unicodedata.normalize("NFC", "दरवा\u095b\u0947")) - n(gpt2, "दरवा\u095b\u0947") == 2  # NFC adds (hin)
    for e in (o200k, gpt2):
        for s in ("ಗುಡ್\u200cಬೈ", "यूनिट\u200b", " x  y "):
            assert e.decode(e.encode_ordinary(s)) == s  # byte-level BPE is lossless: no native normalization


@needs_corpus
def test_E040_telugu_zwsp_after_virama_merges_graphemes():
    regex = pytest.importorskip("regex")
    tel = raw("tel_Telu")
    after_virama = sum(s[j - 1] == "్" for s in tel for j, c in enumerate(s) if c == "\u200b")
    g = lambda s: len(regex.findall(r"\X", s))  # noqa: E731
    drop = sum(g(s) - g(pp.remove_zwsp(s)) for s in tel)
    assert (sum(s.count("\u200b") for s in tel), after_virama, drop) == (19, 17, 34)
    zw = {lang: (sum(s.count("\u200c") for s in raw(lang)), sum(s.count("\u200d") for s in raw(lang))) for lang in LANGS}
    assert zw["kan_Knda"] == (458, 70) and zw["mal_Mlym"] == (302, 147) and zw["tel_Telu"] == (228, 0)
