"""Own per-sentence counts for every variant x language: HF keep_accents=True (content, with specials),
raw SentencePiece on the text and on Python-lowercased text. Writes my_counts.csv."""
import sys, csv, collections
sys.path.insert(0, sys.argv[1])
from v_common import *
t = load_hf(True)
sp = load_sp()
out = open("my_counts.csv", "w", newline="")
w = csv.writer(out)
w.writerow(["variant","lang","idx","hf_content","hf_with_special","first","last","sp_raw","sp_lower"])
overhead = collections.Counter(); maxlen = 0; firstlast = collections.Counter()
for v in VARIANTS:
    for l in LANGS:
        for i, s in enumerate(build(v, l)):
            c = t(s, add_special_tokens=False)["input_ids"]
            ws = t(s)["input_ids"]
            overhead[len(ws) - len(c)] += 1
            firstlast[(ws[0], ws[-1])] += 1
            assert ws[1:-1] == c
            maxlen = max(maxlen, len(ws))
            w.writerow([v, l, i+1, len(c), len(ws), ws[0], ws[-1], len(sp.EncodeAsIds(s)), len(sp.EncodeAsIds(s.lower()))])
out.close()
print("overhead histogram:", dict(overhead)); print("(first,last) id histogram:", dict(firstlast)); print("max length with specials:", maxlen)
