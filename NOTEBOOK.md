# Lab notebook: The Audit

Append-only, chronological. Entry template and ID scheme: `../.claude/rules/evidence.md`.
Labels: MEASURED / CALCULATED / ASSUMED / HYPOTHESIS (defined in `CLAUDE.md`).
Commands are run from the `starter_kit/` root unless stated.

---

## RECON-000: Inventory and integrity baseline

### Date
2026-12-14

### Research Question
What exactly did the previous intern leave us, and can we prove later that we never altered it?

### Methodology
Listed all files, read the PDF, `fertility.py`, `REPORT_v0.md`, `bench/*` in full. Recorded SHA-256.

### Execution Command
```
shasum -a 256 AI_Intern_Assignment_2026.pdf fertility.py REPORT_v0.md bench/model_spec.md bench/bench_log.csv corpus_sample/eng_sample.txt corpus_sample/hin_sample.txt
```

### Observed Results (MEASURED)
```
4fe106a7e90432fd2b70c10a9ab1cb92ed037277d1234ce91497de427f08c43f  AI_Intern_Assignment_2026.pdf
93528e332d552adad2bda677e82b6615a0d024be3a529fd146c6b4756e81d9d4  fertility.py
a461006b351881bc6c6545f855a66c6ac58664a8f4e93d6f42f8b5b436b66437  REPORT_v0.md
1544a15f1e1fe2d46b78d41efa02963c631cfa2f7d4ac3b044cb2767919b67f2  bench/model_spec.md
e6081ebfb5898b871929773c24ae1192dcd2e1cc6bf00aea647683ad39e98b89  bench/bench_log.csv
a9a232fdaab367df3eae3476d84bb91ed092d76f32fd0b4bb54ce4f8802473ed  corpus_sample/eng_sample.txt
8c3c668744b3ae971a7be645201746e6da98810a55014055d2d6e1658ae8f4da  corpus_sample/hin_sample.txt
```

### Conclusion
Baseline recorded. Any later checksum mismatch means a starter file was modified.

### Next Experiment
RECON-001 (corpus internals).

---

## RECON-001: Corpus sample internals

### Date
2026-12-14 (run 07:22 UTC)

### Research Question
Do the sample corpora contain anything (hidden characters, normalization forms, whitespace quirks,
misalignment) that could distort `fertility.py`'s numbers?

### Hypothesis
Planted quirks are likely, given the assignment says the script "has problems". Specifically:
irregular whitespace, and/or non-NFC Devanagari.

### Methodology
Codepoint census, NFC/NFD stability, consecutive-space scan, CR/BOM check. Then read both files
side by side to check the "parallel line-by-line" claim.

### Execution Command
```
python3 submission/recon/inspect_corpus.py corpus_sample/eng_sample.txt corpus_sample/hin_sample.txt
```
Output saved: `submission/recon/output/RECON-001_inspect_corpus.txt`

### Observed Results (MEASURED)
- eng: 10 lines, 78 `split()` words, 458 codepoints, 458 bytes, pure ASCII.
- hin: 10 lines, 61 `split()` words, 300 codepoints, 774 bytes.
- Consecutive spaces: eng line 7 (`books  in`), hin line 10 (`किताबें  अलमारी`).
- No CR, no BOM. Both files are NFC-stable **and** NFD-stable.
- Nukta appears as a separate codepoint U+093C (×3): फ़ is stored decomposed (U+092B U+093C).

**Surprise 1:** an earlier shell `wc -w` gave **62** Hindi words, while Python `split()` gives **61**.
Cause: ठ (U+0920) is encoded `E0 A4 A0`. Under a non-UTF-8 locale `wc` treats byte `0xA0` as Latin-1
NO-BREAK SPACE, i.e. whitespace, splitting "ठीक" (line 6). `wc -m` likewise reported 774 (bytes)
instead of 300 codepoints. Lesson: "word" and "character" counts depend on the tool and locale.
Our scripts count in Python with explicit definitions.

**Surprise 2: the files are not parallel.** Gloss of each Hindi line (AI-produced; **needs human
verification** before use as evidence):

| line | Hindi (gloss) | English at same line | content match in English |
|---|---|---|---|
| 1 | I really like morning tea | airport traffic record | none |
| 2 | It's raining lightly in Bengaluru today | Quarterly Review moved | none |
| 3 | I bought this book just yesterday | I bought this book yesterday from a small shop near MG Road | line 3 (partial; eng has extra content) |
| 4 | We're going to Mysuru next week | children playing cricket | line 8 |
| 5 | Have you eaten? | train on time | none |
| 6 | The train arrived right on time | NASA and ISRO | line 5 |
| 7 | Children are playing cricket in the field | books in cupboard | line 4 |
| 8 | I need a little water | visiting Mysuru | none |
| 9 | There was a lot of work at the office today | tea or coffee | none |
| 10 | The books are kept in the cupboard | GPU cluster | line 7 |

5 of 10 Hindi lines have an English counterpart somewhere, only 1 (partially) at the same index.
The 5 unmatched English lines (1, 2, 6, 9, 10) carry most of the acronyms and proper nouns (NASA,
ISRO, GPU, Quarterly Review, Bengaluru International Airport).

### Analysis
- Double spaces + `split(" ")` (fertility.py:62) will create empty-string words. This is now a
  testable HYPOTHESIS (H1), not a finding.
- NFC (fertility.py:49) can't change anything on these files. My first thought was that NFC might be
  a planted bug; on this data its effect is exactly zero. It becomes the F2 "fine" candidate and needs
  a demonstration on an input where NFC does act.
- If the files are not parallel, the per-line ratio in REPORT_v0 compares different sentences. That
  confound sits in the data, outside the code.

### Conclusion
Two concrete quirks found (double spaces; non-parallel content). Neither is yet shown to move the
reported numbers; that needs A2 experiments.

### Limitations
The glosses are machine-produced (Claude). The user must verify them.

### Next Experiment
A2-EXP-001: reproduce REPORT_v0's table with the original script, then isolate H1.

---

## RECON-002: Environment check

### Date
2026-12-14

### Research Question
Can we run `fertility.py` and HF tokenizers here?

### Execution Command
```
python3 --version; sw_vers; uname -m; df -h ~
python3 -c "import tiktoken"   # and transformers, tokenizers, sentencepiece, regex, pytest, ...
curl -s -o /dev/null -w "%{http_code}" https://huggingface.co/api/models/gpt2
```

### Observed Results (MEASURED)
macOS 26.6.2 arm64; system Python 3.15.2; none of the needed packages installed; Python 3.11 and
`uv` available; 24 GiB disk free; huggingface.co reachable (HTTP 307); HF cache holds
Qwen2.5-0.5B-Instruct and medgemma-4b-it.

### Analysis
HYPOTHESIS (untested): Rust-backed `tokenizers`/`tiktoken` may lack wheels for Python 3.15. Proposed
venv on Python 3.12 via `uv`. Awaiting user approval before installing anything.

### Next Experiment
Environment setup after Gate 1.

---

## RECON-003: Bench log internal consistency

### Date
2026-12-14 (run 07:22 UTC)

### Research Question
What does `reported_tok_s` actually count, and are the columns mutually consistent?

### Hypothesis
REPORT_v0 §2 says long prompts give "better throughput". If `reported_tok_s` includes prompt tokens,
longer prompts would inflate it mechanically.

### Methodology
For every row, recompute (P+G)·N/wall, G·N/wall, and a decode-time estimate
ttft + (G−1)·itl, then compare with `reported_tok_s`, `wall_clock_s`, and `e2e_ms_p95`.

### Execution Command
```
python3 submission/recon/bench_consistency.py bench/bench_log.csv
```
Output saved: `submission/recon/output/RECON-003_bench_consistency.txt`

### Observed Results (MEASURED)
- 13 rows, 11 columns, 0 empty cells.
- `reported_tok_s` matches (P+G)·N/wall in all 13 rows (max deviation 0.2 tok/s).
- Batch-24 long row: reported 1607.4; G·N/wall = 200.9 tok/s.
- **Surprise:** `e2e_ms_p95` > `wall_clock_s` in 12 of 13 rows (e.g. bs 1: 12.86 s vs 10.94 s).
  The exception is bs 48 (105.4 s vs 151.4 s).
- decode_est (ttft + 511·itl) for bs 24 long = 49.6 s vs wall 61.2 s: an 11.6 s gap, unexplained.

### Analysis
The hypothesis is supported: the harness counter includes prompt tokens. The e2e > wall pattern is
physically odd if all requests start together and wall clock spans the run. I have no explanation
yet; possibilities are client-side overhead outside the wall-clock window or a different clock. I am
not building any conclusion on `e2e_ms_p95` until it is explained.

### Conclusion
Recon-level: `reported_tok_s` = total (prompt + generated) tokens / wall clock. To be re-derived
formally and independently in B3.

### Limitations
Recon check only; no verifier pass yet.

### Next Experiment
B1-CALC-001 / B3-CALC-001 after Gate 1.

---

## RECON-004: Preliminary KV-cache arithmetic and unit convention

### Date
2026-12-14

### Research Question
Which unit convention (GB vs GiB) does the harness's `kv_cache_util` use, and does a ~25-sequence
capacity explain the preemptions?

### Execution Command
```
python3 -c "
b=2*28*8*128*2; print('KV bytes/token',b, b/1024,'KiB')
for name,cap,ovh in [('decimal GB',24e9,1.6e9),('GiB',24*2**30,1.6*2**30)]:
    kv=cap*0.92-4.2e9*2-ovh; toks=kv/b
    print(name,'KV budget %.3e'%kv,'tokens %.0f'%toks,'seqs@4096 %.2f'%(toks/4096),
      'util b16 %.3f b24 %.3f b64short %.3f'%(16*4096/toks,24*4096/toks,64*768/toks))
"
```

### Observed Results (CALCULATED)
```
KV bytes/token 114688 112.0 KiB
decimal GB KV budget 1.208e+10 tokens 105329 seqs@4096 25.72 util b16 0.622 b24 0.933 b64short 0.467
GiB KV budget 1.359e+10 tokens 118497 seqs@4096 28.93 util b16 0.553 b24 0.830 b64short 0.415
```
Logged `kv_cache_util`: bs16 long 0.62, bs24 long 0.93, bs64 short 0.47.

### Analysis
Decimal GB matches the log to two decimals at three independent points; GiB does not. Capacity is
≈25 full-length sequences. In the bs 32 row, 32 − 7 preempted = 25, consistent with that.
Caveat: the weights are taken as 4.2e9 params × 2 B; the spec gives no exact param count beyond "4.2 B".

### Conclusion
Preliminary only. B1-CALC-001 will script this with tests and a verifier pass.

### Next Experiment
B1-CALC-001 after Gate 1.

---

## SETUP-001: Python environment

### Date
2026-12-14 (Gate 1 approved by user)

### Execution Command
```
uv venv --python 3.12.11 submission/.venv
VIRTUAL_ENV=submission/.venv uv pip install -r submission/requirements.txt
VIRTUAL_ENV=submission/.venv uv pip freeze > submission/requirements.lock
submission/.venv/bin/python -m pytest -q submission/tools
```

### Observed Results (MEASURED)
Python 3.12.11 (already installed locally by uv, so no interpreter download). Key versions: tiktoken
0.14.0, transformers 5.27.1, tokenizers 0.23.3, sentencepiece 0.2.3, regex 2026.12.10,
huggingface_hub 2.7.0, pytest 9.2.0. Python's `unicodedata` is Unicode 15.0.0 (relevant for NFC).
No torch (transformers warns "PyTorch was not found"; expected, since only tokenizers are needed).
Full pin list: `submission/requirements.lock` (43 packages). Harness tests: 2 passed.

### Notes
Added `submission/tools/run_logged.py`: every experiment runs through it, writes
`results/<EXP-ID>/{stdout.txt,stderr.txt,run.json}`, and refuses to overwrite an existing results dir.

---

## A2-EXP-001: Reproduce REPORT_v0 §1 with the original script

### Date
2026-12-14 (run 07:33:24 UTC, 5.9 s)

### Research Question
Does the original, unmodified `fertility.py` with gpt2 reproduce REPORT_v0's table exactly? Every
later A2 delta is measured against this baseline, so it has to be ours, not the intern's word.

### Hypothesis
Exact reproduction, since the gpt2 BPE files are frozen (2019). If it didn't reproduce, the
tokenizer version would be the first suspect. (This expectation was written in
`reports/phase0_recon.md` §3.1 before the run.)

### Methodology
Run the original `fertility.py` (SHA-256 `93528e33…`, matches RECON-000) on the original samples via
the logging harness. Compare the printed values with REPORT_v0.md lines 12–13 and 17 by regex.

### Variables
Independent: none (pure reproduction). Fixed: script, corpora, tokenizer `gpt2` via tiktoken 0.14.0.

### Execution Command
```
export TIKTOKEN_CACHE_DIR="$PWD/submission/.cache/tiktoken"
submission/.venv/bin/python submission/tools/run_logged.py \
  --exp-id A2-EXP-001 --out-root submission/partA/results \
  --input fertility.py --input corpus_sample/eng_sample.txt --input corpus_sample/hin_sample.txt \
  --hash-dir submission/.cache/tiktoken \
  -- submission/.venv/bin/python fertility.py --corpus eng=corpus_sample/eng_sample.txt \
     --corpus hin=corpus_sample/hin_sample.txt --tokenizer gpt2
```

### Observed Results (MEASURED)
```
lang      fertility (tok/word)    tok/char
eng                       1.27       0.226
hin                       7.45       1.579
hin is 5.89x the fertility of eng (worse tokenization)
```
`comparison_vs_REPORT_v0.txt`: ALL MATCH (eng 1.27/0.226, hin 7.45/1.579, ratio 5.89). stderr empty.
GPT-2 BPE files downloaded by tiktoken to the project cache; their SHA-256 values
(`196139668be63f3b…` encoder.json, `1ce1664773c50f3e…` vocab.bpe) equal the hashes pinned in
tiktoken's `tiktoken_ext/openai_public.py`, so this is the canonical GPT-2 vocabulary.

### Analysis
The intern's numbers are genuinely what this script outputs on these inputs. Any error lies in what
the script computes or in the inputs, not in transcription. "Reproducible" doesn't mean "correct":
reproducing confirms the baseline, not the claims.

### Conclusion
Baseline established: eng 1.27 / 0.226, hin 7.45 / 1.579, ratio 5.89×.

### Limitations
The script prints only 2–3 decimals. Small A2 deltas need unrounded values, so A2-EXP-002+ will
import the original module's functions read-only (the `__main__` guard allows import; the only
import-time side effect is `random.seed(1337)`), plus a copy in `partA/experiments/` with a
one-change diff per hypothesis.

### Next Experiment
A2-EXP-002: H1 (`split(" ")` vs `split()`), isolated, on the same samples.

---

## A2-EXP-002: H1, `split(" ")` counts empty strings as words

### Date
2026-12-14

### Research Question
Does `line.split(" ")` (fertility.py:62) distort the reported fertility, and by how much?

### Hypothesis (written before the tokenizer run)
`str.split(" ")` splits on every single space, so a double space yields an empty-string "word".
`str.split()` splits on runs of any whitespace and drops empties. Pre-check (no tokenizer, word
counts only): exactly two lines differ: eng line 7 (8 → 7 words) and hin line 10 (6 → 5 words),
one empty string each. No tabs or NBSP exist in the samples (RECON-001), so nothing else differs.

Predictions:
1. tok/char unchanged **exactly** (the split never touches `encode()` or `len()`).
2. Fertility rises after the fix for both languages: only those two lines change, their per-line
   fertility is multiplied by 8/7 (eng) and 6/5 (hin), and the result is averaged over 10 lines.
3. Hindi rises more (bigger multiplier, ~6× larger per-line fertility), so the hin/eng ratio rises.
4. Rough size (my estimate from ~1.27 and ~7.45 tok/word): eng ≈ +0.02 (~+1.5%), hin ≈ +0.15
   (~+2%), ratio ≈ +0.5–1%. A small distortion: real, but not what drives the 5.89× headline.

### Methodology
One-line change, everything else identical:
- Copy the original to `partA/experiments/A2-EXP-002/fertility_h1.py`, change line 62 only, save the diff.
- (a) Run the patched copy via its CLI, same arguments as A2-EXP-001 (printed-precision comparison).
- (b) `partA/scripts/compare_variants.py` imports the original and the patched module from their
  paths (the original is never modified) and prints unrounded values and per-line differences.

### Execution Command
First attempt **failed** (A2-EXP-002a, operator error): I passed the `--input ...` flags through an
unquoted zsh variable. zsh doesn't word-split, so the harness tried to execute the flag string as a
program. The harness had already created an empty results dir. Fixes: documented the failure in
`results/A2-EXP-002a/FAILED.md`; harness now writes run.json even when the command can't start
(regression test added, 3/3 pass); re-run with explicit arguments:
```
export TIKTOKEN_CACHE_DIR="$PWD/submission/.cache/tiktoken"
# (a) patched CLI
submission/.venv/bin/python submission/tools/run_logged.py --exp-id A2-EXP-002a-r2 \
  --out-root submission/partA/results --input fertility.py \
  --input submission/partA/experiments/A2-EXP-002/fertility_h1.py \
  --input corpus_sample/eng_sample.txt --input corpus_sample/hin_sample.txt \
  --hash-dir submission/.cache/tiktoken \
  -- submission/.venv/bin/python submission/partA/experiments/A2-EXP-002/fertility_h1.py \
     --corpus eng=corpus_sample/eng_sample.txt --corpus hin=corpus_sample/hin_sample.txt --tokenizer gpt2
# (b) full-precision comparison (same --input flags + compare_variants.py)
submission/.venv/bin/python submission/tools/run_logged.py --exp-id A2-EXP-002b ... \
  -- submission/.venv/bin/python submission/partA/scripts/compare_variants.py \
     --original fertility.py --variant submission/partA/experiments/A2-EXP-002/fertility_h1.py \
     --corpus eng=corpus_sample/eng_sample.txt --corpus hin=corpus_sample/hin_sample.txt \
     --tokenizer gpt2 --out submission/partA/results/A2-EXP-002b/compare.json
```
Diff (exactly one line): `partA/experiments/A2-EXP-002/h1.diff`.

### Observed Results (MEASURED)
(a) Patched CLI: eng 1.28 / 0.226, hin 7.60 / 1.579, ratio 5.92× (vs A2-EXP-001: 1.27 / 7.45 / 5.89×).

(b) Unrounded:
```
lang  metric          original     variant      abs Δ    rel Δ
eng   tok/word        1.265206    1.283063  +0.017857   +1.41%
eng   tok/char        0.225636    0.225636  +0.000000   +0.00%
      changed lines: [7]
hin   tok/word        7.448452    7.598452  +0.150000   +2.01%
hin   tok/char        1.579108    1.579108  +0.000000   +0.00%
      changed lines: [10]
ratio hin/eng fertility: original 5.8871x  variant 5.9221x  Δ +0.0350 (+0.59%)
```
Independent arithmetic check (raw token counts, gpt2): eng line 7 = 10 tokens, hin line 10 = 45 tokens.
Δ = t·(1/b − 1/a)/N gives 10·(1/7 − 1/8)/10 = 0.017857 and 45·(1/5 − 1/6)/10 = 0.150000. Exact match.

### Analysis
All four predictions held: tok/char untouched; both fertilities rise after the fix; Hindi rises more;
the ratio moves +0.59%. The mechanism is fully accounted for: one empty-string "word" per affected
line, entering a 10-line mean. The original script **under-reports** fertility (eng −1.39%,
hin −1.97% relative to the fixed value) and slightly **understates** the hin/eng ratio.

### Conclusion
H1 CONFIRMED as a real code bug: `split(" ")` counts empty strings as words whenever whitespace
repeats. Distortion on the samples is **small** (−0.018 eng, −0.150 hin tok/word; ratio −0.035×) and
does not explain the 5.89× headline. Defensible as a correctness bug, not as a cause of the conclusion.

### Limitations
- Magnitude is corpus-dependent: it scales with the frequency of repeated whitespace. Edited text
  like FLORES may have almost none (to be measured in A1). User-typed production text can have more.
- Magnitude also depends on the aggregation (H3): under the mean of per-line ratios, one affected line
  carries 1/10 weight. Under Σtokens/Σwords it would differ. Measured separately, to keep this
  experiment isolated.
- Untested: whether `split()` vs `split(" ")` matters for tabs or U+00A0 NBSP (none in the samples).
- Not yet independently verified by the research-verifier agent.

### Next Experiment
A2-EXP-003: H2, `.lower()` before encoding (same isolation design).

---

## A2-EXP-003: H2, `.lower()` before encoding

### Date
2026-12-14

### Research Question
Does lowercasing every line before tokenizing (fertility.py:60) change the measured numbers? If so,
in which direction and by how much? Production traffic is not lowercased, and GPT-2's BPE is
case-sensitive, so the script measures text we never serve.

### Hypothesis (written before the tokenizer run)
Pre-check (no tokenizer): `lower()` changes the text of 10/10 eng lines and 0/10 hin lines, and
changes **no** whitespace word counts and **no** `len()` values in either file. So any effect is
purely in the token counts (numerators), on the English side only.

Predictions:
1. Hindi: bit-identical results (Devanagari has no case).
2. English: token counts change. My expected direction, **low confidence**: lowercasing *raises* the
   token count. GPT-2 learned from cased web text, so cased forms of names and acronyms (" NASA",
   " Thursday", " ISRO", " GPU") are more likely single tokens than their lowercase forms. Sentence-
   initial words ("The" → "the") are probably single tokens either way. If right, removing `.lower()`
   lowers eng fertility and tok/char, and **raises** the hin/eng ratio.
3. Magnitude: a few percent on eng; it depends on how many names/acronyms are in the 10 lines (many:
   NASA, ISRO, GPU, MG Road, Bengaluru, Mysuru, Quarterly Review, Thursday, March).

### Methodology
Same isolation design as A2-EXP-002: copy the original to `partA/experiments/A2-EXP-003/fertility_h2.py`
and comment out line 60 only (diff saved). Run (a) the patched CLI and (b) `compare_variants.py`.
Diagnostic (c): `partA/scripts/case_token_diff.py` prints the GPT-2 token pieces of each English line,
cased vs lowercased, to show which words drive any delta.

### Execution Command
```
export TIKTOKEN_CACHE_DIR="$PWD/submission/.cache/tiktoken"
# (a) patched CLI
submission/.venv/bin/python submission/tools/run_logged.py --exp-id A2-EXP-003a \
  --out-root submission/partA/results --input fertility.py \
  --input submission/partA/experiments/A2-EXP-003/fertility_h2.py \
  --input corpus_sample/eng_sample.txt --input corpus_sample/hin_sample.txt \
  --hash-dir submission/.cache/tiktoken \
  -- submission/.venv/bin/python submission/partA/experiments/A2-EXP-003/fertility_h2.py \
     --corpus eng=corpus_sample/eng_sample.txt --corpus hin=corpus_sample/hin_sample.txt --tokenizer gpt2
# (b) full precision
submission/.venv/bin/python submission/tools/run_logged.py --exp-id A2-EXP-003b ... \
  -- submission/.venv/bin/python submission/partA/scripts/compare_variants.py --original fertility.py \
     --variant submission/partA/experiments/A2-EXP-003/fertility_h2.py \
     --corpus eng=corpus_sample/eng_sample.txt --corpus hin=corpus_sample/hin_sample.txt \
     --tokenizer gpt2 --out submission/partA/results/A2-EXP-003b/compare.json
# (c) token pieces
submission/.venv/bin/python submission/tools/run_logged.py --exp-id A2-EXP-003c ... \
  -- submission/.venv/bin/python submission/partA/scripts/case_token_diff.py \
     --corpus corpus_sample/eng_sample.txt --tokenizer gpt2 \
     --out submission/partA/results/A2-EXP-003c/case_tokens.json
```
Diff (exactly one line): `partA/experiments/A2-EXP-003/h2.diff`.

### Observed Results (MEASURED)
(a) Patched CLI: eng 1.23 / 0.220, hin 7.45 / 1.579, ratio 6.06× (vs baseline 1.27 / 7.45 / 5.89×).

(b) Unrounded:
```
eng   tok/word        1.265206    1.229329  -0.035877   -2.84%
eng   tok/char        0.225636    0.219562  -0.006074   -2.69%
      changed lines: [2, 6, 10]
hin   tok/word        7.448452    7.448452  +0.000000   +0.00%
hin   tok/char        1.579108    1.579108  +0.000000   +0.00%
ratio hin/eng fertility: original 5.8871x  variant 6.0590x  Δ +0.1718 (+2.92%)
```
(c) Token pieces (GPT-2), only the 3 lines that differ:
```
line 2:  cased: The| Quarterly| Review| meeting| moved| to| Thursday|.       (8)
         lower: the| quarterly| review| meeting| moved| to| th|ursday|.     (9)
line 6:  cased: NASA| and| IS|RO| announced| a| joint| mission| update|.     (10)
         lower: n|asa| and| is|ro| announced| a| joint| mission| update|.   (11)
line 10: cased: The| GPU| cluster| ran| out| of| memory| during| the| night| job|.   (12)
         lower: the| g|pu| cluster| ran| out| of| memory| during| the| night| job|. (13)
TOTAL eng tokens: cased 96, lower 99 (+3.12%)
```
Independent arithmetic check: Δfert = −(1/7 + 1/8 + 1/11)/10 = −0.035877 and
Δtpc = −(1/47 + 1/47 + 1/55)/10 = −0.006074. Both match to 6 decimals.

### Analysis
All three predictions held, including the low-confidence direction. Lowercasing breaks cased words
that GPT-2's vocabulary holds as single tokens (" Thursday", " NASA", " GPU") into two pieces each.
Surprises: " ISRO" is 2 pieces either way, and the other proper nouns (Bengaluru, MG Road, Mysuru,
March) tokenize identically cased or not. Hindi is bit-identical, as expected.

**Pattern across H1 and H2:** both code bugs bias the script *toward a smaller* Hindi/English gap.
H1 deflates both fertilities, Hindi more in absolute terms. H2 inflates English only. Fixing them
*raises* the gpt2 ratio (5.89× → 5.92× with H1 alone, → 6.06× with H2 alone). So the code bugs don't
explain why the report's 5.89× headline is wrong. If the headline is misleading, the cause lies in
what is being measured (H5 denominator, H6 non-parallel inputs, tokenizer choice), not in these slips.

### Conclusion
H2 CONFIRMED as a measurement bug: the script measures lowercased text that is never served, which
inflates English GPT-2 token counts by 3.1% on the sample (3 of 96 tokens). Effect on reported numbers:
eng fertility overstated by 0.036 (+2.9% vs the fixed value), eng tok/char by 0.006, so the hin/eng
fertility ratio is **understated** by 0.17× (5.89× vs 6.06×). Larger than H1, still second-order.

### Limitations
- Magnitude depends on the density of capitalized names/acronyms (this sample is unusually dense:
  NASA, ISRO, GPU, MG Road) and on the tokenizer. An uncased tokenizer (whose normalizer lowercases
  anyway) would show zero effect. To be re-measured on FLORES in A1/A3.
- Measured in isolation. H1 and H2 change disjoint lines (H1: eng 7, hin 10; H2: eng 2, 6, 10), so
  under the per-line mean their effects should add, but that is an untested prediction until a
  combined run.
- Not yet independently verified by the research-verifier agent.

### Next Experiment
A2-EXP-004: H3, mean of per-line ratios vs ratio of totals.

---

## PROC-001: Adopt the Independent Verification and Evidence Integrity Protocol

### Date
2026-12-14 (after A2-EXP-003; before A2-EXP-004)

### What changed and why
At the user's request, verification is now a defined gate, not a habit. The protocol lives in the
root `CLAUDE.md`. Summary:
- Claim statuses: HYPOTHESIS / MEASURED / CALCULATED / VERIFIED / UNRESOLVED / REJECTED (+ ASSUMED
  for inputs). These replace the earlier four labels, which map 1:1 into this set.
- VERIFIED requires: an independent-method check, a Research Verifier challenge backed by its own
  executed re-derivation, a regression test, and (for language-judgment claims) the user's check.
  Agreement between AI agents is never evidence.
- `reports/EVIDENCE_LEDGER.md` tracks every finding. Only VERIFIED rows may be stated as fact in
  deliverables.

### Effect on earlier entries
Entries A2-EXP-002/003 say "CONFIRMED". Under the protocol those findings (ledger E-008, E-009) are
MEASURED: the independent hand-formula check is done; verifier pass and regression tests are pending.
No earlier result changed.

### Correction found while building the ledger
`reports/phase0_recon.md` §3.3 stated the bs-24 prefill compute bound as "≥ 6 s". Re-computed:
24 × 3584 × 2 × 4.2e9 = 7.2253e14 FLOP / 121e12 FLOP/s = **5.971 s**. Corrected to "≈ 5.97 s" in the
report and ledger (E-013). The conclusion is unchanged: the bound is still ≈ 12× the observed 0.5 s
median TTFT.

### Next
Bring E-008 and E-009 through the gate (regression tests + one batched verifier pass), then A2-EXP-004.

---

## VER-001: Regression tests + blind verification of E-008 (H1) and E-009 (H2)

### Date
2026-12-14

### Research Question
Do H1 and H2 survive the VERIFIED gate: regression tests, plus an adversarial verifier that rebuilds
every number from scratch without seeing my reasoning?

### Methodology
1. Regression tests (`partA/tests/test_a2_regressions.py`, 8 tests): tokenizer-free behaviour tests
   pin what the original does and what the fix does; corpus tests pin the gpt2 numbers.
   **Mutation check:** feeding the original's behaviour into the "fixed" tests made all 4 fail, so the
   tests detect the bugs.
2. Research Verifier, blind brief (claims + paths only; told not to read the notebook or my checks, and
   not to reuse my comparison scripts).
3. Lead re-checked every *new* claim from the verifier with separate code (protocol §8).

### Execution Command
```
submission/.venv/bin/python -m pytest -q submission/partA/tests submission/tools   # 11 passed
```
Verifier report: `reports/verification/VER-001_E008_E009.md` (includes the lead spot-check).

### Observed Results (MEASURED)
- Verifier: **CONFIRMED-WITH-CORRECTION** for both claims. All my numbers reproduced exactly (its own
  implementation, exact fractions).
- Corrections it required:
  - E-008 wording: k consecutive spaces add k−1 empties; the claim is scoped to *this* one-line fix.
    Collapsing whitespace is an equally defensible fix that also removes a stray `' '` token
    (ratio 5.9730×).
  - E-009 **factual error (mine)**: NASA opens line 6, so the token is `NASA` with no leading space.
    I had written " NASA". My test used " NASA"; that is true in isolation but not the corpus form.
    Fixed the test; still 11/11 pass.
  - E-009 **framing**: "bug / never served" over-claims. The comment shows lowercasing was deliberate,
    and nothing proves production traffic is cased. The defensible statement: deliberate but invalid
    for the serving-cost purpose, because it alters only the English side.
- New findings from its attacks, all re-checked by me with separate code (exact match):
  - pooled Σtok/Σword: H1 5.9076 → 5.9285, H2 → 6.0922, both → 6.1137 (mean of ratios, both: 6.0925)
  - tokenizer dependence: Qwen2.5 H2 effect only +0.83% (` Mysuru` gets *cheaper* when lowercased:
    `ĠM|ys|uru` → `Ġmys|uru`)

### Analysis
The gate did its job. The numbers were right, but the verifier found a factual slip (the NASA token
form) and an over-claim (calling a deliberate design choice a "bug" and asserting "never served")
that an examiner could have used against us. Narrower wording is stronger in a defense.
The pooled and Qwen results also show the direction of both effects is robust; only the magnitudes
depend on aggregation and tokenizer.

### Conclusion
E-008 and E-009 → **VERIFIED**, with corrected wording (ledger). New MEASURED rows: E-021
(alternative whitespace fix), E-022 (tokenizer dependence), E-023 (combined effect 6.0925×).

### Limitations
Both effects are measured on 10-line toy samples. Magnitudes on FLORES will differ (fewer double
spaces, different acronym density). E-021–E-023 lack regression tests.

### Next Experiment
A2-EXP-004: H3 (mean of per-line ratios vs Σtokens/Σwords). The verifier's pooled numbers give a
preview, so H3's claim must be about the *aggregation itself*, isolated from H1 and H2.

---

## A2-EXP-004: H3, mean of per-line ratios vs pooled aggregation

### Date
2026-12-14 (after commit 48ca858)

### Research Question
fertility.py:64–67 averages per-line ratios. Does that estimator give materially different numbers
from the pooled corpus rate (Σtokens / Σunits), with everything else held identical? Which estimator
matches the report's purpose (a serving-cost ratio)?

### Hypothesis and derivation (written before the run)
Per line i: tᵢ tokens, wᵢ words, fᵢ = tᵢ/wᵢ; N lines; W = Σwᵢ; w̄ = W/N.
- Original: M = (1/N)·Σfᵢ (each line weighted equally).
- Pooled:   P = Σtᵢ/Σwᵢ = Σ(wᵢ/W)·fᵢ (word-weighted; total tokens are what cost scales with).
- Identity: P − M = Σ(wᵢ/W − 1/N)·fᵢ = Cov_pop(w, f)/w̄. The same holds for tok/char with cᵢ
  in place of wᵢ.

Disclosure: VER-001 already reported the pooled *fertility* ratio under the original preprocessing
(5.9076 vs 5.8871), so that number is **not a blind prediction**. Untested so far: the isolated
code-path result, pooled tok/char, and whether the covariance identity reproduces the measured gap.

Predictions:
1. Pooled vs mean differ by < 2% per language on these samples. Line lengths are similar (7–12 words),
   so Cov(w, f) is small.
2. Measured P − M equals Cov_pop(w, f)/w̄ computed separately from per-line counts, to floating-point
   precision (it is an algebraic identity; a mismatch would mean the code is not doing what I think).
3. Pooled is the right estimator for a cost claim. The per-line mean answers a different question
   (the fertility of an average line). On these samples the distortion is small, so H3 is a
   methodological mismatch, not a driver of the 5.89× headline.

### Methodology
Isolation: copy the original to `partA/experiments/A2-EXP-004/fertility_h3.py`; change only the
aggregation (the two `append` lines and the `return` line inside `analyze`). `.lower()` and
`split(" ")` are **kept as in the original**, so H1/H2 corrections are not mixed in. Same inputs, same
tokenizer (gpt2, tiktoken 0.14.0, same cached BPE files).
(a) patched CLI; (b) `compare_variants.py` (unrounded); (c) a new
`partA/scripts/aggregation_decomposition.py` that recomputes per-line tᵢ, wᵢ, cᵢ from raw tiktoken with
the original preprocessing written out explicitly, then computes M, P, and the covariance identity.

### Execution Command
```
export TIKTOKEN_CACHE_DIR="$PWD/submission/.cache/tiktoken"
# (a) patched CLI
submission/.venv/bin/python submission/tools/run_logged.py --exp-id A2-EXP-004a \
  --out-root submission/partA/results --input fertility.py \
  --input submission/partA/experiments/A2-EXP-004/fertility_h3.py \
  --input corpus_sample/eng_sample.txt --input corpus_sample/hin_sample.txt \
  --hash-dir submission/.cache/tiktoken \
  -- submission/.venv/bin/python submission/partA/experiments/A2-EXP-004/fertility_h3.py \
     --corpus eng=corpus_sample/eng_sample.txt --corpus hin=corpus_sample/hin_sample.txt --tokenizer gpt2
# (b) unrounded comparison
submission/.venv/bin/python submission/tools/run_logged.py --exp-id A2-EXP-004b ... \
  -- submission/.venv/bin/python submission/partA/scripts/compare_variants.py --original fertility.py \
     --variant submission/partA/experiments/A2-EXP-004/fertility_h3.py \
     --corpus eng=corpus_sample/eng_sample.txt --corpus hin=corpus_sample/hin_sample.txt \
     --tokenizer gpt2 --out submission/partA/results/A2-EXP-004b/compare.json
# (c) independent decomposition
submission/.venv/bin/python submission/tools/run_logged.py --exp-id A2-EXP-004c ... \
  -- submission/.venv/bin/python submission/partA/scripts/aggregation_decomposition.py \
     --corpus eng=corpus_sample/eng_sample.txt --corpus hin=corpus_sample/hin_sample.txt \
     --out submission/partA/results/A2-EXP-004c/decomposition.json
```
Isolation check: `h3.diff` touches only the two `append` lines and the `return` in `analyze`. Lines 1–63
(including `line.lower()` at 60 and `split(" ")` at 62) and everything after `analyze` are byte-identical
to the original (`cmp`).

