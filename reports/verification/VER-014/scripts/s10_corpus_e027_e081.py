"""Corpus-level E-027 (defaults vs keep_accents) and E-081 (ZWNJ/ZWJ, round trip) on P_primary."""
import sys, unicodedata as ud, collections
sys.path.insert(0, sys.argv[1])
from v_common import *
td = load_hf(None); tk = load_hf(True); sp = load_sp()
Nk = tk.backend_tokenizer.normalizer
def mn_mc(s):
    c = collections.Counter(ud.category(ch) for ch in s); return c["Mn"], c["Mc"]
print("E-027 per language (P_primary): content tokens keep_accents -> defaults; Mn/Mc in text; Mn/Mc after decode (ka, defaults); unk counts")
for l in LANGS:
    S = build("P_primary", l)
    tka = tdf = 0; mi = [0, 0]; mk = [0, 0]; md = [0, 0]; uk = ud_ = 0; mk_nc = [0, 0]
    for s in S:
        a = tk(s, add_special_tokens=False)["input_ids"]; b = td(s, add_special_tokens=False)["input_ids"]
        tka += len(a); tdf += len(b); uk += a.count(1); ud_ += b.count(1)
        for acc, txt in ((mi, s), (mk, tk.decode(a)), (md, td.decode(b)), (mk_nc, tk.decode(a, clean_up_tokenization_spaces=False))):
            x, y = mn_mc(txt); acc[0] += x; acc[1] += y
    print(f"  {l}: tokens {tka} -> {tdf} (delta {tdf-tka:+d}, {100*(tdf-tka)/tka:+.1f}%)  text Mn/Mc={mi}  decoded ka={mk} (no-cleanup {mk_nc})  decoded defaults={md}  unk ka={uk} defaults={ud_}")
print("\nE-081 ZWNJ/ZWJ (P_primary)")
ZW = {"U+200C": "‌", "U+200D": "‍"}
for l in LANGS:
    S = build("P_primary", l)
    for name, ch in ZW.items():
        occ = sum(s.count(ch) for s in S); nsent = sum(1 for s in S if ch in s)
        if not occ: continue
        kept = space = 0; dtok_hf = dtok_sp = 0
        for s in S:
            if ch not in s: continue
            n = s.count(ch)
            hn = Nk.normalize_str(s); hn0 = Nk.normalize_str(s.replace(ch, ""))
            kept += hn.count(ch)
            # fate test: replace ch by a sentinel-free probe: normalized(s) must equal normalized(s with ch->" ")
            if hn == Nk.normalize_str(s.replace(ch, " ")): space += n
            dtok_hf += len(tk(s, add_special_tokens=False)["input_ids"]) - len(tk(s.replace(ch, ""), add_special_tokens=False)["input_ids"])
            dtok_sp += len(sp.EncodeAsIds(s.lower())) - len(sp.EncodeAsIds(s.replace(ch, "").lower()))
        print(f"  {l} {name}: occurrences {occ} in {nsent} sentences; kept in HF-normalized {kept}; occurrences in sentences where norm(s)==norm(s with ch->space): {space}; tokens(with)-tokens(without): HF {dtok_hf:+d}, SP {dtok_sp:+d}")
print("\nE-081 round trip on P_primary, keep_accents=True")
for l in LANGS:
    S = build("P_primary", l)
    res = collections.Counter(); res2 = collections.Counter(); other = []
    for i, s in enumerate(S):
        ids = tk(s, add_special_tokens=False)["input_ids"]
        own = " ".join(Nk.normalize_str(s).split())
        for r, dec in ((res, tk.decode(ids)), (res2, tk.decode(ids, clean_up_tokenization_spaces=False))):
            if dec == s: r["exact"] += 1
            elif dec == own: r["own_norm"] += 1
            else:
                r["other"] += 1
                if r is res: other.append((i+1, 1 in ids))
    print(f"  {l}: decode default {dict(res)}  | clean_up=False {dict(res2)}  | 'other' sentences (id, contains <unk>): {other}")
print("decode default clean_up_tokenization_spaces attr:", getattr(tk, "clean_up_tokenization_spaces", "?"))
