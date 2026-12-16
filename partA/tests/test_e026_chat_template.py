"""E-026: Qwen2.5-0.5B-Instruct's chat template adds a fixed 29 tokens per request (A2-EXP-009a-c)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from conftest import REPO, load

SCRIPTS = REPO / "submission/partA/scripts"
RESULTS = REPO / "submission/partA/results"
SNAP = (Path.home() / ".cache/huggingface/hub/models--Qwen--Qwen2.5-0.5B-Instruct/snapshots"
        / "7ae557604adf67be50417f59c2c2f167def9a775")
route1 = load(SCRIPTS / "chat_template_overhead.py", "chat_template_overhead")
route2 = load(SCRIPTS / "chat_template_crosscheck.py", "chat_template_crosscheck")

TOY_TEMPLATE = ("{{- '<|im_start|>system\\nYou are Qwen, X.<|im_end|>\\n' }} {{- '<|im_start|>' + m + '\\n' }}"
                " {{- '<|im_end|>' }} {{- '<|im_start|>assistant\\n' }}")


def test_E026_render_puts_content_between_fixed_pieces():
    pieces = route1.template_pieces(TOY_TEMPLATE)
    assert pieces == ("<|im_start|>system\nYou are Qwen, X.<|im_end|>\n", "<|im_start|>user\n",
                      "<|im_start|>assistant\n")
    out = route1.render("hello", pieces)
    assert out == pieces[0] + "<|im_start|>user\nhello<|im_end|>\n<|im_start|>assistant\n"


def test_E026_template_pieces_fail_loudly_when_missing():
    with pytest.raises(ValueError):
        route1.template_pieces("{{- 'nothing here' }}")


def test_E026_two_routes_agree_on_the_real_template():
    if not (SNAP / "tokenizer.json").exists():
        pytest.skip("Qwen2.5-0.5B-Instruct tokenizer not cached")
    template = json.loads((SNAP / "tokenizer_config.json").read_text(encoding="utf-8"))["chat_template"]
    system, user_prefix, gen = route1.template_pieces(template)
    assert system + user_prefix == route2.PREFIX                 # route 1 reads it, route 2 types it
    assert "<|im_end|>\n" + gen == route2.SUFFIX


def test_E026_stored_results_29_on_every_line():
    r1s = json.loads((RESULTS / "A2-EXP-009a/overhead/overhead.json").read_text(encoding="utf-8"))
    r1f = json.loads((RESULTS / "A2-EXP-009b/overhead/overhead.json").read_text(encoding="utf-8"))
    r2 = json.loads((RESULTS / "A2-EXP-009c/cross/crosscheck.json").read_text(encoding="utf-8"))
    assert r1s["revision"] == "7ae557604adf67be50417f59c2c2f167def9a775"
    assert {k: v["overhead_values"] for k, v in r1s["languages"].items()} == {"eng": {"29": 10}, "hin": {"29": 10}}
    assert len(r1f["languages"]) == 8
    assert all(v["overhead_values"] == {"29": 1012} for v in r1f["languages"].values())
    assert (r2["prefix_tokens"], r2["suffix_tokens"], r2["scaffold_tokens"]) == (24, 5, 29)
    assert all(v["lines_with_boundary_merge"] == 0 for v in r2["languages"].values())
    assert sum(v["lines"] for v in r2["languages"].values()) == 20 + 8 * 1012


def test_E026_live_scaffold_count():
    tokenizers = pytest.importorskip("tokenizers")
    if not (SNAP / "tokenizer.json").exists():
        pytest.skip("Qwen2.5-0.5B-Instruct tokenizer not cached")
    tk = tokenizers.Tokenizer.from_file(str(SNAP / "tokenizer.json"))
    n = lambda s: len(tk.encode(s, add_special_tokens=False).ids)   # noqa: E731
    assert (n(route2.PREFIX), n(route2.SUFFIX)) == (24, 5)
    line = "Hello world."
    assert n(route2.PREFIX + line + route2.SUFFIX) - n(line) == 29


@pytest.fixture(scope="module")
def qwen_count():
    tokenizers = pytest.importorskip("tokenizers")
    if not (SNAP / "tokenizer.json").exists():
        pytest.skip("Qwen2.5-0.5B-Instruct tokenizer not cached")
    tk = tokenizers.Tokenizer.from_file(str(SNAP / "tokenizer.json"))
    return lambda s: len(tk.encode(s, add_special_tokens=False).ids)


def test_E026_scope_leading_newline_merges_with_template_newline(qwen_count):
    """VER-007: the template's '\\n' after 'user' merges with a leading newline in the content, so
    such content carries 28, not 29. Stripped lines (all our data) never start with whitespace."""
    over = lambda c: qwen_count(route2.PREFIX + c + route2.SUFFIX) - qwen_count(c)  # noqa: E731
    assert over("\nHello") == 28 and over("  \nHello") == 28
    assert over(" Hello") == 29 and over("Hello\n") == 29 and over("") == 29


def test_E026_scope_other_message_shapes(qwen_count):
    """VER-007, lead re-derived: a supplied system message makes the fixed part 13 (system text then
    counts as content); each extra message adds 5. '29 + content' is for one user turn only."""
    sys_block = "<|im_start|>system\nBe brief.<|im_end|>\n"
    turn = "<|im_start|>user\nHi there<|im_end|>\n<|im_start|>assistant\n"
    assert qwen_count(sys_block + turn) - qwen_count("Be brief.") - qwen_count("Hi there") == 13
    three = (route2.PREFIX + "Hi there<|im_end|>\n<|im_start|>assistant\nSure.<|im_end|>\n"
             "<|im_start|>user\nThanks" + route2.SUFFIX)
    assert qwen_count(three) - sum(qwen_count(s) for s in ("Hi there", "Sure.", "Thanks")) == 39