### Observed Results (MEASURED; baseline = original per-line mean, A2-EXP-001)
| metric | baseline M | pooled P | abs Δ | rel Δ | Cov/ū (separate) | residual |
|---|---|---|---|---|---|---|
| eng tok/word | 1.265206 | 1.253165 (99/79) | −0.012041 | −0.95% | −0.012041 | 1.2e-16 |
| hin tok/word | 7.448452 | 7.403226 (459/62) | −0.045227 | −0.61% | −0.045227 | 6.5e-16 |
| eng tok/char | 0.225636 | 0.220982 (99/448) | −0.004654 | −2.06% | −0.004654 | −1.7e-17 |
| hin tok/char | 1.579108 | 1.582759 (459/290) | +0.003650 | +0.23% | +0.003650 | 9.7e-17 |
| hin/eng fertility ratio | 5.8871× | 5.9076× | +0.0205 | +0.35% | | |
| hin/eng tok/char ratio | 6.9985× | 7.1624× | +0.1639 | +2.34% | | |

(c) independently reproduces the original's M values (1.265206 / 7.448452 / 0.225636 / 1.579108) without
calling fertility.py. That gives E-001 its missing independent route.
`compare_variants` reports no changed *lines*. That is expected: for a single line the mean and the
pooled rate are the same number, so the change only shows at corpus level.
Regression tests: 5 new `test_E014_*`, 16/16 suite passes; a mutation check (roles swapped) fails all 4
discriminating tests.

### Analysis
- Prediction 2 held exactly: the covariance identity reproduces every gap to ~1e-16.
- Prediction 1 **partly failed**: I predicted < 2% per language, and eng tok/char moved −2.06%.
  Lesson: per-char rates are more sensitive to line-length variation than per-word rates here.
- Sign: Cov(u, f) < 0 for both fertilities, meaning shorter lines have higher fertility.
  HYPOTHESIS (untested): a fixed per-line token overhead, e.g. sentence-final punctuation ('.', '?',
  '।') tokenized separately, weighs more in short lines. If true, the per-line mean would diverge
  further on short-message traffic (chat), which matters for A3's choice of estimator.
- REPORT_v0's "7.0× per character" is the per-line-mean value (6.9985×); pooled is 7.16×.
- Purpose: a cost claim ("6× more per request") is about total tokens for equal content, which is
  Σtokens/Σunits. The per-line mean answers "fertility of an average line". It is not wrong as
  arithmetic, but it is the wrong estimator for the claim made.

### Conclusion
E-014 MEASURED (independent check done, tests done; verifier pending). H3 is an estimator mismatch:
a small effect on these samples (fertility ratio +0.35%, tok/char ratio +2.34%), in the same direction
as H1/H2 (it understates the Hindi gap), and not the driver of the headline.

### Limitations
10-line samples with similar line lengths; the gap scales with line-length dispersion (to be measured on
FLORES). The punctuation-overhead explanation for the sign is untested.

### Next Experiment
VER-002 (verifier verdict on E-014), then F1–F4 ("looks suspicious but fine" candidates).

---

## VER-002: Blind verification of E-014 (H3)

### Date
2026-12-14

### Methodology
Research Verifier, blind brief (claim + paths; no notebook, no prior verifier reports, no reuse of my
scripts). Then I re-checked each of its new claims with separate code (protocol §8).
Report: `reports/verification/VER-002_E014.md`.

### Observed Results (MEASURED)
- Verdict: **CONFIRMED.** All 6 numbers reproduced in exact `Fraction` arithmetic. Identity
  P − M = Cov_pop(u, f)/ū proven algebraically (needs only uᵢ > 0) and exact on all 4 cases.
  Isolation confirmed by its own diff.
- Limits on scope (no numeric correction):
  - **Sign flips with Qwen2.5**: fertility-ratio shift −0.14% (gpt2: +0.35%); hin tok/char −0.23%
    (gpt2: +0.23%). Re-checked by me: matches. → E-024.
  - **Mechanism**: positive OLS intercepts mean a fixed per-line token overhead, hence Cov < 0 and P < M.
    Final punctuation is part of it (`।` = 2 gpt2 tokens) but not all: stripping it halves the eng
    per-word gap (−0.95% → −0.45%). Re-checked: matches. → E-025. This **partly supports** my
    A2-EXP-004 hypothesis (punctuation overhead): punctuation contributes, but it is not the whole story.
  - **Can be large**: synthetic short-line case gives −38.5% (re-checked, and derivable by hand).
  - The verifier's "1–3-word fragments" figure (−3.16% / −5.28%) could **not** be reproduced because its
    procedure was not specified. Not entered in the ledger.
  - Wording: "pooled is what cost needs" holds only under an assumption (cost linear in tokens, workload
    = volume of units), now stated. It is an estimator-vs-purpose mismatch; the code matches its docstring.

### Analysis
Second verifier pass in a row where the numbers held and the *wording* needed tightening. The pattern
for the remaining claims: state the assumption behind any "should", and scope every direction claim to
the tokenizer and data actually measured. The Qwen sign flip is a useful defense point: it shows H3's
direction is incidental, while the estimator argument (Cov identity) is general.

### Conclusion
E-014 → **VERIFIED** (hardened wording). New MEASURED rows: E-024, E-025. E-001 gained incidental
reproductions and partial test coverage; status left unchanged (no targeted challenge).
Ledger: 3 VERIFIED (E-008, E-009, E-014), see `EVIDENCE_LEDGER.md`.

### Next Experiment
F1–F4 ("looks suspicious but fine" candidates), starting with F1 `add_special_tokens=False` and
F2 NFC; then H4/H5 need the A1 corpus.

---

## A2-EXP-005: F1, `add_special_tokens=False` (fertility.py:33)

### Date
2026-12-14 (after commit e2958b4)

### Research Question
Is excluding special tokens (BOS/EOS/CLS/SEP) on the HF path correct for a fertility metric, or is it a
flaw? What would the controlled alternative (`True`) do?

### Hypothesis (written before the run)
`False` is **correct** for this metric. Special tokens are a fixed k tokens per sequence (a tokenizer
property: e.g. k=2 for XLM-R/BERT-style `<s>…</s>`, k=1 for BOS-only, k=0 for Qwen2.5). They carry no
language content. Counting them adds k/wᵢ to every line's fertility, which weighs more on short lines and
on the language with fewer words per line.

Predictions:
1. On the reported gpt2 numbers, F1's effect is **exactly zero**: `--tokenizer gpt2` takes the tiktoken
   branch (line 34–38), and line 33 never runs. Original and variant print identical output.
2. Qwen2.5 (the only HF tokenizer cached offline) adds no special tokens (pre-check: k=0), so the
   variant gives identical output there too.
3. For k > 0 (CALCULATED from measured word counts; no k>0 tokenizer is available offline), the
   per-line-mean estimator rises by k·mean(1/wᵢ): eng words/line are larger than hin, so eng rises
   *relatively* more and the hin/eng ratio **shrinks**. I expect the shrink to be large for k=2 (> 10%),
   because English fertility is small (≈1.27), so +2/w is a big relative bump.

### Methodology
Variant `partA/experiments/A2-EXP-005/fertility_f1.py`: line 33 `add_special_tokens=False` → `True`
(one change). (a) gpt2 CLI, original vs variant. (b) `compare_variants.py --own-tokenizers` with
`hf:Qwen/Qwen2.5-0.5B-Instruct` (offline). (c) `partA/scripts/special_token_effect.py`: from measured
per-line word counts (original preprocessing), compute the exact inflation for k = 1, 2.

### Execution Command
```
export TIKTOKEN_CACHE_DIR="$PWD/submission/.cache/tiktoken" HF_HUB_OFFLINE=1
# (a) gpt2 path: original (A2-EXP-005a) and variant (A2-EXP-005b), same args as A2-EXP-001
submission/.venv/bin/python submission/tools/run_logged.py --exp-id A2-EXP-005b ... \
  -- submission/.venv/bin/python submission/partA/experiments/A2-EXP-005/fertility_f1.py \
     --corpus eng=corpus_sample/eng_sample.txt --corpus hin=corpus_sample/hin_sample.txt --tokenizer gpt2
cmp submission/partA/results/A2-EXP-005a/stdout.txt submission/partA/results/A2-EXP-005b/stdout.txt
# (b) HF path, each module with its own load_tokenizer
... compare_variants.py --original fertility.py --variant .../fertility_f1.py --own-tokenizers \
    --tokenizer hf:Qwen/Qwen2.5-0.5B-Instruct ...                                   # A2-EXP-005c
# (c) exact k-effect from measured counts
... special_token_effect.py --corpus eng=... --corpus hin=... --k 0 1 2 ...           # A2-EXP-005d
```
Tool change before this run: `compare_variants.py` gained an opt-in `--own-tokenizers` flag (default
unchanged). Regression check: the H1 comparison still gives 5.8871× → 5.9221×.

### Observed Results
- (a) MEASURED: gpt2 stdout of original and variant is **byte-identical** (`cmp`), with
  baseline = observed = 1.27/0.226, 7.45/1.579, 5.89×; Δ = 0.
- (b) MEASURED: Qwen2.5 HF path, Δ = 0.000000 on all four rates (k = 0: Qwen2.5 adds no special tokens).
  Qwen baseline: eng 1.226948 / 0.218223, hin 4.468452 / 0.946979, ratio 3.6419×.
- (c) CALCULATED (exact, from measured gpt2 tokens and word/char counts):

| k | eng tok/word | hin tok/word | ratio/word | Δ ratio | ratio/char | Δ ratio |
|---|---|---|---|---|---|---|
| 0 | 1.265206 | 7.448452 | 5.8871× | — | 6.9985× | — |
| 1 | 1.398701 | 7.616429 | 5.4454× | −7.50% | 6.4676× | −7.59% |
| 2 | 1.532197 | 7.784405 | 5.0806× | −13.70% | 6.0298× | −13.84% |

  Hand check: k·mean(1/wᵢ) with mean(1/w) = 0.133496 (eng) and 0.167976 (hin); k=2 gives +0.266991 and
  +0.335952, which match.

### Analysis
All three predictions held. With `True`, every line would gain k tokens that say nothing about the
language. English has more words per line, but its fertility is so low that +k/w is a large *relative*
bump, so the cross-language ratio would compress by 7.5% (k=1) to 13.7% (k=2). Excluding special tokens
is the correct choice for a tokens-per-content metric. Special tokens and chat templates are a real
per-request serving cost, but a constant one, so they belong in a separate per-request term, not in the
language comparison.

### Conclusion
F1 (ledger E-017): the suspicious-looking line is **correct**. Measured effect on the reported numbers:
exactly zero (the gpt2 path never reaches it). On the HF path it prevents a 7.5–13.7% ratio distortion
for k = 1–2 (CALCULATED). Status: MEASURED/CALCULATED; verifier and test pending.

### Limitations
No k>0 tokenizer is cached offline, so the k>0 effect is CALCULATED, not MEASURED with a real tokenizer.
A measured confirmation needs e.g. `xlm-roberta-base` (k=2), which is a download awaiting user approval.
The k=1, 2 values use gpt2 token counts plus k. A real k=2 tokenizer would also tokenize the content
differently.

---

## A2-EXP-006: F2, NFC normalization in `read_lines` (fertility.py:49)

### Date
2026-12-14

### Research Question
`line = unicodedata.normalize("NFC", line)` carries the hedge comment "just in case -- some corpora are
messy", which makes it look unnecessary. Is it correct, and does it change any reported number?

### Hypothesis (written before any F2 run)
F2 is correct as written. NFC maps canonically equivalent encodings of the same text to one sequence,
so the measured numbers do not depend on how the input file happened to encode the text. Predictions:
1. On the starter samples, removing line 49 changes nothing: stdout is byte-identical (Δ = 0). Reason:
   both files are NFC-stable (E-003), and the English one is pure ASCII.
2. On a Hindi file holding the *same text* with its 3 nukta letters precomposed (U+095E FA ×2,
   U+095C DDDHA ×1, instead of base + U+093C), the original reports **exactly** the sample's numbers,
   because NFC maps U+0958–U+095F back to base + nukta (they are composition exclusions).
3. Without line 49, on that file: fewer codepoints (−3, so `len()` changes) and, with gpt2, fewer or
   equal tokens (one 3-byte codepoint instead of two). Hin tok/word: down or equal. Hin tok/char: sign
   not predicted (numerator and denominator both shrink).
4. With Qwen2.5, whose `tokenizer.json` declares `normalizer: NFC`, removing line 49 leaves token
   counts unchanged, and only the `len()` denominator moves on the precomposed file.

Pre-check (no tokenizer): eng sample has no non-ASCII characters; hin has 3 nukta sequences (PHA+nukta ×2,
DDA+nukta ×1) and no precomposed U+0958–U+095F codepoints.

### Methodology
- Variant `experiments/A2-EXP-006/fertility_f2.py`: one change, line 49 removed (replaced by a comment).
- Synthetic input: `partA/data/synthetic/hin_sample_precomposed.txt`, built by
  `scripts/make_precomposed_nukta.py` from the original sample by replacing each base + U+093C
  sequence with its precomposed codepoint (U+0958–U+095F only). The script asserts
  NFC(output) == the original sample, so the two files hold canonically equivalent text.
- Runs: (a) original vs variant on the samples (gpt2); (b) original on sample vs original on the precomposed
  file (gpt2); (c) variant on the precomposed file vs the original on the sample (gpt2); (d) same as (c)
  with Qwen2.5 (each module uses its own `load_tokenizer`).

### Variables
Independent: presence of line 49 (and, separately, the encoding of the input file). Controlled:
tokenizer, everything else in the script, the text content.

### Execution Command
```
export TIKTOKEN_CACHE_DIR="$PWD/submission/.cache/tiktoken" HF_HUB_OFFLINE=1
PY=submission/.venv/bin/python; V=submission/partA/experiments/A2-EXP-006/fertility_f2.py
PRE=submission/partA/data/synthetic/hin_sample_precomposed.txt
$PY submission/partA/scripts/make_precomposed_nukta.py --input corpus_sample/hin_sample.txt --output $PRE  # A2-EXP-006-prep
$PY $V --corpus eng=corpus_sample/eng_sample.txt --corpus hin=corpus_sample/hin_sample.txt --tokenizer gpt2   # (a) A2-EXP-006a
$PY fertility.py --corpus eng=corpus_sample/eng_sample.txt --corpus hin=$PRE --tokenizer gpt2                 # (b) A2-EXP-006b
$PY submission/partA/scripts/compare_variants.py --original fertility.py --variant $V \
    --corpus eng=corpus_sample/eng_sample.txt --corpus hin=$PRE --tokenizer gpt2 --out <dir>/compare.json      # (c) A2-EXP-006c-r2
... same with --tokenizer hf:Qwen/Qwen2.5-0.5B-Instruct --own-tokenizers                                      # (d) A2-EXP-006d
```
All runs went through `tools/run_logged.py` (command, input SHA-256 and output in each `run.json`).
Precomposed file SHA-256: 13c3a7ef782032c00d46de24f382ee8853cdcdfaeccaf33c2313620be78c510f (3 replacements,
300 → 297 codepoints, NFC(output) == NFC(input) asserted).

**Failed run:** A2-EXP-006c passed `--out /dev/null`, which compare_variants' refuse-to-overwrite guard
rejected (exit 2, no measurement). Documented in `results/A2-EXP-006c/FAILED.md` and re-run as 006c-r2.

### Observed Results (all MEASURED)
- (a) Samples, gpt2: variant stdout byte-identical to A2-EXP-001; full precision Δ = 0.000000 on all four rates.
- (b) Original on the precomposed file: stdout byte-identical to A2-EXP-001 (hin 7.45 / 1.579, 5.89×).
- (c) gpt2, precomposed file, original → no-NFC variant (eng unchanged):

| metric | original | variant | abs Δ | rel Δ |
|---|---|---|---|---|
| hin tok/word | 7.448452 | 7.336548 | −0.111905 | −1.50% |
| hin tok/char | 1.579108 | 1.574004 | −0.005105 | −0.32% |
| hin/eng fertility ratio | 5.8871× | 5.7987× | −0.0884 | −1.50% |

  Changed lines 4, 8, 9: −2 tokens and −1 codepoint each. One precomposed letter is 3 UTF-8 bytes and 2 gpt2
  tokens; base + nukta is 6 bytes and 4 tokens.
- (d) Qwen2.5, precomposed file: hin tok/word unchanged (4.468452, Δ 0); hin tok/char 0.946979 → 0.958914
  (+0.011935, +1.26%); ratio 3.6419× unchanged.
- Independent route (separate code: raw tiktoken, per-line formula Σ Δtᵢ/wᵢ / N): Δ tok/word −0.111905 and
  Δ tok/char −0.005105, equal to the measured values to 6 decimals.

### Analysis
All four predictions held. Line 49 makes every reported number depend on the *text*, not on which of
two canonically equivalent byte sequences the file used. Without it, the same Hindi sentences give
gpt2 numbers 1.50% lower when the file stores the nukta letters precomposed.

(d) shows the stronger argument. Qwen2.5 normalizes to NFC inside its tokenizer, so its token count
ignores line 49. But `len(line)` and `split(" ")` run on the *script's* string. Without line 49 the
numerator (tokens of the NFC form) and the denominator (codepoints of the raw form) count different
strings, and tok/char moves +1.26% for no change in text. Line 49 puts both on the same string.

The hedge comment ("just in case") undersells it. The line is needed for a well-defined metric.

Caveat for the defense: for these 8 letters NFC picks the *decomposed* form (they are composition
exclusions), which is the more expensive form for gpt2. A deployment that sends un-normalized,
precomposed text to gpt2 would pay up to 2 tokens less per such letter than the benchmark reports. That
is a property of the deployment's input pipeline, not an error in the benchmark, which has to pick one
canonical form. A benchmark sees one form per run; production may see both.

### Conclusion
F2 (ledger E-018): correct as written. Its measured effect on the reported numbers is exactly 0 (both
samples are already NFC). On canonically equivalent precomposed input it prevents a −1.50%
(gpt2 tok/word) or +1.26% (Qwen tok/char) shift. Status: MEASURED; independent route and tests done, verifier pending.

### Limitations
The precomposed file is synthetic: it shows what NFC does, not how often real Hindi corpora store
precomposed nukta letters. FLORES (A1) can be checked for that. Dravidian scripts have their own
normalization cases (e.g. Tamil and Malayalam vowel signs with canonical decompositions), not yet tested.

### Next Experiment
A2-EXP-007: F3, `random.seed(1337)`.

---

## A2-EXP-007: F3, `random.seed(1337)  # reproducibility` (fertility.py:25)

### Date
2026-12-14

### Research Question
The script seeds Python's RNG "for reproducibility". Does any reported number depend on that seed, or
on any other source of run-to-run variation?

### Hypothesis (written before any F3 run)
F3 is dead code with no effect: the script never draws a random number, and both tokenizer paths are
deterministic. Predictions:
1. Static: `random` appears only at the import (line 21) and the seed call (line 25). Pre-check result:
   confirmed by grep and AST walk (no other reference; no shuffle, sample or choice).
2. Removing line 25 leaves stdout byte-identical, with gpt2 and with Qwen2.5.
3. Changing the seed to another value (0) also leaves stdout byte-identical. This is a separate variant.
4. The output does not depend on `PYTHONHASHSEED` either (dict and set ordering), across 3 values. That
   is an environment variable, not a code change, so it is a separate run.
So the line is harmless but its comment is misleading: reproducibility here comes from deterministic
tokenizers and fixed input order, not from the seed. Removing it changes no number.

### Methodology
Two one-line variants in `experiments/A2-EXP-007/`: `fertility_f3_noseed.py` (line 25 removed) and
`fertility_f3_seed0.py` (1337 → 0). Each is compared by `cmp` against the original's stdout from the same
command, with gpt2 and with Qwen2.5. Separately, the original runs under PYTHONHASHSEED = 0, 1, 12345.

### Variables
Independent: presence or value of the seed (two variants), PYTHONHASHSEED (environment only). Controlled:
inputs, tokenizer, the rest of the script.

### Execution Command
```
export TIKTOKEN_CACHE_DIR="$PWD/submission/.cache/tiktoken" HF_HUB_OFFLINE=1
D=submission/partA/experiments/A2-EXP-007
# through tools/run_logged.py, each with --corpus eng=corpus_sample/eng_sample.txt --corpus hin=corpus_sample/hin_sample.txt:
#   007a: $D/fertility_f3_noseed.py --tokenizer gpt2      007b: $D/fertility_f3_seed0.py --tokenizer gpt2
#   007c: fertility.py --tokenizer hf:Qwen/Qwen2.5-0.5B-Instruct  (Qwen baseline)
#   007d: noseed, Qwen                                     007e: seed0, Qwen
cmp submission/partA/results/A2-EXP-001/stdout.txt submission/partA/results/A2-EXP-007a/stdout.txt   # etc.
# 007f (shell loop, no harness; exact command in results/A2-EXP-007f/NOTE.md): PYTHONHASHSEED = 0, 1, 12345
```

### Observed Results (all MEASURED)
- Static: `random` is referenced only at line 21 (import) and line 25 (seed), by grep and by AST walk.
- gpt2: noseed (007a) and seed0 (007b) stdout byte-identical to A2-EXP-001. Δ = 0.
- Qwen2.5: original baseline (007c) eng 1.23 / 0.218, hin 4.47 / 0.947, 3.64×; noseed (007d) and seed0
  (007e) byte-identical to it. Δ = 0.
- PYTHONHASHSEED 0 / 1 / 12345 (007f): all three byte-identical to A2-EXP-001 (same SHA-256 9034b102…).
- Full precision, separate processes, `repr` of `analyze()` for original vs noseed: identical floats
  (gpt2 eng 1.2652056277056276 / 0.2256359380861302, hin 7.44845238095238 / 1.5791082199963777; Qwen eng
  1.2269480519480518 / 0.2182233506735428, hin 4.468452380952381 / 0.9469793474069791).

### Analysis
All four predictions held. The seed is dead code: nothing reads the RNG. Reproducibility comes from
elsewhere: both tokenizers are deterministic functions of their input, files are read in order, and the
output loop follows the order of the `--corpus` flags (a list), not hash order. The comment
"reproducibility" is misleading but harmless. It would only start to matter if someone added sampling
(e.g. sub-sampling a large corpus), and then it would do its job. In the defense, this is a candidate
for the assignment's "looks suspicious but is fine" item, but a weaker one than F1 or F2, because it has
no function at all rather than being correct for a stated purpose.

### Conclusion
F3 (ledger E-019): harmless dead code, no effect on any output (Δ = 0, byte-identical under 2 variants,
2 tokenizers and 3 hash seeds). Status: MEASURED; tests done, verifier pending.

### Limitations
Determinism is shown on one machine, one OS and pinned library versions (`requirements.lock`). Thread
counts and other tokenizer backends are not varied. A tokenizer with BPE dropout enabled would be
non-deterministic, and Python's `random.seed` would not control it.

### Next Experiment
A2-EXP-008: F4, strip and skip blank lines.

---

## A2-EXP-008: F4, `raw.strip()` and skipping blank lines (fertility.py:45–47)

### Date
2026-12-14

### Research Question
`read_lines` strips every line and silently drops empty ones. Does that discard or distort content, or
is it needed for the metric to be well-defined?

### Hypothesis (written before any F4 run)
F4 is correct and necessary. The two parts are tested as separate single changes.
- **F4a, strip** (variant: `line = raw`). Without strip, each line keeps its trailing `\n`. Pre-check:
  gpt2 encodes `\n` as a separate token (198) that does not merge with `.` or `।`, and the samples
  end every line with `\n`. Prediction for the samples: exactly +1 token and +1 codepoint per line, word
  count unchanged (no space before `\n`). So tok/word rises by exactly mean(1/wᵢ): eng 1.265206 → 1.398701,
  hin 7.448452 → 7.616429, numerically equal to the k=1 row of A2-EXP-005d, and the hin/eng ratio falls
  5.8871× → 5.4454× (−7.50%). Tok/char rises for both languages.
- **F4b, skip blank** (variant: the `if not line: continue` pair removed, strip kept). On the samples:
  byte-identical (no blank lines). On a file with an inserted blank line: the variant crashes with
  ZeroDivisionError at `len(tokens) / chars` (chars = 0), while the original's output is byte-identical
  to the sample's.
- `strip()` only touches line edges. Pre-check: it removes NBSP, tab and CR and keeps ZWJ/ZWNJ
  (U+200D/U+200C, meaningful inside Indic words) and ZWSP; no edge whitespace exists in the samples.
  Blank-line skipping cannot misalign anything, because the script treats each language independently
  and never pairs lines.

### Methodology
Variants in `experiments/A2-EXP-008/`: `fertility_f4a_nostrip.py`, `fertility_f4b_noskip.py`, one change
each. Synthetic input `partA/data/synthetic/hin_sample_blankline.txt`: the hin sample with one empty
line inserted after line 5 (built by `scripts/make_blankline_file.py`, which asserts that removing the
blank line restores the original bytes). Comparisons use `compare_variants.py` (gpt2) and `cmp`.

### Variables
Independent: strip present or absent (F4a); blank-skip present or absent (F4b); blank line in the input or
not (F4b). Controlled: tokenizer (gpt2), the rest of the script, text content.

### Execution Command
```
export TIKTOKEN_CACHE_DIR="$PWD/submission/.cache/tiktoken"; PY=submission/.venv/bin/python
D=submission/partA/experiments/A2-EXP-008; BL=submission/partA/data/synthetic/hin_sample_blankline.txt
$PY submission/partA/scripts/make_blankline_file.py --input corpus_sample/hin_sample.txt --after 5 --output $BL  # 008-prep
$PY submission/partA/scripts/compare_variants.py --original fertility.py --variant $D/fertility_f4a_nostrip.py \
    --corpus eng=corpus_sample/eng_sample.txt --corpus hin=corpus_sample/hin_sample.txt --tokenizer gpt2 --out <dir>/compare.json  # 008a
$PY $D/fertility_f4b_noskip.py --corpus eng=corpus_sample/eng_sample.txt --corpus hin=corpus_sample/hin_sample.txt --tokenizer gpt2  # 008b
$PY fertility.py --corpus eng=corpus_sample/eng_sample.txt --corpus hin=$BL --tokenizer gpt2                     # 008c
$PY $D/fertility_f4b_noskip.py --corpus eng=corpus_sample/eng_sample.txt --corpus hin=$BL --tokenizer gpt2      # 008d
```
All runs went through `tools/run_logged.py`. Blank-line file SHA-256:
29a7589b6d2ace5a7decbbe185bfd87b540540df01898e41a8061af5e7c9a36d (10 → 11 lines; removing the inserted line
restores the input bytes, asserted).

### Observed Results (all MEASURED)
- (a) F4a no-strip, samples, gpt2. All 10 lines change in both languages (+1 token `\n` = 198, +1 codepoint):

| metric | original | variant | abs Δ | rel Δ |
|---|---|---|---|---|
| eng tok/word | 1.265206 | 1.398701 | +0.133496 | +10.55% |
| eng tok/char | 0.225636 | 0.243637 | +0.018001 | +7.98% |
| hin tok/word | 7.448452 | 7.616429 | +0.167976 | +2.26% |
| hin tok/char | 1.579108 | 1.559384 | −0.019724 | −1.25% |
| hin/eng fertility ratio | 5.8871× | 5.4454× | −0.4418 | −7.50% |

  The tok/word values equal A2-EXP-005d's k=1 row (1.398701 / 7.616429), as predicted.
- (b) F4b no-skip, samples: stdout byte-identical to A2-EXP-001.
- (c) Original on the blank-line file: stdout byte-identical to A2-EXP-001.
- (d) F4b no-skip on the blank-line file: eng prints, then `ZeroDivisionError: division by zero` at
  `per_line_tpc.append(len(tokens) / chars)` (variant line 64), exit 1.
- Independent route for (a) (separate code: raw tiktoken on the unstripped lines, own per-line loop, asserting
  each line's count is exactly the stripped count + 1): 1.398701 / 0.243637 eng, 7.616429 / 1.559384 hin,
  equal to the measured values.

### Analysis
Three of the four predictions held. **Miss:** I predicted tok/char would rise for both languages, but
Hindi's fell 1.25%. Adding 1 to both numerator and denominator pulls a ratio toward 1: up when it is below 1
(eng 0.23), down when it is above 1 (hin 1.58). I should have derived the sign instead of assuming it.

Strip is necessary. Without it, the file's line terminator becomes a counted token and a counted
character on every line, which adds a fixed per-line overhead unrelated to language, the same mechanism as
k=1 special tokens (F1). It would compress the hin/eng ratio by 7.50%. Skipping blank lines is also
necessary: a blank line has zero characters, so without the skip the script crashes. For tok/word alone
an empty line would add a 0/1 = 0 term and silently pull the mean down. Because each language is processed
independently, skipping cannot misalign parallel lines in this script. A future parallel-sentence metric
(H5/A3) would have to skip *pairs*, not lines.

### Conclusion
F4 (ledger E-020): correct and necessary. Effect on the reported numbers: exactly 0 (samples have no
blank lines and no edge whitespace beyond the newline). It prevents a −7.50% ratio distortion (strip) and a
crash (skip). Status: MEASURED; independent route and tests done, verifier pending.

### Limitations
Only `\n` endings were tested. CRLF files would add `\r` too, which strip also removes. A BOM (U+FEFF) is
*not* removed by `str.strip()` and would be counted on line 1. The samples have none (E-002); FLORES files
can be checked in A1.

### Next Experiment
VER-003: one blind research-verifier pass over E-017 to E-020, each claim challenged separately.

---

## VER-003: blind verification of F1–F4 (E-017 to E-020)

### Date
2026-12-14

### Research Question
Do the four "looks suspicious but is fine" conclusions survive an adversarial check that has no access
to my reasoning?

### Methodology
A research-verifier subagent got the four claims and the artifact paths only. NOTEBOOK, AI_USAGE and
earlier reports were withheld. It wrote its own counter (exact `Fraction` means), diffed every variant,
and attacked each claim separately. I then reproduced each new number it reported with my own code
before entering anything (protocol §8). Report: `reports/verification/VER-003_E017-E020.md`.

### Observed Results
- Verdicts: E-017 CONFIRMED-WITH-CORRECTION, E-018 CONFIRMED, E-019 CONFIRMED-WITH-CORRECTION, E-020
  CONFIRMED-WITH-CORRECTION. No number was wrong; the corrections concern wording, framing and one evidence record.
- New findings, each reproduced by me:
  - (i) Real k=1 tokenizer (Qwen2.5 + BOS post-processor): ratio 3.6419× (False) vs 3.4080× (True). This
    turns F1's counterfactual from calculated into measured for an HF tokenizer.
  - (ii) No-strip on the blank-line file does not crash. It drifts hin to 7.014935 / 1.508531 and the
    ratio to 5.02× (A2-EXP-008e), so strip and skip only work together.
  - (iii) Qwen's chat template adds 29 tokens per request, the same for every line (E-026). My first count
    gave 162 because my slicing took Jinja template text as the system prompt; fixed.
  - (iv) NFD/NFKC comparison: NFD inflates gpt2 ("café résumé naïve" 7 → 16), NFKC changes content.
  - (v) Python's seed does not control BPE dropout: counts 14/16/15/18/13 under the same seed.
- Evidence record fix: A2-EXP-007f (shell loop, no run.json, gpt2 only) superseded by harnessed
  A2-EXP-007g–l, covering gpt2 and Qwen × PYTHONHASHSEED 0/1/12345. All 6 byte-identical to their baselines.
- The verifier also reported its own procedural error (zsh word-splitting, same failure as my A2-EXP-002a),
  which it caught and re-ran.

### Analysis
The verifier's ranking matches the evidence. F2 is the best answer to the assignment's "looks suspicious but is
correct" item: a hedge comment that invites deletion, a measured single-change effect on equivalent
input, and the same behaviour as Qwen's own normalizer. F4 is the most robust (large effect, crash).
F3 is not "correct", only inert. I reframed it rather than defend it as the answer.

### Conclusion
E-017, E-018, E-019, E-020: MEASURED → **VERIFIED** (wording corrections adopted). E-026 added as MEASURED.
The ledger now has 7 VERIFIED findings: E-008, E-009, E-014, E-017 to E-020.

### Limitations
All F-experiments use the 10-line samples and two synthetic files derived from them. The chat-template
count is hand-rendered (jinja2 is not installed), so it assumes the template's default system prompt.

### Next Experiment
A1 (corpus), which needs the user's decisions on Q2 (corpus source and languages) and Q3 (tokenizer
set). H4/H5 (E-015, E-016) wait for A1, per the user's instruction.

---

## A1-EXP-001: A1 feasibility (corpus access, tokenizer inspection, IndicBERT accent check)

### Date
2026-12-14

### Research Question
Can the user's chosen corpus (original Meta FLORES-200 devtest, 8 languages) and tokenizers (gpt2,
o200k_base, XLM-R, IndicBERT) be obtained reproducibly, with known licences, and do the tokenizers
behave correctly on Indic text, before any corpus download?

### Hypothesis
(1) The Meta tarball is reachable and small. (2) The 8 FLORES codes exist. (3) Tokenizer-only files are
enough, with no weights needed. (4) IndicBERT's default ALBERT tokenizer strips Indic vowel signs (the user flagged
accent preservation), so it must be configured explicitly.

