"""Regression tests for confirmed fertility.py bugs (ledger E-008, E-009).

Each bug is pinned twice:
  * behaviour: a tokenizer-free minimal input shows what the original does and what the fix does;
  * numbers:   the measured gpt2 corpus values from A2-EXP-002b / A2-EXP-003b (skip if not cached).
If someone edits the original or a variant, or the tokenizer drifts, these fail.
"""

from __future__ import annotations

import pytest

TOL = 5e-7  # results are compared at the 6 decimal places reported in the ledger


def ten_tokens(_text: str) -> list[int]:
    """Fake encoder: every input is 10 tokens, so fertility = 10 / word count."""
    return [0] * 10


# ---------------------------------------------------------------- E-008 (H1): split(" ")

def test_E008_original_counts_empty_string_as_word(original) -> None:
    fert, _ = original.analyze(["a  b"], ten_tokens)  # double space -> ['a', '', 'b']
    assert fert == pytest.approx(10 / 3)


def test_E008_fixed_counts_only_real_words(variant_h1) -> None:
    fert, _ = variant_h1.analyze(["a  b"], ten_tokens)  # split() -> ['a', 'b']
    assert fert == pytest.approx(10 / 2)


def test_E008_single_spaced_text_is_unaffected(original, variant_h1) -> None:
    line = ["one two three"]
    assert original.analyze(line, ten_tokens) == variant_h1.analyze(line, ten_tokens)


def test_E008_corpus_numbers(original, variant_h1, corpus, gpt2_encode) -> None:
    o_eng, o_eng_tpc = original.analyze(corpus["eng"], gpt2_encode)
    o_hin, o_hin_tpc = original.analyze(corpus["hin"], gpt2_encode)
    v_eng, v_eng_tpc = variant_h1.analyze(corpus["eng"], gpt2_encode)
    v_hin, v_hin_tpc = variant_h1.analyze(corpus["hin"], gpt2_encode)
    assert o_eng == pytest.approx(1.265206, abs=TOL)
    assert v_eng == pytest.approx(1.283063, abs=TOL)
    assert o_hin == pytest.approx(7.448452, abs=TOL)
    assert v_hin == pytest.approx(7.598452, abs=TOL)
    assert (v_eng_tpc, v_hin_tpc) == (o_eng_tpc, o_hin_tpc)  # tok/char untouched
    assert o_hin / o_eng == pytest.approx(5.8871, abs=5e-5)
    assert v_hin / v_eng == pytest.approx(5.9221, abs=5e-5)


# ---------------------------------------------------------------- E-009 (H2): .lower()

def test_E009_original_tokenizes_lowercased_text(original) -> None:
    seen: list[str] = []
    original.analyze(["NASA and GPU"], lambda s: seen.append(s) or [0])
    assert seen == ["nasa and gpu"]


def test_E009_fixed_tokenizes_text_as_served(variant_h2) -> None:
    seen: list[str] = []
    variant_h2.analyze(["NASA and GPU"], lambda s: seen.append(s) or [0])
    assert seen == ["NASA and GPU"]


def test_E009_gpt2_splits_lowercased_names(gpt2_encode) -> None:
    # Forms exactly as they occur in eng_sample.txt: NASA opens line 6 (no leading space);
    # GPU and Thursday are mid-line. Correction from verifier VER-001 (was " NASA").
    for cased, lower in (("NASA", "nasa"), (" GPU", " gpu"), (" Thursday", " thursday")):
        assert len(gpt2_encode(cased)) == 1, cased
        assert len(gpt2_encode(lower)) == 2, lower


def test_E009_corpus_numbers(original, variant_h2, corpus, gpt2_encode) -> None:
    o_eng, o_eng_tpc = original.analyze(corpus["eng"], gpt2_encode)
    v_eng, v_eng_tpc = variant_h2.analyze(corpus["eng"], gpt2_encode)
    o_hin = original.analyze(corpus["hin"], gpt2_encode)
    v_hin = variant_h2.analyze(corpus["hin"], gpt2_encode)
    assert v_eng == pytest.approx(1.229329, abs=TOL)
    assert v_eng - o_eng == pytest.approx(-0.035877, abs=TOL)
    assert v_eng_tpc - o_eng_tpc == pytest.approx(-0.006074, abs=TOL)
    assert v_hin == o_hin  # Devanagari has no case: bit-identical
    assert v_hin[0] / v_eng == pytest.approx(6.0590, abs=5e-5)
    eng_cased = sum(len(gpt2_encode(line)) for line in corpus["eng"])
    eng_lower = sum(len(gpt2_encode(line.lower())) for line in corpus["eng"])
    assert (eng_cased, eng_lower) == (96, 99)


