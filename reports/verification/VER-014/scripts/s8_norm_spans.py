"""Catalogue every normalized-string difference HF vs SP(lower) across all 64 cells, by code-point span."""
import sys, collections, difflib
sys.path.insert(0, sys.argv[1])
from v_common import *
t = load_hf(True); sp = load_sp(); N = t.backend_tokenizer.normalizer
def cps(s): return " ".join(f"U+{ord(c):04X}" for c in s)
spans = collections.Counter(); cellsent = collections.defaultdict(set)
for v in VARIANTS:
    for l in LANGS:
        for i, s in enumerate(build(v, l)):
            hn = "▁" + "▁".join(N.normalize_str(s).split()); sn = sp.Normalize(s.lower())
            if hn == sn: continue
            for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, hn, sn, autojunk=False).get_opcodes():
                if op != "equal":
                    spans[(l, cps(hn[i1:i2]), cps(sn[j1:j2]))] += 1 if v == "S1_no_nfc" else 0
                    cellsent[(v, l)].add(i + 1)
print("cells with any normalized-string difference (sentence ids):")
for c, ids in sorted(cellsent.items()): print(" ", c, len(ids), sorted(ids))
print("\nS1_no_nfc span catalogue: (lang, HF span, SP span) -> occurrences")
for k, n in sorted(spans.items()):
    if n: print(" ", k, n)