### Methodology
Metadata and config reads only: HTTP HEAD on the tarball, HF API (`?blobs=true`) for the three HF repos,
official READMEs (facebookresearch/flores, AI4Bharat/Indic-BERT-v1). Tokenizer-only downloads at
pinned revisions for the two public candidates (XLM-R 8.7 MB; o200k_base 3.6 MB, hash-checked by tiktoken).
`scripts/inspect_tokenizers.py` reports vocab size, normalizer, specials added (k), vocabulary pieces per
script block, and a round-trip probe (each language's own name). The ALBERT accent-stripping path was
read in the installed transformers source and run with the same `tokenizers` normalizers. Environment:
25 GiB free disk; HF cache 953 MB before this step.

### Execution Command
```
curl -sSI https://dl.fbaipublicfiles.com/nllb/flores200_dataset.tar.gz
curl -sS "https://huggingface.co/api/{models/ai4bharat/indic-bert,models/FacebookAI/xlm-roberta-base,datasets/facebook/flores}?blobs=true"
TIKTOKEN_CACHE_DIR=submission/.cache/tiktoken HF_HUB_OFFLINE=1 submission/.venv/bin/python \
  submission/partA/scripts/inspect_tokenizers.py --tiktoken gpt2 --tiktoken o200k_base \
  --hf FacebookAI/xlm-roberta-base@e73636d4f797dec63c3081bb6ed5c7b0bb3f2089 --out <dir>/tokenizers.json
```
**Failed run:** A1-EXP-001 crashed (KeyError 199998): o200k_base has unused ids below `n_vocab`. Fixed by
skipping ids without bytes; re-run as A1-EXP-001-r2 (`results/A1-EXP-001/FAILED.md`).

### Observed Results (MEASURED unless marked)
- Tarball: HTTP 200, 25,585,843 B, Last-Modified 2022-07-14; the official tinyurl 301-redirects to it.
  Meta publishes no checksum. Licence CC-BY-SA 4.0 (root README). All 8 codes are in the README table and in
  the HF repo layout. The HF `facebook/flores` copy is gated and was converted to parquet (lastModified 2026-05-29).
- IndicBERT (`ai4bharat/indic-bert`@4842dd25…): **gated**; config.json returns 401 anonymously; no
  `tokenizer_config.json` in the repo. MIT. Covers as, bn, en, gu, hi, kn, ml, mr, or, pa, ta, te, i.e. all 8 A1 languages.
- ALBERT defaults `keep_accents=False`, `do_lower_case=True`; `keep_accents=False` → `NFKD` + `StripAccents`.
  The same normalizers turn "भारत में विज्ञान की प्रगति" into "भरत म वजञन क परगत" (26 → 17 codepoints, vowel
  signs of category Mn **and** Mc, virama and anusvara removed); Tamil 10 → 6, Kannada 10 → 7, Bengali 10 → 5.
  The official readme prescribes `keep_accents=True`.
- Tokenizer inspection (A1-EXP-001-r2):

| tokenizer | vocab | k specials | Devanagari | Bengali | Tamil | Telugu | Kannada | Malayalam | probe words lossless |
|---|---|---|---|---|---|---|---|---|---|
| gpt2 | 50,257 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 8/8 |
| o200k_base | 200,019 | 0 | 3,985 | 2,132 | 975 | 1,337 | 1,309 | 1,677 | 8/8 |
| xlm-roberta-base | 250,002 | 2 | 7,726 | 2,499 | 2,628 | 3,236 | 2,773 | 3,919 | 8/8 |

  (Pieces containing ≥1 codepoint of the script block. For byte-level vocabularies, partial-UTF-8 pieces
  are not counted, so these are lower bounds.) Probe word token counts, gpt2: 12–18 per Indic word;
  o200k_base: 2–3; XLM-R: 1. XLM-R normalizer: SentencePiece `Precompiled` charsmap.

### Analysis
All four hypotheses held. The IndicBERT result matters most. Its default configuration measures a different, damaged
text, which would make it look artificially *efficient* on Indic scripts. Any A3 number from it must
use `keep_accents=True`, checked by a round-trip test on the real corpus. gpt2 has essentially no Indic
vocabulary (1 Devanagari piece, none for the other scripts), so its Indic counts are byte-fallback counts.
That is a property of gpt2, not of the scripts. This bears on REPORT_v0's "property of the script" claim
(H5/A3). Probe words are each language's own name, so no fertility conclusion is drawn from them.

### Conclusion
Feasible. Corpus: 25.6 MB official tarball, CC-BY-SA 4.0, no login. gpt2, o200k_base and XLM-R are ready
offline with tokenizer files only. IndicBERT needs the user's HF login and acceptance of its gated terms,
then `keep_accents=True`. New ledger rows: E-027 (IndicBERT default strips Indic vowel signs), E-028
(vocabulary coverage), both MEASURED.

### Limitations
The IndicBERT finding is shown on the normalizer that transformers builds; the real `spiece.model` (and
its own NFKC charsmap) is not yet inspected because the repo is gated. Coverage counts are vocabulary
counts, not usage. o200k_base's encoding-file licence is not stated by OpenAI (ASSUMED usable for measurement).

### Next Experiment
A1-EXP-002 (after approval): download the tarball, record SHA-256, extract the 8 devtest files unchanged,
and validate them (1012 lines each, IDs/alignment via line index and metadata, duplicates, NFC status,
BOM/CR/edge whitespace), with a corpus preparation script and tests.

---

## PROC-002: home-directory paths redacted from experiment records

### Date
2026-12-14

### What and why
The user asked that no absolute local paths enter the submission. 41 result files (every `run.json`,
plus two traceback `stderr.txt` files) contained the home directory, in `cwd`, in `TIKTOKEN_CACHE_DIR`
and in traceback file paths. `tools/redact_home_paths.py` replaced the literal home prefix with `~`
(84 occurrences, 41 files). It asserts per file that the only change is that prefix, and logs SHA-256
before and after for every file in `reports/PROC-002_home_path_redaction.json`. `git diff` confirms
exactly 75 path lines swapped for 75 path lines in tracked files; no number, command or output
changed. `tools/run_logged.py` now redacts at write time (tested: `test_redacts_home_directory`).
Earlier commits in git history still contain the path. Removing it from history would need a rewrite;
that is the user's decision.

---

## A1-EXP-002: FLORES-200 devtest corpus (8 languages): extract, preserve, validate

### Date
2026-12-14

### Research Question
Is the downloaded FLORES-200 devtest for eng, hin, mar, ben, kan, tam, tel, mal complete, aligned
one-to-one, well-formed Unicode, and preserved byte-for-byte, so that A3 can treat line *i* in every
file as the same sentence?

### Hypothesis and pass criteria (written before the validation run)
Hard checks. Any failure means A1 fails:
1. Tarball SHA-256 equals the value recorded at download (b8b0b767…).
2. Each language file and `metadata_devtest.tsv` has exactly 1012 sentence lines. The expected count comes
   from the HF dataset card facebook/flores@71abf77d (`devtest num_examples: 1012`), a source separate from
   the tarball. The metadata header is the 5 expected columns, and every row has 5 fields and a URL.
3. No blank line, CR, tab, BOM/ZWNBSP, control, unassigned, private-use or surrogate codepoint. Every file
   decodes as strict UTF-8 and ends with `\n`.
4. raw/ = tar member bytes, working/ = raw/ (byte-identical), nfc/ = NFC(raw) line by line.

Measurements, with predictions (not pass/fail):
5. Sentence IDs are the line index. The tar README says all files share one order, and there are no ID
   fields to cross-check. Alignment evidence therefore has to be *measured*. For each language against
   English I predict a character-length Pearson correlation at offset 0 that is clearly higher than at
   offset +1 (prediction: r0 > 0.8, r+1 < 0.3), and a number-anchor match rate (same set of numbers,
   with Indic digits mapped to ASCII) at offset 0 far above offset +1 (prediction: ≥ 0.6 vs ≤ 0.1). It is
   below 1.0 because translators reformat numbers, e.g. "1,000" splits into two digit runs.
6. NFC: English has 0 NFC-unstable lines. For Indic scripts the count is not predicted (sign unknown).
   Whatever NFC changes is recorded, not silently applied.
7. Script purity: median share of letters in the expected block = 1.0 for every Indic language; a few
   lines below 0.5 are possible (Latin names, URLs).

### Methodology
`scripts/prepare_flores.py` reads the tarball into memory, checks its SHA-256, reads only the 8 devtest
members plus `metadata_devtest.tsv` and `README` (by exact member name; the tar has no links or absolute
paths, checked), writes raw/ read-only (0o444), copies to working/, writes NFC variants to nfc/, and
records `manifest.json`, `validation.json`, `normalization_report.json`. Exit code 1 if any hard check fails.

### Variables
None manipulated. This is a validation of inputs.

### Execution Command
```
curl -fsS -R -o submission/partA/data/downloads/flores200_dataset.tar.gz \
  https://dl.fbaipublicfiles.com/nllb/flores200_dataset.tar.gz                    # A1-EXP-002-download (harnessed)
submission/.venv/bin/python submission/partA/scripts/prepare_flores.py \
  --tarball submission/partA/data/downloads/flores200_dataset.tar.gz \
  --expected-sha256 b8b0b76783024b85797e5cc75064eb83fc5288b41e9654dabc7be6ae944011f6 \
  --langs eng_Latn hin_Deva mar_Deva ben_Beng kan_Knda tam_Taml tel_Telu mal_Mlym \
  --expected-count 1012 --outdir submission/partA/data/flores200                  # A1-EXP-002 (harnessed)
```

### Observed Results (MEASURED)
- Download 2026-12-14T08:47:20Z: HTTP 200, 25,585,843 B (= HEAD in A1-EXP-001), SHA-256 b8b0b767…11f6.
  The tar has 414 members, no links and no absolute or `..` paths. The tar README says all files are in the same order.
- **Validation PASSED** (all hard checks):

| lang | lines | UTF-8 bytes | NFC-changed lines | duplicate sentences | edge-whitespace lines | len r, offset 0 / +1 | number anchors, 0 / +1 |
|---|---|---|---|---|---|---|---|
| eng_Latn | 1012 | 133,108 | 0 | 0 | 0 | — | — |
| hin_Deva | 1012 | 338,106 | 93 | 0 | 18 | 0.925 / 0.090 | 0.975 / 0.010 |
| mar_Deva | 1012 | 356,724 | 0 | 0 | 184 | 0.931 / 0.085 | 0.898 / 0.015 |
| ben_Beng | 1012 | 345,694 | 609 | 0 | 0 | 0.930 / 0.096 | 0.908 / 0.010 |
| kan_Knda | 1012 | 376,492 | 7 | 0 | 83 | 0.916 / 0.083 | 0.934 / 0.010 |
| tam_Taml | 1012 | 422,653 | 2 | 0 | 0 | 0.916 / 0.092 | 0.949 / 0.010 |
| tel_Telu | 1012 | 354,723 | 1 | 0 | 30 | 0.911 / 0.094 | 0.954 / 0.010 |
| mal_Mlym | 1012 | 412,765 | 4 | 0 | 0 | 0.923 / 0.085 | 0.929 / 0.015 |

  Metadata: 5-column header, 1012 rows, all with 5 fields and a URL. Domains: wikinews 341, wikibooks 351,
  wikivoyage 320. Script purity: median 1.0 for every language; one tel line below 0.5.
- NFC goes in two directions:
  - hin and ben store precomposed nukta letters, which are composition exclusions, so NFC *decomposes* them.
    hin: U+095C ×20, U+095B ×16, … in 93 lines (+122 codepoints). ben: U+09DF (য়) ×540, U+09DC, … in 609 lines
    (+1,349 codepoints).
  - kan, tam, tel and mal store some two-part vowel signs as separate codepoints (e.g. Tamil U+0BC6 U+0BBE),
    which NFC *composes* (−2 to −13 codepoints).
- Edge whitespace is only U+0020 (mar: 6 leading, 195 trailing occurrences).
- Independent routes (separate implementations): system `tar -xzf` + `cmp`: raw == tar member == working,
  8/8; `wc -l`: 1012 for all 8 files, 1013 for the metadata (header + rows); the Rust NFC normalizer in
  `tokenizers` gives the same changed-line counts and the same text as `nfc/`.

### Analysis
Predictions 1–5 and 7 held. The alignment statistics separate offset 0 from offset +1 by a wide margin
in every language. Prediction 6 was left open and gives the most useful result: the real FLORES Hindi
mixes precomposed and decomposed nukta letters, which is the situation F2 (E-018) simulated. NFC
changes 9% of Hindi lines and 60% of Bengali lines, so any per-character or per-byte denominator, and
gpt2 token counts, depend on whether A3 tokenizes raw or NFC text. That choice must be stated, and
reported both ways for hin and ben.

Edge whitespace is another A3 decision. A byte-level BPE counts a trailing space as a token, and 18% of
Marathi lines have one. A3 should strip edge ASCII spaces as an explicit, recorded step (or report the
effect), the same mechanism as F4.

**Correction:** SOURCES.md had listed the domains as "Wikinews, Wikijunior, Wikivoyage", attributed to the
README; I wrote that from memory. The metadata says wikinews, wikibooks, wikivoyage. Corrected.

**Script bug found by the tests (does not affect the corpus):** `pearson()` divided by zero on
zero-variance input. It is now guarded (returns NaN). On the real corpus no variance is zero. A re-run of
the fixed script must reproduce all outputs, which is checked before commit.

### Conclusion
A1 corpus: hard validation passed; alignment strongly supported. Ledger E-029 (integrity), E-030 (alignment),
E-031 (NFC instability), E-032 (edge whitespace), E-033 (domains): MEASURED, independent routes done, tests done;
verifier VER-004 pending.

### Limitations
Alignment is shown statistically against English (length correlation, number anchors) at offset 0 vs +1.
It cannot prove that every individual line is a translation of the English line. Script purity is measured
by Unicode block, not by language identification.

---

## VER-004 and A1-EXP-003: blind check of the corpus; artifact inventory

### Date
2026-12-14

### Research Question
Do the A1 corpus claims (E-029 to E-033) survive a blind adversarial check, and does the corpus hold
artifacts that would bias A3's per-sentence comparison?

### Methodology
The research-verifier got claims C1–C5 and the artifact paths only (offline, read-only). I reproduced each
new number it reported with `scripts/corpus_artifacts.py` (A1-EXP-003, re-run as -r2) and short scripts.
Report: `reports/verification/VER-004_E029-E033.md`.

### Observed Results
- Verdicts: C1, C4, C5 CONFIRMED; C2 (alignment) and C3 (NFC) CONFIRMED-WITH-CORRECTION. No number was wrong.
- C2 limit: an adjacent two-line swap is invisible to the global statistics (tam 500/501: r 0.9165 →
  0.9159, reproduced). Per-line anchors confirm 182–242 lines per language individually (my rule).
- C3 corrections: hin line 330 is a canonical reordering, not a nukta decomposition (92 of 93 are);
  ben: 11 of its 609 lines also compose split vowel signs (24), net +1,349. Reproduced.
- New: **CSV quote escaping** in mar 64, ben 67, tam 60, tel 68, mal 58 lines (removing it deletes 244–367
  codepoints per language); ZWSP in eng/hin/tam/tel; runs of 2+ spaces in every Indic language (kan 213
  lines); 281 distinct URLs (sentences cluster by article). All reproduced.
- **My errors in A1-EXP-003:** the CSV detector matched plain full-sentence quotations (eng 3, kan 2), and
  the multi-space regex missed runs touching a line edge (mar 57 vs 67, kan 208 vs 213). Both definitions
  fixed; re-run as A1-EXP-003-r2 (`A1-EXP-003/SUPERSEDED.md`).
- Reproducibility: after the `pearson()` fix, the current `prepare_flores.py` regenerates all 29 corpus
  files byte-identically (scratch re-run, SHA-256 compared).
- 1012 provenance: quoted from the HF dataset card facebook/flores@71abf77d README lines 279–281 (fetched
  in A1-EXP-002); all 204 devtest files in the release have 1012 lines.

### Analysis
A1 passes validation. The corpus is complete, byte-preserved, well-formed and aligned as far as these
files can show; the adjacent-swap limit is stated. The A3-relevant findings concern *text artifacts*, not
integrity. NFC form (hin/ben), CSV quote escaping (5 languages), edge spaces, double spaces and ZWSP all
add tokens in some languages and not others. They have to be handled as explicit, recorded preprocessing
variants in A3, with each one's effect on the headline reported. That is the same lesson as F1/F4: fixed
per-line overhead distorts cross-language ratios.

### Conclusion
E-029, E-031, E-032, E-033 VERIFIED; E-030 VERIFIED with scoped wording; E-034 (CSV escaping), E-035 (URL
clustering) MEASURED. **A1 validation: passed.** A3 not started.

### Limitations
Gale–Church DP and the block-rotation power simulation are verifier-only evidence. Metadata-to-sentence
alignment rests on the release README.

### Next Experiment
A3 design (needs user approval): the preprocessing variants (raw; NFC; CSV-unescaped; edge-stripped; whitespace-
collapsed) and the IndicBERT tokenizer files (gated; user login required).

---

## A1-EXP-002-regen: commit preparation (line endings, read-only copies, `working/` out of git)

### Date
2026-12-14

### Research Question
Do the user's pre-commit changes (LF-only writes, read-only `working/` and `nfc/`, a simpler BOM check, `working/` excluded from git and rebuilt from `raw/`) leave the corpus data unchanged?

### Hypothesis
Yes: the changes touch how files are written and protected, never their content. Prediction: every data file in `raw/`, `working/` and `nfc/` keeps its SHA-256; the only byte difference is the manifest's description string for `working/`.

### Methodology
1. `prepare_flores.py` changes: `encode_lf()` (UTF-8 bytes, raises on any CR) for `nfc/` and the JSON records; `write_readonly()` (mode 0o444) for `working/` and `nfc/`; the BOM test rewritten as `"\ufeff" in line` (same character, same check); new `--rebuild-working CORPUS_DIR` mode that copies `raw/` to `working/` only after checking each file's SHA-256 against `manifest.json`.
2. Regenerate the corpus under the harness (A1-EXP-002-regen) and, separately, into a scratch directory; compare all 29 files.
3. Delete `working/`, rebuild it with `--rebuild-working`, compare.
4. Tamper check: change one byte of a scratch copy of `raw/hin_Deva.devtest`; `rebuild_working` must refuse.

### Variables
Changed: write path and file modes. Fixed: tarball (SHA-256 `b8b0b767…11f6`), language list, expected count 1012.

### Execution Command
```
submission/.venv/bin/python submission/tools/run_logged.py --exp-id A1-EXP-002-regen --outdir submission/partA/results \
  -- submission/.venv/bin/python submission/partA/scripts/prepare_flores.py --tarball submission/partA/data/downloads/flores200_dataset.tar.gz \
  --expected-sha256 b8b0b76783024b85797e5cc75064eb83fc5288b41e9654dabc7be6ae944011f6 \
  --langs eng_Latn hin_Deva mar_Deva ben_Beng kan_Knda tam_Taml tel_Telu mal_Mlym --expected-count 1012 --outdir submission/partA/data/flores200
submission/.venv/bin/python submission/partA/scripts/prepare_flores.py --rebuild-working submission/partA/data/flores200
```

### Observed Results
- Baseline (A1-EXP-002 corpus) vs regenerated: all data files identical; one byte difference overall, the manifest's `working/` description ("none (byte copy of raw; not committed, rebuild with --rebuild-working)"). Prediction held.
- Harness regeneration vs independent scratch regeneration: 29/29 files identical.
- Rebuild of `working/` from `raw/`: 8/8 files identical to the manifest hashes, all mode 0o444.
- CR bytes in generated text files: 0. Tamper check: refused with "raw/hin_Deva.devtest does not match the manifest hash".
- Script SHA-256 recorded by the run (`be8a0347…547b`) equals the committed script.
- Tests: 72 passed (new: LF-only outputs, `encode_lf` rejects CR, read-only modes, rebuild from raw, rebuild refuses a mismatch, byte-identical regeneration).

### Analysis
The changes are write-side only; content is untouched, so E-029 to E-033 stand without re-verification. Excluding `working/` saves a 2.6 MB duplicate; the hash check makes the rebuild safe to trust.

### Conclusion
E-029 stays VERIFIED; its regeneration test now also covers the rebuild path. No finding changed status.

### Limitations
Read-only mode (0o444) stops accidental writes, not a deliberate `chmod`; the SHA-256 tests are the real guard. Windows behaviour is reasoned from the code (`write_bytes`, no text-mode newline translation), not run.

### Next Experiment
Commit (user-approved), then wait for the user's review before A3.

---

## A3-EXP-001: preprocessing audit (pre-registration and chronology)

### Date
2026-12-14

### Research Question
For each candidate preprocessing operation (CSV decode, NFC, edge trim, space collapse, ZWSP removal): how many sentences and code points does it change per language, is it a serialization correction or a text normalization, and do the operations depend on their order?

### Hypothesis
Stated before the first (exploratory) run:
1. The doubled quotes in mar/ben/tam/tel/mal are RFC-4180 serialization (a CSV/TSV writer quoting only fields that contain `"`): every quote-bearing line is wrapped, no other line is, and decoding brings the quote count to the English line's count.
2. Edge spaces are not fixed-width record padding (that would put padded lines at one length); they are stray single ASCII spaces.
3. The five operations commute, so the pipeline order does not matter.

### Methodology
Chronology, as it happened:
- Exploratory dry runs of `preprocess_audit.py` into the scratchpad (not kept as evidence). They showed (a) hypothesis 3 false: `csv_decode x trim_edges` do not commute in 5 languages, because decoding exposes trailing spaces that sat inside the quotes; (b) 23 lines were escaped **twice** (one decode leaves an escaped line); (c) an excerpt-display bug (spaces at excerpt cuts shown as edge spaces).
- Changes made before the logged run: `csv_decode` now decodes to a fixed point (`csv_depth` records the depth); the audit reports each operation alone on raw text and at its design position; commutation is tested pair by pair and for all 24 orders of the four non-CSV operations after decoding; excerpt rendering fixed.
- Logged run: below. Its numbers are therefore checks that the logged run reproduces the dry run, not blind predictions.

### Variables
Inputs: `raw/` (8 × devtest, metadata). Spec: `config/a3_spec.json` (variants V0, P, S1–S5). No tokenizer.

### Execution Command
```
submission/.venv/bin/python submission/tools/run_logged.py --exp-id A3-EXP-001 --out-root submission/partA/results \
  --input submission/partA/config/a3_spec.json --input submission/partA/scripts/preprocess.py \
  --input submission/partA/scripts/preprocess_audit.py --hash-dir submission/partA/data/flores200/raw \
  --note "A3 preprocessing audit" -- submission/.venv/bin/python submission/partA/scripts/preprocess_audit.py \
  --spec submission/partA/config/a3_spec.json --corpus submission/partA/data/flores200 --out submission/partA/results/A3-EXP-001/audit
```

### Observed Results
Logged run A3-EXP-001 reproduced the last dry run byte for byte. Re-run as A3-EXP-001-r2 after a later
fix to `read_sentences` (it read text with universal newlines, so its CR check could never fire; found
by a new test); the output is byte-identical, A3-EXP-001 carries SUPERSEDED.md.
- Hypothesis 1, **supported and extended**. In mar/ben/tam/tel/mal, the quote-bearing lines = the
  escaped lines (64/67/60/68/58 = 317). Python csv agrees with one decode step on all 317. Quote count
  equal to English before decoding: 0/317. **23 lines were escaped twice** (ben 5, tam 1, tel 17):
  equal to English 0/23 after one decode, 20/23 after full decoding. eng/hin/kan: 0 escaped; a blind
  csv-module decode would alter 7 eng and 12 kan genuine quotations.
- Hypothesis 2, **supported**. Edge whitespace is ASCII space only. Lines with a trailing space have
  near-unique lengths (mar 192 lines, 109 lengths). Runs are mostly 1 space after sentence-final
  punctuation. English has 0. Decoding exposes trailing spaces hidden inside quotes: ben 15, tam 12,
  mal 6, mar +10, tel +2.
- Hypothesis 3, **rejected**. `csv_decode x trim_edges` do not commute (mar 10, ben 15, tam 12, tel 2,
  mal 6 sentences); no other pair is affected; after decoding, all 24 orders of the other four agree.
- Per-operation counts at design position (sentences / net cp): see the A3_DESIGN.md §2 table; pinned
  by `test_per_operation_counts_at_design_position`. Measured on each operation alone, csv_decode
  removes 269 / 334 / 261 / 433 / 244 cp (mar/ben/tam/tel/mal). Before the decoder change: 269 / 312 /
  255 / 367 / 244 (E-034, single decode).
- Zero-width: ZWSP eng 2, hin 2, tam 10, tel 19. In tel, 17 of 19 follow a virama, and removing all 19
  lowers the grapheme count by 34 (19 + 15 merged clusters). ZWNJ/ZWJ are frequent (kan 458/70, mal
  302/147, tel 228/0, mar 0/27, ben 9/2) and are never touched.
- Clusters: 281 articles, contiguous, sizes {1:1, 2:49, 3:85, 4:75, 5:68, 6:3}.

### Analysis
The CSV quoting is serialization, so decoding it is a correction, not a normalization. The single
decode measured in A1 (E-034) was incomplete for 23 lines. Edge spaces are not serialization (except
those hidden inside quotes), so trimming is a normalization choice that needs the user's call.
Telugu ZWSP removal changes segmentation, so it cannot be described as invisible.

### Conclusion
New: E-036 (double escaping), E-037 (edge spaces), E-040 (zero-width), all MEASURED pending VER-005.
E-034 refined, still MEASURED. E-035 extended with the size distribution.

### Limitations
"Typing residue" as the cause of edge spaces is an interpretation of the pattern, not shown. That the
Telugu ZWSP changes rendering is a HYPOTHESIS (no shaping engine or reader check yet).

### Next Experiment
A3-EXP-002: how each tokenizer reacts to each operation.

---

## A3-EXP-002: tokenizer mechanism probe (examples only)

### Date
2026-12-14

### Research Question
Does each operation change token counts for gpt2, o200k_base and xlm-roberta-base, in which direction,
and what does each tokenizer do to the text by itself (native normalization)?

### Hypothesis
Not written down before the dry run (an omission, recorded here). The working expectation was: every
operation removes or shortens text, so counts go down; XLM-R's NFKC-like normalizer neutralizes NFC.
The results below are therefore not a pre-registered test.

### Methodology
`tokenizer_probe.py`: 9 hand-made pairs (one per operation, plus ZWNJ as a control) and the first two
sentences each operation changes per language. Content tokens only. For XLM-R it also records the
output of its normalizer. Deliberately not the corpus totals: that is the benchmark, not yet approved.
A dry run in the scratchpad came first; the logged run is byte-identical to it.

### Variables
Tokenizers: gpt2 and o200k_base (tiktoken 0.14.0), xlm-roberta-base @ e73636d4. IndicBERT not run (gated).

### Execution Command
```
TIKTOKEN_CACHE_DIR=submission/.cache/tiktoken HF_HUB_OFFLINE=1 submission/.venv/bin/python submission/tools/run_logged.py \
  --exp-id A3-EXP-002-r2 --out-root submission/partA/results --input submission/partA/config/a3_spec.json \
  --input submission/partA/scripts/tokenizer_probe.py --input submission/partA/scripts/preprocess.py \
  --input submission/partA/scripts/preprocess_audit.py --hash-dir submission/.cache/tiktoken \
  --hash-dir ~/.cache/huggingface/hub/models--FacebookAI--xlm-roberta-base/snapshots/e73636d4f797dec63c3081bb6ed5c7b0bb3f2089 \
  -- submission/.venv/bin/python submission/partA/scripts/tokenizer_probe.py --spec submission/partA/config/a3_spec.json \
  --corpus submission/partA/data/flores200 --out submission/partA/results/A3-EXP-002-r2/probe
```
(A3-EXP-002 was the first logged run, superseded for the same reason as A3-EXP-001; output identical.)

### Observed Results
Per-sentence content-token change over the corpus examples (min to max):

| operation | gpt2 | o200k_base | xlm-roberta-base |
|---|---|---|---|
| csv_decode (n=10) | −4 to 0 | −3 to 0 | −12 to −3 |
| nfc hin+ben (n=4) | +2 to +8 | 0 to +3 | 0 |
| nfc kan/tam/tel/mal (n=7) | −15 to −3 | −8 to 0 | −10 to 0 |
| trim_edges (n=14) | −4 to −1 | −1 to +3 | 0 |
| collapse_spaces (n=14) | −3 to −1 | −3 to −1 | 0 |
| remove_zwsp (n=6) | −2 to −1 | −1 to 0 | 0 |

- Working expectation "always downward", **wrong**. NFC raises gpt2/o200k counts for hin/ben (nukta letters
  get longer), and trimming a leading space raises o200k counts (tel probe `" సినిమా నుండి"`: 2 → 5;
  corpus tel devtest-0024: +3), because o200k has word-initial tokens that include the space.
- XLM-R native behaviour: its normalizer **maps ZWSP and ZWNJ to a space** (so kan/tel/mal ZWNJs
  become word breaks for XLM-R). Its `WhitespaceSplit` pre-tokenizer makes edge and repeated spaces
  irrelevant. Its normalizer unifies the nukta forms (hin/ben NFC: 0) but **does not** compose the
  Dravidian two-part vowel signs (kan devtest-0215: −10 under NFC).
- tiktoken round-trips every probe exactly.

### Analysis
The sign of a preprocessing effect depends on the tokenizer and the language, so no preprocessing
choice is "neutral" across tokenizers. That is why each choice gets its own sensitivity variant instead
of being folded into the primary pipeline.

### Conclusion
E-038 (native normalization) and E-039 (signs differ), MEASURED on examples, pending VER-005.

### Limitations
Examples only (n = 4–14 per cell); corpus-level magnitudes are what S1–S5 will measure. IndicBERT not covered.

### Next Experiment
VER-005 (blind check of C1–C5), then the user's decision on the A3 design. The benchmark has not run.

---

## VER-005: blind check of the A3 preprocessing claims; corrections

### Date
2026-12-14

### Research Question
Do C1–C5 (E-034, E-036 to E-040) survive an independent attempt to refute them?

### Hypothesis
The counts reproduce. The weakest points are the interpretation words ("only", "invisible") and the
tokenizer examples.

### Methodology
Research Verifier, blind (claims + artifact paths; notebook, design doc, ledger and A3 results withheld
until after its derivations). Own decoder (regex + csv.reader), own re-implementation of the five
operations, independent decoding of XLM-R's precompiled character map, and a second tokenizer load path.
The lead re-ran every corrective number before entering it.

### Variables
Same inputs as A3-EXP-001/002.

### Execution Command
Verifier scripts in the session scratchpad; report saved as `reports/verification/VER-005_A3_preprocessing.md`
(the verifier is read-only and could not write it). Lead re-check commands: inline Python in this session;
results in the report's "Lead re-check" table and pinned by tests.

### Observed Results
- All five claims confirmed; four needed corrections:
  - C1: the csv figures depend on settings (strict=False: eng 7, kan 12; strict=True: 3 + 4 errors,
    2 + 10 errors). "0/23 after one decode" is near-automatic and should not count as evidence.
  - C2: "only non-commuting pair" holds on these files, not in general; ben devtest-0444 starts with a ZWNJ.
  - C3: XLM-R also maps ZWJ, NBSP, tab and U+FEFF to a space; ZWSP removal changes tel XLM-R tokens by −4.
  - C4: −34 graphemes holds under Unicode 15.1+ rules (GB9c); −19 under older rules (calculated).
  - C5: **my Hindi probe string had a Latin `e`** (typo for U+0947). The +2 holds only for precomposed U+095B.
- Lead re-check reproduced every corrective number (report table).
- **Surprise:** the design's prediction 5 ("S4 and S5 change XLM-R totals by exactly 0") was already wrong
  for S5 (tel −4). The verifier's side measurement of corpus-level NFC deltas also makes the S1 direction
  prediction non-blind.
- Defense risk raised under C5: invisible characters appear literally in source code. Fixed: all
  ZWSP/ZWNJ/ZWJ/NBSP and the NFC test code points are now `\uXXXX` escapes. A first pass escaped too much
  (ordinary Kannada vowel signs) and was narrowed.
- Re-runs so each run record names the committed script: A3-EXP-001-r3 (byte-identical to r2) and
  A3-EXP-002-r4 (only the Hindi probe changed: 11 → 13, +2). r2/r3 carry SUPERSEDED.md.

### Analysis
The design does not change. It gets more precise: csv settings stated, corpus-scoped wording, a Unicode
version qualifier, prediction 5 withdrawn, and S1's prediction marked non-blind.

### Conclusion
E-034, E-036, E-037 (corpus-scoped), E-038 (fast tokenizer), E-039 (examples), E-040 (segmentation,
Unicode 15.1+): MEASURED → VERIFIED. That the Telugu ZWSP changes rendering stays HYPOTHESIS.

### Limitations
The slow SentencePiece path of XLM-R is untested. The pre-15.1 grapheme figure is calculated, not run.

### Next Experiment
User decision on A3_DESIGN.md (Q1–Q7). The benchmark has not run.

---

## A3-EXP-003: serialization vs exposed whitespace; strict depth-capped decoder (user refinements)

### Date
2026-12-14

### Research Question
The user approved the A3 methodology with refinements. S2 → P mixes two effects: removing the CSV
serialization, and trimming the trailing spaces that decoding exposes. How large is each on its own?

### Hypothesis
Derived from VERIFIED figures before the run, so this is an arithmetic check, not a blind test (a dry run
in the scratchpad also preceded it). Pure decoding (new variant S6 = nfc only → S3 = csv_decode + nfc;
no trimming on either side) equals the decode-alone figures of E-036: mar −269, ben −334, tam −261,
tel −433, mal −244 cp. Exposed whitespace equals the hidden trailing spaces of E-037: mar 10, ben 15,
tam 12, tel 2, mal 6 sentences. Combined = pure + exposed.

### Methodology
- User decisions applied first:
  - **New variant S6_serialized_untrimmed** (nfc only), the contrast partner of S3. S2 is kept and
    relabelled "combined serialization-and-exposed-whitespace effect".
  - **`csv_decode` capped at MAX_CSV_DEPTH = 2**, with strict validation of each layer (`csv_layer`): the
    manual RFC-4180 rule and Python `csv` (strict=True, delimiter U+001F) must return the same single
    field. Deeper or invalid input raises instead of being decoded.
  - numpy==2.5.5 declared in requirements.txt.
  - Wording changes for edge spaces and NFC in A3_DESIGN.md.
- `preprocess_audit.py` gains `serialization_decomposition`. It counts the exposed spaces directly on the
  escaped lines (an independent route) and aborts if combined − pure ≠ exposed.

### Variables
Variants S2, P, S6, S3; all 8 languages. No tokenizer.

### Execution Command
```
submission/.venv/bin/python submission/tools/run_logged.py --exp-id A3-EXP-003 --out-root submission/partA/results \
  --input submission/partA/config/a3_spec.json --input submission/partA/scripts/preprocess.py \
  --input submission/partA/scripts/preprocess_audit.py --hash-dir submission/partA/data/flores200/raw \
  -- submission/.venv/bin/python submission/partA/scripts/preprocess_audit.py --spec submission/partA/config/a3_spec.json \
  --corpus submission/partA/data/flores200 --out submission/partA/results/A3-EXP-003/audit
```

### Observed Results
Matches the prediction exactly (sentences / net cp):

| | mar | ben | tam | tel | mal |
|---|---|---|---|---|---|
| combined S2 → P | 64 / −281 | 67 / −349 | 60 / −275 | 68 / −436 | 58 / −253 |
| pure decoding S6 → S3 | 64 / −269 | 67 / −334 | 60 / −261 | 68 / −433 | 58 / −244 |
| exposed whitespace | 10 / −12 | 15 / −15 | 12 / −14 | 2 / −3 | 6 / −9 |

- Every other audit section is identical to A3-EXP-001-r3, and every earlier variant hash is unchanged
  (the depth-capped decoder gives the same text on the corpus). S6 is new.
- Tokenizer probe re-run as A3-EXP-002-r5, byte-identical to r4.
- Tests: 96 passed. Mutation checks: allowing depth 3 fails 1 test; a spec in which S6 also decodes
  fails 3.

### Analysis
On text, exposed whitespace is a small share of the combined effect (mar 12 of 281 cp; ben 15 of 349).
Its token share is for the benchmark to measure: o200k reacts to edge spaces differently from gpt2 (E-039).

### Conclusion
E-041 added as MEASURED (independent route done; verifier pass to be batched with the benchmark).
A3-EXP-001-r3 and A3-EXP-002-r4 are superseded (SUPERSEDED.md).

### Limitations
Text-level split only. The decoder's depth cap is set from this corpus (max depth 2 observed); other
corpora could legitimately need more and would fail loudly rather than be decoded silently.

### Next Experiment
Commit the design (approved), then wait for the user's approval of the benchmark (Q7).

---

## A3-EXP-004: full tokenizer benchmark (pre-registration, written before any corpus-level token count)

### Date
2026-12-14

### Research Question
On the A1 corpus (FLORES-200 devtest, 8 languages, 1012 parallel sentences), how many content tokens
does each tokenizer (gpt2, o200k_base, xlm-roberta-base) need per language, relative to English, and how
much do the preprocessing variants and the choice of denominator change that answer?

### Methodology checkpoint
Frozen at commit `6fc74c8` (`A3_DESIGN.md`, `config/a3_spec.json`, approved by the user). The benchmark
scripts written now (`a3_benchmark.py`, `a3_bootstrap.py`) implement that spec; any departure from it
gets its own dated entry before results use it. IndicBERT stays excluded (gated, files not inspected),
so the design's `do_lower_case=False` English control run (an IndicBERT setting) does not apply.

### Hypothesis (predictions; 1–3 are the design's blind predictions, 4–8 are added now)
1. For each Indic language, gpt2's parity ratio (P) is the highest of the three tokenizers.
2. The language ranking by tokens per whitespace word differs from the ranking by tokens per parallel
   sentence [H5 / E-016].
3. S3 (edges kept) raises gpt2 totals in every language that has edge spaces; XLM-R is unchanged (0).
4. gpt2 parity ratio (P) lies in [4, 15] for every Indic language.
5. o200k_base parity ratio (P) lies in [1.0, 3.0) for every Indic language.
6. xlm-roberta-base parity ratio (P) lies in [0.8, 2.0] for every Indic language.
7. Clustering matters: the cluster-bootstrap CI is wider than the sentence-iid CI for the parity
   ratios (median width ratio over the 7 × 3 cells > 1.0).
8. Preprocessing is second order: every variant's change in total tokens vs P is under 2% of the P
   total in every language × tokenizer cell.

Confidence: 1, 3 high; 4–6 medium (ranges from general knowledge of byte-level BPE on Indic scripts,
not from any count on this corpus); 2, 7, 8 medium.

## A3-EXP-004: full tokenizer benchmark (results)

### Date
2026-12-14

### Methodology
As pre-registered above; design frozen at `6fc74c8`. New code implementing it: `a3_benchmark.py`
(counts), `a3_bootstrap.py` (statistics), `a3_crosscheck.py` (independent route), `mojibake_check.py`
(diagnostic). The harness now also records the numpy version (`run_logged.py` TRACKED_PACKAGES).

### Variables
Tokenizer (gpt2, o200k_base, xlm-roberta-base @e73636d4) × variant (8) × language (8) × 1012 sentences.
IndicBERT excluded (gated, not inspected).

### Execution Command
```
export TIKTOKEN_CACHE_DIR=submission/.cache/tiktoken HF_HUB_OFFLINE=1
# A3-EXP-004a: counts (input gate: every variant text must hash to A3-EXP-003 audit.json)
submission/.venv/bin/python submission/tools/run_logged.py --exp-id A3-EXP-004a --out-root submission/partA/results \
  --input submission/partA/config/a3_spec.json --input submission/partA/scripts/preprocess.py \
  --input submission/partA/scripts/a3_benchmark.py --input submission/partA/results/A3-EXP-003/audit/audit.json \
  --hash-dir submission/partA/data/flores200/raw -- submission/.venv/bin/python submission/partA/scripts/a3_benchmark.py \
  --spec submission/partA/config/a3_spec.json --corpus submission/partA/data/flores200 \
  --audit submission/partA/results/A3-EXP-003/audit/audit.json --out submission/partA/results/A3-EXP-004a/bench
# A3-EXP-004b: bootstrap (B = 10000, seed 20261214 from the spec)
... run_logged.py --exp-id A3-EXP-004b ... -- submission/.venv/bin/python submission/partA/scripts/a3_bootstrap.py \
  --spec submission/partA/config/a3_spec.json --per-sentence submission/partA/results/A3-EXP-004a/bench/per_sentence.csv \
  --out submission/partA/results/A3-EXP-004b/boot
# A3-EXP-004c-r2: independent route;  A3-EXP-004d-r3: mojibake scan (full commands in each run.json)
```

### Observed Results
Input gate passed (64 variant × language texts = audit hashes). Checks: tiktoken round-trips all
64,768 sentence calls; special overhead 0 (tiktoken) and exactly 2 on every call (XLM-R); no sentence
over 512 tokens.

P_primary parity vs English [95% article-bootstrap CI]:

| lang | gpt2 | o200k_base | xlm-roberta-base |
|---|---|---|---|
| eng (tokens) | 27044 | 26873 | 30661 |
| hin | 7.421 [7.304, 7.537] | 1.572 [1.554, 1.590] | 1.247 [1.233, 1.260] |
| mar | 7.853 [7.739, 7.966] | 1.813 [1.793, 1.833] | 1.209 [1.196, 1.222] |
| ben | 9.601 [9.458, 9.744] | 1.708 [1.688, 1.727] | 1.361 [1.347, 1.376] |
| kan | 13.584 [13.382, 13.787] | 1.968 [1.944, 1.992] | 1.352 [1.335, 1.369] |
| tam | 15.533 [15.298, 15.762] | 1.977 [1.951, 2.002] | 1.340 [1.324, 1.356] |
| tel | 12.965 [12.756, 13.171] | 1.926 [1.900, 1.953] | 1.303 [1.285, 1.320] |
| mal | 15.157 [14.919, 15.392] | 1.954 [1.931, 1.978] | 1.368 [1.352, 1.385] |

Baseline for comparison: REPORT_v0's gpt2 Hindi/English fertility ratio 5.89 (10-line toy samples,
per-word, per-line mean). Corrected gpt2 Hindi parity on FLORES: 7.421, +1.53 (+26%). The two numbers
differ in corpus, denominator and estimator at once, so the +26% is not attributable to any one flaw.

