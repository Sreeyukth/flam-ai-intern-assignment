"""Unit tests for the A3 benchmark and bootstrap (hand-checked tiny inputs; no tokenizer needed)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pytest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
import a3_benchmark as bm  # noqa: E402
import a3_bootstrap as bs  # noqa: E402
import preprocess as pp  # noqa: E402


# ---- denominators -------------------------------------------------------------------------------

def test_denominators_devanagari_and_tamil():
    hin = "नमस्ते"          # न म स ् त े : 6 code points x 3 bytes
    assert bm.utf8_bytes(hin) == 18
    assert bm.graphemes(hin) == 3          # न | म | स्ते  (conjunct joins under GB9c, Unicode 15.1+)
    tam = "தமிழ்"           # த ம ி ழ ் : 5 code points
    assert bm.utf8_bytes(tam) == 15
    assert bm.graphemes(tam) == 3          # த | மி | ழ்
    assert bm.whitespace_words(" a  b ") == 2
    assert bm.utf8_bytes("ab") == 2 and bm.graphemes("ab") == 2


def test_normalizer_changes_counts_replaced_code_points():
    assert bm.normalizer_changes("a\u200bb", "a b") == {"U+200B": 1}
    assert bm.normalizer_changes("x\u00a0y\u00a0", "x y ") == {"U+00A0": 2}
    assert bm.normalizer_changes("same", "same") == {}
    assert bm.normalizer_changes("ab", "aXb") == {}        # a pure insertion replaces no source code point


# ---- inputs: article index and the variant hash gate ------------------------------------------------

def _write(path: Path, lines: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(("\n".join(lines) + "\n").encode("utf-8"))


def test_article_index_numbers_by_first_appearance_and_refuses_gaps(tmp_path):
    _write(tmp_path / "raw" / "metadata_devtest.tsv", ["URL\tdomain", "u1\tx", "u1\tx", "u2\tx"])
    assert bm.article_index(tmp_path, 3) == [0, 0, 1]
    with pytest.raises(ValueError, match="metadata has"):
        bm.article_index(tmp_path, 4)
    _write(tmp_path / "raw" / "metadata_devtest.tsv", ["URL\tdomain", "u1\tx", "u2\tx", "u1\tx"])
    with pytest.raises(ValueError, match="contiguous"):
        bm.article_index(tmp_path, 3)


def _toy_spec() -> dict:
    return {"languages": ["eng_Latn"], "corpus": {"sentences_per_language": 2},
            "variants": {"V0_raw": {"ops": []}, "P_primary": {"ops": ["trim_edges"]}}}


def test_build_variants_passes_on_matching_hash_and_refuses_a_mismatch(tmp_path):
    lines = ["a ", "b"]
    _write(tmp_path / "raw" / "eng_Latn.devtest", lines)
    audit = {"variant_sha256": {"V0_raw": {"eng_Latn": pp.text_sha256(lines)},
                                "P_primary": {"eng_Latn": pp.text_sha256(["a", "b"])}}}
    out = bm.build_variants(_toy_spec(), tmp_path, audit)
    assert out["P_primary"]["eng_Latn"] == ["a", "b"]
    audit["variant_sha256"]["P_primary"]["eng_Latn"] = pp.text_sha256(["a ", "b"])
    with pytest.raises(ValueError, match="SHA-256"):
        bm.build_variants(_toy_spec(), tmp_path, audit)


def test_count_all_records_specials_and_refuses_over_length():
    toy = {"t": {"content": lambda s: list(s), "with_specials": lambda s: [0] + list(s) + [0],
                 "roundtrip": None, "normalize": None, "max_len": 5, "identity": {}}}
    rows, checks = bm.count_all({"P_primary": {"eng_Latn": ["ab", "c"]}}, toy, [0, 0])
    assert [r["t"] for r in rows] == [2, 1]
    assert checks["t"]["special_overhead_values"] == {"2": 2}
    toy["t"]["max_len"] = 3                           # "ab" + 2 specials = 4 > 3
    with pytest.raises(RuntimeError, match="model_max_length"):
        bm.count_all({"P_primary": {"eng_Latn": ["ab", "c"]}}, toy, [0, 0])


# ---- bootstrap ---------------------------------------------------------------------------------

def test_draw_weights_rows_sum_to_units_and_are_seed_reproducible():
    w1 = bs.draw_weights(np.random.default_rng(7), 5, 100)
    w2 = bs.draw_weights(np.random.default_rng(7), 5, 100)
    assert w1.shape == (100, 5) and (w1.sum(axis=1) == 5).all()
    assert np.array_equal(w1, w2)


def test_weighted_article_sums_equal_explicit_resampling():
    """Independent route: W @ A must equal concatenating the drawn articles' sentences and summing."""
    X = np.array([[1, 10], [2, 20], [3, 30], [4, 40], [5, 50]])
    art = np.array([0, 0, 1, 2, 2])
    A = bs.article_sums(X, art)
    assert A.tolist() == [[3, 30], [3, 30], [9, 90]]
    rng_a, rng_b = np.random.default_rng(11), np.random.default_rng(11)
    W = bs.draw_weights(rng_a, 3, 50)
    idx = rng_b.integers(0, 3, size=(50, 3))          # the same draws, consumed the same way
    for r in range(50):
        explicit = sum(X[art == a].sum(axis=0) for a in idx[r])
        assert (W[r] @ A).tolist() == explicit.tolist()


