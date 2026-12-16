"""Tests for the A2 'looks suspicious but is fine' candidates F1-F4 (ledger E-017..E-020).

Each test pins what the original fertility.py does and what the controlled alternative does, on a
minimal input, so a future edit that changes either behaviour fails loudly.
"""

from __future__ import annotations

import sys
import types
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from special_token_effect import with_specials  # noqa: E402


class _FakeHFTokenizer:
    """Stand-in for an HF tokenizer with k=2 specials (BOS id 0, EOS id 1), one id per character."""

    def encode(self, s: str, add_special_tokens: bool = True) -> list[int]:
        ids = [ord(c) for c in s]
        return [0, *ids, 1] if add_special_tokens else ids


@pytest.fixture
def fake_transformers(monkeypatch):
    """Install a fake `transformers` module so load_tokenizer('hf:...') runs offline."""
    fake = types.ModuleType("transformers")
    fake.AutoTokenizer = types.SimpleNamespace(from_pretrained=lambda name: _FakeHFTokenizer())
    monkeypatch.setitem(sys.modules, "transformers", fake)


def test_E017_original_excludes_special_tokens(original, fake_transformers):
    encode = original.load_tokenizer("hf:fake")
    assert encode("ab") == [ord("a"), ord("b")]  # content tokens only


def test_E017_variant_adds_k_special_tokens(variant_f1, fake_transformers):
    encode = variant_f1.load_tokenizer("hf:fake")
    assert encode("ab") == [0, ord("a"), ord("b"), 1]  # +k = 2 per line


def test_E017_tiktoken_path_never_reaches_line_33(original, variant_f1, gpt2_encode):
    """Non-hf specs bypass the changed line, so gpt2 output is identical (A2-EXP-005a/b)."""
    line = "the quick brown fox"
    assert original.load_tokenizer("gpt2")(line) == variant_f1.load_tokenizer("gpt2")(line)


def test_E017_k_shift_hand_checked():
    # tokens 2 and 6 over 2 and 3 words: base mean = (1 + 2)/2 = 1.5; k=1 adds mean(1/w) = (1/2+1/3)/2.
    assert with_specials([2, 6], [2, 3], 0) == pytest.approx(1.5)
    assert with_specials([2, 6], [2, 3], 1) == pytest.approx(1.5 + 5 / 12)


def test_E017_measured_ratio_compression(original, gpt2_encode, corpus):
    """A2-EXP-005d: k specials compress the gpt2 hin/eng fertility ratio 5.8871 -> 5.4454 (k=1) -> 5.0806 (k=2); values from results/A2-EXP-005d/special_tokens.json."""
    def counts(lines):
        lines = [line.lower() for line in lines]
        return [len(gpt2_encode(line)) for line in lines], [len(line.split(" ")) for line in lines]

    (te, we), (th, wh) = counts(corpus["eng"]), counts(corpus["hin"])
    ratios = [with_specials(th, wh, k) / with_specials(te, we, k) for k in (0, 1, 2)]
    assert ratios == pytest.approx([5.887148, 5.445357, 5.080551], abs=1e-6)


# ---- F2 (E-018): NFC normalization in read_lines --------------------------------------------------
from make_precomposed_nukta import precompose_nukta  # noqa: E402

DECOMPOSED = "फ़ल"   # pha + nukta + la  ("फ़ल", decomposed nukta, NFC-stable)
PRECOMPOSED = "फ़ल"        # U+095E FA + la, canonically equivalent


def _read(module, tmp_path, text):
    path = tmp_path / "x.txt"
    path.write_text(text + "\n", encoding="utf-8")
    return module.read_lines(str(path))


def test_E018_original_maps_equivalent_encodings_to_one_string(original, tmp_path):
    assert _read(original, tmp_path, PRECOMPOSED) == [DECOMPOSED]
    assert _read(original, tmp_path, DECOMPOSED) == [DECOMPOSED]


def test_E018_variant_keeps_raw_encoding(variant_f2, tmp_path):
    assert _read(variant_f2, tmp_path, PRECOMPOSED) == [PRECOMPOSED]  # len 2, not 3


def test_E018_precompose_helper_round_trips():
    out, n = precompose_nukta("ड़ " + DECOMPOSED)
    assert (out, n) == ("ड़ " + PRECOMPOSED, 2)


def test_E018_measured_gpt2_effect(original, variant_f2, gpt2_encode):
    """A2-EXP-006b/c: original is invariant to the file's encoding; the no-NFC variant is not."""
    from pathlib import Path
    repo = Path(__file__).resolve().parents[3]
    pre = str(repo / "submission/partA/data/synthetic/hin_sample_precomposed.txt")
    base = str(repo / "corpus_sample/hin_sample.txt")
    orig_pre = original.analyze(original.read_lines(pre), gpt2_encode)
    orig_base = original.analyze(original.read_lines(base), gpt2_encode)
    var_pre = variant_f2.analyze(variant_f2.read_lines(pre), gpt2_encode)
    assert orig_pre == orig_base
    assert orig_pre == pytest.approx((7.448452, 1.579108), abs=1e-6)
    assert var_pre == pytest.approx((7.336548, 1.574004), abs=1e-6)


