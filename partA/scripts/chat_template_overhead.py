#!/usr/bin/env python3
"""E-026 re-run: tokens a chat template adds per request, beyond the content tokens.

Renders Qwen2.5-0.5B-Instruct's chat template for one user message (no tools, no system message,
add_generation_prompt=True) and counts, per line, tokens(rendered) - tokens(content). jinja2 is not
installed, so the template is rendered by hand: the three literal pieces this branch emits are read
out of the template text in tokenizer_config.json (the script fails if any is missing), not typed
from memory. Tokenizer: transformers AutoTokenizer (fast), local cache only, pinned revision.

Usage (from starter_kit/):
  HF_HUB_OFFLINE=1 submission/.venv/bin/python submission/partA/scripts/chat_template_overhead.py \
    --corpus eng=corpus_sample/eng_sample.txt --corpus hin=corpus_sample/hin_sample.txt \
    --out <results-dir>/overhead.json
"""

from __future__ import annotations

import argparse
import json
import logging
import re
import sys
from collections import Counter
from pathlib import Path

MODEL = "Qwen/Qwen2.5-0.5B-Instruct"
REVISION = "7ae557604adf67be50417f59c2c2f167def9a775"
LOG = logging.getLogger("chat_template_overhead")


def template_pieces(template: str) -> tuple[str, str, str]:
    """(system block, user prefix, generation prompt) read from the template's string literals."""
    lits = [s.encode().decode("unicode_escape") for s in re.findall(r"'((?:[^'\\]|\\.)*)'", template)]
    system = next((s for s in lits if s.startswith("<|im_start|>system\nYou are")), None)
    gen = "<|im_start|>assistant\n" if "<|im_start|>assistant\n" in lits else None
    if system is None or gen is None or "<|im_end|>" not in lits or "<|im_start|>" not in lits:
        raise ValueError("template literals not found; template changed?")
    return system, "<|im_start|>user\n", gen


def render(content: str, pieces: tuple[str, str, str]) -> str:
    """The no-tools, user-only branch: system + '<|im_start|>user\\n' + content + '<|im_end|>\\n' + gen."""
    system, user_prefix, gen = pieces
    return system + user_prefix + content + "<|im_end|>" + "\n" + gen


def read_lines(path: Path) -> list[str]:
    """Non-blank lines, stripped (the sample files' convention, as in fertility.py)."""
    lines = [ln.strip() for ln in path.read_text(encoding="utf-8").splitlines()]
    out = [ln for ln in lines if ln]
    if not out:
        raise ValueError(f"{path}: no non-blank lines")
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--corpus", action="append", required=True, metavar="LANG=PATH")
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args(argv)
    if args.out.exists():
        ap.error(f"{args.out} exists; refusing to overwrite")
    logging.basicConfig(level=logging.INFO, format="%(message)s", stream=sys.stderr)

    import transformers
    from transformers import AutoTokenizer

    tok = AutoTokenizer.from_pretrained(MODEL, revision=REVISION, local_files_only=True)
    pieces = template_pieces(tok.chat_template)
    result: dict = {"model": MODEL, "revision": REVISION, "transformers": transformers.__version__,
                    "tokenizer_class": type(tok).__name__, "render": "hand (jinja2 absent)",
                    "pieces": list(pieces), "languages": {}}
    for spec in args.corpus:
        lang, path = spec.split("=", 1)
        diffs = []
        for line in read_lines(Path(path)):
            full = tok.encode(render(line, pieces), add_special_tokens=False)
            body = tok.encode(line, add_special_tokens=False)
            diffs.append(len(full) - len(body))
        result["languages"][lang] = {"path": path, "lines": len(diffs),
                                     "overhead_values": dict(sorted(Counter(diffs).items()))}
        LOG.info("%s: %d lines, overhead values %s", lang, len(diffs), dict(Counter(diffs)))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: v["overhead_values"] for k, v in result["languages"].items()}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
