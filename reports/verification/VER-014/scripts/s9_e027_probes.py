"""E-027 probes: representative vowel signs (Mn/Mc), virama, anusvara, visarga, nukta in 7 Indic scripts.
Compare transformers defaults, keep_accents=True, and raw SentencePiece."""
import sys, unicodedata as ud
sys.path.insert(0, sys.argv[1])
from v_common import *
td = load_hf(None); tk = load_hf(True); sp = load_sp()
Nd = td.backend_tokenizer.normalizer; Nk = tk.backend_tokenizer.normalizer
def cps(s): return " ".join(f"{ord(c):04X}/{ud.category(c)}" for c in s)
def marks(s): return sum(1 for c in s if ud.category(c) in ("Mn", "Mc"))
probes = {
 "hin": ["भारत में विज्ञान की प्रगति", "कि", "की", "कु", "के", "को", "कं", "कः", "क्ष", "क़"],
 "mar": ["महाराष्ट्र", "ळा", "झाडं"],
 "ben": ["বাংলা ভাষা", "কি", "কী", "কে", "কো", "কৌ", "ক্ষ", "কং", "কঃ", "কঁ"],
 "kan": ["ಕನ್ನಡ ಭಾಷೆ", "ಕಿ", "ಕೀ", "ಕೆ", "ಕೇ", "ಕೊ", "ಕೋ", "ಕ್ಕ", "ಕಂ", "ಕಃ"],
 "tam": ["தமிழ் மொழி", "கி", "கீ", "கு", "கெ", "கொ", "க்", "கை"],
 "tel": ["తెలుగు భాష", "కి", "కీ", "కె", "కై", "క్క", "కం", "కః"],
 "mal": ["മലയാളം ഭാഷ", "കി", "കീ", "കെ", "കൊ", "ക്ക", "കം", "കൗ"],
}
for lang, items in probes.items():
    for x in items:
        x = ud.normalize("NFC", x)
        rd, rk = td(x, add_special_tokens=False)["input_ids"], tk(x, add_special_tokens=False)["input_ids"]
        print(f"[{lang}] {x}  input cps: {cps(x)}  marks={marks(x)}")
        print(f"   defaults:     norm={Nd.normalize_str(x)!r} cps={cps(Nd.normalize_str(x))} tokens={len(rd)} {td.convert_ids_to_tokens(rd)} decode={td.decode(rd)!r} marks_after={marks(td.decode(rd))}")
        print(f"   keep_accents: norm={Nk.normalize_str(x)!r} tokens={len(rk)} {tk.convert_ids_to_tokens(rk)} decode={tk.decode(rk)!r} marks_after={marks(tk.decode(rk))}")
        print(f"   raw SP:       norm={sp.Normalize(x)!r} tokens={len(sp.EncodeAsIds(x))} {sp.EncodeAsPieces(x)} decode={sp.DecodeIds(sp.EncodeAsIds(x))!r}")
# Which Indic marks does the default normalizer delete? exhaustive over Mn/Mc/Me code points of the 7 script blocks.
blocks = {"Deva": (0x0900, 0x097F), "Beng": (0x0980, 0x09FF), "Knda": (0x0C80, 0x0CFF), "Taml": (0x0B80, 0x0BFF), "Telu": (0x0C00, 0x0C7F), "Mlym": (0x0D00, 0x0D7F)}
base = {"Deva": "क", "Beng": "ক", "Knda": "ಕ", "Taml": "க", "Telu": "క", "Mlym": "ക"}
print("\nExhaustive mark scan (base consonant + mark, NFC not applied):")
for b, (lo, hi) in blocks.items():
    tot = kept_d = kept_k = 0; kept_list = []
    for cp in range(lo, hi + 1):
        c = chr(cp)
        if ud.category(c) not in ("Mn", "Mc", "Me") or not ud.name(c, ""): continue
        tot += 1; x = base[b] + c
        nd = Nd.normalize_str(x); nk = Nk.normalize_str(x)
        md = marks(nd); mk = marks(nk)
        if md: kept_d += 1; kept_list.append((f"U+{cp:04X}", ud.name(c), repr(nd), cps(nd)))
        if mk: kept_k += 1
    print(f"  {b}: {tot} assigned marks; defaults leaves a mark for {kept_d}; keep_accents leaves a mark for {kept_k}")
    for k in kept_list: print("     defaults kept:", k)
print("StripAccents also deletes Latin accents? defaults('café naïve') ->", repr(Nd.normalize_str("café naïve")), " keep_accents ->", repr(Nk.normalize_str("café naïve")))
