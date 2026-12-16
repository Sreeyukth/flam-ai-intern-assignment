import csv, re
from pathlib import Path
R = Path(__file__).resolve().parents[4]  # starter_kit/ (was an absolute path; redacted on copy)
for n in ("hin_sample.txt", "eng_sample.txt"):
    b = (R / "corpus_sample" / n).read_bytes()
    print(n, "bytes", len(b), "LF", b.count(b"\n"), "CR", b.count(b"\r"), "BOM", b[:3] == b"\xef\xbb\xbf", "endsLF", b.endswith(b"\n"), "empty_lines", sum(1 for l in b.split(b"\n")[:-1] if not l.strip()))
nb = (R / "submission/NOTEBOOK.md").read_text(encoding="utf-8").splitlines()[82:96]
tab = {}
for l in nb:
    m = re.match(r"\| (\d+) \| (.*?) \| (.*?) \| (.*?) \|$", l)
    if m: tab[f"S{int(m.group(1)):02d}"] = (m.group(2), m.group(4))
rows = list(csv.DictReader((R / "submission/reports/human_review/E-004_review_sheet.csv").open(encoding="utf-8", newline="")))
for r in rows:
    g, mt = tab[r["id"]]
    print(r["id"], "gloss_eq", g == r["B_claude_gloss"], "match_eq", mt == r["B_claude_claimed_match"])
