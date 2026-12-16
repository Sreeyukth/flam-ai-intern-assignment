"""VER-015: independent checks of E-004 review CSV against the corpus files."""
import csv, hashlib, itertools, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]  # starter_kit/ (was an absolute path; redacted on copy)
HIN = ROOT / "corpus_sample/hin_sample.txt"
ENG = ROOT / "corpus_sample/eng_sample.txt"
CSV = ROOT / "submission/reports/human_review/E-004_review_sheet.csv"

for p in (HIN, ENG, CSV):
    print("sha256", hashlib.sha256(p.read_bytes()).hexdigest(), p.relative_to(ROOT))

def lines(p):
    b = p.read_bytes()
    print(f"{p.name}: {len(b)} bytes, LF={b.count(b'\\n')}, CR={b.count(b'\\r')}, BOM={b.startswith(b'\\xef\\xbb\\xbf')}, ends_LF={b.endswith(b'\\n')}")
    return b.decode("utf-8").split("\n")[:-1] if b.endswith(b"\n") else b.decode("utf-8").split("\n")

hin, eng = lines(HIN), lines(ENG)
print("n_hin", len(hin), "n_eng", len(eng))
with CSV.open(encoding="utf-8", newline="") as f:
    rows = list(csv.DictReader(f))
print("n_rows", len(rows), "ids", [r["id"] for r in rows])

# Step 1: byte-for-byte equality
mism = 0
for i, r in enumerate(rows):
    hb, eb = r["hin_line"].encode(), r["eng_same_line"].encode()
    ok_h = hb == hin[i].encode(); ok_e = eb == eng[i].encode()
    if not (ok_h and ok_e): mism += 1
    print(f"{r['id']} id_ok={r['id']==f'S{i+1:02d}'} hin_eq={ok_h} eng_eq={ok_e} dblspace_hin={'  ' in hin[i]} dblspace_eng={'  ' in eng[i]}")
print("byte mismatches:", mism)

# Step 2: tallies
A1 = [r["A1_same_line_judgment"] for r in rows]
A2 = [r["A2_counterpart_eng_line"] for r in rows]
same_idx = [r["id"] for r in rows if r["A1_same_line_judgment"] in ("acceptable", "questionable")]
print("A1 counts:", {k: A1.count(k) for k in sorted(set(A1))})
print("same-index matches (acceptable|questionable):", same_idx)
def parse(v):
    v = v.strip().lower()
    if v in ("none", ""): return None
    return int(v.split()[0].lstrip("e"))
hum = {r["id"]: parse(r["A2_counterpart_eng_line"]) for r in rows}
print("human A2:", hum)
off = [k for k, v in hum.items() if v is not None and v != int(k[1:])]
same_a2 = [k for k, v in hum.items() if v is not None and v == int(k[1:])]
none_h = [k for k, v in hum.items() if v is None]
print("A2 same-index:", same_a2, "off-index:", off, "none:", none_h, len(none_h))
def parse_ai(v):
    v = v.strip().lower()
    return None if v.startswith("none") else int(v.split()[1])
ai = {r["id"]: parse_ai(r["B_claude_claimed_match"]) for r in rows}
none_ai = [k for k, v in ai.items() if v is None]
print("AI claimed:", ai, "none:", none_ai, len(none_ai))
print("rows where human != AI:", [k for k in ai if ai[k] != hum[k]])
# consistency A1 vs A2
for k in hum:
    a1 = rows[int(k[1:])-1]["A1_same_line_judgment"]
    if (hum[k] == int(k[1:])) != (a1 in ("acceptable", "questionable")):
        print("A1/A2 inconsistency", k, a1, hum[k])
print("B1 values:", set(r["B1_gloss_judgment"] for r in rows))

# Step 6: alignments
pairs = {(int(k[1:]), v) for k, v in hum.items() if v is not None}
for s in range(-9, 10):
    n = sum(1 for (h, e) in pairs if e - h == s)
    if n: print(f"shift {s:+d}: {n} matched")
print("reversed (S_i<->E_{11-i}):", sum(1 for (h, e) in pairs if e == 11 - h))
# best permutation upper bound = number of distinct matched (each Hindi line has <=1 counterpart, English targets distinct?)
print("distinct English targets:", sorted(e for _, e in pairs), "-> max any 1:1 alignment =", len({e for _, e in pairs}))
print("English lines with no Hindi counterpart (human):", [e for e in range(1, 11) if e not in {e for _, e in pairs}])