def test_percentile_ci_matches_numpy_linear():
    s = np.arange(101, dtype=float)[:, None]
    lo, hi = bs.percentile_ci(s, 0.95)
    assert lo[0] == 2.5 and hi[0] == 97.5


def _cols(variants, langs, toks):
    return np.array([(v, l, m) for v in variants for l in langs for m in list(bs.DENOMS) + toks], dtype=object)


def test_compute_metrics_hand_values():
    variants = ["P_primary", "S2_no_csv_decode", "S3_edges_kept", "S6_serialized_untrimmed"]
    langs, toks = ["eng_Latn", "hin_Deva"], ["t"]
    cols = _cols(variants, langs, toks)
    vals = {  # (bytes, graphemes, words, tokens)
        ("P_primary", "eng_Latn"): (100, 100, 20, 25), ("P_primary", "hin_Deva"): (300, 90, 22, 100),
        ("S2_no_csv_decode", "eng_Latn"): (100, 100, 20, 25), ("S2_no_csv_decode", "hin_Deva"): (310, 95, 22, 108),
        ("S3_edges_kept", "eng_Latn"): (100, 100, 20, 25), ("S3_edges_kept", "hin_Deva"): (301, 91, 22, 101),
        ("S6_serialized_untrimmed", "eng_Latn"): (100, 100, 20, 25),
        ("S6_serialized_untrimmed", "hin_Deva"): (311, 96, 22, 107),
    }
    S = np.array([[vals[(v, l)][list(bs.DENOMS).index(m)] if m in bs.DENOMS else vals[(v, l)][3]
                   for v, l, m in cols]], dtype=float)
    m = bs.compute_metrics(S, cols, variants, langs, toks, "eng_Latn", "P_primary")
    assert m["parity|P_primary|hin_Deva|t"][0] == 4.0
    assert m["per_words|P_primary|hin_Deva|t"][0] == pytest.approx(100 / 22)
    assert m["per_bytes|P_primary|hin_Deva|t"][0] == pytest.approx(1 / 3)
    assert m["delta_abs|S2_no_csv_decode|hin_Deva|t"][0] == 8
    assert m["delta_rel|S2_no_csv_decode|hin_Deva|t"][0] == pytest.approx(0.08)
    assert m["delta_parity|S2_no_csv_decode|hin_Deva|t"][0] == pytest.approx(108 / 25 - 4.0)
    assert m["e041_combined|hin_Deva|t"][0] == -8        # P - S2
    assert m["e041_pure_decode|hin_Deva|t"][0] == -6     # S3 - S6
    assert m["e041_exposed_ws|hin_Deva|t"][0] == -2


