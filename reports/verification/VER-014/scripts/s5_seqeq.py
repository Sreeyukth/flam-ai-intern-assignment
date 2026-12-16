"""Piece/id-sequence equality HF(keep_accents=True) vs SP(x.lower()) for all 64,768 encodings; and normalized-string equality."""
import sys, collections
sys.path.insert(0, sys.argv[1])
from v_common import *
t = load_hf(True); sp = load_sp(); N = t.backend_tokenizer.normalizer
print("sp has Normalize:", hasattr(sp, "Normalize"))
idsdiff = collections.Counter(); normdiff = collections.Counter(); lowerdiff = collections.Counter()
for v in VARIANTS:
    for l in LANGS:
        for i, s in enumerate(build(v, l)):
            a = t(s, add_special_tokens=False)["input_ids"]
            b = sp.EncodeAsIds(s.lower())
            if a != b: idsdiff[(v, l)] += 1
            # normalized strings: HF normalizer then HF-style whitespace handling vs SP normalize (▁ form)
            hn = N.normalize_str(s)
            hn_ws = "▁" + "▁".join(hn.split())  # WhitespaceSplit + Metaspace(prepend always)
            sn = sp.Normalize(s.lower())
            if hn_ws != sn.replace(" ", "▁") and "▁" + "▁".join(sn.split()) != hn_ws: normdiff[(v, l)] += 1
            # does the HF Lowercase differ from Python lower on this text?
            if N.normalize_str(s) != N.normalize_str(s.lower()): lowerdiff[(v, l)] += 1
print("id-sequence differences per cell:", dict(idsdiff))
print("normalized-string differences per cell:", dict(normdiff))
print("cells where HF_norm(s) != HF_norm(s.lower()):", dict(lowerdiff))
