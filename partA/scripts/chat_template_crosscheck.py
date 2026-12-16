#!/usr/bin/env python3
"""Independent route for E-026: the chat-template overhead from the scaffold alone.

Separate from chat_template_overhead.py: the raw `tokenizers` library loads tokenizer.json directly
(no transformers), the scaffold strings are written out here and checked to occur verbatim in the
template text, and the overhead is computed as tokens(prefix) + tokens(suffix), with no content at
all. If BPE never merges across the scaffold/content boundary, this equals route 1's per-line
difference on every line; the script also counts, per line, how often full != prefix + content + suffix.

Usage (from starter_kit/):
  submission/.venv/bin/python submission/partA/scripts/chat_template_crosscheck.py \
    --snapshot <hf-cache>/models--Qwen--Qwen2.5-0.5B-Instruct/snapshots/<rev> \
    --corpus eng=corpus_sample/eng_sample.txt --out <results-dir>/crosscheck.json
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

PREFIX = ("<|im_start|>system\nYou are Qwen, created by Alibaba Cloud. You are a helpful assistant."
          "<|im_end|>\n<|im_start|>user\n")
SUFFIX = "<|im_end|>\n<|im_start|>assistant\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--snapshot", type=Path, required=True)
    ap.add_argument("--corpus", action="append", required=True, metavar="LANG=PATH")
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args(argv)
    if args.out.exists():
        ap.error(f"{args.out} exists; refusing to overwrite")

    import tokenizers

    template = json.loads((args.snapshot / "tokenizer_config.json").read_text(encoding="utf-8"))["chat_template"]
    system_literal = PREFIX[: PREFIX.index("<|im_start|>user")]
    for needle in (system_literal.replace("\n", "\\n"), "'<|im_start|>assistant\\n'"):
        if needle not in template:                                   # the template stores '\n' escaped
            raise SystemExit(f"scaffold piece not in template: {needle!r}")
    tk = tokenizers.Tokenizer.from_file(str(args.snapshot / "tokenizer.json"))
    n = lambda s: len(tk.encode(s, add_special_tokens=False).ids)   # noqa: E731
    scaffold = n(PREFIX) + n(SUFFIX)
    out = {"tokenizers": tokenizers.__version__, "prefix_tokens": n(PREFIX), "suffix_tokens": n(SUFFIX),
           "scaffold_tokens": scaffold, "languages": {}}
    for spec in args.corpus:
        lang, path = spec.split("=", 1)
        lines = [ln.strip() for ln in Path(path).read_text(encoding="utf-8").splitlines() if ln.strip()]
        boundary = sum(1 for ln in lines if n(PREFIX + ln + SUFFIX) != scaffold + n(ln))
        out["languages"][lang] = {"lines": len(lines), "lines_with_boundary_merge": boundary}
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(out, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
