# Defence checklist

For the live session. Every command below was run on 2026-12-16 (PROC-007) from `starter_kit/`. The likely
questions come from the assignment's defence section: "re-derive this number", "run your script with this
input", "add this flag live", and counterfactuals.

## Run the corrected method on pasted text (D1)

`a3_benchmark.py` only accepts the audited FLORES files. For pasted text, save two parallel files (same number of
lines) and use the same tokenizer loaders and primary preprocessing:

```
HF_HUB_OFFLINE=1 submission/.venv/bin/python - eng.txt hin.txt <<'EOF'
import json, sys
sys.path.insert(0, "submission/partA/scripts")
import a3_benchmark as ab, preprocess as pp
spec = json.load(open("submission/partA/config/a3_spec.json"))
toks = ab.load_tokenizers(spec, ("gpt2", "o200k_base", "xlm-roberta-base"))
ops = spec["variants"]["P_primary"]["ops"]
eng, other = ([pp.apply_ops(s, ops) for s in open(f, encoding="utf-8").read().splitlines() if s.strip()] for f in sys.argv[1:3])
assert len(eng) == len(other), "files must be parallel, line for line"
for name, t in toks.items():
    e = sum(len(t["content"](s)) for s in eng); o = sum(len(t["content"](s)) for s in other)
    print(f"{name:17s} eng {e:4d}  other {o:4d}  parity {o/e:.3f}  per-word ratio {(o/sum(map(ab.whitespace_words,other)))/(e/sum(map(ab.whitespace_words,eng))):.3f}")
EOF
```

The original script runs on any file as is: `python fertility.py --corpus eng=a.txt --corpus hin=b.txt`.

## Change a Part B input live (D2)

`bench/` is read-only, so copy the spec, edit the copy, and give a fresh output directory:

```
cp bench/model_spec.md /tmp/spec.md
sed -i '' 's/| `gpu_memory_utilization` | 0.92 |/| `gpu_memory_utilization` | 0.95 |/' /tmp/spec.md
submission/.venv/bin/python submission/partB/scripts/capacity.py --spec /tmp/spec.md --out /tmp/cap_095
```

At 0.95: 111,607 tokens, 27 full sequences (0.92: 105,329 and 25). The fp8 KV case is already printed as a
sensitivity row (210,658 tokens).

## Numbers to re-derive by hand (D3)

- KV bytes per token: 2 × 28 layers × 8 KV heads × 128 × 2 B = 114,688 B; 12.08e9 B ÷ 114,688 = 105,329 tokens
  (`partB/answers.md` B1).
- 200.9 tok/s = 24,576 tokens ÷ (2 × 61.16 s) (`partB/answers.md` B2).
- H1, H2, H3 originals and corrections: ledger E-008, E-009, E-014 (each row gives both numbers).

## Questions to have an answer ready for

- **Why gpt2 Hindi is 7.42 here and 5.89 in REPORT_v0 (D4):** corpus, denominator and estimator all differ, so the
  gap cannot be pinned on one flaw; per-word understates Hindi by 14.6% (E-016).
- **What looks wrong but is fine (D7):** NFC at fertility.py:49 changes nothing on the samples, and the
  precomposed-nukta counterfactual shows why it matters (E-018).
- **B2 if the 29 s is not preemption (D8):** E-056 is UNRESOLVED; the predicted gain is then 0%.
- **Part C statistics (D9):** within-gate ICC, Bonferroni, 324 items, a slower reviewer (E-073, E-074).
- **Why XLM-R as the Indic-aware tokenizer (D10):** it is multilingual, not Indic-specific. IndicBERT was gated
  for the A4 memo; it was measured later on branch `experiment/indicbert` (E-080, VERIFIED): parity 0.90–1.06,
  but it is an encoder, not FLM-4B's tokenizer.
- **Are the starter samples parallel (D5):** no. E-004 is MEASURED from your own review (RECON-005): 1 of 10 Hindi
  lines partly matches its same-row English line (S03), 3 match another row, 6 have no counterpart. So REPORT_v0's
  5.89× compares different sentences. VERIFIED (VER-015). If asked about S10: the Hindi is a statement ("the books
  are kept in the cupboard"), E7 a request ("please keep the books in the cupboard"); you judged it no counterpart.
  Counting it as partial gives 5 of 10 instead of 6; the files are still not parallel. Your gloss check ("all is
  correct") answered "for each of Claude's translations: correct, partly, wrong or unsure".
- **Is tokens per character a valid second metric (D6):** H4 (E-015) was not tested; do not claim it.