Prediction scorecard:

| # | prediction | result |
|---|---|---|
| 1 | gpt2 highest parity for every Indic language | **held** (paired-difference CIs exclude 0) |
| 2 | ranking by tokens/word differs from ranking by parity | **held** for all three tokenizers (0.0%, 0.2%, 0.0% of replicates agree) |
| 3 | S3 raises gpt2 totals where edge spaces exist; XLM-R 0 | **held** (gpt2 +9 to +209 tokens; XLM-R 0 everywhere) |
| 4 | gpt2 parity in [4, 15] | **failed**: tam 15.533 and mal 15.157 above 15 |
| 5 | o200k parity in [1.0, 3.0) | held (1.572–1.977) |
| 6 | xlmr parity in [0.8, 2.0] | held (1.209–1.368) |
| 7 | cluster CI wider than iid CI (median ratio > 1) | held: median 1.16 (1.12–1.30) |
| 8 | every variant changes totals < 2% vs P | held: max 1.08% (V0, tel, xlmr) |

Per-word fertility vs parity (E-016): per-word ratio = parity × W_eng/W_L, so it misstates parity by
the word-count ratio, identically for every tokenizer: hin −14.6%, mar +15.1%, ben +12.4%, kan +36.0%,
tam +30.7%, tel +29.3%, mal +46.8%.

Independent route (A3-EXP-004c-r2): all 64 texts rebuilt from `nfc/` with re-implemented ops hash to
the audit; 320 totals identical through tiktoken's batch API and the raw `tokenizers` library; parity
points identical; gather-based bootstrap with hand-written percentiles equals the CIs to 2.2e-16;
seed 20261215 moves CI endpoints by at most 0.054% (tel, gpt2). Reproducibility: re-running 004a and
004b into a scratch directory gives byte-identical `per_sentence.csv`, `benchmark.json`, `bootstrap.json`.

E-045 check (ad hoc, from `starter_kit/`): counting U+200C/U+200D/U+200B directly in the P text gives
kan 458/70/0, tel 228/0/19, mal 302/147/0, ben 9/2/0, mar 0/27/0, hin 0/2/2, tam 0/0/10, eng 0/0/2,
equal in every cell to XLM-R's normalizer report. Command: a 15-line Python loop over
`pp.apply_variant(pp.read_sentences(raw/<lang>.devtest), P ops)` with `s.count(chr(cp))`, compared to
`benchmark.json["normalizer_report_primary"]` (output: "normalizer counts == direct character counts: True").

### Analysis
- The cost ordering is unambiguous and large: on the same content, gpt2 needs 7.4–15.5× English,
  o200k 1.6–2.0×, XLM-R 1.2–1.4×. gpt2 spends 0.99–1.00 tokens per UTF-8 byte on kan/tam/tel/mal, i.e. it
  has almost no merges for those scripts and falls back to one token per byte.
- Preprocessing choices move totals by at most ~1%, so the headline does not depend on them (E-043).
- Surprises: (a) an upstream mojibake line (mar devtest-0520, E-044), found because XLM-R's normalizer
  report listed U+FFFD; A1 validation checked UTF-8 validity, which mojibake passes; (b) XLM-R rewrites
  ZWNJ/ZWJ (E-045), so its Dravidian counts include word breaks the text does not have.
- Failed prediction 4: my upper bound for gpt2 came from general knowledge, not this corpus; the
  Dravidian byte-fallback rate makes 15+ unsurprising in hindsight. Recorded as failed, not revised.

### Problems in my own runs (logged)
- A3-EXP-004d: the scan pattern `â€.?` displayed the next letter as part of each match (token numbers
  unaffected); fixed in 004d-r2.
- The AI's file-writing tool turned `\uXXXX` escapes into literal characters (including U+00A0 and
  U+FFFD) in `mojibake_check.py`, `a3_crosscheck.py` and `test_a3_benchmark.py`. Converted back to
  escapes with an AST check that every string constant is unchanged; 004c and 004d-r2 re-run as 004c-r2
  and 004d-r3, byte-identical outputs; old runs kept with SUPERSEDED.md.
- A floating-point detail: `(1 − 0.95)/2 × 100` = 2.5000000000000022; the percentile level is now
  rounded to 2.5 (caught by a unit test before the corpus run).
- Mutation check: a mutant that counts normalizer insertions survived the first test set; an insertion
  case was added and it now fails. Two other mutants (graphemes = len(), bootstrap never drawing the
  last article) failed as intended.

### Conclusion
E-042, E-043, E-044, E-045 added as MEASURED; E-016 moved from open hypothesis to MEASURED; E-041 gains
its token split. Independent route done for all; verifier VER-006 pending.

### Limitations
Proxy tokenizers only (FLM-4B unavailable); IndicBERT not run. FLORES is Wikinews/Wikibooks/Wikivoyage
prose, not chat traffic: the CIs cover article-to-article variation within this genre, not transfer to
production. Graphemes have only one implementation (`regex` \X). XLM-R's slow SentencePiece path untested.

### Next Experiment
VER-006 verdicts; then the user's review of the benchmark (no commit until approved).

## VER-006: blind verification of A3-EXP-004 and E-041

### Date
2026-12-14

### Research Question
Do the benchmark's claims (C1–C10) survive an adversarial re-derivation by an agent that has not seen
my reasoning?

### Methodology
The research-verifier received the claim statements and artifact paths only (notebook, ledger,
AI_USAGE and the A3-EXP-004c* runs withheld). It wrote its own CSV decoder, variant pipeline, article
map and bootstrap. Its report is saved as `reports/verification/VER-006_A3_benchmark.md`.

### Observed Results
- CONFIRMED: C1 (totals), C2 (parity and CIs), C3 (specials, length, round-trip), C4 (denominators,
  ranking disagreement), C5 (variants < 2%), C6 (E-041 token and text splits), C10 (per-word identity;
  robust to word definition, ≤ 5.4 pts).
- Corrections:
  - C7: the cluster/iid range is seed-dependent (minimum 1.055–1.116 over six seeds), though every
    cell is > 1 under all six seeds.
  - C8: "≤ 0.011%" depends on the ASCII-quote repair (curly 4/4/4, deletion 12/8/8, ≤ 0.022%).
  - C9: 291/155/250 count all normalizer changes; the ZWNJ/ZWJ-specific counts are 289/139/250.
- No numerical discrepancy in C1–C6 or C10.

Lead re-derivation of the corrections (my code, `a3_benchmark.load_tokenizers`, `preprocess`,
`a3_bootstrap.draw_weights` + `numpy.percentile`):
- C9: kan 289 of 291, tel 139 of 155, mal 250 of 250.
- C8: curly 4/4/4, ASCII 8/4/4, delete 12/8/8 tokens; maximum shares 0.0108%, 0.0108%, 0.0216%.
- C7, seeds 20261214, 1, 2, 3, 4, 5: medians 1.160, 1.187, 1.161, 1.168, 1.166, 1.172; minima 1.116,
  1.106, 1.079, 1.095, 1.055, 1.099.
- XLM-R totals after removing ZWNJ/ZWJ: kan 41459 → 41381 (−78), tel 39945 → 39928 (−17),
  mal 41949 → 41791 (−158).

All agree with the verifier. Pinned by `test_E044_E045_verifier_corrections_live`.

### Analysis
The three corrections are wording, not numbers. Each made a claim narrower and more defensible:
- name the repair assumption;
- count ZWNJ/ZWJ sentences, not all changed sentences;
- do not quote a Monte Carlo range endpoint as if it were fixed.

### Conclusion
E-016, E-041, E-042, E-043, E-044 and E-045 are now VERIFIED, with the corrected wording in the ledger.
Total VERIFIED rows: 24.

### Limitations
The verifier shares the tokenizer libraries (tiktoken, HF `tokenizers`), so the tokenizer counts are
independent of our pipeline but not of those libraries. No slow XLM-R model file is cached.

### Next Experiment
User review of the benchmark summary. No commit until approved.

---

## A4-001: recommendation memo draft, evidence map, and a correction to A3-EXP-004

### Date
2026-12-14

### Research Question
What can the A4 memo state as fact? It must give the four elements the assignment asks for in ≤ 1 page:
corrected headline numbers, routing recommendation, biggest caveat, one production metric.

### Methodology
- The A3 methodology and results are frozen at `1877deb`; nothing in A1–A3 was re-run or changed.
- Built `partA/A4_evidence_map.md` before drafting. It has 19 claims and 6 recommendations, each with
  ledger ID, status, what the evidence establishes and what it does not.
- New `partA/scripts/a4_memo_numbers.py` computes every A3-derived number in the memo from
  `benchmark.json`, `bootstrap.json` and `run.json`.
- New `partA/tests/test_a4_memo.py` (4 tests) checks:
  - every computed string appears verbatim in the memo;
  - every square-bracketed ledger ID (stated as fact) is VERIFIED;
  - parenthetical IDs carry their status in the sentence;
  - the memo stays ≤ 560 words of prose plus an ≤ 8-row table.
- Mutation check: bracketing a MEASURED ID, dropping a status phrase and altering one table cell are
  each caught.

### Observed Results
- **Correction to the A3-EXP-004 results entry and to ledger row E-042.** gpt2 tokens per UTF-8 byte on
  kan/tam/tel/mal is **0.98–1.00** (kan 367366 / 375341 = 0.9788; tam 0.9970, tel 0.9926, mal 0.9962),
  not "0.99–1.00". It was caught when the numbers script recomputed the range. VER-006's claim list did
  not include that sentence. The ledger is corrected (status unchanged, change-log row added), as is
  the evidence map. The conclusion, gpt2 byte fallback on Dravidian scripts, stands.
- **The 29-token chat-template figure (E-026) was removed from the memo.** It has no stored raw output.
  It came from a verifier re-derivation and my spot-check in VER-003, neither saved as a run. The memo
  keeps the qualitative point with E-026's MEASURED status in the sentence.
- **Length:** first draft 666 words of prose plus the table, cut to about 515. Removed: the Malayalam
  line, the E-028 vocabulary-coverage sentence and the Marathi/Hindi numbers. The cuts were for length;
  no claim was weakened to fit.

### Analysis
The memo's argument rests on VERIFIED rows: E-042, E-016, E-043, E-044, E-045, E-008/E-009/E-014 and
E-017–E-020. The capacity statement (1/parity) is CALCULATED from VERIFIED parity. The routing advice
and the monitoring metric are recommendations and are labelled as such.

### Conclusion
Draft memo at `partA/memo.md`; quality review requested (see A4-002).

### Limitations
"≤ 1 page" is checked by a word budget, not by rendering: no pandoc or LaTeX is installed.

### Next Experiment
Quality-reviewer audit; revisions only where evidence supports them.

---

## A4-002: quality-reviewer audit of the A4 memo, and the revisions it led to

### Date
2026-12-14

### Research Question
Does the A4 memo (A4-001 draft) meet the assignment's A4 item and the admission rule (protocol §9),
and which of the reviewer's objections does the evidence support?

### Hypothesis
Not an experiment. The review audits wording against the ledger, the results and the PDF.

### Methodology
The quality-reviewer subagent (read-only) received the memo, the PDF, the ledger, the evidence map
and the results, and none of the lead's reasoning. Its report came back through the agent hand-back.
The lead did not save it to a file and could not extract it later from the agent's transcript. The
list below is the lead's record of its findings, not the reviewer's own text. Each finding was
checked against the ledger or a results file before the memo changed.

### Variables
Memo wording only. No result, ledger status or methodology changed.

### Execution Command
```
submission/.venv/bin/python submission/partA/scripts/a4_memo_numbers.py --results submission/partA/results
HF_HUB_OFFLINE=1 TIKTOKEN_CACHE_DIR=submission/.cache/tiktoken submission/.venv/bin/python -m pytest -q submission/partA/tests/test_a4_memo.py
```

### Observed Results
Reviewer findings and what was done with each:

BLOCKING (all accepted):
1. Over one page (~1.1–1.6 pages). Accepted. The memo went from 666 to 600 to 480 prose words plus a
   6-row table. The gpt2 column left the table (gpt2 is quoted in prose: Hindi 7.42, Tamil 15.53),
   and the "harness runs in 21 s" sentence was cut. The test limit went from 560 to 500 words.
2. "Vocabulary size does not determine parity" was unsupported: the three proxies are monotone in
   vocabulary (50,257 / 200,019 / 250,002) and parity. Accepted. Replaced by: none of the three is
   FLM-4B's; they bracket its 128k; three tokenizers cannot place it on the 1.21×–15.53× range.
3. Unlabelled non-VERIFIED numbers. Accepted. 0.51 is labelled "(calculated from E-042)", the
   same-language-reply claim is labelled "(hypothesis)", the 21 s figure is removed, and the 10%
   alarm is labelled "(threshold assumed)".
4. The A2 sentence called E-009 and E-014 "code defects", left out the samples/gpt2 scope, and
   stated a common direction that is only MEASURED (E-010) and reverses for H3 under Qwen2.5 (E-024).
   It also quoted E-009 as +2.92%, though the largest effect in the ledger is +3.13% pooled.
   Accepted. New wording: "three smaller flaws each move the Hindi ratio by at most 3.13% (gpt2,
   10-line samples)". The direction claim is dropped.

SHOULD-FIX (accepted): "the script is not the cause" → "the script does not set the cost"; "the gap
belongs to gpt2" → "most of REPORT_v0's gap is gpt2's" with 7.42 vs 5.89; the CI is described as a
corpus-ratio interval, not single requests, with one translation per sentence; "tokens are one input
to cost", naming prefill, decode, batching and KV cache; content vs special tokens; the "(Part B)"
pointer removed, because the Part B folders are empty; the metric gained a window (weekly), a
within-language baseline, the language-detection dependency and the bytes-per-meaning blind spot;
step 2 gained a consented real-traffic check; step 1 names the loader change; capacity is "on
average"; the ZWNJ effect is sized (≤ 0.38%, fast tokenizer); mojibake is "at most 12 tokens under
three trial repairs", left unrepaired; default routing is explicit; "our seven variants";
"translation holds content roughly fixed (assumed)"; "ratio of totals".

SHOULD-FIX (partly accepted): the chat-template overhead. Its 29-token figure (E-026) has no stored
raw output under results/, so the memo now says only "chat templates add more" (see Analysis).

NITs: "pooled per-word ratio" adopted; Malayalam is not in the six-language table but appears in the
ZWNJ sentence; the biggest caveat now leads with one item, with secondary caveats after "Also:";
the tests were tightened (below). Not adopted: the reviewer's own per-sentence spread figures
(e.g. Hindi o200k p5–p95), because they exist only in its scratch work and no stored run produced them.

Supporting changes:
- `a4_memo_numbers.py`: 2-column rows; added the gpt2 summary, the vocabulary sizes (from
  `benchmark.json`) and the ZWNJ maximum share (158 / 41,949 = 0.377%, from the E-045 deltas pinned by
  `test_E044_E045_verifier_corrections_live`); removed harness_seconds.
- `test_a4_memo.py`: checks the new strings, "at most 3.13%" against the ledger's "+3.13% pooled",
  the understates/overstates sentence computed from the results (−14.6%; others +12.4% to +36.0%),
  and that the 0.51, hypothesis and threshold labels are present; word limit 500. Mutation check: a
  changed table cell, a dropped "(threshold assumed)", a dropped "(hypothesis)", a non-VERIFIED ID
  put in brackets, and a changed per-word figure each make a test fail (5/5).
- `A4_evidence_map.md`: row 9 rescoped; row 13 marked "not quoted"; rows 20–22 added (vocabulary
  sizes, ZWNJ share, output-token hypothesis).

Baseline → observed: memo 666 → 480 prose words; memo tests 4/4 → 4/4 (stricter); full suite 119 passed.

### Analysis
Three of the four blocking findings were the lead's own overreach: a causal sentence about
vocabulary size that three monotone data points cannot support, a direction claim taken from a
MEASURED row, and a label ("code defects") that E-009's ledger row contradicts.

E-026 is MEASURED, but no raw output for it is stored under `results/`, and protocol §1 requires one
for MEASURED. The lead has not changed its status: that is the user's decision. Until then the memo
does not quote it.

### Conclusion
The memo meets the A4 item (corrected headline numbers, routing recommendation, biggest caveat, one
production metric) within one page by word budget. No ledger status changed.

### Limitations
One page is checked by word count, not by rendering (no pandoc or LaTeX). The reviewer's report is
recorded here from the lead's notes, not verbatim.

### Next Experiment
User review of the memo. Open decision: E-026's status (re-run and store its output, or downgrade).

---

## A2-EXP-009: E-026 re-run with stored outputs (chat-template overhead)

### Date
2026-12-14

### Research Question
Does the 29-token figure for Qwen2.5-0.5B-Instruct's chat template (E-026, first seen in VER-003 with no
stored output) reproduce from the cached tokenizer, and does it hold beyond the 20 sample lines?

### Hypothesis
Stated before the run: 29 tokens on every sample line, and on every FLORES line in all 8 languages,
because the template's pieces are separated from the content by special tokens and a newline.

### Methodology
- Tokenizer: Qwen/Qwen2.5-0.5B-Instruct @7ae557604adf67be50417f59c2c2f167def9a775, already in the local
  Hugging Face cache before this project (it was used offline in A2-EXP-005 to 008). Nothing was downloaded.
  The cache folder also holds `model.safetensors`; no weights were loaded.
- jinja2 is not installed, so the template was rendered by hand. Route 1 (`chat_template_overhead.py`,
  transformers `AutoTokenizer`) reads the system block and the generation prompt out of the template's own
  string literals, and fails if either is missing. Overhead = tokens(rendered) − tokens(content), per line.
- Route 2 (`chat_template_crosscheck.py`, raw `tokenizers`, no transformers) types the scaffold out, checks
  that it occurs verbatim in the template, and counts tokens(prefix) + tokens(suffix) with no content. It
  also counts lines where full ≠ prefix + content + suffix (boundary merges).
- Inputs: `corpus_sample/{eng,hin}_sample.txt` (20 lines, the original E-026 inputs) and
  `partA/data/flores200/nfc/*.devtest` (8 × 1,012 lines), stripped, blank lines skipped.

### Variables
The only quantity measured is the template overhead. The tokenizer revision, the template branch (one
user message, no system message, no tools, generation prompt on) and the inputs are fixed.

### Execution Command
```
Q=~/.cache/huggingface/hub/models--Qwen--Qwen2.5-0.5B-Instruct/snapshots/7ae557604adf67be50417f59c2c2f167def9a775
HF_HUB_OFFLINE=1 submission/.venv/bin/python submission/tools/run_logged.py --exp-id A2-EXP-009a \
  --out-root submission/partA/results --input corpus_sample/eng_sample.txt --input corpus_sample/hin_sample.txt \
  --hash-dir $Q -- submission/.venv/bin/python submission/partA/scripts/chat_template_overhead.py \
  --corpus eng=corpus_sample/eng_sample.txt --corpus hin=corpus_sample/hin_sample.txt \
  --out submission/partA/results/A2-EXP-009a/overhead/overhead.json
```
A2-EXP-009b runs the same script with `--corpus <lang>=submission/partA/data/flores200/nfc/<lang>.devtest`
for all 8 languages; A2-EXP-009c runs `chat_template_crosscheck.py --snapshot $Q` on all 10 files. The
exact commands are in each `run.json`.

### Observed Results
- Baseline (VER-003, no stored output): 29 tokens on 20 sample lines.
- A2-EXP-009a: eng {29: 10}, hin {29: 10}. Difference from baseline: 0 (0%).
- A2-EXP-009b: {29: 1012} in each of the 8 languages.
- A2-EXP-009c: prefix 24 + suffix 5 = 29; 0 boundary merges in 8,116 lines.
- Run times 0.8 s, 2.8 s and 2.0 s. The run records keep the input hashes and the tokenizer-file hashes
  (home folder shown as `~`).

### Analysis
Both routes agree on every line. They share only the cached tokenizer files. The independent check of
the rendering itself came from VER-007 (next entry), because neither repo route runs Jinja.

### Conclusion
E-026 reproduces: 29 tokens, now with stored outputs. Its status after VER-007: VERIFIED with scoped
wording (see VER-007).

### Limitations
The rendering in the repo is by hand. Only one template, from a model that is not FLM-4B, was measured.

### Next Experiment
VER-007, the blind verification.

---

## VER-007: blind verification of E-026

### Date
2026-12-14

### Research Question
Can the research-verifier refute "29 tokens per request, fixed, language-independent" for this template?

### Hypothesis
Not a lead experiment. The verifier received only the claim and the artifact paths.

### Methodology
See `reports/verification/VER-007_E026.md`. The verifier rendered the real Jinja template through
transformers' `apply_chat_template` using a scratch copy of the system Python's jinja2 (nothing installed
in the project), counted tokens with its own pure-Python BPE, and fuzzed 20,000 strings.

### Variables
Content shape (leading whitespace, special-token text, scripts) and request shape (system message, turns, tools).

### Execution Command
The verifier's commands are in VER-007. The lead's re-derivation used a short inline script (raw
`tokenizers`, hand rendering). Its checks are now `test_E026_scope_*` in `partA/tests/test_e026_chat_template.py`.

### Observed Results
- CONFIRMED: 29 / 24 / 5 on 8,116 / 8,116 lines. 0 render mismatches against real Jinja, 0 count mismatches
  against the from-scratch BPE. Stored outputs are byte-identical to a fresh re-run.
- Corrections:
  - Content starting with whitespace that contains a newline gets 28 (fuzz: 1,067 of 1,856 such strings).
  - A system message gives 13; each extra message adds 5; one small tool gives 159.
- Lead re-derivation: `"\nHello"` 28, `" Hello"` 29, system message 13, three messages 39. All match.

### Analysis
The 29 is exact for the request shape measured. "Fixed" and "per request" were too broad. The newline case
cannot occur in our data, because every line is stripped.

The verifier disclosed that its first attempt (symlinking jinja2) wrote 21 `.pyc` files into the system
Python's site-packages. It deleted exactly those files and re-checked that none were left. The lead did not
re-inspect that folder. It also fetched the Hugging Face API file listing for this revision to compare blob
hashes. That was a read-only web request and sent nothing about the project.

### Conclusion
E-026: MEASURED → **VERIFIED**, with the verifier's scoped wording adopted in the ledger. 2 scope tests
were added (7 E-026 tests in all). The A4 memo is unchanged: it keeps "chat templates add more" without
the number, because the figure belongs to Qwen2.5, not FLM-4B.

### Limitations
The real-Jinja comparison exists only in the verifier's scratch run. Adding jinja2 to the venv would make it
a repo test, which is a user decision.

### Next Experiment
None for E-026.

---

## PROC-003: invisible characters in NOTEBOOK.md and AI_USAGE.md replaced by visible escapes

### Date
2026-12-14

### Research Question
Not an experiment: a documentation cleanup the user requested.

### Hypothesis
n/a

