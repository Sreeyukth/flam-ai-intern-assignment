"""Determinism: hash of all 64,768 id sequences; repeated calls in one process, batch call, and separate fresh processes."""
import sys, hashlib
sys.path.insert(0, sys.argv[1])
from v_common import *
def digest(t, batch=False):
    h = hashlib.sha256()
    for v in VARIANTS:
        for l in LANGS:
            S = build(v, l)
            seqs = t(S, add_special_tokens=False)["input_ids"] if batch else [t(s, add_special_tokens=False)["input_ids"] for s in S]
            for ids in seqs: h.update((",".join(map(str, ids)) + "\n").encode())
    return h.hexdigest()
t = load_hf(True)
d1 = digest(t); d2 = digest(t); d3 = digest(t, batch=True)
t2 = load_hf(True); d4 = digest(t2)
print("call1", d1); print("call2", d2); print("batch", d3); print("reload", d4)
