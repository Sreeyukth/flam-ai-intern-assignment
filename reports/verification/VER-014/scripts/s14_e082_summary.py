import sys, csv, collections
sys.path.insert(0, sys.argv[1])
from v_common import *
tk = load_hf(True); sp = load_sp()
rows = list(csv.DictReader(open("my_counts.csv")))
for v in ("V0_raw", "S1_no_nfc"):
    for l in LANGS:
        R = [r for r in rows if r["variant"] == v and r["lang"] == l]
        hf = sum(int(r["hf_content"]) for r in R); s = sum(int(r["sp_lower"]) for r in R)
        per = [(int(r["idx"]), int(r["hf_content"]) - int(r["sp_lower"])) for r in R if r["hf_content"] != r["sp_lower"]]
        if hf != s:
            S = build(v, l); unk_hf = sum(tk(S[i-1], add_special_tokens=False)["input_ids"].count(1) for i, _ in per)
            unk_sp = sum(sp.EncodeAsIds(S[i-1].lower()).count(1) for i, _ in per)
            print(f"{v} {l}: HF {hf} SP {s} diff {hf-s:+d} = {100*(hf-s)/s:.4f}% of SP, {100*(hf-s)/hf:.4f}% of HF; sentences {per}; <unk> in those sentences HF {unk_hf} SP {unk_sp}")