### Methodology
An earlier scan found one literal U+FEFF (NOTEBOOK, A1 entry on `prepare_flores.py`: the BOM test
"rewritten as `"<U+FEFF>" in line`") and one literal U+200C (AI_USAGE, A3 section: "`<U+200C>` was written
as the invisible character"). Both were the escape-to-literal tool hazard, which wrote invisible characters
where a visible escape was meant. Each was replaced by its six-character visible escape (backslash, `u`,
four hex digits). The replacement was built in code, so the hazard could not recur.

### Variables
2 characters in 2 files.

### Execution Command
Inline Python: assert exactly one occurrence per file, replace it, assert no format characters (category Cf) remain.

### Observed Results
NOTEBOOK.md: 1 → 0 format characters. The sentence now shows the same code as `prepare_flores.py:84`.
AI_USAGE.md: 1 → 0. The sentence names the escape that had been turned into the character.

### Analysis
The meaning is unchanged. Both sentences were about the escape, and now display it. This entry edits the
text of two earlier entries, the one exception to append-only, made at the user's request and recorded here.

### Conclusion
No ledger change.

### Limitations
None.

### Next Experiment
None.

---

## B-RECON-001: Part B reconnaissance and pre-registered plan

### Date
2026-12-14

### Research Question
What exactly does Part B ask? Which inputs are given and which are ambiguous? What will each B answer
rest on? All of this is written down before any Part B calculation runs.

### Hypothesis
Pre-registered predictions, carried over from recon (RECON-003/004). B1-B3 test them:
- KV bytes/token = 114,688 B. KV pool ≈ 105,329 tokens ≈ 25.7 sequences of 4096 (decimal GB).
- The decimal-GB capacity reproduces the logged `kv_cache_util` in every unpreempted row, to rounding.
- In both preempted rows, N − preempted = 25.
- `reported_tok_s` = (P+G)·N/wall in 13/13 rows. The batch-24 long goodput is 200.9 tok/s by both routes.
- B2 mechanism (hypothesis): KV exhaustion above N ≈ 25 caps the running set, so the run completes in waves.

### Methodology
Read the PDF's Part B text (via `pdftotext`), `bench/model_spec.md`, all of `bench/bench_log.csv`,
`REPORT_v0.md` §2, the Phase 0 recon §3.3, and ledger rows E-011 to E-013. No script was run. The only new
numbers are hand sums of logged values used as predictions (e.g. 61.16 + 36.30 = 97.5 s; 25·4096/105,329 = 0.972).

### Variables
n/a (reconnaissance).

### Execution Command
`pdftotext -layout AI_Intern_Assignment_2026.pdf - | sed -n '/Part B/,/Part C/p'`

### Observed Results
- The Part B folders hold no files yet.
- Eight ambiguities are listed, each with a planned handling (`partB/PLAN.md` §2): GB vs GiB; the rounded
  4.2 B parameter count; whether the 1.6 GB overhead sits inside the 0.92 budget; 4096 vs 4095 KV tokens
  per sequence; engine and preemption mode not named; the counter formula not documented; the
  e2e > wall and flat-TTFT oddities; and which counter the "naive scaling" refers to.
- Two B2 change options to compute: capping concurrency at 24, and an fp8 KV cache. A dead end found
  while planning: by the wave model, the cap does not help at N=32 (97.5 s modelled vs 94.71 s measured),
  only at N=48. This is recorded now, before the calculation, so the B2 answer cannot drop it.

### Analysis
The recon numbers are consistent with one another, but none has been through the VERIFIED gate.

### Conclusion
Plan written to `partB/PLAN.md`. Waiting for the user's approval (Phase 2 gate). No ledger change.

### Limitations
The predictions above come from recon arithmetic, not yet scripted or tested.

### Next Experiment
B1-CALC-001 after approval.

---

## B1-CALC-001: KV bytes per token and theoretical capacity (route 1), with a hand derivation

### Date
2026-12-14

### Research Question
From the model spec alone: (a) KV-cache bytes per token, exactly; (b) how many 4096-token sequences fit at once.

### Hypothesis
Pre-registered in B-RECON-001: 114,688 B/token; about 105,329 tokens; about 25.7 sequences (decimal GB).

### Methodology
`partB/scripts/capacity.py` parses the markdown tables of `bench/model_spec.md`. It reads the inputs
without retyping them, so a changed spec changes the answer. Units: 1 GB = 1e9 B (ASSUMED, approved by
the user). Theoretical capacity only: no benchmark data is read.

Inputs, with spec row and units:

| input | value | spec row |
|---|---|---|
| layers | 28 | "layers" |
| KV heads | 8 | "KV heads (GQA)" |
| head_dim | 128 | "head_dim" |
| KV precision | fp16 = 2 B per element | "KV cache precision" |
| parameters | 4.2e9 | "parameters" (rounded) |
| weights precision | fp16 = 2 B per parameter | "weights precision" |
| GPU memory | 24 GB = 24e9 B | "GPU" |
| gpu_memory_utilization | 0.92 | "`gpu_memory_utilization`" |
| non-KV overhead | 1.6 GB = 1.6e9 B | "non-KV runtime overhead … assume ~1.6 GB" |
| max_model_len | 4096 tokens | "`max_model_len`" |

Hand derivation (route 3, written out):
- Bytes per token: each layer stores one K and one V vector per KV head, each of head_dim fp16 values.
  2 × 28 = 56; 56 × 8 = 448; 448 × 128 = 57,344; 57,344 × 2 B = **114,688 B** (= 112 × 1024 B = 112 KiB).
  The 24 query heads share the 8 KV heads (GQA, 3 query heads per KV head), so 8, not 24, enters.
  Consistency: 24 × 128 = 3072 = d_model.
- Engine budget: 24e9 × 0.92 = 22.08e9 B.
- Weights: 4.2e9 × 2 = 8.4e9 B.
- Pool for KV: 22.08e9 − 8.4e9 − 1.6e9 = **12.08e9 B**.
- Tokens: 12.08e9 / 114,688 = 105,329.24, so **105,329 whole tokens**. (Exact: 12,080,000,000 / 114,688 =
  11,796,875 / 112.)
- Sequences: 105,329.24 / 4096 = **25.715**, so 25 full sequences at once. Check: 25 × 4096 = 102,400 ≤ 105,329
  < 106,496 = 26 × 4096.
- Paged blocks (16 tokens, ASSUMED vLLM default): 16 × 114,688 = 1,835,008 B per block;
  12.08e9 / 1,835,008 = 6,583.08, so 6,583 blocks. 4096 / 16 = 256 blocks per sequence; 6,583 / 256 = 25.7,
  so 25 sequences again.

### Variables
Sensitivity:
- unit convention (GiB: 118,497 tokens, 28.93 sequences);
- parameter count 4.15 B / 4.25 B: 106,201 / 104,457 tokens, 25.93 / 25.50 sequences;
- fp8 KV (counterfactual for B2): 210,658 tokens, 51.43 sequences.

### Execution Command
```
submission/.venv/bin/python submission/tools/run_logged.py --exp-id B1-CALC-001 --out-root submission/partB/results \
  --input bench/model_spec.md -- submission/.venv/bin/python submission/partB/scripts/capacity.py \
  --spec bench/model_spec.md --out submission/partB/results/B1-CALC-001/capacity/capacity.json
```

### Observed Results
114,688 B/token; budget 22,080,000,000 B; pool 12,080,000,000 B; 105,329 tokens; 25.715 sequences → 25 full;
6,583 blocks → 25 full. Baseline (recon RECON-004 prediction) vs observed: identical, difference 0.

### Analysis
The script, the hand derivation and the recon prediction agree exactly. The answer is "about 25"
whichever way the rounding goes: 25.5–25.9 across the parameter-count range.

### Conclusion
E-046 (B1a) and E-047 (B1b): CALCULATED. The verifier pass is pending.

### Limitations
Three inputs are ASSUMED or rounded: decimal GB, the 4.2 B parameter count, and the overhead
"~1.6 GB". The block size of 16 is an assumption; with 4096 a multiple of 16 it changes nothing.

### Next Experiment
B1-EXP-001: compare the prediction with the log.

---

## B1-EXP-001: predicted vs logged KV utilisation and preemption, all 13 runs

### Date
2026-12-14

### Research Question
Does the theoretical capacity (B1-CALC-001) explain the observed `kv_cache_util` and `preempted_seqs`?

### Hypothesis
Pre-registered: the decimal-GB capacity reproduces `kv_cache_util` in every unpreempted run to rounding,
predicts preemption exactly where it occurs, and N − preempted = 25 in the preempted runs.

### Methodology
`partB/scripts/log_check.py` reads `bench/bench_log.csv` and B1-CALC-001's `capacity.json`. Theory and
observation stay in separate columns.
- Prediction for N identical requests that finish together: demand = N·(P+G) tokens at the last step;
  peak util = min(1, demand/capacity); preemption predicted iff demand > capacity.
- For preempted runs, the log implies a running set of N − preempted_seqs; its utilisation is
  running·(P+G)/capacity. Both the decimal-GB and GiB capacities are tested.

### Variables
Capacity: 105,329 tokens (decimal) or 118,497 (GiB). Everything else is from the log.

### Execution Command
```
submission/.venv/bin/python submission/tools/run_logged.py --exp-id B1-EXP-001 --out-root submission/partB/results \
  --input bench/bench_log.csv --input submission/partB/results/B1-CALC-001/capacity/capacity.json -- \
  submission/.venv/bin/python submission/partB/scripts/log_check.py --csv bench/bench_log.csv \
  --capacity submission/partB/results/B1-CALC-001/capacity/capacity.json --out submission/partB/results/B1-EXP-001/log/log_check.json
```

### Observed Results
- Decimal GB:
  - Utilisation matches in 11/11 unpreempted runs, e.g. bs24 long 0.9333 → 0.93, bs16 long
    0.6222 → 0.62, bs64 short 0.4667 → 0.47, bs1 short 0.0073 → 0.01.
  - Preemption is predicted correctly in 13/13 runs. Demand exceeds capacity only at bs32 long
    (131,072 tokens) and bs48 long (196,608).
- Preempted runs:
  - Implied running set 32 − 7 = 25 and 48 − 23 = 25.
  - 25 × 4096 / 105,329 = 0.9722 → 0.97, which equals the logged value.
- **Disagreement:** the naive prediction for the preempted runs is a capped 1.00, but the log shows 0.97.
- GiB: utilisation matches in 3/11 runs (only bs1, 2, 4 short, where rounding to 0.01 hides the difference).

### Analysis
The 1.00 vs 0.97 disagreement was investigated, not forced. The 0.97 is exactly what 25 full-length
sequences occupy. The remaining 105,329 − 102,400 = 2,929 tokens (2.8%) cannot hold a 26th full sequence.
So at peak the engine holds 25 complete sequences and not a partly filled pool.

What this does not settle: why the sampled peak never shows ~1.00 at the moment a preemption is
triggered. One possibility is that the counter is sampled after the scheduler frees the preempted blocks;
that is not established.

A related open point for B2: about 29 prompts of 3584 tokens fit at prefill (105,329 / 3584 = 29.4). Yet
preempted_seqs = 7 = 32 − 25 means every sequence not running at peak had been preempted at least once,
rather than simply never admitted. The exact scheduling sequence is a B2 question.

### Conclusion
E-048: MEASURED. The theoretical capacity explains the observed utilisation and preemption in all 13
runs. The verifier pass is pending.

### Limitations
The utilisation semantics are inferred ("peak KV cache block utilization" per the spec). The 2-decimal
rounding allows a capacity range, not a point; B1-CALC-002 quantifies it.

### Next Experiment
B1-CALC-002: an independent route, including capacity inferred from the log without the spec.

---

## B1-CALC-002: independent route (exact arithmetic; capacity from the log alone)

### Date
2026-12-14

### Research Question
Do a separate implementation and a separate data path reproduce B1?

### Hypothesis
Exact rational arithmetic gives the same numbers. The log's rounded utilisations, used without any spec
value, allow a capacity range that contains 105,329 and excludes the GiB value 118,497.

### Methodology
`partB/calculations/independent_check.py` imports neither route-1 script.
- Part 1: its own regex reading of the spec, then `fractions.Fraction` arithmetic, so no floating point.
- Part 2: log only. For each unpreempted run with util ≥ 0.05, the 2-decimal rounding bounds capacity
  to (N(P+G)/(u+0.005), N(P+G)/(u−0.005)]; the bounds are intersected across runs.
- Part 3: the log-only range is combined with the spec's memory, weights and bytes per token to back out
  the non-KV overhead the log implies.

### Variables
The utilisation threshold of 0.05 drops bs1/2/4 short, where rounding to 0.01 gives no useful bound.

### Execution Command
```
submission/.venv/bin/python submission/tools/run_logged.py --exp-id B1-CALC-002 --out-root submission/partB/results \
  --input bench/model_spec.md --input bench/bench_log.csv -- submission/.venv/bin/python \
  submission/partB/calculations/independent_check.py --spec bench/model_spec.md --csv bench/bench_log.csv \
  --out submission/partB/results/B1-CALC-002/independent/independent.json
```

### Observed Results
- Exact: 114,688 B/token; pool 12,080,000,000 B; tokens 11,796,875/112 = 105,329.2411; sequences 25.7151.
  These equal route 1 (difference 0).
- Log-only capacity range, from 8 runs: **105,138 to 105,703 tokens**. The tightest bounds come from
  bs24 long (lower: 98,304/0.935) and from bs64 short and bs4 long (upper: /0.465 and /0.155).
- The spec value 105,329.24 lies inside the range; the GiB value 118,497 lies outside.
- Implied non-KV overhead: **1.557 to 1.622 GB**, against the spec's "~1.6 GB".

Dead end, my error: the first version computed the GiB capacity as 113,096 tokens, against route 1's
118,497. The two routes disagreed because route 2 had also converted the weights into GiB. The weights
are a byte count (4.2e9 parameters × 2 B), not a quantity quoted in GB; only "24 GB" and "1.6 GB" are
quoted in GB. After the fix, route 2 gives 118,497.4, agreeing with route 1. The disagreement between the
routes is what caught the bug.

### Analysis
The log alone pins capacity to a band 565 tokens wide (about 0.5%), and the spec-derived 105,329 sits in
it. Read the other way, the log is consistent with the spec's 1.6 GB overhead to within about ±0.03 GB.
These are two separate data paths agreeing.

### Conclusion
E-046 and E-047 have their independent route. E-048's log check is confirmed by the log-only range.
Statuses unchanged (CALCULATED / MEASURED) until the verifier pass.

### Limitations
Part 3 reuses spec inputs (memory, weights, bytes per token), so only part 2 is spec-free.

### Next Experiment
User review of B1 (stop condition). Then B3 and B2 as planned, and one verifier pass over B1–B3.

---

## B1-TEST-001: B1 tests, and a stale-bytecode dead end in the mutation check

### Date
2026-12-14

### Research Question
Do the B1 tests (`partB/tests/test_b1.py`, 12 tests) catch wrong calculations?

### Hypothesis
Each of four deliberate mutants makes at least one test fail.

### Methodology
The four mutants:
1. drop the factor 2 for K and V;
2. make GiB the default unit;
3. leave gen_len out of the utilisation demand;
4. widen the rounding half-width in the log-only route.

Each mutant is applied with `sed`, the tests are run, and the file is restored from a copy.

### Variables
One change per mutant.

### Execution Command
`PYTHONDONTWRITEBYTECODE=1 submission/.venv/bin/python -m pytest -q -p no:cacheprovider submission/partB/tests`
(per mutant; the loop is shown in the session record)

### Observed Results
- First attempt, with bytecode caching on: every mutant failed, but the full suite then failed 3 B1
  tests on the restored code. The engine budget came out as 23,708,219,473.92 B, the GiB value.
- Cause: Python reused a stale `__pycache__` file from the "GiB as default" mutant. That mutant
  (`2**30 `) is the same length as the original (`10**9 `), the restore happened within the same second,
  and Python checks a cached file only by source size and modification time, so it did not notice.
- Fix: delete `partB/**/__pycache__`, re-run with `PYTHONDONTWRITEBYTECODE=1`.
- Clean mutation results: drop K/V factor → 4 failed; GiB default → 3 failed; demand without gen → 3
  failed; rounding half-width → 1 failed. Baseline and after-restore runs: 12/12 passed. Full suite: 138 passed.

### Analysis
The first attempt's failure counts for mutants 3 and 4 were partly distorted by the stale cache. All
four mutants are still caught on the clean run. The stored results (B1-CALC-001, B1-EXP-001, B1-CALC-002)
were produced before any mutation, and the tests that compare them against the code pass.

Earlier mutation checks are not affected: the E-026 mutants changed the file's length, and the A4
mutants edited `memo.md`, which is not Python.

### Conclusion
B1 tests are discriminating. From now on, mutation checks run with `PYTHONDONTWRITEBYTECODE=1`.

### Limitations
The mutants are hand-picked, not exhaustive.

### Next Experiment
User review of B1.

---

## B3-CALC-001: what `reported_tok_s` counts; goodput from the run duration (route A)

### Date
2026-12-14

### Research Question
REPORT_v0 §2 concludes that (1) longer prompts give better throughput and (2) batch 48 will deliver ~3200
tok/s. Which column was misread? What is the batch-24 long-prompt goodput? What should the report have said?

### Hypothesis
Pre-registered in B-RECON-001: `reported_tok_s` = (P+G)·N/wall in 13/13 runs (it counts prompt tokens);
goodput for batch-24 long = 200.9 tok/s by both routes.

### Methodology
- Assumption: goodput = generated tokens per second of wall clock = N·G/wall (ASSUMED definition). Under
  the spec's protocol every request generates exactly gen_len tokens, so all generated tokens are useful
  and no latency SLO filter is applied. (Some serving papers define goodput as requests meeting a latency
  SLO; the log has no SLO, so that definition cannot be applied here.)
- Formula identification: five candidate meanings of the counter were evaluated on all 13 runs:
  - (P+G)·N/wall
  - G·N/wall
  - P·N/wall
  - (P+G)·N/e2e_p95
  - N/ITL

  A run counts as fitting when |reported − formula| ≤ 0.05 + formula × 0.005/wall, the error that the
  log's rounding alone allows (reported to 0.1, wall to 0.01 s).
- Per run, `goodput.py` also writes the prompt share P/(P+G) and N/ITL (planned as a decode-rate bound).

### Variables
Inputs: the logged columns only. Nothing from the model spec is used.

### Execution Command
```
submission/.venv/bin/python submission/tools/run_logged.py --exp-id B3-CALC-001 --out-root submission/partB/results \
  --input bench/bench_log.csv -- submission/.venv/bin/python submission/partB/scripts/goodput.py \
  --csv bench/bench_log.csv --out submission/partB/results/B3-CALC-001/goodput/goodput.json
```

### Observed Results
- Counter formula: (P+G)·N/wall fits 13/13 runs (max |residual| 0.19 tok/s). G·N/wall, P·N/wall,
  (P+G)·N/e2e_p95 and N/ITL each fit 0/13.
- Hand check, data row 11 (bs24, P 3584, G 512, wall 61.16 s): (3584 + 512) × 24 = 98,304 tokens;
  98,304 / 61.16 = 1607.3 tok/s against the logged 1607.4 (residual 0.1, within rounding).
- Goodput (route A), batch-24 long: 24 × 512 = 12,288 generated tokens; 12,288 / 61.16 = **200.916 tok/s**.
  The counter is 1607.4 / 200.9 = 8.0× goodput: for these runs 3584/4096 = 87.5% of what it counts is
  prompt (66.7% for the short runs).
- Short vs long at the batch sizes the sweeps share (goodput; counter in brackets):

  | bs | short (P 512, G 256) | long (P 3584, G 512) | long/short goodput |
  |---|---|---|---|
  | 4 | 87.0 (261.0) | 70.7 (565.4) | 0.81 |
  | 8 | 165.2 (495.4) | 112.8 (902.6) | 0.68 |
  | 16 | 294.5 (883.2) | 163.9 (1311.4) | 0.56 |
  | 32 | 496.5 (1489.6) | 173.0 (1384.0) | 0.35 |

- Batch 48 long: counter 1298.5, goodput 151.41 s → 48 × 512 / 151.41 = **162.3 tok/s**.
- Surprise, not forced: N/ITL was planned as an upper bound on goodput, but at bs1 short it is 23.0 tok/s,
  below goodput's 23.4. The latency columns overshoot that run: TTFT + 255 × ITL = 0.0711 + 255 × 0.04348
  = 11.16 s, against a wall time of 10.94 s. N/ITL is dropped as evidence (E-052, same family as E-011).

### Analysis
- The misread column is `reported_tok_s`. It is a token-processing rate that counts each request's prompt
  tokens as throughput. Prompt tokens are real work (prefill), but they are not output, so a longer prompt
  inflates the counter.
- Conclusion (1) reverses: at every shared batch size the long-prompt workload delivers less generated
  output per second. The counter shows the long workload higher at bs 4, 8 and 16 only because 87.5% of it
  is prompt. Caveat: the sweeps differ in both P and G, so this compares the two workloads, not prompt
  length in isolation.
- Conclusion (2) has two errors. It takes the best counter value (1607 at bs24) as capacity and scales it
  linearly (×48/24). The counter already fell past bs24 (1384, 1298.5), and goodput fell with it
  (200.9 → 173.0 → 162.3). The cause of that fall is B2 (B1 has shown capacity for about 25 full sequences).

What REPORT_v0 §2 should have said:
- `reported_tok_s` counts prompt and generated tokens; useful output is generated tokens per second.
- On that measure, the long-prompt workload is slower at every batch size tested (bs16: 163.9 vs
  294.5 tok/s), so packing more context per request lowers output throughput.
- The best long-prompt goodput observed is 200.9 tok/s at batch 24. Batch 48 gave 162.3 tok/s, not 3200,
  because past about 25 concurrent 4k sequences the KV cache is full and sequences are preempted.
- Plan capacity on goodput for the expected prompt/generation mix, not on the raw counter.

### Conclusion
E-049 MEASURED; E-050, E-051 CALCULATED; E-052 MEASURED. The verifier pass is pending (B1–B3 together).

### Limitations
The goodput definition is ASSUMED. The short/long comparison confounds P and G. All values derive from
the log's rounded columns.

### Next Experiment
B3-CALC-002: route B, from the counter without the wall clock.

---

## B3-CALC-002: goodput from `reported_tok_s` alone (route B)

### Date
2026-12-14

### Research Question
Does a second data path, one that never reads `wall_clock_s`, give the same goodput?

### Hypothesis
If the counter is (P+G)·N/wall, its generated share G/(P+G) equals N·G/wall: 1607.4 × 512/4096 = 200.9.

### Methodology
`partB/calculations/goodput_check.py` imports nothing from `goodput.py`. It reads only the columns
batch_size, prompt_len, gen_len and reported_tok_s, and uses exact `Decimal` arithmetic. A test replaces
every other column (including wall_clock_s) with 999 and checks that the output is unchanged.

### Variables
Columns read: 4 of 11.

### Execution Command
```
submission/.venv/bin/python submission/tools/run_logged.py --exp-id B3-CALC-002 --out-root submission/partB/results \
  --input bench/bench_log.csv -- submission/.venv/bin/python submission/partB/calculations/goodput_check.py \
  --csv bench/bench_log.csv --out submission/partB/results/B3-CALC-002/goodput_check/goodput_check.json
```

### Observed Results
- Batch-24 long: 1607.4 × 512 / 4096 = **200.925 tok/s** (exact), against route A's 200.916. The difference
  of 0.009 tok/s (0.005%) is within the rounding tolerance of 0.05 × 0.125 + 200.9 × 0.005/61.16 = 0.023.
- All 13 runs: the two routes agree within their combined rounding tolerance. Batch 48: 162.312 (route B)
  against 162.3 (route A).

### Analysis
Route A uses wall_clock_s, route B uses reported_tok_s, and they share no code. Agreement on every run
also re-confirms E-049's formula: route B is only valid if the counter is (P+G)·N/wall.

### Conclusion
E-050 has its independent route. Status CALCULATED until the verifier pass.

### Limitations
Route B depends on E-049's formula; it is independent of the wall-clock column, not of that identification.

### Next Experiment
B3-TEST-001.

---

## B3-TEST-001: B3 tests and mutation check

### Date
2026-12-14

### Research Question
Do the B3 tests reject wrong formulas and catch wrong code?

### Hypothesis
Each of four mutants fails at least one test.

### Methodology
`partB/tests/test_b3.py` (20 tests):
- the counter formula, plus 4 wrong counter formulas that must fit 0 runs;
- goodput by both routes, and agreement on all 13 runs;
- route B's blindness to wall_clock_s (scrambled-column test);
- 5 deliberately wrong goodput variants that must be rejected: the counter itself (1607.4), prompt tokens
  (1406.5), p95 latency instead of wall (177.5), N/ITL (249.8), per-request rather than aggregate (8.4);
- the N/ITL bound failing at bs1, the boundaries, the corrected comparisons, and the stored results.

Mutants were run with `PYTHONDONTWRITEBYTECODE=1` (lesson from B1-TEST-001).

### Variables
Four mutants:
1. goodput counts prompt tokens;
2. route B uses G/P;
3. zero rounding tolerance;
4. route B also reads wall_clock_s.

### Execution Command
`PYTHONDONTWRITEBYTECODE=1 submission/.venv/bin/python -m pytest -q -p no:cacheprovider submission/partB/tests`

### Observed Results
Baseline: 32/32 Part B tests pass. Mutants: 5, 2, 1 and 1 failures. Every mutant was caught, the files
were restored, and no `__pycache__` was left behind.

### Analysis
The tests pin both the right formula and the specific wrong readings an examiner might propose.

### Conclusion
B3 complete pending user review and the B1–B3 verifier pass.

### Limitations
The mutants are hand-picked.

### Next Experiment
User review of B3 (stop condition). B2 and B4 are not started.

---

## B2-EXP-001: the long-prompt throughput anomaly, tested against the B1 capacity (route 1)

### Date
2026-12-14

### Research Question
Why does throughput fall after 24 concurrent long-prompt requests? Do KV-cache exhaustion and preemption
explain it?

### Hypothesis
Pre-registered (B-RECON-001):
- Demand N·4096 tokens exceeds the ~105,329-token pool above N ≈ 25.
- The scheduler holds at most 25 full sequences; the rest are preempted and finish later, so the run
  completes in waves.
- Prediction made before this run: the cap does not help at N = 32 (97.5 s modelled vs 94.71 s measured).

### Methodology
Input rows: `bench/bench_log.csv` file lines 9–14 (the P = 3584 runs: N = 4, 8, 16, 24, 32, 48); focus
N = 16, 24, 32, 48.

The log has no running-request or waiting-request columns, so everything about the scheduler is
inferred. `partB/scripts/b2_anomaly.py` separates three kinds of quantity:
- **Measured:** wall time, generated tokens, goodput, utilisation, preemptions, TTFT p50, ITL p50.
- **Calculated from the log:**
  - marginal wall time per added request;
  - a single-wave minimum per request, TTFT + 511·ITL (medians);
  - a least-squares ITL(N) fit on the four unpreempted runs, and the batch size the observed ITL implies;
  - a memory-bandwidth reading of that fit;
  - a two-wave model (each wave's time interpolated from the unpreempted runs; one flagged step of
    extrapolation allowed, for N = 25);
  - predictions for a cap of 24 or 25 and for an fp8 KV cache.
- **Theory:** the B1 capacity (105,329 tokens, 6,583 blocks of 16).

### Variables
Cap 24 vs 25; KV precision fp16 vs fp8 (counterfactual).

### Execution Command
```
submission/.venv/bin/python submission/tools/run_logged.py --exp-id B2-EXP-001 --out-root submission/partB/results \
  --input bench/bench_log.csv --input submission/partB/results/B1-CALC-001/capacity/capacity.json -- \
  submission/.venv/bin/python submission/partB/scripts/b2_anomaly.py --csv bench/bench_log.csv \
  --capacity submission/partB/results/B1-CALC-001/capacity/capacity.json --out submission/partB/results/B2-EXP-001/b2/b2.json
```

### Observed Results
Measured:

| N | wall s | generated tokens | goodput tok/s | util | preempted | TTFT p50 ms | ITL p50 ms |
|---|---|---|---|---|---|---|---|
| 16 | 49.97 | 8,192 | 163.9 | 0.62 | 0 | 498.3 | 77.20 |
| 24 | 61.16 | 12,288 | 200.9 | 0.93 | 0 | 500.5 | 96.07 |
| 32 | 94.71 | 16,384 | 173.0 | 0.97 | 7 | 636.9 | 101.79 |
| 48 | 151.41 | 24,576 | 162.3 | 0.97 | 23 | 955.4 | 100.00 |

Calculated:
- Wall time per added request: 1.83 s (4→8), 1.71 s (8→16), 1.40 s (16→24), then **4.19 s (24→32)** and
  **3.54 s (32→48)**.
- Wall time divided by the single-wave minimum: 1.08, 1.12, 1.25, 1.23 for N = 4–24, then **1.80 (N = 32)**
  and **2.91 (N = 48)**.
- ITL fit on N = 4, 8, 16, 24: 43.34 + 2.183·N ms. If all sequences decoded together it predicts 113.2 ms
  (N = 32) and 148.1 ms (N = 48); observed 101.79 and 100.00. The observed values imply about **26.8 and
  26.0 running**.
- Bandwidth reading: reading the weights once per step at 300 GB/s takes 28.0 ms (fit intercept 43.3, so
  65% efficiency). Reading one sequence's KV at an average context of 3840 tokens takes 1.468 ms (fit slope
  2.183, 67%). Decode behaves as memory-bound at about two-thirds of peak bandwidth.
- Two-wave model at capacity 25:
  - N = 32: waves [25, 7] → 97.03 s vs 94.71 s observed (the model is 2.3 s too slow).
  - N = 48: waves [25, 23] → 122.32 s vs 151.41 s observed: **29.09 s (19.2%) unexplained**.
- Blocks: 25 full sequences use 6,400 of 6,583 blocks (0.9722); 183 blocks stay free, fewer than one
  3584-token prompt needs (224). Right after preempting one sequence, utilisation would be 0.961–0.966.
- Cap 24:
  - N = 48: waves [24, 24] → 2 × 61.16 = **122.32 s → 200.9 tok/s, +23.8%** over the observed 162.3.
  - N = 32: waves [24, 8] → 61.16 + 36.30 = 97.46 s → 168.1 tok/s, **−2.8% (no help)**.
  - Cap 25 gives the same at N = 48 and −2.4% at N = 32, using the flagged extrapolation.
- fp8 KV (low confidence): capacity 210,658 tokens, so 51 full sequences. ITL(48) = 43.34 + (2.183/2) × 48
  = 95.7 ms. Non-decode time 0.503 s per request, taken from the N = 24 run. Prediction for N = 48:
  73.1 s → 336.4 tok/s (+107%).

### Analysis
Measured facts:
- After N = 24 goodput falls, wall time grows about 3× faster per request, preemption appears, and
  utilisation stops at 0.97.
- Preemption occurs exactly in the two runs whose demand exceeds the B1 capacity (E-048).

What the calculations support:
1. N − preempted = 25 in both runs, and the ITL implies about 26–27 sequences decoding per step, not 32 or
   48. Both point to a running set capped near the KV capacity.
2. The wall/minimum ratio jumps from about 1.2 to 1.8 and 2.9, so requests did not all run at once. That
   is consistent with waves.
3. The logged 0.97 is the occupancy of 25 full sequences. 1.00 is not seen, because the free remainder
   (183 blocks) cannot take another prompt (224 blocks). Any counter sampled after a preemption has freed
   its blocks reads 0.961–0.966. That 1.00 is never recorded is consistent with the counter being sampled
   after scheduling, but this is inferred: the harness's sampling is not documented.

What is inferred, not shown:
- The log does not record running or waiting counts over time. "Waves" are a model that fits N = 32 within
  2.4% but explains only 122 of N = 48's 151 s. The other 29 s may come from recompute-style preemption
  (preempted sequences redo their prefill, possibly more than once). The log cannot separate that.
- Preemption co-occurs with the decline. Causation rests on the mechanism's consistency with four
  independent signals, not on an intervention: no run with a cap or with fp8 exists.
- Rival explanations:
  - Compute or bandwidth saturation with all sequences running would make ITL keep rising (fit: 113 and
    148 ms). Instead it plateaus, which argues against it.
  - A scheduler cap (max_num_seqs ≈ 25) would queue requests without preempting them, but
    preempted_seqs > 0.
  - Thermal throttling cannot be excluded from the log.

Cap recommendation: predicted +23.8% at N = 48, using only measured runs. At N = 32 it does not help
(−2.8%), because the observed preemptive run already finishes slightly faster than two clean waves. The
cap trades throughput against waiting: in the model, the second wave of 24 requests waits about 61 s
before it starts.

fp8: the prediction rests on extrapolating the ITL line from N ≤ 24 to 48 and on a non-decode time per
request taken from one run. Its quality effect is not measured: fp8 rounding of K and V can change model
outputs, so it needs an evaluation before use. Hardware and engine support (the L4 is an Ada-generation
GPU; engines offer an fp8 KV-cache option) is not verified here. It stays an alternative, not the
recommendation.

E-013 interacts with this: a 0.5 s median TTFT at N = 24 cannot be reconciled with prefilling 24 × 3584
tokens at 121 TFLOPS (≥ 5.97 s). B2 does not rest on absolute TTFT. Prefix caching of identical prompts
could explain the TTFT, but it would also lower the KV occupancy, and the logged utilisation matches
unshared accounting in 11 of 11 runs.

### Conclusion
New ledger rows E-053 to E-056 (statuses set after the verifier, VER-008).

### Limitations
Medians (TTFT, ITL), not per-request traces. Wave times come from interpolated unpreempted runs. One
flagged extrapolation (N = 25). No intervention data.

### Next Experiment
B2-CALC-001: the independent route; then VER-008.

---

## B2-CALC-001: independent route for B2

### Date
2026-12-14

### Research Question
Does a separate implementation reproduce the B2 numbers?

### Hypothesis
Same values, to floating-point precision.

### Methodology
`partB/calculations/b2_check.py` imports neither `b2_anomaly.py` nor `capacity.py`. It uses:
- exact Fractions for the wall-time arithmetic and the waves;
- `numpy.polyfit` for the ITL fit (route 1 has a hand-written least squares);
- its own CSV reading (raw strings);
- the capacity from B1's independent route (B1-CALC-002), not route 1's file.

### Variables
None.

### Execution Command
```
submission/.venv/bin/python submission/tools/run_logged.py --exp-id B2-CALC-001 --out-root submission/partB/results \
  --input bench/bench_log.csv --input submission/partB/results/B1-CALC-002/independent/independent.json -- \
  submission/.venv/bin/python submission/partB/calculations/b2_check.py --csv bench/bench_log.csv \
  --independent submission/partB/results/B1-CALC-002/independent/independent.json --out submission/partB/results/B2-CALC-001/check/b2_check.json
```

### Observed Results
- Goodput, marginal wall times (1.39875 / 4.19375 / 3.54375 s) and wall/minimum ratios (1.80 / 2.91) are
  identical to route 1.
- ITL fit: intercept 43.3408, slope 2.18263; implied running 26.78 / 25.96. Identical.
- Cap 24: N = 48 122.32 s, 200.916 tok/s, +23.78%; N = 32 97.46 s, −2.82%. Two waves at 25: N = 48
  unexplained 29.09 s. Utilisation of 25 full sequences 0.97220, 183 free blocks.
- Difference from route 1: 0 on every compared value (pinned by `test_B2_stored_results_and_routes_agree`).

### Analysis
The two implementations share only the CSV file and the inputs B1 established.

### Conclusion
B2's numbers are independently reproduced. The mechanism itself is an inference; it goes to the verifier.

### Limitations
Both routes use the same wave model, so their agreement checks the arithmetic, not the model.

### Next Experiment
VER-008.

---

## VER-008: blind verification of B1–B3 and the B2 mechanism; corrections accepted

### Date
2026-12-14

### Research Question
Do the Part B claims (E-046 to E-051 and the B2 claims) survive an adversarial check by a verifier that
sees only the claim statements and artifacts, and rebuilds every number with its own code?

### Hypothesis
B1 and B3 arithmetic survives. The B2 mechanism is the claim most likely to break (stated in PLAN.md).

### Methodology
Blind research-verifier pass: claim statements and artifact paths only; ledger, NOTEBOOK, PLAN and AI_USAGE
withheld. Its report is saved verbatim in `reports/verification/VER-008_partB.md`. Then a lead
re-derivation of every new number it introduced, using a separate inline script that reads only
`bench/bench_log.csv`, and tests pinning each one (`partB/tests/test_b2_ver008.py`, 17 tests). No B1 or B3
script or method was changed.

### Variables
None changed. The checks vary the unit convention, the wave-time model and the non-decode time per request.

### Execution Command
```
# The lead's first re-derivation was an unsaved inline script. Every number below is now recomputed by
# test_b2_ver008.py, which is the reproducible form; the two FLOP figures come from the line below it.
submission/.venv/bin/python -c "print(2*4.2e9*48/121e12*1e3, 23*3584*2*4.2e9/121e12)"
PYTHONDONTWRITEBYTECODE=1 submission/.venv/bin/python -m pytest -q -p no:cacheprovider submission/partB/tests/test_b2_ver008.py
```

### Observed Results
Verdicts: B1-1, B1-2, B3-1, B3-3, B2-1, B2-3 CONFIRMED. B1-3, B3-2, B2-2, B2-4, B2-5
CONFIRMED-WITH-CORRECTION.

Lead re-derivation (all agree with the verifier):
- Capacities from 98,304 to 131,071 tokens all score 13/13 on "who preempts"; GiB 118,497 and 113,096 are
  inside. What discriminates: utilisation rounding (decimal 11/11, GiB 3/11) and N − preempted = 25
  (GiB predicts 27–28).
