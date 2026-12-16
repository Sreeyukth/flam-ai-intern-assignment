"""Minimal pairs: ZWNJ/ZWJ in context (E-081); split vowel signs (E-082) mechanism; whitespace handling."""
import sys, unicodedata as ud
sys.path.insert(0, sys.argv[1])
from v_common import *
tk = load_hf(True); sp = load_sp(); N = tk.backend_tokenizer.normalizer
def cps(s): return " ".join(f"{ord(c):04X}" for c in s)
def show(x, tag=""):
    ids = tk(x, add_special_tokens=False)["input_ids"]
    print(f"  {tag:28s} in=[{cps(x)}]")
    print(f"      HF norm=[{cps(N.normalize_str(x))}] tokens={len(ids)} {tk.convert_ids_to_tokens(ids)} decode={tk.decode(ids)!r}")
    print(f"      SP norm=[{cps(sp.Normalize(x.lower()))}] tokens={len(sp.EncodeAsIds(x.lower()))} {sp.EncodeAsPieces(x.lower())} decode={sp.DecodeIds(sp.EncodeAsIds(x.lower()))!r}")
print("=== E-081 ZWNJ / ZWJ minimal pairs")
pairs = [
 ("mal ZWJ chillu-style", "അവന്‍ വന്നു", "അവന് വന്നു"),          # ന്‍ (virama+ZWJ)
 ("mal ZWNJ", "ഇന്‌ത്യ", "ഇന്ത്യ"),
 ("kan ZWNJ", "ಸರ್ಕಾರ್‌ ಆದೇಶ", "ಸರ್ಕಾರ್ ಆದೇಶ"),
 ("kan ZWNJ mid-word", "ಕನ್‌ನಡ", "ಕನ್ನಡ"),
 ("tel ZWNJ", "క్‌ష", "క్ష"),
 ("ben ZWNJ", "র‌্যাব", "র্যাব"),
 ("ben ZWJ", "র‍্যাব", "র্যাব"),
 ("hin ZWJ eyelash", "र्‍य", "र्य"),
 ("mar ZWJ", "क्‍ष", "क्ष"),
 ("ZWNJ next to space", "ಕನ್ನಡ ‌ಭಾಷೆ", "ಕನ್ನಡ ಭಾಷೆ"),
 ("ZWNJ at edges", "‌ಕನ್ನಡ‌", "ಕನ್ನಡ"),
]
for tag, a, b in pairs:
    print(f"[{tag}]")
    show(a, "with")
    show(b, "without")
    show(a.replace("‌", " ").replace("‍", " "), "ZW->space")
print("\n=== Does the HF normalizer itself collapse spaces? norm('a  b') =", repr(N.normalize_str("a  b")), " norm('a \\u200cb') =", repr(N.normalize_str("a ‌b")))
print("\n=== E-082 mechanism: split two-part vowel signs")
cases = [
 ("kan ಕೇಳಿ split", "ಕೇಳಿ"), ("kan ಕೇಳಿ NFC", ud.normalize("NFC", "ಕೇಳಿ")),
 ("ben কো split", "কো"), ("ben কো NFC", "কো"),
 ("ben ো mark pair alone", "ো"),
 ("kan pair alone", "ೇ"),
 ("tam கொ split", "கொ"), ("tel కై split", "కై"), ("mal കോ split", "കോ"),
 ("kan 3-part ೋ", "ಕೋ"),
]
for tag, x in cases:
    print(f"[{tag}]"); show(x, "")
print("\n=== Grapheme hypothesis: is the HF charsmap applied to whole grapheme clusters, not to substrings within a cluster?")
for tag, x in [("pair after space", "ক ো"), ("pair after ZWNJ", "ক‌ো"), ("pair after Latin", "aো"), ("ka+pair", "কো"), ("pair+ka", "োক")]:
    print(f"  {tag:18s} HF=[{cps(N.normalize_str(x))}]  SP=[{cps(sp.Normalize(x))}]")
print("\n=== Whitespace handling probes")
for x in ["  a   b  ", "a\tb", "a b", "a​b", "a　b", "a\nb", "''x''", "``x``", "İstanbul", "ǅ", "ß", "ＡＢＣ", "①", "ﬁ"]:
    ids = tk(x, add_special_tokens=False)["input_ids"]
    print(f"  {x!r:14s} HF pieces={tk.convert_ids_to_tokens(ids)}  SP(lower) pieces={sp.EncodeAsPieces(x.lower())}  SP(raw) pieces={sp.EncodeAsPieces(x)}")
