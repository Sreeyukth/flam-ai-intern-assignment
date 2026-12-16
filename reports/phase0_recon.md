# Phase 0: reconnaissance report

> **Historical (PROC-007, 2026-12-16).** This is the Phase 0 plan. Its status line and the output file names in the requirement map (`corpus.md`, `audit.md`, `analysis.md`, `defense_qbank.md`) are the plan, not the result; where each requirement is answered is listed in `submission/README.md`.

Date: 2026-12-14. Status: Phase 0 complete. **Gate 1 passed** (env approved). Done since: SETUP-001, A2-EXP-001 (baseline reproduced exactly), A2-EXP-002 (H1 confirmed, small effect), A2-EXP-003 (H2 confirmed; ratio understated 5.89 vs 6.06). PROC-001 verification protocol adopted (ledger: `EVIDENCE_LEDGER.md`). VER-001: E-008/E-009 VERIFIED (reworded). A2-EXP-004 + VER-002: E-014 VERIFIED. A2-EXP-005…008 + VER-003: F1–F4 (E-017…E-020) VERIFIED; F2 (NFC) is the strongest "looks suspicious but is correct" answer. A1-EXP-001 (feasibility), A1-EXP-002/003 + VER-004: FLORES-200 devtest corpus (8 langs) validated, E-029–E-033 VERIFIED. Next: A3 design (preprocessing variants; IndicBERT access). H4/H5 wait for A3 approval.
Sections 1–6 below are the Phase 0 snapshot (written before any experiment ran); current findings
and statuses live in `EVIDENCE_LEDGER.md`. Items below marked MEASURED come from the recon scripts in
`submission/recon/` (outputs in `submission/recon/output/`). Everything else is a HYPOTHESIS or a
preliminary CALCULATION to be redone formally.

## 1. Inventory (starter kit, read-only)

| file | size | SHA-256 (integrity baseline) | content |
|---|---|---|---|
| `AI_Intern_Assignment_2026.pdf` | 125 KB | `4fe106a7…08c43f` | 4 pages: rules, Parts A–C, deliverables, scoring |
| `fertility.py` | 106 lines | `93528e33…e81d9d4` | tokens/word and tokens/char per corpus; gpt2 via tiktoken or `hf:<repo>` |
| `REPORT_v0.md` | 39 lines | `a461006b…b66437` | §1 tokenizer findings (gpt2, eng 1.27 / hin 7.45), §2 throughput claims |
| `bench/model_spec.md` | 41 lines | `1544a15f…67f2` | FLM-4B (28 L, d 3072, 24 Q / 8 KV heads, hd 128, fp16), 1× L4 24 GB, `gpu_memory_utilization` 0.92, overhead 1.6 GB |
| `bench/bench_log.csv` | 13 rows × 11 cols | `e6081ebf…98b89` | 7-row short sweep (P=512, G=256, bs 1–64), 6-row long sweep (P=3584, G=512, bs 4–48) |
| `corpus_sample/eng_sample.txt` | 10 lines, 458 B | `a9a232fd…73ed` | English, ASCII |
| `corpus_sample/hin_sample.txt` | 10 lines, 774 B | `8c3c6687…f4da` | Hindi, Devanagari, UTF-8 |

Full checksums: `shasum -a 256` output recorded in NOTEBOOK entry RECON-000.

## 2. Requirement map

