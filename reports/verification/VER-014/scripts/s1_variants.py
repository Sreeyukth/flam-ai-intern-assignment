import json, sys
sys.path.insert(0, sys.argv[1])
from v_common import *
audit = json.load(open(ROOT / "results/A3-EXP-003/audit/audit.json"))["variant_sha256"]
ok = 0; bad = []
for v in VARIANTS:
    for l in LANGS:
        h = sha(build(v, l))
        if h == audit[v][l]: ok += 1
        else: bad.append((v, l, h, audit[v][l]))
print("cells matching audit sha256:", ok, "/", len(VARIANTS)*len(LANGS)); print("mismatches:", bad)
u = articles(); print("distinct URLs:", len(set(u)))
# contiguity of articles
runs = sum(1 for i in range(len(u)) if i == 0 or u[i] != u[i-1]); print("URL runs (contiguous blocks):", runs)