# ---------------------------------------------------------------- E-014 (H3): per-line mean vs pooled

def _short_long_encoder(text: str) -> list[int]:
    """Fake encoder: the 1-word line costs 10 tokens, the 9-word line costs 9 tokens."""
    return [0] * (10 if text == "a" else 9)


SHORT_LONG = ["a", "b c d e f g h i j"]  # per-line fertility 10.0 and 1.0


def test_E014_original_is_unweighted_line_mean(original) -> None:
    fert, _ = original.analyze(SHORT_LONG, _short_long_encoder)
    assert fert == pytest.approx((10 / 1 + 9 / 9) / 2)  # 5.5: the 1-word line weighs as much as the 9-word one


def test_E014_variant_is_pooled_rate(variant_h3) -> None:
    fert, _ = variant_h3.analyze(SHORT_LONG, _short_long_encoder)
    assert fert == pytest.approx((10 + 9) / (1 + 9))  # 1.9 = total tokens / total words


def test_E014_variant_keeps_original_preprocessing(original, variant_h3) -> None:
    # Isolation: H3 changes only the aggregation. A single line has identical mean and pooled rate,
    # so any difference here would mean the H1 (split) or H2 (lower) behaviour leaked into the variant.
    seen: list[str] = []
    variant_h3.analyze(["NASA  GPU"], lambda s: seen.append(s) or [0] * 10)
    assert seen == ["nasa  gpu"]  # still lowercased (H2 behaviour kept)
    assert variant_h3.analyze(["a  b"], ten_tokens) == original.analyze(["a  b"], ten_tokens)  # split(" ") kept


def test_E014_covariance_identity_on_corpus(original, variant_h3, corpus, gpt2_encode) -> None:
    for lang in ("eng", "hin"):
        lines = [s.lower() for s in corpus[lang]]
        t = [len(gpt2_encode(s)) for s in lines]
        for units in ([len(s.split(" ")) for s in lines], [len(s) for s in lines]):
            n = len(units)
            f = [ti / ui for ti, ui in zip(t, units)]
            mu, mf = sum(units) / n, sum(f) / n
            cov = sum((u - mu) * (fi - mf) for u, fi in zip(units, f)) / n
            m, p = mf, sum(t) / sum(units)
            assert p - m == pytest.approx(cov / mu, abs=1e-12)
        m_word, m_char = original.analyze(corpus[lang], gpt2_encode)
        p_word, p_char = variant_h3.analyze(corpus[lang], gpt2_encode)
        w = [len(s.split(" ")) for s in lines]
        c = [len(s) for s in lines]
        assert p_word == pytest.approx(sum(t) / sum(w), abs=1e-12)
        assert p_char == pytest.approx(sum(t) / sum(c), abs=1e-12)
        assert m_word == pytest.approx(sum(ti / wi for ti, wi in zip(t, w)) / len(w), abs=1e-12)
        assert m_char == pytest.approx(sum(ti / ci for ti, ci in zip(t, c)) / len(c), abs=1e-12)


def test_E014_corpus_numbers(original, variant_h3, corpus, gpt2_encode) -> None:
    o = {k: original.analyze(v, gpt2_encode) for k, v in corpus.items()}
    v = {k: variant_h3.analyze(x, gpt2_encode) for k, x in corpus.items()}
    assert v["eng"][0] == pytest.approx(1.253165, abs=TOL)   # 99 / 79
    assert v["hin"][0] == pytest.approx(7.403226, abs=TOL)   # 459 / 62
    assert v["eng"][1] == pytest.approx(0.220982, abs=TOL)   # 99 / 448
    assert v["hin"][1] == pytest.approx(1.582759, abs=TOL)   # 459 / 290
    assert o["hin"][0] / o["eng"][0] == pytest.approx(5.8871, abs=5e-5)
    assert v["hin"][0] / v["eng"][0] == pytest.approx(5.9076, abs=5e-5)
    assert o["hin"][1] / o["eng"][1] == pytest.approx(6.9985, abs=5e-5)
    assert v["hin"][1] / v["eng"][1] == pytest.approx(7.1624, abs=5e-5)