| req | pts | what is asked | planned evidence | owner | output |
|---|---|---|---|---|---|
| A1 | 10 | ≥4 langs incl. eng, hin, 2 Dravidian; source documented; size, domain, preprocessing; "what it cannot tell you" paragraph | A1-EXP-001 fetch+verify+manifest | tokenizer-auditor | `partA/data/`, `partA/corpus.md` |
| A2 | 20 | code bugs, ≥1 conceptual flaw, ≥1 suspicious-but-fine item; each isolated, measured, direction+magnitude | A2-EXP-001 baseline repro, then one EXP per candidate (§3.1) | tokenizer-auditor → verifier | `partA/audit.md` |
| A3 | 12 | ≥2 tokenizers (≥1 multilingual/Indic-aware), ≥2 denominators, on A1 corpus; which single number drives routing/cost and why | A3-EXP-001 matrix with bootstrap CIs | tokenizer-auditor → verifier | `partA/analysis.md` |
| A4 | 8 | ≤1 page: headline numbers, routing rec, biggest caveat, one production metric | — | lead + user | `partA/memo.md` |
| B1 | 7 | exact KV bytes/token; max concurrent 4096-token seqs; arithmetic; check vs log | B1-CALC-001 | inference-auditor → verifier | `partB/answers.md` |
| B2 | 6 | anomaly in P=3584 sweep; mechanism via rows/cols; one change + predicted effect | B2-CALC-001 | inference-auditor → verifier | `partB/answers.md` |
| B3 | 4 | misread column; batch-24 long goodput two ways; what report should have said | B3-CALC-001 | inference-auditor → verifier | `partB/answers.md` |
| B4 | 3 | one counter confirming B2 + expected value | — | inference-auditor | `partB/answers.md` |
| C | 15 | ≤1 page: assumptions, BoE arithmetic, success metric w/ threshold, kill criterion w/ date, day-1 experiment | C-CALC-001 (arithmetic) | lead + user → verifier | `partC/memo.md` |
| — | graded | `NOTEBOOK.md` chronological incl. dead ends; `AI_USAGE.md` honest | ongoing | lead | root of `submission/` |
| Defense | 15 + gate | re-derive, live edits, counterfactuals | defense question bank | lead + quality-reviewer | `reports/defense_qbank.md` |

## 3. Initial findings

### 3.1 `fertility.py`: candidate issues (all HYPOTHESES until tested)

| id | line(s) | observation | hypothesis to test | planned experiment |
|---|---|---|---|---|
| H1 | 62 | `line.split(" ")` | Consecutive spaces create empty-string "words" (MEASURED in recon: eng line 7 and hin line 10 each contain a double space), and tabs/NBSP aren't split, so the word count is inflated and fertility deflated. | `split(" ")` vs `split()`, everything else fixed |
| H2 | 60 | `line.lower()` before encoding | We tokenize text that is never served. English acronyms and proper nouns (NASA, ISRO, GPU, MG Road) may tokenize differently in lowercase. Devanagari has no case, so this only moves the English side and therefore the ratio. Direction unknown. | with vs without `.lower()` |
| H3 | 64–67 | mean of per-line ratios | Short lines get equal weight, so the result differs from Σtokens/Σwords. Size unknown. | both aggregations |
| H4 | 63, 65 | `len(line)` = codepoints | "tok/char" divides by a script-dependent unit (Devanagari vowel signs and virama are separate codepoints), so per-char numbers aren't comparable across scripts. REPORT_v0 §1.2 reads 7.0× as confirming 5.89×. | codepoints vs grapheme clusters vs bytes per language |
| H5 | concept (54–67, 100–102) | tokens per **whitespace word** treated as a cross-language cost ratio | Words aren't a fixed amount of content across languages (Hindi splits postpositions out as words, Dravidian languages agglutinate). Cost per request scales with tokens per unit of **content**, so the parallel sentence is the honest denominator. *Candidate for the "conceptual" flaw.* | fertility ratio vs tokens-per-parallel-sentence ratio on FLORES |
| H6 | data, not code | the samples are described as "parallel line-by-line" | They aren't aligned (my gloss, needs human verification; table in NOTEBOOK RECON-001). Example: eng line 1 is about an airport, hin line 1 means "I really like morning tea". Any per-line cross-language comparison on these files compares different content. | human check of glosses + re-run on a truly parallel corpus |
| F1 | 33 | `add_special_tokens=False` | **Suspicious-but-fine candidate**: excluding BOS/EOS/CLS/SEP is correct for counting content tokens. Including them would add a constant per line and inflate short-line fertility. | with vs without special tokens on an HF tokenizer |
| F2 | 49 | NFC normalization | **Fine candidate**: canonical-equivalence normalization is correct. MEASURED in recon: both files are already NFC- and NFD-stable (nukta stored decomposed, U+092B+U+093C), so NFC is a no-op here. | delta = 0 on samples; demonstrate on a precomposed-nukta input |
| F3 | 21, 25 | `random` imported and seeded, never used | Dead code; harmless. | grep shows no use; outputs identical with the line removed |
| F4 | 45–47 | strip + skip blank lines | Probably fine; it also hides alignment breaks if blank lines carry meaning in a parallel file. | count lines before/after |

