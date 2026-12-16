"""For each sentence where HF and SP(lower) differ: differing normalized spans with code points,
NFC vs non-NFC comparison, and cross-feeding test (each segmenter given the other's normalized string)."""
import sys, unicodedata as ud, difflib
sys.path.insert(0, sys.argv[1])
from v_common import *
t = load_hf(True); sp = load_sp(); N = t.backend_tokenizer.normalizer; PT = t.backend_tokenizer.pre_tokenizer; M = t.backend_tokenizer.model
def cps(s): return " ".join(f"U+{ord(c):04X}" for c in s)
def hf_norm_ws(s):
    return "▁" + "▁".join(N.normalize_str(s).split())
def sp_norm(s):
    return sp.Normalize(s.lower()).replace(" ", "▁")
def hf_pieces_from_normalized(ns):
    # bypass HF normalizer: pre-tokenize + unigram model on an already-normalized string
    words = [w for w, _ in PT.pre_tokenize_str(ns.replace("▁", " "))]
    return [tok.value for w in words for tok in M.tokenize(w)]
variants = ["V0_raw","S1_no_nfc","P_primary"] if len(sys.argv) < 3 else sys.argv[2].split(",")
seen_spans = {}
for v in variants:
    for l in LANGS:
        for i, s in enumerate(build(v, l)):
            a = t.convert_ids_to_tokens(t(s, add_special_tokens=False)["input_ids"]); b = sp.EncodeAsPieces(s.lower())
            if a == b: continue
            hn, sn = hf_norm_ws(s), sp_norm(s)
            print(f"\n### {v} {l} devtest-{i+1:04d}  HF={len(a)} SP={len(b)} diff={len(a)-len(b)}  s==NFC(s): {s==ud.normalize('NFC',s)}")
            sm = difflib.SequenceMatcher(None, hn, sn, autojunk=False)
            for op, i1, i2, j1, j2 in sm.get_opcodes():
                if op == "equal": continue
                # widen to whole words for display
                lo = hn.rfind("▁", 0, i1); hi = hn.find("▁", i2); hi = len(hn) if hi < 0 else hi
                lo2 = sn.rfind("▁", 0, j1); hi2 = sn.find("▁", j2); hi2 = len(sn) if hi2 < 0 else hi2
                print(f"  {op}: HF[{hn[i1:i2]}] = {cps(hn[i1:i2])} | SP[{sn[j1:j2]}] = {cps(sn[j1:j2])}")
                print(f"     HF word {hn[lo:hi]!r} pieces {[p for p in a if p]}"[:0] + f"     HF word {hn[lo:hi]} / SP word {sn[lo2:hi2]}")
            # input span(s) at the same place: locate the differing chars in the original lowercased text
            sl = s.lower(); nf = ud.normalize("NFC", sl)
            if sl != nf:
                sm2 = difflib.SequenceMatcher(None, sl, nf, autojunk=False)
                for op, i1, i2, j1, j2 in sm2.get_opcodes():
                    if op != "equal": print(f"  input non-NFC span: {cps(sl[i1:i2])} -> NFC {cps(nf[j1:j2])}  ({ud.name(sl[i1],'?')} ...)")
            # cross-feeding
            cross_hf_on_sp = hf_pieces_from_normalized(sn)   # HF segmenter on SP-normalized string
            cross_sp_on_hf = sp.EncodeAsPieces(hn.replace("▁", " ").strip())  # SP (renormalizes; should be idempotent) on HF-normalized string
            print(f"  HF-model on SP-normalized == SP pieces: {cross_hf_on_sp == b}   SP on HF-normalized == HF pieces: {cross_sp_on_hf == a}")
            print(f"  SP.Normalize(HF-normalized) == HF-normalized: {sp_norm(hn.replace('▁',' ').strip()) == hn}")
            # piece-level diff
            pm = difflib.SequenceMatcher(None, a, b, autojunk=False)
            for op, i1, i2, j1, j2 in pm.get_opcodes():
                if op != "equal": print(f"  pieces {op}: HF {a[i1:i2]} | SP {b[j1:j2]}")
