import csv, collections
from pathlib import Path
ROOT=Path(__file__).resolve().parents[5] / "submission/partA/results/A3-EXP-005a-r2/bench/per_sentence.csv"  # [REPO]
theirs = {}
for r in csv.DictReader(open(ROOT)):
    theirs[(r["variant"], r["lang"], int(r["sentence_id"].split("-")[1]))] = int(r["indic-bert"])
mine = {}; tot = collections.defaultdict(lambda: collections.Counter())
for r in csv.DictReader(open("my_counts.csv")):
    k = (r["variant"], r["lang"], int(r["idx"]))
    mine[k] = r
    for c in ("hf_content","sp_raw","sp_lower"): tot[(r["variant"], r["lang"])][c] += int(r[c])
    tot[(r["variant"], r["lang"])]["theirs"] += theirs[k]
print("keys equal:", set(theirs) == set(mine), len(theirs))
diff = [k for k in mine if int(mine[k]["hf_content"]) != theirs[k]]
print("per-sentence mismatches hf_content vs per_sentence.csv:", len(diff), diff[:5])
print(f"{'variant':24s}{'lang':10s}{'theirs':>8s}{'hf_mine':>8s}{'sp_lower':>9s}{'hf-spl':>7s}{'sp_raw':>8s}")
for (v,l),c in tot.items():
    print(f"{v:24s}{l:10s}{c['theirs']:8d}{c['hf_content']:8d}{c['sp_lower']:9d}{c['hf_content']-c['sp_lower']:7d}{c['sp_raw']:8d}")
# sentence-level hf vs sp_lower differences per cell (count of sentences, sum of abs, sum of signed)
print("\nsentence-level hf_content vs sp_lower differences per cell:")
cell = collections.defaultdict(list)
for k,r in mine.items():
    d = int(r["hf_content"]) - int(r["sp_lower"])
    if d: cell[(k[0],k[1])].append((k[2], d))
for c, L in sorted(cell.items()):
    print(c, "n_sent", len(L), "sum", sum(d for _,d in L), "sum_abs", sum(abs(d) for _,d in L), "neg_sentences", sum(1 for _,d in L if d<0))