First experiment (A2-EXP-001): reproduce REPORT_v0's table exactly (eng 1.27 / 0.226, hin 7.45 / 1.579)
with the original script and gpt2. If it doesn't reproduce, that is itself a finding (tiktoken version?).

### 3.2 REPORT_v0 §1 claims to test

- "5.89× → 6× cost per request": cost follows tokens per request for equal content, not the ratio of
  tokens/word (H5). Testable in A3.
- "Two metrics agree, so the result is robust": 5.89 vs 7.0 is not agreement. Both share the same
  numerator and the same non-parallel inputs, so agreement wouldn't be independent evidence anyway.
- "Property of the script, not the tokenizer": falsifiable by an Indic-aware tokenizer on the same
  text (A3). Hindi (hin_Deva) vs Marathi (mar_Deva) is a same-script control.

### 3.3 Bench log (MEASURED in recon via `recon/bench_consistency.py`, unless labelled)

- 13 rows, 11 columns, 0 empty cells.
- `reported_tok_s` = (prompt_len + gen_len) × num_requests / wall_clock_s in all 13 rows, to ±0.2 tok/s.
  So it counts prompt tokens as throughput. Generated-token rate (gen × N / wall) for batch 24 long
  = **200.9 tok/s** vs reported 1607.4. Formal two-method derivation is B3.
- Long sweep, `bench_log.csv` file lines 13–14 (bs 32, 48; line 1 is the header): `preempted_seqs` 7 → 23, `kv_cache_util` 0.97,
  `wall_clock_s` 94.7 → 151.4, `ttft_ms_p50` 637 → 955, and `reported_tok_s` *falls* 1607 → 1384 → 1299.
  This is the B2 anomaly.
- Preliminary CALCULATION (redo in B1-CALC-001): KV bytes/token = 2 × 28 × 8 × 128 × 2 B = **114,688 B**
  (112 KiB). Pool = 24e9 × 0.92 − 8.4e9 (weights) − 1.6e9 = 12.08e9 B, i.e. 105,329 tokens, i.e.
  **≈25.7 sequences of 4096**. Note 3584 + 512 = 4096 exactly. With decimal GB this reproduces the logged
  `kv_cache_util` (bs16 → 0.622 vs 0.62; bs24 → 0.933 vs 0.93; short bs64 → 0.467 vs 0.47). The GiB
  reading gives 0.553 / 0.830 / 0.415, which doesn't match. The number running concurrently in the
  preempted rows, 32 − 7 = 25, is consistent with ≈25.
- **Oddity 1**: `e2e_ms_p95` > `wall_clock_s` in 12 of 13 rows. If all requests start together and the run
  ends when the last finishes, no request's latency can exceed the wall clock. Unexplained (client-side
  timing? different clocks?). Keep conclusions independent of this column until explained.
- **Oddity 2** (CALCULATED bound): `ttft_ms_p50` stays ≈ 0.5 s from bs 4 to bs 24 in the long sweep, while
  total prefill work grows 6×. 24 × 3584 tokens × 2 × 4.2e9 FLOP ≈ 7.2e14 FLOP, i.e. ≈ 5.97 s at the
  121 TFLOPS peak (corrected 2026-12-14 from "≥ 6 s"; see EVIDENCE_LEDGER change log). A median of 0.5 s implies most requests did not wait for all prefills. Possible
  explanations: prefix caching of identical prompts, chunked prefill scheduling, or a synthetic log.
  Open question for B2; no claim yet.
- Engine: spec keys (`max_model_len`, `gpu_memory_utilization`) match vLLM's names. The engine is
  never named, so "vLLM" is ASSUMED.

### 3.4 Part C first-pass constraints (no recommendation yet)

- The reviewer covers 2 of the 6 languages (hin, kan). Tamil, Telugu, Bengali, and Marathi get no
  native human evaluation, which is the binding constraint for any path.
- Reviewer budget ≈ 10 h/week × 3 weeks to launch review = 30 h total (CALCULATED; confirm whether
  week 3 counts).
- No API budget, so synthetic "casualized" data must come from an open model on the single A100.
- The ≤1B rewriter adds a second model to the serving path (latency + memory) and its own
  per-language quality risk.

## 4. Environment