def test_load_matrix_roundtrips_benchmark_csv(tmp_path):
    rows = []
    for v in ("P_primary", "V0_raw"):
        for l in ("eng_Latn", "hin_Deva"):
            for i, a in ((0, 0), (1, 1)):
                rows.append({"variant": v, "lang": l, "sentence_id": f"devtest-{i + 1:04d}", "article": a,
                             "bytes": 10 + i, "graphemes": 5 + i, "words": 2 + i, "t": 3 + i + (l == "hin_Deva")})
    bm.write_csv(rows, tmp_path / "ps.csv")
    X, art, cols = bs.load_matrix(tmp_path / "ps.csv", ["P_primary", "V0_raw"], ["eng_Latn", "hin_Deva"], ["t"])
    assert X.shape == (2, 16) and art.tolist() == [0, 1]
    j = {tuple(c): k for k, c in enumerate(cols)}
    assert X[:, j[("V0_raw", "hin_Deva", "t")]].tolist() == [4, 5]
    assert (tmp_path / "ps.csv").read_bytes().count(b"\r") == 0


# ---- measured A3-EXP-004 numbers (pinned; skip when the results are not present) -------------------

RESULTS = Path(__file__).resolve().parents[1] / "results"
BENCH = RESULTS / "A3-EXP-004a" / "bench" / "benchmark.json"
BOOT = RESULTS / "A3-EXP-004b" / "boot" / "bootstrap.json"
MOJI = RESULTS / "A3-EXP-004d-r3" / "mojibake" / "mojibake.json"
TOKS = ("gpt2", "o200k_base", "xlm-roberta-base")
P_TOTALS = {  # A3-EXP-004a, P_primary content tokens: gpt2, o200k_base, xlm-roberta-base
    "eng_Latn": (27044, 26873, 30661), "hin_Deva": (200688, 42247, 38221), "mar_Deva": (212379, 48709, 37073),
    "ben_Beng": (259641, 45892, 41739), "kan_Knda": (367366, 52886, 41459), "tam_Taml": (420087, 53122, 41091),
    "tel_Telu": (350620, 51758, 39945), "mal_Mlym": (409904, 52516, 41949),
}
INDIC = [l for l in P_TOTALS if l != "eng_Latn"]


def _json(path: Path) -> dict:
    if not path.exists():
        pytest.skip(f"{path} not present")
    return json.loads(path.read_text(encoding="utf-8"))


def test_E042_primary_totals_parity_and_intervals():
    tot = _json(BENCH)["totals"]["P_primary"]
    assert {l: tuple(tot[l][t] for t in TOKS) for l in P_TOTALS} == P_TOTALS
    m = _json(BOOT)["metrics"]
    assert m["parity|P_primary|hin_Deva|gpt2"]["point"] == pytest.approx(200688 / 27044)
    assert [round(x, 3) for x in m["parity|P_primary|hin_Deva|gpt2"]["ci_cluster"]] == [7.304, 7.537]
    assert [round(x, 3) for x in m["parity|P_primary|tam_Taml|o200k_base"]["ci_cluster"]] == [1.951, 2.002]
    assert [round(x, 3) for x in m["parity|P_primary|mal_Mlym|xlm-roberta-base"]["ci_cluster"]] == [1.352, 1.385]
    for l in INDIC:  # gpt2 > o200k > xlmr, and the paired-difference intervals exclude 0
        assert m[f"tok_diff|P_primary|{l}|gpt2-o200k_base"]["ci_cluster"][0] > 0
        assert m[f"tok_diff|P_primary|{l}|o200k_base-xlm-roberta-base"]["ci_cluster"][0] > 0
    widths = sorted(m[f"parity|P_primary|{l}|{t}"]["width_ratio_cluster_over_iid"] for l in INDIC for t in TOKS)
    assert widths[0] > 1.0 and round(widths[10], 2) == 1.16      # median of 21 cells


