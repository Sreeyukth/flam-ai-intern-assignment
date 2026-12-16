"""Own article-level cluster bootstrap for P_primary IndicBERT parity vs English, from my own counts (my_counts.csv)."""
import sys, csv, json, collections
import numpy as np
sys.path.insert(0, sys.argv[1])
from v_common import LANGS, articles, ROOT  # ROOT added for [REPO] path
urls = articles(); order = list(dict.fromkeys(urls)); aidx = np.array([order.index(u) for u in urls]); A = len(order)
cnt = {l: np.zeros(1012, dtype=np.int64) for l in LANGS}
for r in csv.DictReader(open("my_counts.csv")):
    if r["variant"] == "P_primary": cnt[r["lang"]][int(r["idx"]) - 1] = int(r["hf_content"])
T = {l: np.bincount(aidx, weights=cnt[l], minlength=A) for l in LANGS}
theirs = json.load(open(ROOT / "results/A3-EXP-005b/boot/bootstrap.json"))["metrics"]
B = 10000
def run(M, label):
    print(f"--- {label}")
    for l in LANGS[1:]:
        r = (M @ T[l]) / (M @ T["eng_Latn"])
        lo, hi = np.percentile(r, [2.5, 97.5])
        t = theirs[f"parity|P_primary|{l}|indic-bert"]
        print(f"  {l}: point {cnt[l].sum()/cnt['eng_Latn'].sum():.6f} (theirs {t['point']:.6f})  CI [{lo:.4f}, {hi:.4f}] (theirs [{t['ci_cluster'][0]:.4f}, {t['ci_cluster'][1]:.4f}])  |dlo|={abs(lo-t['ci_cluster'][0]):.5f} |dhi|={abs(hi-t['ci_cluster'][1]):.5f}  se={r.std(ddof=1):.5f}")
# Route 1: different generator and seed, multinomial multiplicities
g = np.random.Generator(np.random.MT19937(777))
M1 = g.multinomial(A, np.full(A, 1.0 / A), size=B).astype(float)
run(M1, "own: MT19937 seed 777, multinomial article weights, B=10000")
# Route 2: second independent seed to show Monte Carlo spread of the endpoints
g2 = np.random.Generator(np.random.PCG64(31337))
M2 = np.stack([np.bincount(g2.integers(0, A, A), minlength=A) for _ in range(B)]).astype(float)
run(M2, "own: PCG64 seed 31337, index resampling, B=10000")
# Route 3: attempt to replicate the declared RNG (default_rng(20261214), first draw B x articles)
g3 = np.random.default_rng(20261214)
idx = g3.integers(0, A, size=(B, A))
M3 = np.stack([np.bincount(row, minlength=A) for row in idx]).astype(float)
run(M3, "replication attempt: default_rng(20261214).integers(0,281,(B,281)), articles in first-appearance order")
print("articles:", A, " eng total", cnt["eng_Latn"].sum(), {l: int(cnt[l].sum()) for l in LANGS})
print("route-3 exact float differences vs bootstrap.json:")
for l in LANGS[1:]:
    r = (M3 @ T[l]) / (M3 @ T["eng_Latn"]); lo, hi = np.percentile(r, [2.5, 97.5]); t = theirs[f"parity|P_primary|{l}|indic-bert"]["ci_cluster"]
    print(f"  {l}: {lo!r} vs {t[0]!r} (diff {lo-t[0]:.3e}); {hi!r} vs {t[1]!r} (diff {hi-t[1]:.3e})")