# ---- F3 (E-019): random.seed(1337) is dead code ---------------------------------------------------
import ast  # noqa: E402
import random  # noqa: E402

FERTILITY = Path(__file__).resolve().parents[3] / "fertility.py"


def test_E019_random_only_imported_and_seeded():
    tree = ast.parse(FERTILITY.read_text(encoding="utf-8"))
    refs = sorted({(n.lineno, ast.unparse(n)) for n in ast.walk(tree)
                   if isinstance(n, ast.Name) and n.id == "random"})
    assert refs == [(25, "random")]  # only `random.seed(1337)`; the import is an ast.Import, not a Name


def test_E019_output_independent_of_rng_state(original, gpt2_encode, corpus):
    random.seed(1337)
    first = original.analyze(corpus["hin"], gpt2_encode)
    random.seed(0)
    random.random()
    second = original.analyze(corpus["hin"], gpt2_encode)
    assert first == second


# ---- F4 (E-020): strip and skip blank lines -------------------------------------------------------
def _read_raw(module, tmp_path, raw: str):
    path = tmp_path / "y.txt"
    path.write_text(raw, encoding="utf-8")
    return module.read_lines(str(path))


def test_E020_original_strips_and_skips(original, tmp_path):
    assert _read_raw(original, tmp_path, "a b\n\n  \nc\n") == ["a b", "c"]


def test_E020_nostrip_keeps_newline(variant_f4a, tmp_path):
    assert _read_raw(variant_f4a, tmp_path, "a b\nc\n") == ["a b\n", "c\n"]


def test_E020_noskip_crashes_on_blank_line(variant_f4b, tmp_path):
    lines = _read_raw(variant_f4b, tmp_path, "a b\n\nc\n")
    assert lines == ["a b", "", "c"]
    with pytest.raises(ZeroDivisionError):
        variant_f4b.analyze(lines, lambda s: list(s))


def test_E020_measured_nostrip_effect(variant_f4a, gpt2_encode):
    """A2-EXP-008a: no-strip adds the '\\n' token on every line; hin/eng ratio 5.8871 -> 5.4454."""
    repo = Path(__file__).resolve().parents[3]
    rates = {lang: variant_f4a.analyze(variant_f4a.read_lines(str(repo / f"corpus_sample/{lang}_sample.txt")),
                                       gpt2_encode) for lang in ("eng", "hin")}
    assert rates["eng"] == pytest.approx((1.398701, 0.243637), abs=1e-6)
    assert rates["hin"] == pytest.approx((7.616429, 1.559384), abs=1e-6)


def test_E020_nostrip_blank_line_drifts_silently(variant_f4a, gpt2_encode):
    """A2-EXP-008e (VER-003): without strip, '\\n' is truthy, the skip never fires, and the blank line is
    counted as 1 token / 1 word / 1 char, pulling hin to 7.014935 / 1.508531 instead of crashing."""
    repo = Path(__file__).resolve().parents[3]
    lines = variant_f4a.read_lines(str(repo / "submission/partA/data/synthetic/hin_sample_blankline.txt"))
    assert len(lines) == 11 and "\n" in lines
    assert variant_f4a.analyze(lines, gpt2_encode) == pytest.approx((7.014935, 1.508531), abs=1e-6)


def test_E017_real_k1_tokenizer_compresses_ratio(original, variant_f1, monkeypatch):
    """VER-003 / lead re-check: Qwen2.5 tokenizer + a BOS post-processor (k=1, real): the original
    (False) keeps 3.6419; the True variant gives 3.4080. Skips if the Qwen tokenizer is not cached."""
    import glob
    tokenizers = pytest.importorskip("tokenizers")
    snaps = glob.glob(str(Path.home() / ".cache/huggingface/hub/models--Qwen--Qwen2.5-0.5B-Instruct"
                          "/snapshots/*/tokenizer.json"))
    if not snaps:
        pytest.skip("Qwen2.5-0.5B-Instruct tokenizer not cached")
    tok = tokenizers.Tokenizer.from_file(snaps[0])
    eot = tok.token_to_id("<|endoftext|>")
    tok.post_processor = tokenizers.processors.TemplateProcessing(
        single="<|endoftext|> $A", special_tokens=[("<|endoftext|>", eot)])

    class _HF:  # minimal AutoTokenizer-like wrapper around the k=1 tokenizer
        def encode(self, s, add_special_tokens=True):
            return tok.encode(s, add_special_tokens=add_special_tokens).ids

    fake = types.ModuleType("transformers")
    fake.AutoTokenizer = types.SimpleNamespace(from_pretrained=lambda name: _HF())
    monkeypatch.setitem(sys.modules, "transformers", fake)
    repo = Path(__file__).resolve().parents[3]

    def ratio(module):
        enc = module.load_tokenizer("hf:k1")
        r = {lang: module.analyze(module.read_lines(str(repo / f"corpus_sample/{lang}_sample.txt")), enc)[0]
             for lang in ("eng", "hin")}
        return r["hin"] / r["eng"]

    assert ratio(original) == pytest.approx(3.6419, abs=5e-5)
    assert ratio(variant_f1) == pytest.approx(3.4080, abs=5e-5)