def test_E042_special_tokens_roundtrip_and_length():
    checks = _json(BENCH)["checks"]
    assert checks["gpt2"]["special_overhead_values"] == {"0": 64768}
    assert checks["o200k_base"]["special_overhead_values"] == {"0": 64768}
    assert checks["xlm-roberta-base"]["special_overhead_values"] == {"2": 64768}
    assert all(c["roundtrip_failures"] == {} and c["over_max_len"] == 0 for c in checks.values())


def test_E043_preprocessing_variants_change_totals_by_under_2_percent():
    m = _json(BOOT)["metrics"]
    rel = {k: v["point"] for k, v in m.items() if k.startswith("delta_rel|")}
    assert len(rel) == 7 * 8 * 3 and max(abs(v) for v in rel.values()) < 0.02
    worst = max(rel, key=lambda k: abs(rel[k]))
    assert worst == "delta_rel|V0_raw|tel_Telu|xlm-roberta-base" and round(rel[worst] * 100, 2) == 1.08
    for l in P_TOTALS:  # XLM-R ignores edge spaces and repeated spaces (WhitespaceSplit)
        assert m[f"delta_abs|S3_edges_kept|{l}|xlm-roberta-base"]["point"] == 0
        assert m[f"delta_abs|S4_spaces_collapsed|{l}|xlm-roberta-base"]["point"] == 0


def test_E041_token_split_combined_equals_pure_plus_exposed():
    m = _json(BOOT)["metrics"]
    assert (m["e041_combined|mar_Deva|gpt2"]["point"], m["e041_pure_decode|mar_Deva|gpt2"]["point"],
            m["e041_exposed_ws|mar_Deva|gpt2"]["point"]) == (-92, -80, -12)
    for l in ("mar_Deva", "ben_Beng", "tam_Taml", "tel_Telu", "mal_Mlym"):
        assert m[f"e041_exposed_ws|{l}|xlm-roberta-base"]["point"] == 0
        for t in TOKS:
            c, p, x = (m[f"e041_{k}|{l}|{t}"]["point"] for k in ("combined", "pure_decode", "exposed_ws"))
            assert c == p + x


def test_E016_per_word_ratio_distorts_parity_by_the_word_count_ratio():
    tot = _json(BENCH)["totals"]["P_primary"]
    e = tot["eng_Latn"]
    want = {"hin_Deva": -14.6, "mar_Deva": 15.1, "ben_Beng": 12.4, "kan_Knda": 36.0, "tam_Taml": 30.7,
            "tel_Telu": 29.3, "mal_Mlym": 46.8}
    for l, pct in want.items():
        for t in TOKS:
            fert = (tot[l][t] / tot[l]["words"]) / (e[t] / e["words"])
            parity = tot[l][t] / e[t]
            assert round((fert / parity - 1) * 100, 1) == pct            # identical for every tokenizer
            assert fert / parity == pytest.approx(e["words"] / tot[l]["words"])
    rk = _json(BOOT)["rankings"]
    assert not any(rk[t]["same_order"] for t in TOKS)


def test_E044_one_mojibake_line_with_negligible_token_effect():
    hits = _json(MOJI)["hits"]
    assert [(h["lang"], h["sentence_id"]) for h in hits] == [("mar_Deva", "devtest-0520")]
    h = hits[0]
    assert h["code_points_suspect"].count("U+FFFD") == 2 and h["code_points_suspect"].count("U+20AC") == 4
    assert (h["gpt2"]["difference"], h["o200k_base"]["difference"], h["xlm-roberta-base"]["difference"]) == (8, 4, 4)
    assert max(h[t]["share_of_language_total"] for t in TOKS) < 0.00011


def test_E045_xlmr_normalizer_rewrites_zwnj_zwj_in_dravidian_text():
    rep = _json(BENCH)["normalizer_report_primary"]["xlm-roberta-base"]
    assert {l: rep[l]["sentences_changed"] for l in ("kan_Knda", "tel_Telu", "mal_Mlym")} == \
        {"kan_Knda": 291, "tel_Telu": 155, "mal_Mlym": 250}
    assert rep["kan_Knda"]["code_points"]["U+200C"] == 458 and rep["mal_Mlym"]["code_points"]["U+200D"] == 147