- 29 prompts fit at once (6,583 // 224), occupancy 0.9868. 25 full sequences = 0.9722.
- Two-wave model at 25: N=48 goodput 200.9 tok/s, the same as N=24. N=32: 168.9 tok/s.
- Preemption cost per preempted sequence: −0.33 s (N=32) vs +1.26 s (N=48).
- e2e_ms_p95 residuals from the linear fits: long 0.0 on all 4 rows; short −0.1 to 0.2 ms. e2e_p95 >
  wall_clock_s in 12/13 rows.
- Non-decode s/request: {4: 0.688, 8: 0.561, 16: 0.658, 24: 0.503}.
- Straight-line wave fit 23.15 + 1.612N; cap-24 N=48 = 123.66 s, +22.4% (baseline claim +23.8%,
  difference −1.4 percentage points).
- fp8 with 0.688 s/request: 81.9 s, 300.0 tok/s (baseline claim 336.4 tok/s; difference −36.4, −10.8%).
  My first inline run printed 299.9 because it rounded 0.688 first; the test caught the difference.
- Cap 16 at N=48: 163.9 tok/s.
- Decode-step compute at N=48: 3.33 ms at 121 TFLOPS, against 100 ms ITL. Re-prefill of 23 prompts: 5.72 s
  at peak.

Not re-derived, so not used as fact: the verifier's overhead-ratio model (+30.6%; fp8 about 424 tok/s), its
6.4 s prefill floor, and a remembered L4 MiB figure it said not to cite.

### Analysis
The B2 statement I wrote in B2-EXP-001 overclaimed. The capacity limit explains why concurrency sticks at
about 25–27 and explains N=32 within 2.4%. It does not explain N=48: the same model predicts no drop, and the
whole N=48 decline is the 29.1 s residual, which re-prefill (about 6 s at peak) covers only in part. So the
cap-24 gain is conditional on that residual being preemption overhead, and it could be 0%.

### Conclusion
- VERIFIED: E-046, E-047, E-049, E-051, E-053, E-055 (as arithmetic).
- VERIFIED with corrected wording: E-048, E-050.
- E-054 CALCULATED (inferred, not causal). E-056 UNRESOLVED. E-057, E-058 CALCULATED predictions,
  conditional. E-059 MEASURED (new).
- The B2-EXP-001 entry said "E-053 to E-056"; the final IDs are E-053 to E-059 as listed here.

### Limitations
One run per configuration. No running or waiting gauge, no timestamps, engine unnamed. The verifier and lead
used the same CSV, so a wrong CSV would fool both.

### Next Experiment
B4 (awaiting approval): the serving counter that would separate the candidates for the N=48 residual, now
including the preemption/recompute count over time, not only the running-requests gauge.

---

## B4-PLAN-001: which serving metric would confirm the B2 mechanism (predictions written before any run)

### Date
2026-12-14

### Research Question
Assignment B4, verbatim: "One paragraph: which single counter or metric from the serving stack would you
pull to confirm your B2 mechanism, and what value do you expect it to show?"

### Hypothesis
The B2 mechanism (E-054, inferred) says concurrency is held at about 25 resident sequences once N × 4096 >
~105,329 tokens, so runs finish in waves. The CSV shows this only indirectly (N − preempted_seqs = 25; the
ITL plateau; util 0.97). A time series of the running-requests gauge would show it directly.

Predictions, before writing the scripts:
- Running gauge during decode: 16 at N=16, 24 at N=24; at N=32 a plateau at 25 (range 25–27) then 7; at
  N=48 a plateau at 25 (25–27) then 23. Waiting = N − 25 during the plateau, then 0.
- Plateau durations from the two-wave model (E-055): N=32 about 62.6 s + 34.5 s; N=48 about 62.6 s + 59.8 s
  = 122.3 s, against 151.4 s observed.
- Preemption counter increase per run: 0, 0, at least 7, at least 23.
- Route 1 (built on B1/B2 route 1) and route 2 (built on B1/B2 route 2) will agree exactly.

### Methodology
Metric names checked against vLLM source (record: `partB/sources/vllm_metrics_2026-12-14.md`). Engine
ASSUMED vLLM. Expected values from two separate chains of code; a blind verifier pass; tests.

### Variables
None; this is a prediction from accepted B1/B2 results.

### Execution Command
See B4-CALC-001 and B4-CALC-002.

### Observed Results
Pending (the runs follow).

### Analysis
Choice of primary metric. The preemption counter's "at least 7 / 23" part restates what the CSV's
`preempted_seqs` already shows, so it adds little to confirming the cap. Its excess over `preempted_seqs`
would detect repeated preemption, one candidate for the 29.1 s gap. The running gauge tests the inferred
part of the mechanism (how many sequences actually run at once, and for how long), which the CSV does not
contain. Planned primary: `vllm:num_requests_running`, read as a time series; the preemption counter as the
companion for the gap.

### Conclusion
Planned; ledger rows after the runs and the verifier.

### Limitations
Engine and version unnamed. The gauge is sampled when Prometheus scrapes it, so short peaks can be missed.

### Next Experiment
B4-CALC-001 (route 1), B4-CALC-002 (route 2).

---

## B4-CALC-001 and B4-CALC-002: expected values of the confirming metric, two routes

### Date
2026-12-14

### Research Question
If the B2 mechanism holds, what would the running-requests gauge, the waiting gauge and the preemption
counter show during the P=3584 runs at N = 16, 24, 32 and 48?

### Hypothesis
As pre-registered in B4-PLAN-001.

### Methodology
- Metric names: vLLM source and docs read on 2026-12-14 (`partB/sources/vllm_metrics_2026-12-14.md`). Same
  gauge name `vllm:num_requests_running` in V0 (v0.6.6) and V1 (main). Preemption counter: `vllm:num_preemptions`
  in V1 code and docs, `vllm:num_preemptions_total` in v0.6.6 code; a prometheus Counter is scraped with the
  `_total` suffix in both. Engine ASSUMED vLLM; the spec does not name it.
- Route 1 (`partB/scripts/b4_metric.py`): concurrency = B1 route-1 token capacity // 4096; waves and phase
  durations from B2 route-1 functions (`waves`, `interp_wall`); plateau range upper end from the ITL-implied
  running count, rounded up.
- Route 2 (`partB/calculations/b4_check.py`, no shared code): concurrency from blocks (B1 route-2 exact tokens
  // 16 = 6,583 blocks, // 256 blocks per sequence = 25); waves from a FIFO queue simulation; durations with
  exact Fractions and its own interpolation.
- The output separates what the CSV contains (`observed_in_csv`) from predicted metric values.

### Variables
None changed; inputs are the accepted B1 and B2 results and the CSV.

### Execution Command
```
submission/.venv/bin/python submission/tools/run_logged.py --exp-id B4-CALC-001 --out-root submission/partB/results \
  --input bench/bench_log.csv --input submission/partB/results/B1-CALC-001/capacity/capacity.json -- \
  submission/.venv/bin/python submission/partB/scripts/b4_metric.py --csv bench/bench_log.csv \
  --capacity submission/partB/results/B1-CALC-001/capacity/capacity.json --out submission/partB/results/B4-CALC-001/b4/b4.json
submission/.venv/bin/python submission/tools/run_logged.py --exp-id B4-CALC-002 --out-root submission/partB/results \
  --input bench/bench_log.csv --input submission/partB/results/B1-CALC-002/independent/independent.json -- \
  submission/.venv/bin/python submission/partB/calculations/b4_check.py --csv bench/bench_log.csv \
  --independent submission/partB/results/B1-CALC-002/independent/independent.json --out submission/partB/results/B4-CALC-002/check/b4_check.json
```

### Observed Results
Both routes give identical values (CALCULATED predictions, not measurements):

| N | running (decode plateau) | range | waiting | phases (running × s) | predicted end | CSV wall | gap | counter increase ≥ | CSV preempted_seqs |
|---|---|---|---|---|---|---|---|---|---|
| 16 | 16 | 16 | 0 | 16 × 49.97 | 49.97 | 49.97 | 0.00 | 0 | 0 |
| 24 | 24 | 24 | 0 | 24 × 61.16 | 61.16 | 61.16 | 0.00 | 0 | 0 |
| 32 | 25 | 25–27 | 7 | 25 × 62.56 + 7 × 34.47 | 97.03 | 94.71 | −2.32 | 7 | 7 |
| 48 | 25 | 25–26 | 23 | 25 × 62.56 + 23 × 59.76 | 122.32 | 151.41 | 29.09 | 23 | 23 |

Against the pre-registered predictions: all match except the plateau range at N=48, which is 25–26, not
25–27 (ITL-implied 25.96 rounds up to 26). Difference: upper end −1 sequence.

Tests: `partB/tests/test_b4.py`, 14 tests. Mutation check (in place, restored, bytecode off): plateau without
the cap → 4 failures; lower bound off by one → 4 failures; waiting count wrong → 1 failure; `math.ceil` →
`round` → 0 failures, because both give 27 and 26 on this data (equivalent on these inputs, not a test gap
for any quoted number).

### Analysis
At N=16 and 24 the gauge should simply equal N. The test of the mechanism is at N=32 and 48: about 25 running,
not 32 or 48, for about 62.6 s, with the rest waiting, then a second phase of 7 or 23. The counter's lower
bound equals `preempted_seqs`, so that part adds nothing new; an increase above 23 at N=48 would be new
evidence (repeated preemption).

### Conclusion
Expected values computed by two routes that agree. Ledger rows follow the verifier (VER-009).

### Limitations
Predictions inherit every B1/B2 assumption (decimal GB, 16-token blocks, waves of identical requests). The
values describe the decode plateau; the gauge's early peak is not predicted. Gauge values are only as fine
as the Prometheus scrape interval.

### Next Experiment
VER-009 (blind verifier on the metric choice and values).

---

## VER-009: blind verification of B4; the flat-25 prediction corrected (revises B4-CALC-001/002)

### Date
2026-12-14

### Research Question
Do the B4 metric names, the metric choice, the expected values and the gap reasoning survive a blind,
adversarial check?

### Hypothesis
The names and the choice survive. The expected values are the weakest part.

### Methodology
Blind research-verifier pass (claims B4-1 to B4-4 and artifact paths only). Report saved verbatim with a lead
re-derivation in `reports/verification/VER-009_B4.md`. Corrections applied to the B4 scripts (not to B1–B3),
both routes re-run under new IDs, the first runs kept and marked superseded.

### Variables
Changed in the B4 scripts only: the predicted gauge shape (flat 25 → early peak of 26–29 stepping down to
25). Durations, gap and counter bounds unchanged.

### Execution Command
```
# lead re-derivation (inline): staircase by tokens and by blocks
PYTHONDONTWRITEBYTECODE=1 submission/.venv/bin/python -c "
from fractions import Fraction as F; import math
tok=F(11796875,112); print(25*4096, float(tok), int(tok//3584), 6583//224)
print([int(tok//(3584+t)) for t in (0,48,49,177,178,317,318,467,468,512)])
print([6583//math.ceil((3584+t)/16) for t in (48,49,176,177,304,305,464,465)])"
# corrected runs: the same commands as B4-CALC-001/002 with --exp-id B4-CALC-001-r2 / B4-CALC-002-r2 and
# --out submission/partB/results/B4-CALC-00{1,2}-r2/...
PYTHONDONTWRITEBYTECODE=1 submission/.venv/bin/python -m pytest -q -p no:cacheprovider submission/partB/tests/test_b4.py
```

### Observed Results
Verdicts: B4-1 (names) CONFIRMED; B4-2 (choice) CONFIRMED-WITH-CORRECTION; B4-3 (values)
CONFIRMED-WITH-CORRECTION; B4-4 (gap) CONFIRMED.

The decisive correction: 25 × 4096 = 102,400 ≤ 105,329.24, so 25 full sequences never exhaust the pool.
Preemption, which the CSV records, therefore needs at least 26 running. My predicted flat 25 contradicted the
CSV.

Lead re-derivation:
- 29 full prompts fit (tokens 105,329 // 3,584 = 29; blocks 6,583 // 224 = 29).
- Staircase by tokens: 29 (steps 0–48), 28 (49–177), 27 (178–317), 26 (318–467), 25 (468–512). By blocks:
  29 (0–48), 28 (49–176), 27 (177–304), 26 (305–464), 25 (465–512).
- Median decode step: 27 running. ITL-implied running: 26.78 (N=32), 25.96 (N=48). Baseline prediction
  (superseded): 25; difference +2 at the median step.
- Corrected expected values (both routes identical): peak 26–29 at N=32 and 48; 25 just before wave 1 ends;
  7 / 23 after; waiting during wave 1 3–7 and 19–23. Durations 62.56 + 34.47 and 62.56 + 59.76 s; gaps −2.32
  and 29.09 s; counter ≥ 7 and ≥ 23 if `preempted_seqs` is engine preemption.
- Tests: 18 pass. Mutation check: peak lower bound 25 instead of 26 → 3 failures; staircase off by one token
  → 1; counter bound off by one → 4; median step 300 instead of 256 → 0 (step 300 is also level 27, so the
  mutant is equivalent on this data).

My dead end this round: the first r2 attempt ran both commands through a zsh loop with an unquoted variable.
zsh does not split it into words, so `run_logged.py` rejected the arguments before anything ran (no folders
were created). This is the same mistake as A2-EXP-002a. Re-run with the commands written out.

Side finding (E-064): the CSV's 23 distinct preempted at N=48 need, if at most 29 are resident at once, at
least 19 admissions into space freed by preemption during wave 1 (3 at N=32). The verifier's toy FCFS
simulation preempts only about 4 distinct sequences and reaches util 1.00 (not re-derived by me).

### Analysis
The metric choice holds, but my expected values were wrong in shape. The gauge's readout that confirms the
mechanism is that, while requests wait, it stays far below N (26–29, then 25), and the run then has a second,
smaller phase. The counter becomes more useful than I credited: besides detecting repeated preemption, a run
total well below 23 would show that the CSV's `preempted_seqs` is not the engine's count (E-064).

### Conclusion
E-060 VERIFIED. E-061 CALCULATED (recommendation). E-062 CALCULATED predictions (corrected). E-063 HYPOTHESIS.
E-064 UNRESOLVED. B1–B3 rows unchanged.

### Limitations
Not re-derived by me: the V1 `len(self.running)` lines, the prometheus_client `_total` lines, the Prometheus
1m default, and the verifier's toy simulation; each is cited with attribution only. The upper peak bound 29
counts fully prefilled requests; with chunked prefill a brief reading above 29 is possible.

### Next Experiment
None in Part B until approval. Final integration (`partB/answers.md`) waits for the user.

---

## B-ANS-001: Part B deliverable `partB/answers.md`, quality review and revisions

### Date
2026-12-14

### Research Question
Does `answers.md` answer every Part B sub-question with only supported numbers and correctly labelled claims?

### Hypothesis
Every number traces to a stored result. The risk is in wording: status labels, caveats and the length of B4.

### Methodology
- Drafted `answers.md` from the ledger, the stored results and VER-008/009.
- Confirmed `--max-num-seqs` in vLLM source before naming it (source record addendum 2).
- Wrote `partB/tests/test_answers.py`, which recomputes key numbers from stored results and checks each
  status label against the ledger.
- Quality-reviewer pass (blind to my reasoning): re-ran all 9 current result commands and recomputed every
  number from `bench/`.

### Variables
Text of `answers.md` only. No B1–B4 script, result or method changed.

### Execution Command
```
PYTHONDONTWRITEBYTECODE=1 submission/.venv/bin/python -m pytest -q -p no:cacheprovider submission/partB/tests/test_answers.py
```

### Observed Results
The reviewer reproduced all 9 result files byte-identically. Every number matched except one; Part B tests
passed (109 at review time).

Blocking findings, all re-derived by me and fixed:
1. B1 labelled N − `preempted_seqs` = 25 as "sequences resident when preempting", contradicting B4's "at
   least 26 at a preemption". It counts sequences never preempted. Relabelled, with a cross-reference.
2. "164 vs 295 tok/s" in the corrected REPORT wording. 16 × 256 / 13.91 = 294.46, so 294. "295" came from
   rounding the already-rounded 294.5. Fixed and added to the test.
3. "+31%" and "424 tok/s" came from VER-008's scratch model, which is not in the repo and which I never
   re-derived. Removed. A test now forbids them.

Should-fix items applied:
- B4 cut to one paragraph of 186 words (was 339 plus a table and a second paragraph); the supporting
  calculation is now a separate, labelled block.
- Status labels limited to the protocol set ("CALCULATED (inferred mechanism …)", "CALCULATED (conditional
  prediction)").
- "Ruled out" list given its status; the compute argument replaced by the memory-bound one. Bandwidth floor
  28.0 ms + 1.468 ms per sequence; the ITL fit runs at 65–67% of it.
- The bold +23.8% now carries its condition.
- ITL at N = 48 noted as a mixture of the two waves: 48% of intervals come from wave 2 (23 × 511 / 48 × 511).
- `preempted_seqs` reading cross-referenced to E-064 in B1, plus the "about 4 preemptions" reading in B4.
- 0.972 relabelled as occupancy.
- `_total` suffix attributed to VER-009.
- Chunked-prefill caveat restored on the peak bound of 29.

Nits applied:
- TTFT and ITL spelled out.
- "either GiB reading matches 3/11".
- TTFT example moved to N = 24 (about 3 s median wait).
- v0.6.6 help text attributed.
- "after the admission ramp".
- 19.2% "of observed".
- The 8 log-only runs explained (util ≥ 0.06; bounds set by lines 12, 8 and 9).
- "(mechanism inferred)" in the corrected REPORT text.
- Ledger E-049 "row 11" → "line 12" (wording only).

Tests: `test_answers.py` 30 pass. Mutation check: 6 deliberate edits to answers.md (a wrong number, a wrong
status, a wrong percentage, a wrong bound, 295, a wrong label), and each made a test fail. One of my
mutations first failed to apply, because sed works per line and the label wraps across lines; re-run with a
mutation that applied.

### Analysis
The analysis held; the deliverable's wording did not. The B1/B4 residency contradiction was mine: I relabelled
a ledger fact ("N − preempted = 25") with an interpretation ("resident") that the later B4 finding refuted.
The reviewer's estimate is about 18/20 before the fixes.

### Conclusion
`answers.md` revised. No ledger status changed; E-049 wording only.

### Limitations
The reviewer's grade estimate is an AI judgment, not evidence. B2's recommendation remains conditional by
design.

### Next Experiment
Await the user's approval to commit Part B.

---

## C-RECON-001: Part C reconnaissance and pre-registered predictions

### Date
2026-12-14

### Research Question
Under the stated constraints (one A100-80GB for 2 weeks; one reviewer, Hindi and Kannada only, 10 h/week;
launch review in 3 weeks; no API budget), which of (a) SFT on synthetic casual pairs, (b) a ≤1B rewriter,
(c) prompt engineering only can be shown to work, and what would the evidence for that look like?

### Hypothesis
No winner is chosen here. Predictions, written before any calculation (C-CALC-001) runs:
1. The binding constraint is reviewer hours, not A100 hours. Prediction: the A100 work for any path
   (pair generation + LoRA) fits in under 2 days of the 14, while the 30 reviewer hours allow at most a few
   hundred to about 2,000 pairwise judgments in total (spread over 2 languages).
2. Full fine-tuning of a 4.2 B model with mixed-precision Adam needs about 16 bytes/parameter, about 67 GB
   before activations, so it is tight on 80 GB; LoRA fits with large headroom.
3. A ≤1B fp16 rewriter on the production L4 takes up to 2 GB from the 12.08 GB KV pool (E-047), cutting
   full 4096-token concurrency from 25 to about 21 (about −16%), and adds a full second decode per reply.
4. Prompt-only cost is small relative to a 4096-token context: an English instruction of a few hundred
   tokens is language-independent; in-language few-shot examples cost 1.2–2.0× their English token count
   (E-042, proxy tokenizers).
5. With n = 100 pairwise judgments per language, a 95% interval on a win rate near 65% is about ±9 points;
   so a per-language threshold needs roughly 100 judgments or more to separate from 50%.
6. Paths (a) and (b) depend on the quality that local prompting can reach, because their training pairs must
   be generated locally.

### Methodology
Read the Part C text of the assignment PDF (`pdftotext -layout`). Listed the starter kit for Part C
materials. Read the A4 memo and ledger rows E-026, E-042 to E-047 for reusable inputs. Wrote
`submission/partC/PLAN.md` (requirements, inventory, comparison framework, experiments, metrics, reviewer
allocation, risks, timeline).

### Variables
None yet. All inputs that C-CALC-001 will use are listed in PLAN.md §4 and §7 with their status.

### Execution Command
`pdftotext -layout AI_Intern_Assignment_2026.pdf - | sed -n '/Part C/,/Deliverables/p'` (read-only).

### Observed Results
- No Part C starter files, datasets or models exist in the kit. The scenario text is the only input.
- `submission/partC/` held no files before this entry.
- Reusable verified inputs: E-042 (parity), E-026 (chat-template overhead, proxy), E-046/E-047 (KV and
  capacity on the L4).
- The scenario does not name the main model or the serving GPU. Treating FLM-4B on the L4 as the main model
  is ASSUMED and needs the user's confirmation.

### Analysis
The reviewer's coverage (Hindi and Kannada) leaves Tamil, Telugu, Bengali and Marathi without any human
quality signal in all three paths. That is a property of the constraints, independent of the path chosen.

### Conclusion
Plan written; nothing calculated. No ledger row yet: the predictions above are HYPOTHESIS until C-CALC-001.

### Limitations
The predictions use rounded figures from memory of the papers (16 B/param from ZeRO), not yet checked
against the primary sources (C-SRC-001 needs network approval).

### Next Experiment
C-SRC-001 (source checks, if approved), then C-CALC-001.

---

## C-RES-001: Part C primary-source research (revises C-RECON-001's assumptions)

### Date
2026-12-14

### Research Question
What do primary sources establish about (a) LoRA/SFT, (b) ≤1B rewriters and (c) prompting for casual
register in Hindi, Kannada, Tamil, Telugu, Bengali and Marathi, and about evaluating it with one Hindi +
Kannada reviewer?

### Hypothesis
C-RECON-001's six predictions (above). Additionally: some ≤1B model will have documented Indic
conversational ability (low confidence).

### Methodology
The user approved web research. Three research agents read primary sources in parallel and each wrote one
file: `partC/sources/S1_hardware_training.md` (NVIDIA datasheet, LoRA, QLoRA, ZeRO, Kaplan, PaLM,
Megatron-LM, Korthikanti, FlashAttention, Chen 2016, HF PEFT/TRL/Transformers, vLLM), `S2_small_models.md`
(model cards and config.json of ≤1B candidates; parameter counts recomputed from configs), `S3_literature.md`
(LIMA, AlpaGasus, multilingual tuning, forgetting, Self-Instruct, model collapse, Krishna et al. formality
transfer, CoCoA-MT, Ersoy et al., Hada et al., METAL, Chatbot Arena, WMT 2007, code-mixing, MEGA, Aya). A
fourth fetch recorded vLLM prefix caching (`S4_vllm_prefix_caching.md`). I spot-checked every headline figure
against its quoted passage with grep. No model weights or datasets were downloaded.

### Variables
None (literature).

### Execution Command
Web reads by subagents; spot-checks: `grep -n -E "<figure>" submission/partC/sources/S*.md`.

### Observed Results
- A100 80GB: 2,039 GB/s SXM, 1,935 GB/s PCIe; 312 TFLOPS BF16 dense (S1).
- Full mixed-precision Adam: 16 B/param (ZeRO) vs 18 B/param (HF guide). My C-RECON-001 used 16 only.
- No source gives a LoRA FLOPs factor or a single-GPU LoRA MFU (NOT VERIFIED).
- LIMA's footnote: a 7B model needed ≥ 2,000 examples for stability; "1,000 is enough" is not supported
  for small models.
- No ≤1B model has documented casual generation in kn/ta/te; Llama-3.2-1B is 1.236B, over the limit.
- No openly licensed human-written casual assistant data in the six languages was found.
- Native crowdworkers' formality agreement: Fleiss κ 0.21 (hi), 0.22 (kn) (Krishna et al.).
- Hada et al. covers no Indian language; I had listed it in the research brief as Indic evidence.
- No primary study of prompting chat models for casual register in these languages (NOT FOUND).
- vLLM prefix caching reuses full cached blocks of a shared prefix and skips its prefill; default not stated.

### Analysis
The search strengthened the case that local prompting is the gate for all three paths, and removed one
hypothesis of mine (a credible ≤1B Indic conversational model).

### Conclusion
Hypothesis about a ≤1B candidate: REJECTED (negative search, E-069). Ledger E-069 added.

### Limitations
A negative search can miss sources. Live docs (PEFT, TRL, vLLM) can change. Several dataset licences are
unchecked (S3).

### Next Experiment
C-CALC-001 with source-backed inputs.

---

## C-CALC-001 and C-CALC-002: Part C back-of-envelope model, two routes

### Date
2026-12-14

### Research Question
Under low / medium / high inputs, what do GPU time, memory, reviewer judgments, serving capacity, latency and
prompt overhead look like for options A, B and C?

### Hypothesis
C-RECON-001 predictions 1–5.

### Methodology
`partC/calculations.py` reads `partC/config/c_inputs.json` (every input labelled GIVEN, SOURCE-BACKED,
ASSUMED or UNKNOWN, with a source) and two verified result files: Part B capacity (E-046/E-047) and Part A
parity (E-042, o200k_base and XLM-R as proxies). `partC/check_independent.py` re-derives the headline rows with
separate code: closed-form Wilson sample sizes (score-test inversion, n > z²b(1−b)/(p−b)²), LoRA parameters
from an explicit list of matrix shapes, memory from element counts, and the KV pool re-derived from the
spec rather than read from Part B's result.

Changes made before the logged run, in order:
1. A bug of mine in the prompting block (a dict written then overwritten) fixed before any output was used.
2. The rewriter KV reserve was an arbitrary token count; replaced by concurrent rewrites × (input reply +
   output reply + instruction) after S2 gave real candidates.
3. S1 values replaced the PENDING labels; full-FT high scenario set to 18 B/param (HF guide).
4. I had left out the output logits (seq × batch × 128,000 vocabulary). Added: 4.2 GB at the medium
   setting. This moved full fine-tuning from "tight" to 69–101 GB.
5. SFT pairs re-anchored on S3: 1,000 / 2,000 / 9,200 (was 1,000 / 3,000 / 10,000).

### Variables
All inputs in the config, three scenarios.

### Execution Command
```
submission/.venv/bin/python submission/tools/run_logged.py --exp-id C-CALC-001 --out-root submission/partC/results --input submission/partC/config/c_inputs.json --input submission/partB/results/B1-CALC-001/capacity/capacity.json --input submission/partA/results/A3-EXP-004b/boot/bootstrap.json --input submission/partC/calculations.py --note "Part C back-of-envelope model, three scenarios" -- submission/.venv/bin/python submission/partC/calculations.py --out submission/partC/results/C-CALC-001/calc
submission/.venv/bin/python submission/tools/run_logged.py --exp-id C-CALC-002 --out-root submission/partC/results --input submission/partC/config/c_inputs.json --input submission/partB/results/B1-CALC-001/capacity/capacity.json --input submission/partA/results/A3-EXP-004b/boot/bootstrap.json --input submission/partC/check_independent.py --note "Independent second route for Part C headline numbers" -- submission/.venv/bin/python submission/partC/check_independent.py
```

### Observed Results
(low / medium / high)
- Usable A100 hours 286 / 235 / 168; reviewer unique judgments 2,268 / 1,188 / 432.
- n for win-rate lower bound > 0.5: 25 / 43 / 97. n for meaning-change upper bound < 5%: 115 / 203 / 457.
  Final evaluation per language: 324 / 216 / 108.
- Pair generation 0.01 / 0.20 / 8.9 h; LoRA training 0.04 / 0.26 / 8.4 h.
- LoRA memory 4.4 / 15.3 / 36.4 GB; full FT ≥ 69.4 / 73.7 / 101.4 GB.
- Rewriter: 25 → 23 / 20 / 14 full sequences; first visible text 6.1 / 10.2 / 17.9 s.
- Prompting, Kannada: 100 / 672 / 1,974 extra tokens; at a typical request 105 → 95, 70 → 48, 42 → 23.
- C-CALC-002 equals C-CALC-001 on every shared row in all three scenarios.

Against C-RECON-001: prediction 1 held; 2 held for LoRA but not for "full FT tight" (it can exceed 80 GB);
3 refined (25 → 14–23) and missed the streaming loss; 4 wrong for few-shot prompts (about −30% concurrency
without prefix caching); 5 held but the binding sample size is the meaning guardrail.

### Analysis
GPU time is not the constraint for any path. Reviewer judgments are: the final evaluation can certify one
candidate per language in the medium case and none in the high case. The rewriter's streaming loss holds on
any hardware.

### Conclusion
Ledger E-065 to E-068 added, CALCULATED (independent route done; verifier pending).

### Limitations
Every scenario value marked ASSUMED is a planning input, not a measurement. Parity uses proxy tokenizers.
FLM-4B on the L4 is ASSUMED to be production. Activation constants are GPT-style.

### Next Experiment
C-DEC-001: decision and memo.

---

## C-DEC-001: Part C decision, memo and tests

### Date
2026-12-14

### Research Question
Which approach, or which staging, is best supported by C-RES-001 and C-CALC-001?

### Hypothesis
None was set in advance beyond C-RECON-001's statement that no winner would be chosen by intuition.

### Methodology
Wrote `partC/research_review.md`, `approach_comparison.md`, `decision.md` and `one_page_memo.md` from the
source files and C-CALC-001. Day-1 and kill thresholds computed with the same Wilson function at n = 81, 100,
200, 216. `partC/tests/test_memo.py` pins every memo number to C-CALC-001 or to the Wilson function; two
deliberate edits to the memo (1,188 → 1,198; 35 → 36 of 81) each made a test fail, and the memo was restored
(`cmp` identical).

### Variables
None.

### Execution Command
`PYTHONDONTWRITEBYTECODE=1 submission/.venv/bin/python -m pytest -q -p no:cacheprovider submission/partC/tests`

### Observed Results
Decision: prompting first; LoRA only if earned by day 10; no rewriter; launch casual Hindi and Kannada only
if they pass; the other four stay on current behaviour until a native reviewer exists. Thresholds: go at
≥ 50 of 81 (Wilson lower bound > 0.5); kill prompting at ≤ 35 of 81 (upper bound < 0.55); adapter must win
≥ 60 of 100; final success ≥ 60% of ≥ 200 with ≤ 3 meaning flags. 28 Part C tests pass.

My errors in this entry, caught before use: a hand value in a test (3,884.05 instead of 3,883.81 tok/s); the
few-shot token range written as 289–474 (mixed XLM-R and o200k values; correct o200k range 377–474); the
prompting concurrency range written as starting at 0% (instruction-only already costs −10%); 81 judgments for
one language stated as 3 h (it is 1.5 h; 3 h covers two languages).

### Analysis
The recommendation follows from the arithmetic only together with the day-1 result: the decisive quantity
(FLM-4B's casual quality under a prompt) is UNKNOWN.

### Conclusion
Proposed decision only; no ledger status changes. The memo states its numbers as calculated.

### Limitations
No blind verifier or quality review of Part C yet. The memo is 472 words (target about 450). The assignment's
deliverable path is `partC/memo.md`; the memo is currently `one_page_memo.md` as the user requested.

### Next Experiment
Blind verifier pass on E-065 to E-069 and the memo; quality review against the PDF.

---

## VER-010: blind verification of Part C (E-065 to E-069 and the memo)

### Date
2026-12-14

### Research Question
Do the Part C ledger rows E-065 to E-069 and the memo's numbers survive an adversarial check by a verifier that
did not see our reasoning?

### Hypothesis
The arithmetic reproduces; the wording of some claims may overreach.

### Methodology
The research-verifier agent received the claims, the artifacts and pointers to primary sources. It was told
not to read NOTEBOOK.md, AI_USAGE.md, PLAN.md, research_review.md, approach_comparison.md or decision.md. It
re-derived every number with its own scratch scripts (Wilson in closed form, exact Clopper-Pearson by
bisection, per-matrix memory enumeration, a 16-token-block KV route) and re-read the primary sources (LIMA,
QLoRA, AlpaGasus, ZeRO, Korthikanti, the A100 datasheet, IndicNLG, Hub API metadata, the vLLM design page). I
re-checked every point that would change a finding with my own code. Its report is saved verbatim in
`partC/verification_report.md`.

### Variables
None (verification only).

### Execution Command
Agent run; the verifier's commands are listed in `partC/verification_report.md` §3. My re-check used scratch
code with `math.comb` binomial tails and `curl -L` fetches.

### Observed Results
- E-065: confirmed with corrections. With whole-number flag counts the n for a 5% upper bound is 257 / 539 /
  142 (not 203 / 457 / 115); the 1/2/3% rates are ASSUMED, not observed; at 30/h the final gives 108 per
  language; P(pass | true 2%) at n = 216 is 0.566.
- E-066: LoRA part confirmed with corrections (logits peak 10–14 B/element; QLoRA embeddings kept in bf16;
  recompute adds time). Full-FT "does not safely fit" refuted as a general statement: 8-bit Adam gives about
  57 GB, and 69.4 / 73.7 GB are under 80.
- E-067: confirmed with corrections. The 23 / 20 / 14 confound model, concurrency and reply length (equal
  settings: 23 / 20 / 19). Latency is a floor; the bench log's ITL gives 16–37 s.
- E-068: confirmed with corrections. vLLM ref-counts shared prefix blocks, so recovery is probably near-full
  with prefix caching on (not measured). XLM-R parity gives 490–527 tokens, 51–52 sequences.
- E-069: refuted as worded. Minmini-1B (Gemma-3-1B-IT fine-tune, 999,885,952 parameters) documents
  colloquial Tamil chat in a blind test (two raters, about 50% agreement).
- Memo: the day-3 kill fires on a no-effect prompt only about 1.8% of the time (both languages).

Two failed or mistaken checks of mine:
1. My first fetch of the vLLM design page returned 0 bytes because the curl command did not follow the
   redirect. Re-fetched with `curl -L` (140,732 bytes); all four quotes found.
2. The verifier quoted 43.48 ms as the bench minimum ITL p50; that is the batch-1 row. The true minimum is
   43.1 ms (batch 2). In my re-check table I then wrote 15.8–37.2 s for a 365-token reply. The correct lower
   end with 43.1 ms is 15.7 s (365.2 × 0.0431); 15.8 came from rounding. Recomputed in C-CALC-003.

### Analysis
No number was fabricated; the problems are wording, an overstated bound, one refuted negative claim and weak
decision rules.

### Conclusion
No status changed by this entry. Proposed changes listed in `partC/verification_report.md` Part C; applied in
C-FIX-001 after the user's approval.

### Limitations
The verifier and I are both AI agents; our agreement is not evidence. The evidence is the executed
re-derivations and the primary-source quotes.

### Next Experiment
Quality review of Part C against the assignment (C-QR-001).

---

## C-QR-001: quality review of Part C against the assignment

### Date
2026-12-14

### Research Question
Does Part C meet the assignment's requirements, and are its decision rules defensible?

### Hypothesis
None.

### Methodology
The quality-reviewer agent (read-only) checked the eleven questions the user listed, re-ran the tests and
scripts, and recomputed decision-rule probabilities with its own exact binomial code. I re-derived every new
figure. Report saved verbatim in `partC/quality_review.md`.

### Variables
None.

### Execution Command
Agent run; my re-check used scratch code with `math.comb`.

### Observed Results
Verdict "Ready after minor corrections"; 0 Critical, 11 Major (QR-01 to QR-11), 10 Minor (QR-12 to QR-21).
New figures, all reproduced by me:
- P(≤ 3 of 200 flags | true 2%) = 0.431.
- Joint final pass at win 0.65 and flags 2%: 0.405 per language.
- Adapter gate P(≥ 60 of 100 | 0.50) = 0.028.
- Day-1 grey zone 36–49 of 81 at true 0.50: 0.844.
- Reviewer schedule at 60/h: 22.9 h.

### Analysis
Three Major items (QR-03 kill rule, QR-04 adapter gate, QR-05 success metric) are design changes, not wording.

### Conclusion
No status changed. Corrections applied in C-FIX-001.

### Limitations
The reviewer's score estimate is an AI opinion, not evidence.

### Next Experiment
C-FIX-001.

---

## C-FIX-001: Part C correction pass, decision-rule redesign (design written before C-CALC-003)

### Date
2026-12-14

### Research Question
Which decision rules (day 1–3 screen, adapter gate, final success metric) kill an approach with no benefit,
keep a genuinely useful one, block meaning damage, and fit 30 reviewer hours?

### Hypothesis
A two-stage screen with a futility stop, a one-sided exact meaning bound and a motive-dependent adapter gate
give, per language: P(kill | no effect) > 0.9; P(final pass | p = 0.65, q = 0.02) ≥ 0.8; P(final pass |
q = 0.05) ≤ 0.05.

### Methodology
Before writing code I explored candidate rules in two scratch scripts (exact binomial tails with `math.comb`;
not part of the submission). I chose the rules below from that table, so the predictions are not blind: they
are the scratch values that C-CALC-003 (`calculations.py`) and C-CALC-004 (`check_independent.py`) must
reproduce with separate code.

Definitions. One reviewer judgment = one blind item with two separate questions:
1. Naturalness: a forced choice between the candidate reply and the current reply, in random order. There is
   no tie option; identical texts are detected automatically and replaced. p is the share preferring the
   candidate.
2. Meaning: "do the two replies differ in any fact, number, name, instruction or intent?" Every difference
   counts against the candidate (conservative). q is the flag rate.

Rules, per language, never "both languages":
- Screen. Stage 1, 81 items (day 1–2): go at ≥ 50 wins (Wilson 95% lower bound > 0.5); stop at ≤ 40 wins
  (point estimate at or below parity); otherwise stage 2, 81 more (day 3), go at ≥ 94 of 162 pooled, else
  kill. Meaning kill: ≥ 5 flags of 81, or ≥ 7 of 162 (one-sided binomial test against the assumed 2% at
  α = 0.05).
- Adapter gate (day 10). G1 benefit (automatic): the best prompt costs ≥ 10% concurrency at a typical request
  in a load test with prefix caching on (ASSUMED budget). G2 quality, adapter vs best prompt, 100 items: if
  G1 holds, ≥ 45 wins (not clearly worse: Wilson lower bound > 0.35); if not, ≥ 60 wins (clearly better).
  G3 meaning: ≤ 5 flags of 100. G4: held-out capability set within 2 points. G5: Tamil, Telugu, Bengali and
  Marathi outputs byte-identical under greedy decoding (routing check).
- Final success metric (by day 19), n = 324 per language: wins ≥ 180 (Wilson lower bound > 0.5); flags ≤ 9
  (exact one-sided 95% upper bound < 5%); repeat agreement ≥ 75%; ≥ 99% correct language and script; serving
  cost within the 10% budget.

Scratch predictions:
- Screen P(go): 0.039 at p = 0.5, 0.746 at 0.6, 0.975 at 0.65.
- Meaning kill: P(kill at 81 | q = 0.02) = 0.023; P(kill | q = 0.10) = 0.917.
- Adapter: P(G2 ≥ 45 | parity) = 0.864; P(G2 ≥ 45 | 0.35) = 0.025.
- Final: P(meaning pass | 0.02) = 0.881; P(meaning pass | 0.05) = 0.036; P(natural pass | 0.6) = 0.954.

Why each change:
- The old day-3 kill required evidence of harm.
- The old adapter gate required superiority even when the motive was cost.
- The old final metric spent a two-sided 95% interval on a one-sided safety question and added a 60% point
  threshold that cost power without lowering false launches.

### Variables
Rule thresholds; true p and q; reviewer rate 30 / 45 / 60 / 90 per hour.

### Execution Command
Scratch only; see C-CALC-003 and C-CALC-004 for the logged runs.

### Observed Results
See C-CALC-003.

### Analysis
See C-CALC-003.

### Conclusion
Design recorded before the logged runs.

### Limitations
q is defined against the current reply, so legitimate differences in a freshly generated reply count as
meaning changes; the assumed 2% may be optimistic for prompting. It is measured on day 1. The ASSUMED
values are: independence of the naturalness and meaning outcomes, the 10% cost budget and the 2-point
capability margin.

### Next Experiment
C-CALC-003: implement the rules, the schedule and the VER-010 corrections in `calculations.py`.

---

## C-CALC-003 and C-CALC-004: corrected Part C model and the new decision rules, two routes

### Date
2026-12-14

### Research Question
Do the VER-010 corrections and the C-FIX-001 rules hold when implemented, and does a separate implementation
reproduce them?

### Hypothesis
The scratch predictions in C-FIX-001 are reproduced to 3 decimals by both routes, and the reviewer schedule
for the medium rate (60/h) fits 30 h with no week above 10 h.

### Methodology
`calculations.py` was rewritten (binomial tails with `math.comb`; two-stage screen by summing over stage-1
outcomes; schedule by placing blocks into week caps). `check_independent.py` was rewritten as a separate
route: lgamma binomials, closed-form win thresholds, full enumeration of the two-stage screen, the schedule
written out by hand per tier, memory from element counts, ITL parsed by splitting lines. Config changes in
`config/c_inputs.json`: review window fixed at 3 weeks (GIVEN); logits 2 / 10 / 14 B per element; LoRA FLOPs
6 / 6 / 8 N; bf16 embeddings in the 4-bit base; 8-bit Adam at 12 B/param; rule inputs with status and source
(62 inputs). `meaning_change_observed` renamed `meaning_change_assumed`.

### Variables
Scenario inputs (low / medium / high); rule thresholds; reviewer rate 30 / 45 / 60 / 90.

### Execution Command
```
submission/.venv/bin/python submission/tools/run_logged.py --exp-id C-CALC-003 --results-root submission/partC/results ... \
  -- submission/.venv/bin/python submission/partC/calculations.py --out submission/partC/results/C-CALC-003/calc
submission/.venv/bin/python submission/tools/run_logged.py --exp-id C-CALC-004 ... -- submission/.venv/bin/python submission/partC/check_independent.py
```
Run records: `partC/results/C-CALC-003/run.json`, `C-CALC-004/run.json` (inputs: config, B1 capacity, A3
bootstrap, `bench/bench_log.csv`, the script; exit 0; 0.06 s and 0.03 s).

### Observed Results
Baseline (C-CALC-001, revision 1) → observed (C-CALC-003):
- Reviewer unique judgments (low / medium / high): 2,268 / 1,188 / 432 → 2,268 / 1,458 / 702 (+0 / +270 / +270).
- Meaning-bound n (whole counts): 115 / 203 / 457 → 142 / 257 / 539 (+27 / +54 / +82; +23% / +27% / +18%).
- LoRA memory: 4.4 / 15.3 / 36.4 GB → 5.6 / 21.6 / 78.3 GB (+1.2 / +6.3 / +41.9 GB).
- LoRA training: 0.04 / 0.26 / 8.4 h → 0.05 / 0.40 / 11.2 h.
- Full FT AdamW: 69.4 / 73.7 / 101.4 → 69.4 / 80.0 / 143.4 GB; new 8-bit Adam row 52.6 / 63.2 / 118.2 GB.
- Rewriter at equal settings: 23 / 20 / 19 (new); first visible text at bench ITL, medium: 15.75–37.20 s (new).
- Prompt overhead at XLM-R parity, medium: 490–527 tokens, 70 → 51–52 sequences (new).
- Rules: thresholds 50 / 94 / 38 / 45 / 60 / 180 wins; 5 / 7 / 6 / 9 flags; n_final_min 234. Final pass at
  p = 0.65, q = 0.02: 0.405 (revision-1 rules) → 0.881. All C-FIX-001 scratch predictions reproduced
  (screen go 0.039 / 0.746 / 0.975; meaning kill 0.023 / 0.917; adapter 0.864 / 0.025; final meaning
  0.881 / 0.036; natural 0.954).
- Schedule: 60/h full plan 27.9 h (9.0 / 10.0 / 8.9); 90/h 20.0 h; 45/h no adapter round, 27.0 h, 303 final
  items; 30/h one language, 25.0 h. Minimum rates 52 / 37 / 26 per hour.
- C-CALC-004 equals C-CALC-003 on every shared value (asserted by `test_two_routes_agree`).

### Analysis
The medium LoRA memory rise comes from the logits (10.5 GB of the 21.6). The high case at 78.3 GB is too
close to 80 GB to plan on without a chunked loss. Prediction about the schedule held at 60/h; at 45/h the
full plan does not fit week 2 (adapter gate), which I had not predicted. A surprise in my own test file: I
typed P(X ≥ 5 | 81, 0.02) as 0.0226; the code's 0.02345 is right (hand sum with `math.comb`: 0.023445).
The test caught my constant, not a code bug.

### Conclusion
E-065 to E-068 reworded (CALCULATED); E-070, E-073, E-074, E-075 added (CALCULATED); E-071 REJECTED; E-072
UNRESOLVED; E-069 REJECTED as worded. None VERIFIED (no blind pass on the corrected values).

### Limitations
Every input marked ASSUMED in the config stays assumed until day 1. The schedule places blocks greedily in
week order; another placement could fit a tier this one rejects.

### Next Experiment
C-DEC-002: revise the documents and the memo against these outputs; regression and mutation tests.

---

## CORR-001: correction to VER-010 entry (15.7 s vs 15.8 s)

### Date
2026-12-14

### Research Question
Which value is right for the low end of the rewriter's first-visible-text delay at the bench's minimum ITL?

### Hypothesis
None; a correction of my own entry.

### Methodology
Recomputed from C-CALC-003: reply 365.44 tokens (medium) × 43.1 ms.

### Variables
n/a

### Execution Command
`python3 -c "print(365.44*0.0431)"` → 15.750.

### Observed Results
15.75 s, which rounds to 15.8 s. VER-010 entry (above, "Lead re-derivation" list) says "The correct lower
end with 43.1 ms is 15.7 s (365.2 × 0.0431); 15.8 came from rounding." That sentence is wrong: it used
365.2 tokens instead of 365.44. The value 15.8 was right, and the quality reviewer's 15.7 was the slip.

### Analysis
The VER-010 entry is left as written; this entry supersedes that sentence. The minimum-ITL correction
itself stands: the verifier quoted 43.48 ms as the minimum ITL, the true minimum in `bench_log.csv` is
43.1 ms, and C-CALC-003 uses 43.1 (`bench_itl_ms_range` [43.1, 101.79]).

### Conclusion
No ledger status changes; E-067 quotes 15.8–37.2 s.

### Limitations
n/a

### Next Experiment
n/a

---

## C-DEC-002: Part C documents revised, memo renamed to `memo.md`, ledger corrected, tests

### Date
2026-12-14

### Research Question
Do the deliverables now state the corrected numbers and rules, and do the tests catch errors in them?

### Hypothesis
Every number the memo quotes is asserted by a test; a deliberate error in the memo or the rules code fails
at least one test.

### Methodology
- `one_page_memo.md` renamed to `memo.md` (the assignment's path) and rewritten from C-CALC-003.
- `decision.md`, `approach_comparison.md`, `research_review.md` revised; each says "Revision 2" and names
  what changed; `approach_comparison.md` gains the rules section, the five candidate types, the schedule and
  the deployment comparison (QR-06). `PLAN.md` marked superseded (kept as written).
- `sources/S4_vllm_prefix_caching.md`: dated addendum with the reference-count quotes, which I checked in my
  own copy of the design page (140,732 bytes, sha256 096c6427…).
- Ledger: E-065 to E-069 rewritten with revision-1 values kept in the change log; E-070 to E-075 added.
- Tests: `test_memo.py` rewritten (10 tests); `test_calculations.py` 21 → 39 tests (+18): hand-checked binomials,
  thresholds, a two-stage hand case, `test_E065_*` to `test_E075_*`, the five candidate types, a
  no-contradiction test, the schedule, stored-run equality and route agreement.
- Page test changed from a whitespace-token count (≤ 480) to lines ≤ 40, longest line ≤ 110 characters and
  ≤ 3,000 bytes. Reason: the old count treated "≥", "×" and numbers as words; the rewritten memo is 411 prose
  words, 39 lines and 2,961 bytes, the same layout the quality review judged 85–95% of a page.

### Variables
n/a

### Execution Command
```
PYTHONDONTWRITEBYTECODE=1 submission/.venv/bin/python -m pytest -q -p no:cacheprovider submission/partC/tests
```

### Observed Results
- 49 passed (Part C), after fixing one test constant (C-CALC-003 entry).
- Mutation check (each applied to a copy, then restored byte for byte):

  | mutation | result |
  |---|---|
  | Wilson lower bound shifted by −0.01 | 5 failed |
  | memo "≥ 180 wins" → 170 | 1 failed |
  | memo day-1 "Go at ≥ 50 of 81" → 45 | 1 failed |
  | memo schedule "27.9 h" → 25.0 | 1 failed |
  | memo "≥ 5 flags" → 7 | 1 failed |
  | exact-bound loop off by one | 4 failed |
  | kill-threshold off by one | 4 failed |
  | `<= alpha` → `< alpha` | 49 passed |

  The last one is equivalent on this data: it changes behaviour only when a tail equals exactly 0.05, which
  none does. Two of my first mutation commands did not apply (search strings did not match the file); they
  were redone with exact strings and an assertion that the string occurs once.

### Analysis
The tests pin the memo's numbers and the rule logic, and catch both off-by-one errors.

### Conclusion
Ledger rows as in C-CALC-003's conclusion. No Part C finding is VERIFIED.

### Limitations
The memo's one-page fit is judged by lines and bytes, not by rendering. The rules are new and have had no
blind verifier pass.

### Next Experiment
User review; then, if approved, a blind verifier pass on E-073 to E-075 and the memo.

---

## VER-011 and C-RENDER-001: final Part C verification (E-073 to E-075, memory headroom, memo render)

### Date
2026-12-14

### Research Question
Do E-073 (decision rules), E-074 (schedule) and E-075 (deployment) survive a blind re-derivation; is the
LoRA high case's 78.3 GB a real fit; is full fine-tuning stated conditionally; does the memo print on one
page?

### Hypothesis
The thresholds and probabilities reproduce (two routes already agree); any problems are in wording. The memo
prints on one page at 11 pt with 1-inch margins.

### Methodology
Blind research-verifier pass (claims and artifacts only; NOTEBOOK, earlier reviews and C-CALC-004 closed to
it); its scripts copied to `reports/verification/VER-011_scripts/`. Lead re-check of every disputed number
with separate code (`VER-011_scripts/lead_check.py`) and of the revision-1 record. Memo rendered by
`partC/render_memo.py` (new) with WeasyPrint at four settings and with LibreOffice.

### Variables
Rule thresholds, final n, reviewer rate; renderer, page size, font size, margins.

### Execution Command
```
submission/.venv/bin/python submission/reports/verification/VER-011_scripts/lead_check.py
submission/.venv/bin/python submission/tools/run_logged.py --exp-id C-RENDER-001-r2 --out-root submission/partC/results \
  --input submission/partC/memo.md --input submission/partC/render_memo.py \
  -- submission/.venv/bin/python submission/partC/render_memo.py --memo submission/partC/memo.md --out submission/partC/results/C-RENDER-001-r2/render
```

### Observed Results
- All thresholds, final-pass, adapter-gate and scenario probabilities reproduce exactly (verifier and lead).
- Discrepancies (full list D1–D14 in `partC/final_verification.md`), each re-derived by the lead:
  revision-1 comparison mislabelled (0.405 is right for the memo's 200 / ≥ 120 / ≤ 3 rule; the prose says
  216 / ≤ 4, which gives 0.563); power is saw-toothed in n (28 values in 234–324 below 0.8, minimum 0.737 at
  259; n = 284 at 52/h gives 0.788, so the full-plan minimum is 53/h); spot-check "by day 5" needs 11.2 h in
  week 1 at 60/h; "at least one language 0.133" should be 0.249; screen go with the meaning kill is
  0.0375 / 0.946 (quoted wins-only 0.039 / 0.975); one-sided exact sample sizes 124 / 208 / 410 (comparison
  §2 quotes the two-sided 142 / 257 / 539); final n = 303 needs ≥ 169 wins, ≤ 8 flags; LoRA high uses
  2,048-token sequences and 18 B/param (ledger text says 1,024 and 16), headroom 1.7 GB against 80e9 B;
  full FT with AdamW fits at low (69.4 GB), contradicting "only with 8-bit Adam"; G5 is not a valid sole
  test (vLLM not batch-invariant by default; verifier's quotes, not re-fetched by the lead).
- Render: WeasyPrint 1 page in all four settings (body fill 81% Letter 11 pt, 97% Letter 12 pt, 70% A4
  11 pt, 92% A4 12 pt); 2 pages at 12.5 pt Letter and 13 pt A4 (scratch); LibreOffice 2 pages (ignores page
  CSS, A4, larger block spacing).
- My error: C-RENDER-001 hung because `render_memo.py` gave LibreOffice a relative profile path; stopped,
  recorded in `FAILED.md`, fixed (absolute path, 180 s timeout), re-run as C-RENDER-001-r2 (4.4 s).

### Analysis
The arithmetic holds; the hypothesis that only wording was wrong is partly refuted: one tier rate (52 → 53/h),
one deadline (spot-check) and one gate design (G5) change. None changes the recommendation or any screen,
success or kill threshold. The one-page claim holds for conventional print settings only.

### Conclusion
No ledger status changed (user instruction: report first). Proposed: E-066 and E-070 wording, E-073 to E-075
corrections, as tabled in `final_verification.md`. Nothing VERIFIED.

### Limitations
The verifier's vLLM quotes and the CUDA-visible memory figure (a secondary source) were not re-fetched by the
lead. Rendering used two renderers and a hand-written Markdown subset converter.

### Next Experiment
On approval: apply D1–D14, re-run as C-CALC-005 with a power-based tier test, add tests, trim the memo, add a
render test and a `memo.pdf`.

---

## C-FIX-002, C-CALC-005, C-CALC-006 and C-RENDER-002: VER-011 corrections D1–D14 applied

### Date
2026-12-15

### Research Question
Do the Part C documents, code and ledger still say what the arithmetic supports once VER-011's
discrepancies D1–D14 (entry "VER-011 and C-RENDER-001" above) are corrected? This entry revises C-FIX-001
and C-DEC-002 (Part C revision 2) and closes the "Next Experiment" of the VER-011 entry. The user approved
all fourteen corrections on 2026-12-15.

### Hypothesis
Written before the code changes:
1. Testing tier feasibility by the pass probability at the n a tier can afford (not by n ≥ 234) moves the
   full-plan minimum from 52/h to 53/h (VER-011 D2) and changes no other tier minimum.
2. No D item changes the recommendation (prompting first, adapter only if earned, Hindi and Kannada only).
3. The corrected memo still fits one page at the submission setting, WeasyPrint, US Letter, 11 pt, 1 inch.

### Methodology
- `calculations.py`: `final_pass_at_n` (joint pass probability at any n, thresholds recomputed),
  `power_sawtooth`, `min_n_whole_flags_exact` (one-sided exact, the final rule's own test),
  `selected_language_screen_go`, G5 split into `route_lora` / `g5_routing_ok` / `g5_output_ok`, a fourth
  tier `one_language_single_screen`, `infeasible_rates_above_min`, `min_rate_spot_check_week1`, chunked-loss
  memory and `fit` records (headroom against 80e9 B and against 85.198e9 B, 10% planning margin), adapter
  size by MLP shape. New config inputs: `a100_memory_bytes`, `a100_cuda_visible_bytes` (secondary source),
  `memory_planning_margin_fraction` (ASSUMED 0.1), `chunked_loss_bytes_per_elem` (ASSUMED 2),
  `language_script_min` (ASSUMED 0.99), `spot_check_deadline_day` (ASSUMED 10).
- `check_independent.py`: separate implementations of each (its own joint pass function, tier plans written
  out per tier, pairwise enumeration of the day-1 language choice, the spot-check rate in exact fractions,
  a downward scan for the exact sample sizes). No function is imported from `calculations.py`.
- Documents: memo, decision (revision 3), approach comparison and research review rewritten where a D item
  touches them; ledger rows E-065 to E-075 reworded, E-076 and E-077 added as REJECTED, old wording kept in
  the change log.
- `render_memo.py`: named submission setting, `--pdf` writes `memo.pdf`; two render tests in `test_memo.py`.

### Variables
Changed: the tier feasibility test (sample size → pass probability), the screen-go figure quoted (wins only
→ with the meaning kill), the G5 gate, the memory fit rule (fits if ≤ 72 GB of 80e9 B). Fixed: every
threshold, target and block duration of revision 2, the A100 and L4 inputs, the proxy tokenizers.

### Execution Command
```
submission/.venv/bin/python submission/tools/run_logged.py --exp-id C-CALC-005 --out-root submission/partC/results --input submission/partC/config/c_inputs.json --input submission/partC/calculations.py -- submission/.venv/bin/python submission/partC/calculations.py --config submission/partC/config/c_inputs.json --out submission/partC/results/C-CALC-005/calc
submission/.venv/bin/python submission/tools/run_logged.py --exp-id C-CALC-006 --out-root submission/partC/results --input submission/partC/config/c_inputs.json --input submission/partC/check_independent.py -- submission/.venv/bin/python submission/partC/check_independent.py --config submission/partC/config/c_inputs.json
submission/.venv/bin/python submission/tools/run_logged.py --exp-id C-RENDER-002 --out-root submission/partC/results --input submission/partC/memo.md --input submission/partC/render_memo.py -- submission/.venv/bin/python submission/partC/render_memo.py --memo submission/partC/memo.md --out submission/partC/results/C-RENDER-002/render --pdf submission/partC/memo.pdf
```
C-CALC-005 exit 0 (3.09 s), C-CALC-006 exit 0 (0.43 s), C-RENDER-002 exit 0 (4.02 s). C-CALC-003 and
C-CALC-004 are kept with a `SUPERSEDED.md` each.

### Observed Results
Baseline is revision 2 (C-CALC-003/004); observed is C-CALC-005, reproduced value for value by C-CALC-006.
- Full-plan minimum rate 52/h → **53/h** (+1/h). At 52/h the affordable final n is 284, pass probability
  0.788; at 53/h, n = 293, 0.863. No-adapter minimum 37/h unchanged, but the tier is infeasible again at
  38–39/h (n 243 / 252, joint pass 0.782 / 0.756). One-language minimum 26/h unchanged; new single-screen
  tier 20/h.
- Exact one-sided sample sizes 124 / 208 / 410 at an observed 1 / 2 / 3% (revision 2: two-sided Wilson
  142 / 257 / 539; −18 / −49 / −129, −12.7% / −19.1% / −23.9%).
- Pass probability by n at p = 0.65, q = 0.02: first ≥ 0.8 at 234, below 0.8 at 237–259 and 280–285
  (lowest 0.735 at 259), ≥ 0.8 from 286. At 303 items: ≥ 169 wins, ≤ 8 flags, 0.843. At 324: 0.881.
- Screen go with the meaning kill 0.037 / 0.946 at p = 0.50 / 0.65 (wins only 0.039 / 0.975).
- Old day-3 rule on a no-effect prompt: 0.133 per language, 0.249 in at least one, 0.018 in both.
- Selection effect in the one-language tier: 0.073 (0.071 with the meaning kill) against 0.039 for a
  single pre-chosen language; final naturalness pass at p = 0.50 is 0.026.
- Spot-check in week 1 fits only from 71/h (11.2 h in week 1 at 60/h); it is now in week 2.
- LoRA high 78.30 GB at 18 B/param (78.07 at 16), headroom 1.70 GB against 80e9 B, does not fit with the
  margin; chunked loss 5.6 / 13.2 / 28.0 GB. Full fine-tuning AdamW 69.4 / 80.0 / 143.4 GB, chunked
  69.4 / 71.6 / 93.0; 8-bit Adam 52.6 / 63.2 / 118.2 (high chunked 67.85).
- Adapter 52.1–58.9 MB at medium by MLP shape; 336 MB slack before the 25th full sequence is lost.
- Render (C-RENDER-002): WeasyPrint Letter 11 pt 1 page at 87.1% fill (the submission setting); Letter 12 pt
  2 pages; A4 11 pt 1 page at 75.7%; A4 12 pt 2 pages; LibreOffice 2 pages. `memo.pdf` 24,830 bytes,
  1 page, SHA-256 `f1763103c7e9…f209`. memo.md 40 lines, 3,309 bytes (revision 2's memo: 87–97% fill).
- Tests: Part C 60 pass (49 calculation, 11 memo).

### Analysis
Hypothesis 1 held for the full plan and failed for the no-adapter tier: the joint pass probability (wins
and flags) has its own saw-tooth, which adds n = 237 to the below-0.8 list that VER-011 computed with the
meaning test alone, and that puts 38–39/h below the bar. An alternative was to plan each tier's final n at
a saw-tooth peak (e.g. 279 items at 52/h passes 0.8), which would keep 52/h feasible; it was not adopted,
because the user asked for 53/h and choosing n after seeing the curve is a second tuning step. Hypothesis 2
held: every D item changes a label, a bound or a schedule detail, not the order of approaches. Hypothesis 3
held at the stated setting only; at 12 pt or in LibreOffice the memo is two pages, so "one page" is stated
with its renderer and setting.

Our chunked-loss LoRA high value (28.0 GB) differs from VER-011's 27.7 GB because the config sets 18 B/param
for the high case and the verifier used 16; both are quoted.

### Conclusion
E-065, E-066, E-067, E-068, E-070, E-073, E-074 and E-075 stay CALCULATED with corrected wording; E-076
and E-077 are REJECTED; nothing is VERIFIED. The corrections have two routes and tests but no blind
verification after the change.

### Limitations
All Part C numbers are calculated from ASSUMED targets, rates and block durations; no model was trained,
prompted or evaluated. Independence of wins and flags is assumed. The one-page result depends on renderer
and font size.

### Errors during this pass
- An Edit to `reviewer_schedule` failed on the first try (wrong docstring text); re-issued with the exact text.
- `power_sawtooth` raised ValueError for small n where no win count can pass; `final_pass_at_n` now returns 0.0.
- The calculation tests took 51.8 s; cached in the test module, now about 4 s.
- decision.md first quoted VER-011's meaning-only 0.784 / 0.758 for n = 243 / 252; the joint values the
  schedule uses are 0.782 / 0.756, corrected before any check ran.
- The first corrected memo was 3,704 bytes, 97% fill at Letter 11 pt; trimmed twice to 3,309 bytes (87.1%).
- `test_memo_pdf_is_one_page_and_matches_memo_md` failed until C-RENDER-002 wrote `memo.pdf` (expected).

### Next Experiment
None started. A blind verifier pass on the corrected E-065 to E-077 would be the next step if the user
wants any Part C row VERIFIED; Part C deliverables do not depend on it.

---

## VER-012: final blind verification of corrected Part C

### Date
2026-12-15

### Research Question
Do E-065 to E-077, the revised rules, the schedule, the deployment plan, `memo.md` / `memo.pdf` and the
D1–D14 corrections (entry C-FIX-002 above) survive an independent, adversarial re-derivation?

### Hypothesis
No number changes; some wording does not match the corrected numbers.

### Methodology
A research-verifier agent was briefed with the artifacts and claims only. It had no access to the notebook,
AI_USAGE or the earlier review reports, and it was barred from importing or running the Part C scripts. It
wrote 8 scripts in exact fractions and lgamma and read the primary sources. The lead then re-checked every
disputed point against C-CALC-005 and the config.

### Variables
None changed; read-only pass.

### Execution Command
Verifier scripts in `[SCRATCH]/scratchpad/ver012/` (outside the repo), run with
`submission/.venv/bin/python -I <script>`. Lead re-checks are in `partC/final_blind_verification.md` §A.

### Observed Results
- **Numbers:** none of the headline numbers was refuted. Every value it compared equals C-CALC-005.
- **Statuses across 26 findings:** 11 VERIFIED, 3 CALCULATED, 2 SOURCE-BACKED, 10 REJECTED as worded,
  0 UNRESOLVED.
- **Discrepancies:** 1 Major, 14 Minor. The Major one (V12-04): "pass probability 0.88" is wins × flags
  only; with the repeat gate at a true agreement of 0.80 the joint is 0.733 (lead re-computed: 0.832 × 0.881).
- **Minor items include:**
  - the approach §4 high-column fit row (the 8-bit chunked high case fits at 67.85 GB)
  - the E-066 low rank (8, not 16)
  - the E-065 calibration hours (2 / 3 / 4)
  - the memo tier wording below 26/h
  - the memo adapter bar against current replies
  - test gaps (the saw-tooth test starts at 238)

### Analysis
The hypothesis held. The corrections pass fixed the numbers but left wording that overstates or omits
conditions in a few places. Most of these were introduced in C-FIX-002 itself (the 20/h tier never reached
the memo; the fit row was written without checking the `fit` record).

### Conclusion
No ledger status changed. Proposed corrections are in `partC/final_blind_verification.md` §C, awaiting the
user's approval.

### Limitations
The verifier did not run the test suite (its brief barred importing the Part C code). It took the L4's
compute capability from memory. It did not re-fetch the S2–S4 literature.

### Next Experiment
On approval: apply §C, add the test fixes, re-render the memo as a new C-RENDER run.

---

## C-FIX-003, C-CALC-007, C-CALC-008 and C-RENDER-003: VER-012 §C corrections applied

### Date
2026-12-15

### Research Question
After VER-012 (`partC/final_blind_verification.md`), what is the pass probability of the complete success
metric, and which reviewer-rate tiers survive when they are tested on it? This entry revises VER-012's
proposed figures and the C-FIX-002 entry's numbers; neither earlier entry is edited.

### Hypothesis
Stated before computing: adding the repeat-agreement and language/script gates lowers the planning
probability below 0.881 and raises the tier minimums. Expected direction: the two-language floor (37/h)
rises; the 53/h full-plan floor may hold, because at 60/h the plan has slack.

### Methodology
- **Complete metric.** Per language at final n: wins ≥ the smallest count whose two-sided 95% Wilson lower
  bound exceeds 0.5; flags ≤ the exact one-sided Clopper-Pearson allowance (5% cap, α = 0.05); repeats =
  ⌊n × 0.1 / 0.9⌋ with ≥ ⌈0.75 × repeats⌉ agreeing; ≤ ⌊0.01 × 2,000⌋ = 20 wrong language or script in
  2,000 automatic checks. Cost is a precondition measured at G1, not a probability.
- **Combining the gates.** Independence is not justified (one reviewer judges wins, flags and repeats), so
  planning uses the Bonferroni bound 1 − Σ(1 − P_i), valid under any dependence; the product is reported
  beside it.
- **Planning values (ASSUMED, added to the config):** true repeat agreement 0.85, true script correctness
  0.995, script-check sample 2,000.
- **Design change made in this pass:** the script gate moves from the judged replies to 2,000 automatic
  checks. Reason: on 324 replies a 99.5%-correct candidate passes only 0.919, which alone would take the
  bound below 0.8.
- **Tier rule changed in this pass:** the final n is the largest affordable n whose bound is ≥ 0.8
  (`final_n_for_plan`). It depends on the rate only, so it is fixed before any data. The old rule tested
  the bound at the affordable n and failed rates whose affordable n sat in a dip of the saw-tooth.
- **Second route.** `check_independent.py` has its own complete-metric function (lgamma tails, Fractions for
  the repeat count) and its own tier scan.
- **Documents corrected per §C:** memo, decision, approach comparison, research review; addendum to
  `correction_report.md`; ledger E-065 to E-068 and E-073 to E-075.

### Variables
Independent: the gate set (2 vs 4), the combination rule (product vs bound), the tier rule, reviewer rate
(20–90/h). Fixed: p = 0.65, q = 0.02, all C-CALC-005 inputs.

### Execution Command
```
submission/.venv/bin/python submission/tools/run_logged.py --exp-id C-CALC-007 --out-root submission/partC/results --input submission/partC/config/c_inputs.json --input submission/partC/calculations.py -- submission/.venv/bin/python submission/partC/calculations.py --config submission/partC/config/c_inputs.json --out submission/partC/results/C-CALC-007/calc
submission/.venv/bin/python submission/tools/run_logged.py --exp-id C-CALC-008 --out-root submission/partC/results --input submission/partC/config/c_inputs.json --input submission/partC/check_independent.py -- submission/.venv/bin/python submission/partC/check_independent.py --config submission/partC/config/c_inputs.json
submission/.venv/bin/python submission/tools/run_logged.py --exp-id C-RENDER-003 --out-root submission/partC/results --input submission/partC/memo.md --input submission/partC/render_memo.py -- submission/.venv/bin/python submission/partC/render_memo.py --memo submission/partC/memo.md --out submission/partC/results/C-RENDER-003/render --pdf submission/partC/memo.pdf
```

### Observed Results
- **Complete metric at 324 items:**

  | gate | P(pass) |
  |---|---|
  | wins | 0.9998 |
  | flags | 0.8813 |
  | repeats ≥ 27 of 36 | 0.9649 |
  | script ≤ 20 of 2,000 | 0.9985 |
  | product | 0.849 |
  | Bonferroni bound | 0.844 |

  Baseline (C-CALC-005, wins and flags only): 0.881. Difference: −0.032 absolute (−3.6%) for the product,
  −0.037 (−4.2%) for the bound.
- **Sensitivity:** the bound needs a true repeat agreement ≥ 0.827 (product 0.823). At a = 0.80 the repeat
  gate passes 0.832, the product 0.732 and the bound 0.712. At s = 0.99 the bound is 0.405. At p = 0.60 the
  bound is 0.798.
- **Saw-tooth of the bound:** first ≥ 0.8 at n = 288 (baseline 234); below 0.8 at 234–287 and 299–310;
  ≥ 0.8 from 311 (baseline 286).
- **Tier minimums:**

  | tier | before | after |
  |---|---|---|
  | full plan | 53/h | 53/h |
  | no adapter round | 37/h, gaps at 38–39 | 44/h |
  | one language, both screened | 26/h | 26/h |
  | one language, fixed in advance | 20/h | 22/h |

  No rate above a minimum is infeasible. 45/h affords 303 items and uses 298 (≥ 166 wins, ≤ 8 flags,
  ≥ 25 of 33 repeats, bound 0.802).
- **Scenario 5** (Hindi launches, Kannada does not): 0.827 with all gates (baseline 0.858).
- **Render (C-RENDER-003):**
  - submission setting (WeasyPrint, US Letter, 11 pt, 1-inch margins): 1 page, fill 0.892 (C-RENDER-002:
    0.871);
  - Letter 12 pt: 2 pages; A4 11 pt: 1 page (0.793); A4 12 pt: 2 pages; LibreOffice: 2 pages;
  - `pdftotext` matches `memo.md` except one line break inside "44–52/h";
  - `memo.pdf` SHA-256 `4c4cbf0da4f8…`.
- **Routes and tests:** both routes agree on every shared value and re-run byte for byte; 303 tests pass.

### Analysis
The hypothesis held for the direction. The full-plan floor held at 53/h, as predicted. The two-language
floor rose by 7/h, and the fixed-language floor rose by 2/h. The plan is now most sensitive to the
reviewer's self-consistency, which nobody has measured. The day-1 repeats give its first reading.

**Errors in this pass, all caught before the final checks:**
1. I typed one test constant as 0.799 from the 4-digit display 0.7985; the true value is 0.79846, so it is
   0.798.
2. My first memo draft said the 78 GB high case was "inside our assumed 10% margin". It is over the 72 GB
   the margin allows; the config's `fits_with_margin` is false.
3. I first attributed the 101.79 ms ITL to the 48-request run. It is the 32-request run (7 preempted); the
   48-request run is 100.0 ms. Found by reading `bench_log.csv`; now pinned by
   `test_V12_12_bench_itl_upper_end_is_the_preempted_32_request_run`.
4. One edit script failed on a non-matching anchor and wrote nothing; it was re-run.
5. One scratch probe crashed on a missing config key.
6. `check_independent.py` crashed on `round()` of a list.
7. One placeholder assert that tested nothing was written into a new test and removed.
8. Rendering at 0.953 fill required two trims.

**Found in the final scan, not fixed:** the VER-012 report (`final_blind_verification.md` l.127) contains
the absolute home path once. The user asked for that report to stay unchanged, so it is listed for
decision.

### Conclusion
- **Stay CALCULATED:** E-065, E-066, E-067, E-068 and E-075 (reworded).
- **E-073 and E-074 stay CALCULATED.** VER-012 independently re-derived the revision-3 values, but the
  complete-metric probabilities and the re-derived tiers are new in this pass and have had no blind
  verifier. The protocol's VERIFIED gate needs that pass for the claim as now worded, and promoting the
  whole finding on the strength of its older subclaims is not allowed.
- No status changed.

### Limitations
- The planning values (agreement 0.85, script 0.995) are ASSUMED.
- The Bonferroni bound is conservative, so the true joint probability lies between it and the minimum
  single-gate probability.
- The largest-feasible-n rule is a design choice made in this pass, after seeing the saw-tooth. It is
  disclosed here and pinned by tests.
- The one-page check holds for WeasyPrint at the submission setting only.

### Next Experiment
User review. If approved: a blind verifier pass on the complete-metric claims (E-073, E-074) before either
could become VERIFIED.

---

## PROC-004: one personal path redacted in the VER-012 report

### Date
2026-12-15

### What changed
On the user's instruction, line 127 of `partC/final_blind_verification.md` (VER-012) had the absolute home
directory in the verifier's command log. It was replaced with `[REDACTED_HOME]`; the rest of the path
(`/starter_kit/submission/.venv/bin/python -I <script>`) and every other line are unchanged. `diff`
against a pre-edit copy shows only line 127. The line count is still 207. The file went from 33,618 to
33,610 bytes (−8, the length difference between the path and the placeholder). SHA-256 before
`5f66084201db…`, after `ff8444b01398…`. The report's substantive content (findings, numbers, verdicts) is
unchanged.

### Scan of all submission files (521 tracked or untracked, git-ignored files excluded)
- **Home paths `/Users/…` or `/home/…`:** 0.
- **Email addresses, organisation domain, secrets:** 0.
- **Username matches:** 2, both FLORES sentence 233 (`raw/` and `nfc/eng_Latn.devtest`). The name is a
  singer in a news report, third-party dataset text, and was left unchanged.
- **Machine temp paths `/private/tmp/claude-501/…`:** 7 matches in 4 files (NOTEBOOK l.4215,
  `final_blind_verification.md` l.14 and l.113, `final_verification.md` l.116, l.144 and l.393,
  `VER-011_scripts/c1b.py` l.1). They contain a numeric user ID and a session ID, no name. They are
  historical evidence and were left unchanged; reported to the user.
- **`~/…` paths:** 148 matches in 87 files, from the PROC-002 redaction (run records), plus two Hugging Face
  cache paths in NOTEBOOK. No name.
- **Git history:** commits `736e7dc` to `dd912e3` still contain the home path (up to 37 files). Every commit
  from `f8e089b` to HEAD is clean. History is left as is, per the user's earlier decision.

---

## VER-013: blind verification of E-073 and E-074 (four-gate probability and reviewer tiers)

### Date
2026-12-15

### Research Question
Do the C-FIX-003 claims hold up under an independent derivation: the four-gate pass probability (0.881 /
0.849 / ≥ 0.844), the reviewer tiers (53 / 44 / 26 / 22 per hour) and the decision-rule consistency?

### Hypothesis
The numbers reproduce, since two routes already agree. If anything fails, it will be wording or an untested
convention, because both routes share their modelling conventions.

### Methodology
- **Verifier:** a Research Verifier agent. Its brief held the claims, config, documents and stored outputs,
  but none of the lead's reasoning.
- **Its method:** it derived everything with its own code (exact `Fraction` recursion, lgamma, a score-test
  inversion for the Wilson thresholds, exact enumeration of the screen, its own week-by-week schedule
  model). Only then did it read `calculations.py` and `check_independent.py`, to compare conventions.
- **Its attacks:** the "any dependence" wording (Boole proof, a sharp coupling, beta-binomial
  overdispersion), the repeat-count convention, a freely chosen repeat count, and a scan of 15–95/h.
- **Lead re-checks:** I re-ran every disputed point with `plan_tier` and my own lgamma and beta-binomial
  code.

### Variables
None changed; read-only pass.

### Execution Command
The verifier's scripts, copied to `submission/reports/verification/VER-013_scripts/`, run as
`submission/.venv/bin/python -I <script>`. Lead re-checks are in `partC/VER-013_final_independent_verification.md` §8a.

### Observed Results
- **Numbers:** every number reproduces. Gates 0.99982 / 0.88127 / 0.96487 / 0.99846; product 0.84884; bound
  0.84441; wins and flags 0.8811.
- **Bound:** exact and attainable for dependence between the gates, and the joint lies in [0.844, 0.881]. Not
  robust to dependence within a gate: an ICC of 0.005 gives 0.7316 (lead: 0.7316).
- **Tiers:** 53 / 44 / 26 / 22 per hour, no gaps, ≤ 30 h, ≤ 10 h/week, every final n ≥ 0.8 on all four
  gates. This holds only with the fixed ⌊n/9⌋ (10%) repeats. Under round(n/9) the two-language floor is
  43/h; with a free repeat count the floors are 52 / 41 / 21.
- **My error:** `final_correction_report.md` §3 says "324 from 54/h (0.844)". It is wrong: 54–55/h use 298
  (0.802), 56/h uses 318 (0.821), and 324 starts at 57/h (lead re-run confirms).
- **Further Minor items:**
  - the day-1 order needed by the 22–25/h tier is unspecified;
  - the end-to-end probability for a good candidate is 0.7985, while 0.8 is the final-evaluation target;
  - the non-monotone plan (53/h 0.820 vs 54–55/h 0.802);
  - scenario 5 and candidate 3 are products, not bounds;
  - the "all gates" wording sits next to the cost clause.

### Analysis
The hypothesis held. No number is wrong in the memo, decision or ledger. One number is wrong in the
correction report, and it was mine: I wrote that §3 row by extrapolating, without running 54/h. The two
Major wording issues (the dependence scope, absolute floors) come from conventions both routes share, which
is exactly what an agreement between them could not catch.

### Conclusion
- **E-073 and E-074:** both CONFIRMED-WITH-CORRECTION by the blind verifier. Both stay CALCULATED until the
  user approves the wording fixes F1–F5 in the VER-013 report §8. After those fixes both are
  VERIFIED-eligible, E-074 within the fixed-10%-repeat model.
- **Proposed REJECTED rows:** for the unqualified "under any dependence" wording and for "324 from 54/h".
- No ledger, rule or deliverable was changed.

### Limitations
- The verifier inferred two conventions (n/0.9 hours, ⌊n/9⌋ repeats) from the documents, so agreement on
  them is not independent. It tested the alternatives separately.
- It did not re-derive the uncached concurrency losses.

### Next Experiment
User decision on F1–F11 and the ledger proposals.

---

## C-FIX-004: VER-013 corrections F1–F11 applied (Part C)

### Date
2026-12-15

### Research Question
Can the eleven VER-013 corrections be applied without changing any number that was already verified, and
does each new or reworded quantity survive two independent routes and a regression test?

### Hypothesis
- **Existing numbers:** none changes; the corrections are scope, labels and one wrong table row (E-079).
- **New quantities:** each reproduces VER-013's own value to 4 decimals on both routes. These are the
  within-gate ICC bounds, the round(n/9) floors, the full-tier rows for 53–58/h, n = 299, the end-to-end
  probability and the scenario-5 and candidate-3 conservative values.
- **Memo:** it stays one page at the submission setting. Risk: it may exceed the ≤ 90% fill guard.

### Methodology
- **`calculations.py`:**
  - `repeats_for` takes a rule (floor, the plan; round, a sensitivity); config input `repeat_rule`.
  - `beta_binom_pmf` and `full_metric_icc`: the within-gate correlation sensitivity.
  - `day1_languages`, the day-1 order rule; config inputs `day1_first_language`, `day1_second_language`.
  - Product/bound labels on candidates 3 and 5; scenario 4 tagged ASSERTED.
  - Outputs: `full_tier_rows_53_58`, `min_rate_for_tier_round_repeats`, `end_to_end_good_candidate`,
    `knife_edge_n299`, `day1_order_rule`.
- **`check_independent.py` (separate methods):**
  - a term-ratio beta-binomial recursion;
  - repeats in exact fractions under floor or round;
  - its own tier plan for the full-tier rows and the round floors;
  - two-stage enumeration times its own complete metric for the end-to-end value.
- **Runs:** C-CALC-009 and C-CALC-010 through `run_logged.py`. C-CALC-007 and 008 are marked SUPERSEDED.
- **Documents:** wording in `memo.md`, `decision.md`, `approach_comparison.md`, `research_review.md`, and
  `final_correction_report.md` (in place, with a dated note that quotes the old wording).
- **Ledger:** E-065 reworded; E-073 and E-074 promoted; E-078 and E-079 added (REJECTED).
- **Render:** `memo.pdf` re-rendered as C-RENDER-004; C-RENDER-003 marked SUPERSEDED.

### Variables
- **Changed:** wording, labels, new outputs, a policy rule (day-1 order) and a config convention made
  explicit (`repeat_rule` = floor).
- **Unchanged:** every planning input, threshold and rule.

### Execution Command
```
submission/.venv/bin/python submission/tools/run_logged.py --exp-id C-CALC-009 --out-root submission/partC/results --input submission/partC/config/c_inputs.json --input submission/partC/calculations.py -- submission/.venv/bin/python submission/partC/calculations.py --config submission/partC/config/c_inputs.json --out submission/partC/results/C-CALC-009/calc
submission/.venv/bin/python submission/tools/run_logged.py --exp-id C-CALC-010 --out-root submission/partC/results --input submission/partC/config/c_inputs.json --input submission/partC/check_independent.py -- submission/.venv/bin/python submission/partC/check_independent.py --config submission/partC/config/c_inputs.json
submission/.venv/bin/python submission/tools/run_logged.py --exp-id C-RENDER-004 --out-root submission/partC/results --input submission/partC/memo.md --input submission/partC/render_memo.py -- submission/.venv/bin/python submission/partC/render_memo.py --memo submission/partC/memo.md --out submission/partC/results/C-RENDER-004/render --pdf submission/partC/memo.pdf
```

### Observed Results
- **Earlier values:** C-CALC-009 changes no value of C-CALC-007, checked key by key over the whole JSON; it
  only adds keys. C-CALC-010 adds one line (`ver13`) to C-CALC-008's output.
- **New quantities, identical on both routes:**

| quantity | value |
|---|---|
| full tier, n (bound) by rate | 53/h 293 (0.8201); 54–55/h 298 (0.8021); 56/h 318 (0.8206); 57–58/h 324 (0.8444) |
| round(n/9) floors | 53 / 43 / 26 / 22 |
| n = 299 | 0.79994 |
| end to end | 0.9456 × 0.8444 = 0.7985 (0.7755 at 53/h) |
| ICC 0.005 / 0.01 / 0.02 | 0.7316 / 0.6662 / 0.5782 |
| candidate 3 | product 0.849, bound 0.844 |

- **Scenario 5:** product 0.8269; fully conservative 0.8225, where Hindi's final uses the Bonferroni bound
  and Kannada's launch the Fréchet upper bound. VER-013's 0.823 used the product for Kannada; both are
  reported.
- **Memo fill:** the first draft filled 93.2%, which broke the ≤ 90% guard. Moving the end-to-end sentence
  to `decision.md` (VER-013 lists F8 for decision and approach, not the memo) and shortening wording gave
  89.2%. memo.pdf is one page (US Letter, 11 pt, 1 in).
- **Tests:**
  - **Suite:** 310 pass in total, 73 of them Part C (7 new calculation tests, plus extended memo and
    two-route tests).
  - **Mutation check:** 5 of 5 deliberate breaks were caught (ICC ignored; day-1 threshold swapped;
    round behaving as floor; the scenario-5 bound replaced by the product; the plan picking the smallest
    n). The file was restored, and its hash equals C-CALC-009's input record.
- **Reproducibility:** fresh runs of both routes are byte-identical to C-CALC-009 and C-CALC-010.

### Analysis
The hypothesis held: no verified number moved. One error of mine during the pass: I typed 29.0 h for the
55/h total in `approach_comparison.md`. The value is 29.0505 h, which rounds to 29.1. The new test caught it
before anything else ran.

### Conclusion
- **E-073 → VERIFIED** at the planning values, with within-gate independence assumed. The uncached
  concurrency losses were removed from the row because VER-013 did not re-derive them.
- **E-074 → VERIFIED** within the fixed 10% repeat convention.
- **E-065** stays CALCULATED: its sample-size subclaims were outside VER-013's scope.
- **E-078 and E-079 added, REJECTED.** These are the unqualified "under any dependence" wording and
  "324 from 54/h".

### Limitations
- **Not blind-checked:** the corrected wording, the day-1 order rule (a policy choice) and the fully
  conservative 0.822.
- **Assumptions unchanged:** every probability rests on the ASSUMED p, q, repeat agreement and script
  correctness. Reviewer consistency is unmeasured.
- **Not modelled:** script-checker false positives, clustered script errors and the definition of repeat
  agreement (VER-013 F11).

### Next Experiment
User review of `VER-013_correction_report.md`. Before day 1: define repeat agreement (choice only, or choice
and flag).

---

## PROC-005: Pre-commit status check for Part C (2026-12-15)

Before the Part C commit, the ledger was checked against the user's list: E-073 VERIFIED only at the
planning values with within-gate independence assumed; E-074 VERIFIED only within the fixed 10% repeat
convention; E-078 and E-079 REJECTED; E-065 CALCULATED; the 0.822 scenario-5 value is absent from the
ledger and labelled CALCULATED (not blind-checked) in `partC/VER-013_correction_report.md`. One gap was
found: the VERIFIED E-074 row describes the day-1 order rule (VER-013 F7) without saying it is outside the
verified scope. One sentence was added to that row's limitations column and a change-log row appended.
No number, status or rule changed.

---

## PROC-006: Temporary-folder paths redacted before publishing (2026-12-16)

**Why.** The submission is to be published as a snapshot of this branch. A scan of the snapshot of `379c873`
found 19 occurrences of the AI session's temporary folder, `/private/tmp/claude-501/s/<session number>/`
(a numeric user ID and a session number, no name), in verifier reports and scripts. At the user's
instruction (option B), the prefix is replaced with `[SCRATCH]/` in a new commit; history is not rewritten.

**What changed.** 15 files, 18 lines, 19 occurrences: `partC/final_verification.md` (3),
`partC/final_blind_verification.md` (2), `partC/VER-013_final_independent_verification.md` (2),
`NOTEBOOK.md` (1, in the VER-012 entry), `reports/verification/VER-011_scripts/c1b.py` (1) and 10 scripts in
`reports/verification/VER-013_scripts/` (1 each, the `sys.path.insert` line). The scripts still parse; they
were never runnable from the repository, because the helper modules they import stayed in the temporary
folder (recorded in VER-011 and VER-013).

**Check.** For each file, mapping `[SCRATCH]/` back to the original prefix reproduces `379c873` byte for byte.
Two lines that describe the earlier path scan (NOTEBOOK PROC-004 summary and the VER-013 report's scan table)
quote only the generic form `/private/tmp/claude-501/…` and are left as historical text. No calculation,
result, evidence status, test or conclusion changed.

---

## A3-EXP-005: IndicBERT as a fourth A3 tokenizer (experimental extension)

### Date
2026-12-16

### Research Question
On the frozen A3 corpus, text variants and bootstrap, how many content tokens does IndicBERT
(`ai4bharat/indic-bert` @ 4842dd25, the tokenizer pre-registered in `a3_spec.json` with keep_accents=true
and default lowercasing) need per language, and does it preserve the text it counts?

### Hypothesis
Stated after a scratch probe, so not blind. The probe (2026-12-16, first 100 nfc/ lines per language,
not a logged run, numbers not used as results): keep_accents=True gave Indic/English token ratios of
0.90–1.07; library defaults stripped vowel signs ("भारत में विकास" decoded as "भरत म वकस", E-027) and
inflated Indic counts; the model's own normalizer turned most ZWNJ into a space. Predictions for the full
corpus, primary variant: (1) IndicBERT parity vs English 0.85–1.15 in every Indic language, below XLM-R's
in every language; (2) defaults raise Indic content tokens by more than 30% and remove most Mn/Mc marks
after decode; keep_accents=True keeps them; (3) ZWNJ mostly maps to a space and removing it first lowers
the token count; (4) special-token overhead k = 2 ([CLS], [SEP]) for every sentence; (5) no sentence
exceeds 512 positions.

### Methodology
Gated access granted to the user's Hugging Face account on 2026-12-16; only `config.json` (507 B) and
`spiece.model` (5,646,064 B) downloaded, no weights. New script `partA/scripts/a3_indicbert.py` imports the
frozen `a3_benchmark.py` functions (variant rebuild with audit hash check, count_all, totals) without
changing them, and adds the IndicBERT loader. The run produces a merged per-sentence file (A3-EXP-004a's
rows plus an indic-bert column, keys and denominators checked row by row), on which the frozen
`a3_bootstrap.py` runs unchanged with four tokenizers (A3-EXP-005b). Independent route: A3-EXP-005c.

### Variables
Tokenizer (indic-bert added; the three existing columns copied from A3-EXP-004a); keep_accents True vs
library default (diagnostic only); text variant (the 8 frozen variants); language (8).

### Execution Command
See A3-EXP-005a/run.json (recorded by run_logged.py).

Logged runs, all from `starter_kit/` with `HF_HUB_OFFLINE=1` through `submission/tools/run_logged.py`:
`a3_indicbert.py` (A3-EXP-005a, superseded; A3-EXP-005a-r2), `a3_bootstrap.py --tokenizers
gpt2,o200k_base,xlm-roberta-base,indic-bert` on the merged file (A3-EXP-005b), `a3_indicbert_crosscheck.py`
(A3-EXP-005c). Exact commands are in each `run.json`.

### Observed Results
Baseline: the frozen A3 result (A3-EXP-004a/b, three tokenizers). Observed: the indic-bert column.

| P_primary | content tokens | parity vs eng [95% CI] | vs XLM-R total | tokens/word | library default tokens |
|---|---|---|---|---|---|
| eng | 30,363 | 1.000 | 0.990× | 1.386 | 30,338 (−0.1%) |
| hin | 32,272 | 1.063 [1.050, 1.076] | 0.844× | 1.259 | 43,480 (+34.7%) |
| mar | 28,716 | 0.946 [0.936, 0.956] | 0.775× | 1.509 | 44,486 (+54.9%) |
| ben | 27,774 | 0.915 [0.904, 0.925] | 0.665× | 1.425 | 47,476 (+70.9%) |
| kan | 27,455 | 0.904 [0.894, 0.915] | 0.662× | 1.705 | 51,587 (+87.9%) |
| tam | 28,097 | 0.925 [0.916, 0.935] | 0.684× | 1.676 | 56,449 (+100.9%) |
| tel | 27,245 | 0.897 [0.886, 0.909] | 0.682× | 1.609 | 48,219 (+77.0%) |
| mal | 27,682 | 0.912 [0.901, 0.922] | 0.660× | 1.855 | 56,102 (+102.7%) |

- Marks: with keep_accents=True every Mn/Mc mark survives decoding (counts equal the input); with library
  defaults 0 remain in every Indic language (E-027, now on the real files).
- Special tokens: k = 2 on all 64,768 sentences; none over 512 positions (config.json limit; the repository
  sets no `model_max_length`, so the frozen check would have been vacuous).
- ZWNJ/ZWJ: every occurrence becomes a space (E-081). Exact round trip: kan 524/1012, tel 649, mal 696,
  hin 965, others 875–882; English 0 (lowercasing). All non-exact cases equal the tokenizer's own
  normalization, except 6 English and 3 Bengali sentences, which are exactly the ones containing `<unk>`.
- Sensitivity: CSV decoding up to +1.57% (tel); NFC ≤ +0.10%; other operations ≤ 0.01%.
- Bootstrap: the 1,752 metrics of the three existing tokenizers are identical to A3-EXP-004b.
- Independent route (A3-EXP-005c): primary totals, parity points and same-seed intervals identical;
  other-seed endpoint shift ≤ 0.045%; default-setting counts and mark counts identical. Verdict **FAIL**,
  kept: 10 of 64 variant cells differ, all in the two variants without NFC (V0_raw, S1_no_nfc), the
  benchmark higher by 4 to 28 tokens (≤ 0.10%).

### Analysis
The cross-check failure was diagnosed rather than explained away: in those sentences the text holds
two-part vowel signs written as two code points (Bengali U+09C7 + U+09BE for U+09CB, Kannada U+0CC6 +
U+0CD5 for U+0CC7, and Tamil, Telugu, Malayalam equivalents). SentencePiece's own normalizer joins them;
the `tokenizers` port used by transformers leaves most of them split, which costs extra tokens (Kannada
ಕೇಳಿ: 3 HF tokens vs 1). NFC joins them first, so every NFC variant, the primary included, agrees exactly
(E-082). This supports NFC in the primary pipeline. IndicBERT's lower parity is real Indic efficiency:
its English total is within 1% of XLM-R's while its Indic totals are 16–34% lower. All five predictions
held: parity 0.897–1.063, below XLM-R everywhere; defaults +35% to +103% and all marks lost; ZWNJ/ZWJ all
to spaces; k = 2; no sentence over 512.

### Conclusion
E-027 MEASURED on the real files; E-080, E-081, E-082 added as MEASURED. None VERIFIED: no blind verifier
pass was run. Experimental branch only; the frozen A3 result (E-042) and the A4 memo are unchanged.

### Limitations
IndicBERT is an encoder (ALBERT); like XLM-R it shows what an Indic-aware vocabulary achieves, not what the
production generator (FLM-4B) costs. Lowercasing is part of the measured setting. FLORES news/wiki text,
not chat. Graphemes still have one implementation. The predictions were written after a 100-line probe.

### Errors along the way
- First draft of `zw_effects` had a garbled line; fixed before any run.
- A3-EXP-005a stored the normalizer's embedded character-map blob (about 300 KB) because the script
  assumed the normalizer exposed its parts; superseded by 005a-r2 with the blob hashed, counts identical.
- E-027's new wording first gave the default-settings range as "to 101% (tam)"; the largest is mal +102.7%.
  Caught by re-computing before review.

### Next Experiment
Blind verifier pass on E-027 and E-080 to E-082, if the extension is to be merged. Then decide whether the
A3 table and A4 memo should mention IndicBERT.

## VER-014: Blind verification of E-027, E-080, E-081, E-082 (IndicBERT, experimental branch)

### Date
2026-12-16, on `experiment/indicbert` after commit 8c98ea1. Follows A3-EXP-005; does not replace A3-EXP-005c,
whose FAIL verdict stays as recorded.

### Research Question
Do the four IndicBERT claims survive a verifier that never saw the code or the reasoning behind them?

### Hypothesis
The claims as worded in the ledger after A3-EXP-005 hold: E-027 (defaults delete vowel signs and use 35% to
103% more tokens), E-080 (totals, parity, CIs, k = 2, determinism), E-081 (ZWNJ/ZWJ become spaces; round-trip
categories), E-082 (on non-NFC text transformers leaves split vowel signs split; +28 ben to +4 tam, ≤ 0.10%,
zero in every NFC variant). Prediction: E-082 is the weakest, because its cause was inferred by the same
person who wrote the benchmark.

### Methodology (independent experiment)
The research-verifier agent received the claim statements and the paths of the frozen inputs and outputs.
It was told not to open `a3_indicbert.py`, `a3_indicbert_crosscheck.py`, the IndicBERT tests, the A3-EXP-005
entry, AI_USAGE or the four ledger rows, and not to treat a matching count as proof of a cause. It worked
offline from the cached `config.json` and `spiece.model` and wrote only to the session scratchpad; repository
`git status` was identical before and after. It wrote 14 scripts: its own variant builder (regex CSV decoder,
NFC, trim, collapse, ZWSP), per-sentence counts with transformers and raw sentencepiece, its own bootstrap,
a determinism hash, probes in all seven scripts, and a cross-feed test (each library given the other's
normalized text).

### Variables
Independent: route (verifier's code vs A3-EXP-005), library (transformers vs sentencepiece), lowercasing,
NFC. Fixed: model revision 4842dd25, the frozen corpus and variants, seed 20261214 for the replication.

### Execution Command
`sh submission/reports/verification/VER-014/rerun.sh`, run from a new empty directory (see the folder's
README). Re-run after copying into the repository: all 17 outputs byte-identical to the verifier's.

### Observed Results
Baseline: the ledger rows as committed in 8c98ea1. Observed: VER-014.
- Variant texts: 64/64 SHA-256 equal `audit.json`.
- E-080: per-sentence counts equal on 64,768/64,768 rows; the 8 primary totals exact (difference 0); parity
  points equal to all printed digits; two other RNGs within 0.0004 of every CI endpoint; replication of the
  declared RNG: difference 0.0 on all 14 endpoints; special tokens [CLS] … [SEP] on every encoding, longest 92
  positions; one id-sequence hash across calls, batch, reload and two processes.
- E-027: all 8 keep → default totals exact (difference 0); 0 Mn/Mc after decode under defaults; with
  keep_accents=True the decoded mark counts equal the input's. Defaults delete every assigned mark after a
  consonant in the six Indic blocks except 7 recently encoded ones, none of which occurs in the corpus.
- E-081: every occurrence, sentence and token-effect count exact; round-trip categories exact.
- E-082: the 10 cells and their deltas exact; 25 sentences, all positive per sentence, none in NFC variants.
  Cross-feed: 64,768/64,768 id sequences equal in both directions.

### Disagreements
Four, all in E-082; none in E-027, E-080 or E-081.
1. "SentencePiece" was ambiguous: raw SentencePiece does not lowercase, and without lowercasing every cell
   differs (eng 29,671 vs 30,363). The claim holds for SentencePiece on lowercased text.
2. "≤ 0.10%" is false by a hair: ben 28 / 27,774 = 0.1008%.
3. "Zero in every NFC variant" holds for counts, not ids. transformers also rewrites `''` and doubled backticks
   to `"`; SentencePiece does not. The ids differ in 5 sentences in every variant (mar 334, 344, 533; mal 49,
   520, 1-based) with equal counts; the probe ``` ``x`` ``` gives 3 vs 4 tokens. I reproduced this.
4. Missing effect: on the split text transformers produces `<unk>` (ben 2, tel 5 per non-NFC variant) where
   SentencePiece produces none. I reproduced the mechanism: U+09D7 and U+0C56 alone are `<unk>` in both
   libraries; SentencePiece first joins them with the preceding sign into a known character.
Smaller notes: the tam lower endpoint 0.9155155 rounds to 0.916 at Monte Carlo resolution (quote 0.9155);
VER-014 numbers sentences from 1, the benchmark from 0.

### Analysis
The prediction held: E-082 was the claim that needed correcting, but its mechanism survived the strongest test
available without the library source. Feeding each library the other's normalized string removes every
difference, so the counts differ because of normalization alone, not because of segmentation. The
corrections narrow the wording; no number in A3-EXP-005 changes.

### Corrections
Applied to the ledger the same day: E-082 rewritten with corrections 1–4; E-027 gains the 7-rare-marks scope
note; E-080 the tam endpoint and lowercasing notes; E-081 the definition of "own normalization". Four tests
added (`test_E082_quote_rewrite_changes_ids_not_counts_original_vs_fixed`,
`test_E082_unk_only_from_hf_on_non_nfc_text`, `test_E080_counts_assume_lowercasing`,
`test_E082_max_relative_difference_is_0_1008_percent_original_vs_fixed`); each runs the tokenizer on the
frozen corpus after checking the text against the audit hash.

When copying VER-014 into `submission/reports/verification/VER-014/`, I replaced local paths in four files
(the report's scratchpad and Python paths; the repository root in three scripts). The first copy computed
the root one directory too shallow (`parents[4]`), so the first re-run stopped at its first script; fixed
to `parents[5]`. The edits and the pre-edit hashes are in that folder's README and `original_sha256.txt`.

### Conclusion (final verdict)
VER-014: E-027 CONFIRMED, E-080 CONFIRMED, E-081 CONFIRMED, E-082 CONFIRMED-WITH-CORRECTION. Ledger: E-027,
E-080, E-081 VERIFIED; E-082 VERIFIED within the corrected wording. Each is scoped to transformers 5.27.1,
tokenizers 0.23.3, sentencepiece 0.2.3, revision 4842dd25 and FLORES-200 devtest. Experimental branch only.

### Limitations
Not verified: why the `tokenizers` Precompiled normalizer skips the multi-code-point entries (needs the Rust
source), whether lowercasing and keep_accents=True match IndicBERT's training, and the slow pure-SentencePiece
path in transformers. The verifier is an AI agent: its verdicts count here because they rest on its executed
code, which reproduces byte for byte. Its agreement with A3-EXP-005 would count for nothing on its own.

### Next Experiment
None planned for IndicBERT. Merging this branch into the submission, and whether A3 or A4 should mention
IndicBERT, are the user's decisions.

## PROC-007: Pre-defence review of PRE_DEFENCE_ISSUES.md (2026-12-16, branch `experiment/indicbert`)

### Research Question
Which of the 34 items in `reports/PRE_DEFENCE_ISSUES.md` (a to-do list from a read-only walkthrough with a
quality-reviewer pass) hold when re-checked, and which need a change?

### Methodology
Each item was re-checked with a command (grep, ledger rows, the assignment PDF, test runs, renders) before it
was classified. Fixes were kept to the smallest change; no measured output, failed run or verdict was edited.
The list itself stays untracked, as its header asks.

### Observed Results (classification)

| item | finding on re-check | class | action |
|---|---|---|---|
| B1 | no "what this corpus cannot tell you" paragraph anywhere (PDF A1 asks for one); SOURCES.md planning notes stale | requirement gap | A1 section added to `partA/data/SOURCES.md`; outcome lines on the stale notes |
| B2 | the nine fields exist (ledger rows, experiments, NOTEBOOK) but are hard to find; E-016 had no fertility.py line | documentation gap | E-016 location added; A2 table in `README.md`; no separate audit file (it would duplicate the ledger) |
| B3 | `A3_DESIGN.md` title says "the benchmark has not run"; analysis is in E-042, E-016, memo, bootstrap.json | documentation error | dated status note under the title (frozen text kept); index points to the analysis |
| B4 | no `submission/README.md`; recon's requirement map names files that never existed | confirmed | `README.md` written; historical note in `phase0_recon.md` |
| S1 | E-004 still HYPOTHESIS; needs language judgment | requires additional evidence (user's check) | none; flagged in README and checklist |
| S2 | E-015 listed under "Open hypotheses (not yet tested)" | limitation already disclosed | none |
| S3 | memo "overstates the others by 12.4% to 36.0%": exact for the five other tabled languages, ambiguous because Malayalam (+46.8%) is mentioned elsewhere | wording error | "the other five"; test pin and evidence-map note updated |
| "450 words" | our own proxy; the PDF says ≤ 1 page | correct, informational | A4 memo rendered (A4-RENDER-001): 1 page at 11 pt Letter, fill 0.887; 2 pages at 12 pt |
| S4 | "G1" used twice in the Part C memo, never defined; length 625 words, 1 page only at 11 pt | wording error; length already disclosed (C-RENDER-004) | "test G1" → "load test G1"; re-rendered C-RENDER-005: 1 page, fill 0.892 (unchanged) |
| S5 | no summary; 17 of 18 human-verification boxes unticked | confirmed | short summary at the top of AI_USAGE.md; boxes left for the user to tick |
| S6 | 12 process files in `partC/`; NOTEBOOK 260 KB | valid observation | not changed: moving files breaks paths and tests for no content gain (user's call) |
| S7 | home path in old commits (dd912e3 75, e2958b4 18, …); HEAD clean | already handled by the publishing snapshot (b154cb3) | none; this repository's history must not be published as is |
| S8 | E-060's independent check and verifier verdict are one VER-009 read; E-001 MEASURED with verifier pending | weakness, partly disclosed | gate note added to E-060's limitations; E-001's status is accurate |
| nit 1 | A2-EXP-002a, A2-EXP-007f, C-RENDER-001 lack run.json; each has FAILED.md or NOTE.md | already disclosed | none |
| nit 2 | `b4_metric.py:32` `_load_b2` has no return annotation | confirmed nit | not changed: the script's hash is in B4-CALC-001 and -r2 run.json |
| nit 3 | render tools not in requirements.txt; A4 memo had no page proof | confirmed | README names the system tools; A4-RENDER-001 |
| nit 4 | NOTEBOOK:1919 "0.99–1.00 tokens per byte" | already fixed (NOTEBOOK:2034, A4-001) | none |
| nit 5 | many entries share 2026-12-14 | valid | not changed: adding times now would be reconstruction |
| nit 6 | B4 answer longer than one paragraph, extra section labelled | already disclosed | none |
| D1 | `a3_benchmark.py` accepts only audited FLORES files | confirmed defence gap | tested snippet in `reports/defense_checklist.md` |
| D2 | `capacity.py` takes only --spec and --out | confirmed | tested copy-and-edit route in the checklist (0.95 → 111,607 tokens, 27 sequences) |
| D3–D9 | pointers checked: 114,688 / 105,329 / 200.9 in `partB/answers.md`; E-016 −14.6%; E-018; E-056 UNRESOLVED; E-073/E-074 | defence preparation | summarised in the checklist |
| D10 | memo said "IndicBERT was not run (gated)"; false on this branch since A3-EXP-005 | wording conflict on this branch | memo: "IndicBERT is not in these numbers (gated at the time)"; checklist answer updated |
| baseline | "310 passed" | stale | now 331 passed, 0 skipped (21 tests added since: 17 IndicBERT, 4 VER-014) |

### Analysis
None of the items changes a number, a status or a recommendation. The material ones were the missing A1
paragraph (a stated requirement), the missing index (graders could not find the A2 and A3 answers), and three
memo wordings. The A1 paragraph uses only facts already in the ledger or the metadata; where the files do not
document something (how the translations were made), it says so.

### Conclusion
Fixed: B1, B2 (location + index), B3 (status note), B4, S3, S4, S5, S8 (note), nit 3, D1, D2, D10. Left as
disclosed or for the user: S1, S2, S6, S7, nits 1, 2, 4, 5, 6. No ledger status changed.

### Limitations
The A2 nine fields are still spread across the ledger, the experiments and this notebook; the index maps them
but does not restate them. "Which single number and why" (A3) is answered in two sentences of the memo and in
E-016; a longer write-up was not added.

## PROC-008: Hand-in preparation and final audit (2026-12-16, branch `experiment/indicbert`)

### Research Question
Does the branch pass a final reproducibility and integrity audit, and what remains that only the user can do?

### Methodology
Full test suite; VER-014's `rerun.sh` from a new empty directory outside the repository; pdfinfo on the Part C
memo; existence check of the deliverables the PDF names; a scan of the 656 files proposed for hand-in for keys,
tokens, home paths and user names; a layout test (`git archive HEAD submission`, without the starter files,
then pytest). Prepared, without filling in any human judgment: an E-004 review sheet
(`reports/human_review/E-004_review_sheet.md/.csv`), a sign-off table for AI_USAGE.md, a Part C defence sheet
and a migration plan for a clean snapshot (`reports/handin_prep/`, personal notes, not for hand-in).

### Observed Results
- Tests: 331 passed, 0 skipped (baseline 331 at PROC-007; difference 0).
- VER-014 re-run: `files differing from the recorded outputs: 0`; 16 files compared, all IDENTICAL.
- Part C `memo.pdf`: 1 page. Deliverables named in the PDF: all present.
- Scan: no keys or tokens; the only path hits are generic mentions of the temporary-folder prefix (no user
  name) already discussed in PROC-006.
- Layout test: without `bench/`, `fertility.py`, `corpus_sample/` and `REPORT_v0.md` beside `submission/`,
  pytest stops at collection with 4 errors (Part B tests, `FileNotFoundError` on `bench/`).

### Correction to the VER-014 entry
The VER-014 entry above (Execution Command) and the folder README said "all 17 outputs byte-identical".
`rerun.sh` compares 16 files: 15 `out_*.txt` and `my_counts.csv`. The count was wrong; the result (0 files
differing) was not. The README was corrected; the entry above is left as written.

### Conclusion
No number, status or verdict changed. E-004 stays HYPOTHESIS until the user's language review. The submission
needs the starter files beside it to run its tests.

### Limitations
The scan is pattern-based. The layout test covers the test suite, not every documented command.

## RECON-005: Human language review of E-004 (2026-12-16, branch `experiment/indicbert`)

### Research Question
Are `corpus_sample/hin_sample.txt` and `eng_sample.txt` parallel line by line? Until now E-004 rested only on
Claude's English glosses of the Hindi (RECON-001), which no human had checked.

### Hypothesis
E-004 as written: 1 of 10 Hindi lines partly matches the same-index English line; 5 of 10 have no counterpart.

### Methodology
The user reviewed `reports/human_review/E-004_review_sheet` in two parts. Part A, before seeing any AI gloss:
for each Hindi line, does the same-row English line match (A1), and which English line, if any, says the same
(A2). Part B, afterwards: judge each RECON-001 gloss. The user answered in their own words in the session;
Claude mapped the A1 words to the sheet's labels ("not same" → incorrect; S03 "part of it the same but not full
sentence" → questionable) and quoted the words in column A3. `recon/tally_e004_review.py` checks that the
sheet's text equals the corpus byte for byte and tallies the answers.

### Variables
Reviewer: the user (one reader). Fixed: the corpus files (SHA-256 in `recon/results/RECON-005/run.json`).

### Execution Command
`python3 submission/tools/run_logged.py --exp-id RECON-005 --out-root submission/recon/results --input ... --
submission/.venv/bin/python submission/recon/tally_e004_review.py --csv
submission/reports/human_review/E-004_review_sheet.csv --hin corpus_sample/hin_sample.txt --eng
corpus_sample/eng_sample.txt --out submission/recon/results/RECON-005/tally` (full command in `run.json`).

### Observed Results
- Same-index match: 1 of 10 (S03, partial; the English adds "from a small shop near MG Road"). Baseline (E-004
  as written): 1. Difference 0.
- Counterpart on another line: 3 (S04↔E8, S06↔E5, S07↔E4).
- No counterpart anywhere: 6 of 10 (S01, S02, S05, S08, S09, S10). Baseline: 5. Difference +1 (+20%).
- The one disagreement with RECON-001 is S10: Hindi "The books are kept in the cupboard" (statement) vs E7
  "Please keep the books in the cupboard" (request). Claude had counted it a match; the user did not.
- RECON-001 glosses: all 10 judged correct by the user.

### Analysis
The files are not translations of each other line by line, under either reading of S10. REPORT_v0's 5.89×
therefore compares the token cost of two different sets of sentences.

### Conclusion
E-004: HYPOTHESIS → MEASURED, claim rewritten to the user's counts. Regression tests `test_E004_*`
(`partA/tests/test_e004_review.py`). Blind verifier pass VER-015 requested.

### Limitations
One human reviewer. The A1 labels are Claude's mapping of the user's words (quoted beside them). S10 is a
judgment call; the conclusion holds either way.

### Next Experiment
VER-015 blind verification of the tally and the claim wording.

## VER-015: Blind verification of E-004 (2026-12-16, branch `experiment/indicbert`)

### Research Question
Does E-004, as rewritten in RECON-005, survive an attempt to refute it by a verifier given only the claim and
the files?

### Methodology
The research-verifier agent received the claim text and the paths of the corpus files and the filled review
CSV; it was not shown `recon/tally_e004_review.py`, RECON-005 or the tests. It wrote its own scripts
(`reports/verification/VER-015/`), checked the CSV against the corpus byte for byte, re-derived every count,
checked the A1 labels against the user's quoted words, and tried other alignments (shifts, reversal, any
one-to-one reordering).

### Observed Results
Verdict CONFIRMED, no correction. All counts reproduce (same-index 1, off-index 3, none 6 vs 5 for the AI
reading, S10 the only difference). Byte mismatches 0. No shift aligns more than 1 pair, reversal aligns 2, and
no one-to-one reordering can align more than 4 of 10, since the user's counterparts use only E3, E4, E5 and E8.
Notes, not corrections: S10/E7 is the one row a reader could judge differently (count 6 → 5, conclusion
unchanged); "not same" → `incorrect` is reasonable but the same-index count also follows from A2 alone; the B1
column records "correct", a word outside the sheet's four labels, from the user's single reply "all is
correct". For the record: that reply answered Claude's question "for each line, say correct, partly, wrong or
unsure" about Claude's ten translations, so "correct" stands for the sheet's "acceptable". The verifier's
first script printed wrong line-ending counts (an escaping slip in one print statement); its second script
gives the correct values (10 LF each).

### Conclusion
E-004: MEASURED → VERIFIED (all four gate items: independent route, verifier, test, human check).

### Limitations
One human reader. The second route is the AI gloss table (9 of 10 agree); a second fluent reader would be
stronger. The verifier checked the quoted words only against the excerpts in its brief.

## PROC-009: Hand-in scope and starter-file check (2026-12-16, branch `experiment/indicbert`)

### Research Question
What goes into the hand-in, and what does a grader see if the tests run without the starter files?

### Methodology
Scope decided by the user: the items the assignment PDF lists (`NOTEBOOK.md`, `AI_USAGE.md`, `partA/`,
`partB/`, `partC/memo.md`) plus the evidence they cite (all of `partC/`, `reports/`, `recon/`, `tools/`, README,
requirements). Left out: the PDF, the starter files, the AI instruction files, personal preparation notes. A copy
of the hand-in contents was tested alone and placed beside the starter files.

### Observed Results
- Copy alone: 211 passed, 37 failed, 21 errors, 2 skipped; 4 Part B test files could not load.
- Copy beside the starter files: 334 passed, 2 skipped (the FLORES tarball, not included).
- After adding `conftest.py` (stops pytest with one message naming the missing starter files, exit code 4) and
  `tools/test_starter_check.py` (4 tests): repository 340 passed (baseline 336, +4); copy beside the starter
  files 338 passed, 2 skipped; copy alone: the message and exit 4; only `bench/` missing: the message names the
  two `bench/` files.

### Conclusion
No evidence status changed. README gained a setup note and a line that the AI instruction files are not
included. The clean snapshot itself is not built yet.

### Limitations
The check covers the five starter files the tests read; `REPORT_v0.md` is read by no test, so it is not checked.

## PROC-010: Correction to PROC-009; fresh-clone setup fixed (2026-12-16, branch `experiment/indicbert`)

### Research Question
Does the hand-in pass its tests from a real git export, as a grader would get it?

### What went wrong in PROC-009
PROC-009's copy of the hand-in was made with `rsync -a`, which keeps file permissions. The FLORES `raw/` and
`nfc/` files are read-only in this working copy, so the copy was too. Git does not store read-only permission:
a `git archive` export of `e6ff187` (the first build of the clean package) has them as `-rw-r--r--`, and
`test_E029_raw_and_nfc_readonly_working_identical` failed there (1 failed, 323 passed, 16 skipped). PROC-009's
numbers (334 / 338 passed, 2 skipped) are correct for the `rsync -a` copy it measured; they do not describe a
git clone. The same run showed that PROC-009's README note was wrong about tiktoken: the tests do not download
the encodings; 14 of them skip unless `submission/.cache/tiktoken/` holds the files.

### Change
- `prepare_flores.py --rebuild-working` now first calls `restore_readonly`: every `raw/` and `nfc/` file listed in
  `manifest.json` must exist and match its SHA-256; only then is write permission removed. Any missing or
  differing file stops it with exit code 1, a message naming the file, and no permission changed. File contents
  are never written. It then rebuilds `working/` as before.
- 6 tests in `partA/tests/test_a1_corpus.py` (`test_E029_restore_readonly_*`, `test_E029_rebuild_working_command_*`,
  `test_E029_fresh_clone_then_rebuild_passes_readonly_check`): writable files made read-only; a hash mismatch
  and a missing file fail with nothing changed; the command run twice; a clear failure; a fresh-clone copy of the
  real corpus passing the E029 checks after the command. `test_E029_raw_and_nfc_readonly_working_identical` is
  unchanged.
- README setup: the rebuild command, and the tiktoken cache command (network once), offline afterwards.

### Observed Results
Repository suite: 346 passed (baseline 340, +6). Fresh export of the changed tree via a temporary git index and
`git archive` (no copy that keeps permissions); FLORES files exported as `-rw-r--r--`, no `working/`:
- A, no starter files: pytest stops, exit 4, message naming the 5 files.
- B, starter files added: before the command, test_a1_corpus 1 failed (E029 read-only), 41 passed, 2 skipped. The
  command: 18 files made read-only, 8 `working/` files written, exit 0; run again: 0 and 0, exit 0. After it:
  42 passed, 2 skipped.
- C, no tiktoken cache: 330 passed, 16 skipped (14 tiktoken: "gpt2 BPE files not cached in
  submission/.cache/tiktoken" ×11, "tiktoken cache not present" ×2, "tiktoken cache missing" ×1; 2 FLORES tarball).
- D, cache populated: 344 passed, 2 skipped (the FLORES tarball). The 3 cache files were copied from the existing
  cache, not downloaded; the README command then ran with network blocked and accepted them. The download step
  itself was not run in this session (no network use).
- E, VER-014 `rerun.sh` from an empty directory: 16 of 16 IDENTICAL, 0 differing.

### Conclusion
No evidence status changed. The hand-in now passes from a git export once the two documented setup commands
have run.

### Limitations
The tiktoken download was not exercised; the command was checked offline against the cache file names (SHA-1
of the URLs) and tiktoken's own hash check.

## PROC-011: Defence checklist left out of the hand-in (2026-12-16, hand-in package)

After the final submission audit, the user decided to remove `reports/defense_checklist.md`, their own preparation
sheet for the live defence, from this hand-in package. It is kept unchanged in the working repository (branch
`experiment/indicbert`, `submission/reports/defense_checklist.md`). The PROC-007 table above still names it in rows
D1, D2, D3–D9 and D10; those rows are left as written. The D1 pasted-text snippet and the D2 copy-and-edit commands
were only in the checklist and are not in this package; the numbers it summarised are in `partB/answers.md` and
the ledger rows named in those rows. No result, evidence status or caveat changed. With this entry and the removal,
`NOTEBOOK.md` and the file list no longer match the source commit named in `PROVENANCE.md` exactly.