| item | finding |
|---|---|
| OS / arch | macOS 26.6.2, arm64 (Apple Silicon). No NVIDIA GPU, so Part B stays analytic. |
| Python | system `python3` = **3.15.2**. Tokenizer wheels (`tokenizers`, `tiktoken`) may not exist for 3.15 yet. `/opt/homebrew/bin/python3.11` and `uv` are available. |
| packages | none of tiktoken / transformers / tokenizers / sentencepiece / regex / pytest installed |
| disk | 24 GiB free (88% used). FLORES-200 ≈ 25 MB tarball; tokenizer files are a few MB each; no model weights needed for Part A. |
| network | huggingface.co reachable |
| HF cache | `Qwen/Qwen2.5-0.5B-Instruct`, `unsloth/medgemma-4b-it` present |
| git | not a repository |

Proposed setup (awaiting approval): `uv venv --python 3.12 submission/.venv`, then
`uv pip install -r submission/requirements.txt`. No torch; tokenizers load without it.

## 5. Risks and unresolved questions

| risk / question | impact | mitigation |
|---|---|---|
| The production ("FLM-4B", 128k vocab) tokenizer isn't provided | A3 can't measure *our* tokenizer, so routing advice rests on proxies | Use a modern 128k–200k-vocab proxy (o200k_base; Llama-3-class if accessible) and state the gap in A4 as a caveat |
| Wrong "suspicious but fine" call | −5 per unverified flaw | Every candidate gets an experiment; the verifier attacks each before inclusion |
| FLORES access: `openlanguagedata/flores_plus` is gated on HF; the original Meta tarball may have moved | A1 blocked | Check both; IN22 (AI4Bharat) as a fallback |
| FLORES domain = formal Wikimedia text translated from English | Misses chat style, Hinglish/code-mixing, romanized Indic | Write it into the A1 "cannot tell you" paragraph; optionally add IN22-Conv as a conversational check |
| Grapheme counts depend on Unicode version (Indic conjunct rule GB9c, Unicode 15.1) | Denominator shifts between library versions | Pin `regex`; record its Unicode version in `run.json` |
| Bench oddities (e2e > wall; flat TTFT) | Could undercut a B2 mechanism that relies on them | Base B2 on the self-consistent columns (wall, preempted, kv_util, reported) and report the oddities |
| Hindi glosses in H6 are AI-produced | Wrong gloss = false claim | User verifies before H6 enters any deliverable |
| 10 h timebox | Over-building | Gate per phase; three airtight A2 claims over many weak ones |

Questions for the user:
1. Approve the env setup (Python 3.12 venv via uv, packages in `requirements.txt`)?
2. Corpus: FLORES-200 devtest (1012 sentences/lang). Languages: eng, hin, kan, tam (required) + tel,
   mal (Dravidian breadth) + mar (same script as hin, a control for the "script" claim) + ben (Part C
   coverage)? Source: gated `flores_plus` (needs your HF login) or the original tarball?
3. Tokenizers: gpt2 (baseline), o200k_base (modern BPE), xlm-roberta-base (multilingual SentencePiece),
   plus one Indic-aware (sarvam-1 or MuRIL, depending on gating)?
4. Can you read Devanagari well enough to verify the H6 glosses?
5. `git init` the workspace so chronology is provable? (Commits only when you say so.)

## 6. Roadmap and gates (≈10 h budget)

| order | step | est. | gate |
|---|---|---|---|
| ✅ | Phase 0 recon + workspace | 1 h | **Gate 1: approve env, corpus, tokenizers** |
| 1 | Env setup, record versions | 0.25 h | |
| 2 | A2-EXP-001 reproduce REPORT_v0 table | 0.25 h | stop if it doesn't reproduce |
| 3 | A2-EXP-002…: isolated tests H1–H4, F1–F4 on samples | 1.5 h | verifier pass |
| 4 | A1 corpus build + manifest + caveats | 1 h | |
| 5 | A2 H5 (conceptual) on FLORES; A3 matrix + CIs | 1.5 h | verifier pass; **Gate 2: Part A review** |
| 6 | A4 memo | 0.5 h | |
| 7 | B1–B4 scripts + tests + answers (can run parallel to step 4–5) | 1.5 h | verifier pass; **Gate 3** |
| 8 | Part C memo with user | 1.25 h | verifier on arithmetic; **Gate 4** |
| 9 | Quality review, defense question bank, final repro | 1 h | **Gate 5: hand-in** |

File ownership and agent roles: `submission/AGENTS.md`.