def test_E042_live_recount_eng_hin_matches_results():
    """Re-tokenize eng and hin (P) now; skips if a tokenizer is not cached locally."""
    import os
    os.environ.setdefault("HF_HUB_OFFLINE", "1")
    cache = Path(__file__).resolve().parents[2] / ".cache" / "tiktoken"
    if not cache.exists():
        pytest.skip("tiktoken cache not present")
    os.environ.setdefault("TIKTOKEN_CACHE_DIR", str(cache))
    spec = pp.load_spec(Path(__file__).resolve().parents[1] / "config" / "a3_spec.json")
    corpus = Path(__file__).resolve().parents[1] / "data" / "flores200"
    try:
        toks = bm.load_tokenizers(spec, TOKS)
    except Exception as e:  # noqa: BLE001 - any load failure means the cache is incomplete
        pytest.skip(f"tokenizer not available offline: {e}")
    ops = spec["variants"]["P_primary"]["ops"]
    for lang in ("eng_Latn", "hin_Deva"):
        sents = pp.apply_variant(pp.read_sentences(corpus / "raw" / f"{lang}.devtest"), ops)
        got = tuple(sum(len(toks[t]["content"](s)) for s in sents) for t in TOKS)
        assert got == P_TOTALS[lang]


def test_E044_E045_verifier_corrections_live():
    """VER-006 corrections, re-derived live: ZWNJ/ZWJ-specific sentence counts and mojibake repair bounds."""
    import os
    import re
    os.environ.setdefault("HF_HUB_OFFLINE", "1")
    cache = Path(__file__).resolve().parents[2] / ".cache" / "tiktoken"
    if not cache.exists():
        pytest.skip("tiktoken cache not present")
    os.environ.setdefault("TIKTOKEN_CACHE_DIR", str(cache))
    spec = pp.load_spec(Path(__file__).resolve().parents[1] / "config" / "a3_spec.json")
    corpus = Path(__file__).resolve().parents[1] / "data" / "flores200"
    try:
        toks = bm.load_tokenizers(spec, TOKS)
    except Exception as e:  # noqa: BLE001
        pytest.skip(f"tokenizer not available offline: {e}")
    ops = spec["variants"]["P_primary"]["ops"]
    text = {l: pp.apply_variant(pp.read_sentences(corpus / "raw" / f"{l}.devtest"), ops)
            for l in ("kan_Knda", "tel_Telu", "mal_Mlym", "mar_Deva")}
    norm, xc = toks["xlm-roberta-base"]["normalize"], toks["xlm-roberta-base"]["content"]
    zw = {l: sum(1 for s in text[l] if ("\u200c" in s or "\u200d" in s) and norm(s) != s
                 and "\u200c" not in norm(s) and "\u200d" not in norm(s)) for l in ("kan_Knda", "tel_Telu", "mal_Mlym")}
    assert zw == {"kan_Knda": 289, "tel_Telu": 139, "mal_Mlym": 250}
    removed = {l: sum(len(xc(s.replace("\u200c", "").replace("\u200d", ""))) for s in text[l]) - P_TOTALS[l][2]
               for l in zw}
    assert removed == {"kan_Knda": -78, "tel_Telu": -17, "mal_Mlym": -158}
    s = text["mar_Deva"][519]
    dq = re.compile("\u00e2\u20ac[\u0080-\u00ff\u0152\u0153\u0161\u017e\u2018-\u201e\u2122]?\ufffd?")
    runs = dq.findall(s)
    curly = s
    for m in runs:
        curly = curly.replace(m, "\u201d" if "\ufffd" in m else "\u201c", 1)
    diff = {name: tuple(len(toks[t]["content"](s)) - len(toks[t]["content"](r)) for t in TOKS)
            for name, r in (("curly", curly), ("ascii", dq.sub('"', s)), ("delete", dq.sub("", s)))}
    assert diff == {"curly": (4, 4, 4), "ascii": (8, 4, 4), "delete": (12, 8, 8)}
