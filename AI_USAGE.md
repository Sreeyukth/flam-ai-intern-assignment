# AI usage

Honest log of where AI helped and where it misled. Updated in the same session as the work.

## Summary (added 2026-12-16, PROC-007)

- **What AI did.** Claude Code (Opus 5.5) wrote most scripts, tests and first drafts, and ran the experiments.
  Blind research-verifier subagents re-derived the main claims with their own code (VER-001 to VER-014). The
  user approved the A3 methodology (`A3_DESIGN.md` §10) and the decimal-GB convention (Part B); commits are made
  only on the user's instruction. On 2026-12-16 the user accepted all Part C ASSUMED inputs as their own
  assumptions, including the planning values and the Letter 11 pt one-page rendering (the items listed under
  "Still needing human judgment" in the Part C entries below).
- **Where it misled** (each caught and logged below):
  - Facts written from memory: FLORES domains given as "Wikijunior" (the metadata says wikibooks); "13 of 19"
    and "307" in the A3 design (recounts: 17 and 317); expected test values for E-017 typed from memory.
  - Wording broader than the evidence, caught by blind verifiers: "≥ 0.844 under any dependence" (E-078),
    "324 from 54/h" (E-079), and E-082's "≤ 0.10%" and unqualified "SentencePiece" (VER-014).
  - A VERIFIED row with a wrong range: gpt2 "0.99–1.00 tokens per byte" on Dravidian text (Kannada is 0.979;
    corrected in A4-001).
  - Tool hazards: `\uXXXX` escapes written as invisible literal characters; a shell variable named `path`.
- **Human checks.** The unticked boxes below are checks the user has not recorded as done. The one claim that
  rests on language judgment, E-004 (the starter samples are not parallel), stays a HYPOTHESIS.

## Tools

| tool | model | used for |
|---|---|---|
| Claude Code (VS Code extension) | Claude Opus 5.5 (`claude-opus-5-5`) | reconnaissance, workspace setup, scripts, drafting; acts as "lead" with specialist subagents defined in `../.claude/agents/` |

## Log

### 2026-12-14: Phase 0 (reconnaissance + workspace setup)

**What Claude did**
- Read the PDF and all starter files; wrote `recon/inspect_corpus.py` and `recon/bench_consistency.py`
  (stdlib only) and ran them.
- Drafted `CLAUDE.md`, `AGENTS.md`, the four subagent definitions, `.claude/rules/*`,
  `reports/phase0_recon.md`, this file, and the RECON entries in `NOTEBOOK.md`.
- Proposed the candidate list of `fertility.py` issues (H1–H6, F1–F4). These are **hypotheses only**;
  none is claimed as a bug yet.

**Needs human verification (owner: me, the user)**
- [x] Hindi glosses in NOTEBOOK RECON-001 (the "corpora are not parallel" observation rests on them). Checked
  2026-12-16: all 10 judged correct (`reports/human_review/E-004_review_sheet.csv`, column B1).
- [ ] Preliminary KV arithmetic in RECON-004: re-derive by hand before the defense.
- [ ] That I can explain every H/F candidate in `phase0_recon.md` §3.1 without notes.

**Claude suggestions I have not accepted yet**
- Adding mar_Deva as a "same script" control and ben_Beng for Part C coverage (pending my decision).
- The tokenizer shortlist (pending my decision).

**Errors / corrections so far**
- Recon report: a checksum was pasted at full length in a truncated column, and a CSV row reference
  mixed file lines and data rows. Claude caught and fixed both before hand-off.
- Not an AI error, but a trap worth noting: shell `wc` miscounted Hindi words and characters
  (locale/byte issue, see RECON-001). Counting is done in Python with explicit definitions.

### 2026-12-14: Environment + A2-EXP-001

**What Claude did**
- Created the Python 3.12 venv, installed and froze dependencies (`requirements.lock`).
- Wrote `tools/run_logged.py` (experiment harness) and its two tests.
- Ran A2-EXP-001 and checked the output against REPORT_v0 by regex, not by eye.
- Explained how GPT-2 is used: tokenizer only (tiktoken BPE files), no model weights.

**Human verification**
- [x] Re-run A2-EXP-001 myself with a new ID (e.g. `A2-EXP-001-r2`) and confirm the same numbers. Done
  2026-12-16: `partA/results/A2-EXP-001-r2`, stdout byte-identical to A2-EXP-001, same input hashes.
- [ ] Be able to explain byte-level BPE and why Devanagari gets ~3 bytes per codepoint.

### 2026-12-14: A2-EXP-002 (H1, split(" "))

**What Claude did**
- Wrote the prediction before the run; created the one-line variant and `partA/scripts/compare_variants.py`
  (loads the original and the variant as modules, so the comparison runs the real code).
- Checked the measured deltas with a second method (raw token counts + formula).

**Where AI got it wrong**
- Claude's first run command failed: it passed shell flags via an unquoted variable, which zsh
  doesn't split. It also exposed a harness gap (empty results dir on launch failure). Claude
  documented the failure (`results/A2-EXP-002a/FAILED.md`) and fixed the harness, with a regression test.

**Human verification**
- [ ] Re-derive Δ = t·(1/b − 1/a)/N by hand for eng line 7 (t=10, a=8, b=7, N=10).

### 2026-12-14: A2-EXP-003 (H2, .lower())

**What Claude did**
- Wrote the prediction before the run, including a low-confidence direction (lowercasing raises GPT-2
  token counts), which held. Wrote `partA/scripts/case_token_diff.py` to show token pieces.
- Pointed out the pattern: H1 and H2 both bias *against* the report's conclusion, so they can't be
  why the headline is wrong.

**Human verification**
- [ ] Re-derive Δfert = −(1/7 + 1/8 + 1/11)/10 by hand; know which 3 words split (Thursday, NASA, GPU).
- [ ] Be ready for the counterfactual "what if the tokenizer were uncased?" (answer: zero effect).

### 2026-12-14: Verification protocol (PROC-001)

**What Claude did**
- At my request, wrote the Independent Verification and Evidence Integrity Protocol into the root
  `CLAUDE.md` and merged the old four evidence labels into its six statuses (one source of truth).
- Created `reports/EVIDENCE_LEDGER.md` and assigned statuses to existing findings. Nothing is VERIFIED
  yet, because no verifier pass or regression test has run.
- Updated `AGENTS.md` (blind verifier brief; verdict → status mapping) and all four subagents.
- Fixed an inconsistency Claude had introduced: `AGENTS.md` assigned `partA/scripts/` to the tokenizer
  auditor while the lead was writing there. The rule now matches practice.

**Where AI got it wrong**
- The recon report rounded a compute bound up ("≥ 6 s"; the exact value is 5.97 s). Claude caught this
  while building the ledger, and the correction is logged in the ledger change log and PROC-001.

### 2026-12-14: Regression tests + verifier pass (VER-001)

**What Claude did**
- Wrote 8 regression tests for E-008/E-009 and ran a mutation check showing they detect the bugs.
- Ran the `research-verifier` subagent blind, then re-checked each of its new claims with separate code
  rather than accepting them on trust.

**Where AI got it wrong (caught by the AI verifier, confirmed by re-running code)**
- Claude (lead) wrote the corpus token as " NASA" (with a leading space). It is line-initial `NASA`.
  The test used the wrong form too; fixed.
- Claude over-claimed E-009 as a "bug" in text that is "never served". The code comment shows
  lowercasing was deliberate, and no source shows production traffic is cased. Reworded to
  "deliberate but invalid for the serving-cost purpose, one-sided".
- Claude's E-008 wording ("wherever spaces repeat") was imprecise and implied `split()` gives *the*
  corrected value; whitespace collapsing is an equally valid fix (5.973×).

**Human verification**
- [ ] Read VER-001 and be able to answer both "breaking questions" in it without notes.
- [ ] Explain why VERIFIED here rests on executed code and tests, not on two AIs agreeing.

### 2026-12-14: A2-EXP-004 (H3) + VER-002

**What Claude did**
- Derived the identity P − M = Cov(u, t/u)/ū before running; built an isolated variant (aggregation only)
  and an independent re-implementation; wrote 5 regression tests (mutation-checked).
- Ran the verifier blind, then re-checked its new claims; refused to enter one verifier number that
  could not be reproduced (fragment experiment, unspecified procedure).

**Where AI got it wrong**
- Claude's prediction "< 2% per language" missed: eng tok/char moved −2.06%.
- Claude's draft claim implied "pooled is what cost needs" without stating the assumption behind it,
  and did not scope the direction to gpt2. With Qwen2.5 the sign flips (verifier finding, re-checked).
- Claude's punctuation-overhead hypothesis was only partly right: punctuation explains part of the gap.
- Claude typed "4 VERIFIED" in a notebook entry where the ledger has 3; caught before commit and fixed.

**Human verification**
- [ ] Be able to prove P − M = Cov(u, f)/ū on a whiteboard (three lines; see VER-002).
- [ ] Explain why the per-line mean is a fine statistic but the wrong one for a cost claim.

### 2026-12-14: A2-EXP-005…008 (F1–F4, "looks suspicious but is fine" candidates)

**What Claude did**
- Pre-registered a hypothesis per candidate, built single-change variants (5 in total), built two
  synthetic inputs (precomposed nukta; inserted blank line) with scripts that assert what they changed,
  and ran every comparison through the logging harness.
- Re-derived every delta with separate code (raw tiktoken plus hand formulas); wrote 18 tests, each
  mutation-checked where the test pins a behaviour.
- Added an opt-in `--own-tokenizers` flag to `compare_variants.py` (needed for F1, where the variant
  changes `load_tokenizer` itself). The H1 regression was re-checked after the change.

**Where AI got it wrong**
- Claude typed the expected values for the E-017 corpus test from memory, at 6 decimals. Two of three
  were wrong (5.887136 vs the recorded 5.887148). The test failed, and the values were replaced with
  those in `results/A2-EXP-005d/special_tokens.json`. Lesson: test constants are copied from recorded
  output, never retyped.
- Claude passed `--out /dev/null` to a script that refuses existing paths, so A2-EXP-006c failed. It is
  documented in `FAILED.md` and was re-run as 006c-r2.
- Claude predicted tok/char would rise for both languages without strip (F4a). Hindi's fell 1.25%:
  (t+1)/(c+1) moves toward 1, and Hindi's ratio is above 1. The sign should have been derived.

**Human verification**
- [ ] Explain why NFC picks the *decomposed* nukta form (composition exclusions) and what that costs gpt2.
- [ ] Explain why F4a's numbers equal F1's k=1 numbers (both add one constant token per line).

### 2026-12-14: A1 feasibility (A1-EXP-001) and E-004 review export

**What Claude did**
- Checked corpus and tokenizer access through metadata only (HEAD, HF API, official READMEs). Downloaded
  tokenizer files only (XLM-R 8.7 MB, o200k_base 3.6 MB), at pinned revisions with hashes recorded.
- Traced IndicBERT's accent handling to the installed transformers source and to AI4Bharat's own readme,
  then demonstrated the effect with the same normalizers.
- Exported the E-004 sentence pairs and the AI glosses verbatim for the user's review (script-generated,
  byte-checked against the sample files).

**Where AI got it wrong**
- `inspect_tokenizers.py` assumed contiguous token ids; o200k_base has gaps, so the first run crashed
  (A1-EXP-001, FAILED.md).
- Claude first looked for the IndicBERT GitHub readme at the old repo path (redirected; file named
  `readme.md`, not `README.md`). Two 404s before finding it; no claim depended on it.

**Human verification**
- [x] Review `reports/human_review/E-004_hin_eng_review.{md,csv}` (Hindi glosses are Claude's). Done 2026-12-16
  through `E-004_review_sheet.csv` (same rows and glosses; own judgments in Part A recorded before the glosses were shown).
- [x] Log in to Hugging Face and accept the `ai4bharat/indic-bert` terms (gated), if IndicBERT is to be used.

### 2026-12-14: A1-EXP-002/003 (FLORES corpus) + VER-004 + PROC-002

**What Claude did**
- Downloaded the official tarball (harnessed), built `prepare_flores.py` (raw / working / nfc kept apart,
  manifest + validation), wrote 41 corpus tests, checked every result through a second implementation
  (system tar, `wc`, Rust NFC), ran a blind verifier and reproduced its new findings.
- Redacted the home-directory path from 41 result files (PROC-002) and made the harness redact at write time.

**Where AI got it wrong**
- SOURCES.md listed the FLORES domains as "Wikinews, Wikijunior, Wikivoyage", attributed to the README;
  it was written from memory. The metadata says wikibooks, not Wikijunior. Corrected.
- `pearson()` crashed on zero variance (caught by a new unit test; no effect on outputs, re-run verified).
- Three test expectations were wrong (CR/TAB are also control characters; "हि GPU" is 2/5, not 3/6).
- In A1-EXP-003 the CSV-escape detector and the multi-space regex had definition errors, found by
  comparison with the verifier; re-run as -r2.
- Claude's alignment wording ("line i is the same sentence") claimed more than the statistics show; the
  verifier showed an adjacent swap would be missed. Scoped.
- Claude missed the CSV quote escaping, the ZWSPs and the URL clustering; the verifier found them.

**Human verification**
- [x] Decide A3 preprocessing variants (raw vs NFC; CSV un-escaping; edge/double-space handling).
- [x] Git history rewrite: user decided no (2026-12-14); earlier local commits keep the home path, current files are redacted.

### A1 commit preparation (2026-12-14)
- Claude implemented the user's pre-commit changes in `prepare_flores.py` (LF-only writes, read-only `working/` and `nfc/`, BOM check simplified, `--rebuild-working`) and the tests for them.
- Claude wrote two needlessly convoluted lines in the regeneration test (a no-op `and False` filter, a redundant path ternary); simplified before commit, tests re-run.
- Human decisions: exclude `working/` from git; no history rewrite.

### A3 design and preprocessing audit (2026-12-14)
- Claude wrote `preprocess.py`, `preprocess_audit.py`, `tokenizer_probe.py`, `config/a3_spec.json`, `A3_DESIGN.md` and `test_a3_preprocess.py`.
- **Wrong AI assumptions, caught by its own checks:**
  - It assumed the five operations commute; the audit showed csv_decode × trim_edges do not.
  - It assumed one CSV decode is enough (as in A1's E-034); 23 lines were escaped twice.
  - Its first excerpt renderer showed ordinary spaces at excerpt cuts as edge spaces.
  - `read_sentences` used `read_text`, whose universal newlines silently hide CR, so its CR check could never fire; a new test caught it.
  - It expected every operation to lower token counts; NFC raises them for hin/ben, and trimming a leading space raises o200k counts.
  - While writing the design doc it quoted "13 of 19" Telugu ZWSPs after virama and "307" escaped lines from memory; a recount gives 17 and 317, and the doc is corrected.
  - It drafted a notebook line claiming a probe hypothesis was written before the dry run; that was not true, and it was corrected before saving.
- A test name mislabelled E-035 as E036 (from A1); renamed.
- **Human decisions pending:** Q1–Q6 in `A3_DESIGN.md` §10.
- After VER-005:
  - Claude's Hindi probe string had a Latin `e` (typo for U+0947).
  - Its prediction "S5 leaves XLM-R totals at 0" was wrong (tel −4).
  - Invisible characters had been written literally into source code.
  - Its first fix escaped ordinary Kannada vowel signs too and had to be narrowed.
  All are corrected, re-run (A3-EXP-001-r3, A3-EXP-002-r4) and logged.
- User refinements to the A3 design (2026-12-14), all implemented as specified:
  - S6 contrast and S2 relabelled;
  - csv_decode capped at depth 2 with strict per-layer validation;
  - user wording for edge spaces ("input-cleaning policy; cause not established") and NFC ("canonically equivalent; rendering equivalence not tested") replaces Claude's earlier claims ("edge spaces carry no content", "NFC never changes what is displayed"), which overstated what was shown;
  - numpy pinned.

## A3 benchmark (A3-EXP-004), 2026-12-14

- **Tool:** Claude Code (Opus 5.5) as lead; research-verifier subagent for VER-006.
- **What Claude implemented:** `a3_benchmark.py`, `a3_bootstrap.py`, `a3_crosscheck.py` (independent
  route), `mojibake_check.py`, `test_a3_benchmark.py` (18 tests); numpy added to the harness's
  recorded packages. Methodology unchanged from the user-approved design at `6fc74c8`.
- **Claude's prediction that failed:** gpt2 parity ≤ 15 for every Indic language (tam 15.53,
  mal 15.16). Recorded as failed, not revised.
- **AI errors, all caught and logged:**
  - Claude's file-writing tool turned `\uXXXX` escapes into literal characters (U+00A0, U+FFFD, U+200B)
    in three files. They were converted back with an AST check that the strings are unchanged, and the
    two affected runs were repeated.
  - The mojibake scan pattern `â€.?` displayed one extra letter per match (004d superseded).
  - The percentile level came out as 2.5000000000000022 (caught by a unit test).
  - The first test set missed one mutant (normalizer insertions); a test was added.
- **Found by running, not suggested:** the mojibake line (E-044) and XLM-R's ZWNJ/ZWJ rewriting
  counts (E-045). Both surfaced in the benchmark's own normalizer report.
- **Needs human verification:** none of these claims rests on language judgment. The open human
  checks are still E-004 (Hindi) and Q6 (Telugu rendering).
- **VER-006 corrections accepted (verifier right, Claude's wording too broad):**
  - E-045 counted all XLM-R normalizer changes as ZWNJ/ZWJ changes (kan 291 → 289, tel 155 → 139).
  - E-044's "≤ 0.011%" did not name the repair it assumed.
  - E-042 quoted a seed-dependent range as fixed.
  All three were re-derived by the lead before the ledger changed.
- **The escape-to-literal tool behaviour recurred** in the new live test: `\u200c` was written as the
  invisible character. It was fixed the same way (AST-checked). This is a standing hazard: any `\uXXXX`
  in Claude's tool input arrives as the literal character, so every new file is now scanned for
  invisible characters before use.

## A4 recommendation memo, 2026-12-14

- **Tool:** Claude Code (Opus 5.5) as lead; quality-reviewer subagent for the memo audit.
- **What Claude implemented:** `partA/memo.md`, `partA/A4_evidence_map.md`,
  `scripts/a4_memo_numbers.py` (computes every A3-derived string in the memo from the committed
  results) and `tests/test_a4_memo.py` (4 tests, mutation-checked).
- **AI errors caught:**
  - By Claude's own script: VERIFIED row E-042 said gpt2 spends 0.99–1.00 tokens per byte on
    Dravidian text; Kannada is 0.979. Corrected in the ledger with a change-log row (A4-001).
  - By the reviewer, in Claude's draft: an unsupported causal claim ("vocabulary size does not
    determine parity", from three monotone points); E-009 and E-014 called "code defects"; a
    direction claim taken from a MEASURED row; the memo running over one page.
  - Claude dropped a 29-token chat-template figure (E-026) once it found that no stored run backs it.
- **Not adopted:** the reviewer's own per-sentence spread figures, which no stored run produced.
- **Needs human judgment:** the routing recommendation and the 10% alarm threshold are engineering
  judgment, labelled as such in the memo. E-026's status is a decision for the user.
- **E-026 follow-up (same day, at the user's request):** Claude re-ran the chat-template count with
  stored outputs (A2-EXP-009a/b/c), wrote an independent route and 7 tests, and sent the claim to a blind
  verifier (VER-007). The verifier refuted Claude's wording, not the number: "fixed" fails for content
  that starts with a newline (28), and "per request" fails once there is a system message (13), more
  turns (+5 each) or tools. Claude re-derived each counterexample before adopting the scoped wording.
  The verifier also disclosed a side effect: a first attempt wrote, then deleted, 21 `.pyc` files in
  the system Python's site-packages.
- **Invisible characters:** two literal format characters left by the escape hazard (one each in
  NOTEBOOK.md and AI_USAGE.md) were replaced by visible escapes (PROC-003).

## Part B, B1 (capacity), 2026-12-14

- **What Claude implemented:** `partB/scripts/capacity.py` (route 1, parses the spec),
  `partB/scripts/log_check.py` (prediction vs all 13 runs), `partB/calculations/independent_check.py`
  (route 2: exact fractions; capacity from the log alone) and `partB/tests/test_b1.py` (12 tests).
  The hand derivation is in NOTEBOOK B1-CALC-001.
- **AI errors caught:**
  - Route 2 first converted the weights to GiB, so its GiB capacity (113,096) disagreed with route 1's
    (118,497). The weights are a byte count. The disagreement between the routes exposed it.
  - Claude's mutation check left a stale `__pycache__` file behind: the GiB mutant was the same length as
    the original line. That made 3 tests fail on correct code until the cache was cleared. Mutation checks
    now run with bytecode caching off.
- **Assumption approved by the user:** decimal GB. The log supports it: 11/11 utilisation matches, against
  3/11 for GiB.
- **B3 (same day):** Claude wrote `partB/scripts/goodput.py` (route A, plus a check of five candidate
  formulas), `partB/calculations/goodput_check.py` (route B, which never reads the wall clock) and
  `partB/tests/test_b3.py` (20 tests, including 5 deliberately wrong goodput formulas). Claude's plan had
  called N/ITL an upper bound on goodput. The data refuted that at bs1 (23.0 < 23.4), so it was dropped as
  evidence and logged (E-052).
- **B2 (same day):** Claude wrote `partB/scripts/b2_anomaly.py` (route 1), `partB/calculations/b2_check.py`
  (route 2, Fractions and numpy.polyfit) and the B2 tests. **An overclaim corrected by the blind verifier
  (VER-008):** Claude's first B2 statement said KV-cache exhaustion and preemption explain the whole
  throughput decline after batch 24. The verifier pointed out that Claude's own two-wave model predicts
  200.9 tok/s at N=48, no drop at all, so the capacity mechanism explains the N=32 drop but not the 29.1 s
  excess at N=48. The cap-24 gain (+23.8%) is therefore a conditional prediction, not a supported one. The
  verifier also found that the 13/13 preemption match does not discriminate between unit conventions, that
  "two independent routes" in B3 share one time base, and that `e2e_ms_p95` looks generated. Claude
  re-derived every new number before accepting it. Two of Claude's own test constants were wrong on the
  first run (0.9725 typed for 0.9722; 299.9 from a rounded input, 300.0 unrounded); the tests caught both.
- **B4 (same day):** a web-fetch subagent read vLLM's metric definitions (V1 main, v0.6.6, docs); the record
  is in `partB/sources/`. Claude wrote `partB/scripts/b4_metric.py`, `partB/calculations/b4_check.py` and
  `partB/tests/test_b4.py`. **Claude's error, caught by the blind verifier (VER-009):** Claude predicted the
  running gauge would sit flat at 25 during wave 1. That is impossible given the CSV: 25 full sequences use at
  most 102,400 of ~105,329 tokens, so the recorded preemptions mean at least 26 were running. Claude
  re-derived the corrected shape (a peak of 26–29 stepping down to 25) by two routes before accepting it, and
  kept the first runs as superseded. Claude also repeated an earlier shell mistake (an unquoted variable in a
  zsh loop); the command failed before running and was re-run written out.
- **Part B answers (same day):** Claude drafted `partB/answers.md` and `partB/tests/test_answers.py`. A
  quality-reviewer subagent found three blocking errors in Claude's draft:
  - a B1 row relabelled "N − preempted_seqs" as "resident when preempting", contradicting B4;
  - "295" where the value rounds to 294 (a double rounding);
  - two numbers ("+31%", "424") from the verifier's unpublished scratch model.

  It also found that B4 exceeded "one paragraph". Claude re-derived each finding before fixing it. No
  analysis or method changed.
- **Part C research and decision (2026-12-14):** Claude launched three research subagents that read primary
  sources and wrote `partC/sources/S1`–`S3`, plus a fetch of vLLM's prefix-caching docs (`S4`); Claude
  spot-checked their headline figures against the quoted passages. Claude wrote `partC/calculations.py`,
  `check_independent.py`, `config/c_inputs.json`, the tests and the four documents. Errors, all Claude's and
  all caught before use: omitted the output-logits memory (full fine-tuning moved from "tight" to up to
  101 GB); predicted prompting would be cheap (few-shot costs about 30% concurrency without prefix caching);
  listed Hada et al. as Indic judge evidence in the research brief (it has no Indian language); one wrong
  hand value in a test; three wrong ranges in drafts (token range, concurrency range, reviewer hours). No
  model was trained, prompted or evaluated. The research agents' agreement with Claude is not evidence; the
  quoted sources and the two calculation routes are.
- **Part C verification, quality review and correction pass (2026-12-14):** Claude ran a blind research-verifier
  agent (VER-010, `partC/verification_report.md`) and a separate quality-reviewer agent
  (`partC/quality_review.md`), then, with the user's approval, applied the corrections (C-FIX-001,
  C-CALC-003/004, C-DEC-002): new decision rules, corrected arithmetic, the memo renamed to `memo.md`, ledger
  rows E-065 to E-075. The rules were designed by Claude from exact binomial operating characteristics, not
  copied from the reviewer; the user asked for them to be tested against five candidate types, which they
  now are (`test_E073_*`). What the agents found that Claude had got wrong: Tamil has a documented ≤1B
  conversational model (Minmini-1B), so "none" was false; full fine-tuning fits 80 GB with 8-bit Adam; the
  logits buffer was undercounted (4 B instead of 10–14 B per element); the meaning-bound sample sizes
  allowed fractional flags; the review window was cut to 2–2.5 weeks without saying so; the 28 ms latency
  floor was quoted as typical; prefix caching's reference counting was in the source and Claude missed it;
  the old day-3 kill almost never fired on a useless prompt; a merged adapter contradicted the plan to leave
  four languages unchanged. Claude's own errors in this stage: the first `curl` of the vLLM design page
  omitted `-L` and saved an empty file (re-fetched; the copy used is 140,732 bytes); in the VER-010 notebook
  entry Claude wrongly "corrected" 15.8 s to 15.7 s (correct: 365.44 × 0.0431 = 15.75; fixed by CORR-001);
  the verifier quoted 43.48 ms as the minimum ITL, the true minimum is 43.1 ms; one typed test constant
  (0.0226 instead of 0.0234); two mutation commands that silently did not apply; wrong test counts in a
  notebook entry, fixed the same session. Human verification still needed: the user's judgment on the
  ASSUMED targets (65% wins, 2% flags, 5% cap, 0.35 margin, 10% cost budget), and the product decision on
  code-mixing. Agreement between the agents and Claude is not evidence; the executed binomials, the two
  calculation routes and the tests are.
- **Part C final verification (2026-12-14, VER-011):** Claude ran a blind research-verifier agent on E-073 to
  E-075, the memory headroom and the memo, re-derived each disputed number itself, and wrote
  `partC/render_memo.py` to print the memo. The agent's findings that held up: a mislabelled revision-1
  comparison, a saw-toothed power curve that moves one tier rate from 52 to 53/h, an infeasible "day 5"
  deadline, "at least one language" misquoted, LoRA-high labelled with the wrong sequence length, "full FT
  fits only with 8-bit Adam" contradicted by the AdamW low value, and an invalid G5 test. The agent rated the
  revision-1 issue Critical because it could not see which rule revision 1 stated; the notebook shows the
  number is right and the label wrong. Claude's error: a relative LibreOffice profile path that hung the first
  render run. No corrections applied yet; the user reviews them first.
- **Part C correction pass (2026-12-15, C-FIX-002):** with the user's approval Claude applied VER-011's D1–D14:
  code in `calculations.py` and `check_independent.py` (pass probability at the affordable n instead of a
  minimum n, exact one-sided sample sizes, selection effect, G5a/G5b, chunked-loss memory and headroom),
  six new config inputs, 11 new or extended tests, rewritten memo, decision, comparison and review text,
  ledger rows E-065 to E-075 reworded and E-076/E-077 added as REJECTED, and `memo.pdf` (C-RENDER-002).
  Claude chose to test tier feasibility with the joint wins-and-flags probability; that found one thing
  VER-011 had not (the no-adapter tier fails at 38–39/h). Claude's errors in this pass: one failed edit
  string, a ValueError for small n in the saw-tooth scan, a 52 s test suite (cached), meaning-only
  probabilities 0.784/0.758 first quoted where the joint 0.782/0.756 apply, a first memo draft at 97% page
  fill. All caught before the final checks. Still needing human judgment: every ASSUMED target and the
  choice of renderer for the one-page rule. No model was trained, prompted or evaluated.
- **Part C final blind verification (2026-12-15, VER-012):** a research-verifier agent re-derived Part C with
  its own code and primary sources (`partC/final_blind_verification.md`). It refuted no number. It found one
  Major wording error made by Claude: "pass probability 0.88" omits the repeat and script gates. It also found
  14 Minor ones, several introduced in Claude's own C-FIX-002 pass (a wrong fit-table cell, a memo tier
  sentence that dropped the 20/h tier, the E-066 low-case rank). Claude re-checked each disputed point
  before recording it; no correction applied yet.
- **Part C final correction pass (2026-12-15, C-FIX-003):** Claude applied VER-012's §C corrections.
  - **Probability model:** the success metric's pass probability now covers all four gates (0.849 if
    independent, ≥ 0.844 Bonferroni bound, used for planning).
  - **Tiers:** re-derived on the complete metric: 53 / 44 / 26 / 22 per hour; previously 53 / 37 / 26 / 20.
  - **Two design choices Claude made in this pass, disclosed for human judgment:**
    - the script gate checks 2,000 automatic replies instead of the 324 judged ones;
    - each tier's final n is the largest affordable n that meets 0.8.
  - **Claude's errors in this pass:**
    - a test constant typed as 0.799 (true 0.798);
    - memo wording that put 78 GB "inside" the 10% margin, when it is over it;
    - the 101.79 ms latency attributed to the wrong bench run (48 instead of 32 requests).

    All three were caught before the final checks, the last by reading the bench log and now pinned by a
    test.
  - **Statuses:** Claude kept E-073 and E-074 CALCULATED rather than promote them, because the new values
    have had no blind check.
  - **Still needing human judgment:**
    - the planning values (repeat agreement 0.85, script correctness 99.5%);
    - the renderer for the one-page rule;
    - whether to redact the home path in the VER-012 report.

  No model was trained, prompted or evaluated.
- **Path redaction (2026-12-15, PROC-004):** at the user's instruction, Claude replaced the one absolute home
  path in the VER-012 report (line 127) with `[REDACTED_HOME]`, changing nothing else (diff shows one line).
  - **When it was found:** the path was first flagged in the C-FIX-003 final scan, after the report had been
    written.
  - **Full scan:** a scan of all 521 submission files found no other home path, email or secret. Claude
    reported, without changing, 7 machine temp paths (numeric user ID only) and two FLORES sentences that
    contain a common surname.
- **Part C blind verification of E-073/E-074 (2026-12-15, VER-013):** a research-verifier agent
  re-derived the four-gate probability and the reviewer tiers with its own exact-arithmetic code and
  schedule model (`partC/VER-013_final_independent_verification.md`).
  - **Numbers:** it confirmed every number in the memo, decision and ledger.
  - **An error by Claude:** one row Claude wrote in `final_correction_report.md` ("324 from 54/h") without
    running that rate. The real values are 298 at 54–55/h, 318 at 56/h and 324 from 57/h.
  - **Two overstated wordings that both of Claude's routes shared:**
    - "≥ 0.844 under any dependence" holds only for dependence between gates; a within-gate ICC of 0.005
      gives 0.73;
    - the tier floors are absolute only under the fixed 10% repeat share.
  - **Lead re-check:** Claude re-ran each disputed point with its own code before recording it.
  - **Not done:** no correction applied; ledger unchanged pending the user.
- **Part C VER-013 corrections (2026-12-15, C-FIX-004):** Claude applied F1–F11.
  - **What changed:** code and config, tests, documents, the ledger promotions of E-073 and E-074, and
    E-078/E-079.
  - **Checks:** two routes, a 5-of-5 mutation check, and a byte-identical re-run.
  - **Errors by Claude, caught:**
    - a typed total (29.0 h for 29.05 h at 55/h), caught by its own test;
    - a first memo draft that filled 93.2% of the page, caught by the existing ≤ 90% guard.
  - **Disclosed:** Claude's fully conservative scenario-5 value (0.822) differs from VER-013's 0.823 because
    of the Kannada term, and both are reported.
  - **Kept, not adopted:** VER-013's free-repeat floors (52 / 41 / 21) and its suggestion to switch to the
    highest-bound n, because either would be a rule change after seeing the data.
- **Temp-path redaction for publishing (2026-12-16, PROC-006):** at the user's instruction, Claude replaced
  the AI session's temporary-folder prefix `/private/tmp/claude-501/s/<session>/` with `[SCRATCH]/` in 15
  files (19 occurrences: verifier reports, one NOTEBOOK line, 11 verifier scripts). Checked by mapping
  `[SCRATCH]/` back and comparing with the previous commit byte for byte. No number, status, test or
  conclusion changed. Claude's own slip while checking the snapshot: a zsh loop variable named `path`
  replaced the shell's command search path, so the first hash check failed to run; it was redone in Python.
- **A3 IndicBERT extension (2026-12-16, A3-EXP-005, experimental branch):** after the user accepted the
  model's terms, Claude downloaded only `config.json` and `spiece.model`, added `a3_indicbert.py` (imports the
  frozen A3 code unchanged), ran the frozen bootstrap on four tokenizers, wrote an independent
  sentencepiece route and 17 tests (5 of 5 mutations caught). The independent route disagreed in 10 cells;
  Claude traced it to split vowel signs that the transformers port of the normalizer does not join (E-082)
  and kept the FAIL verdict. Claude's errors: a garbled line in a first draft (fixed before running), a
  stored 300 KB normalizer blob (run superseded), and a wrong maximum in the E-027 wording (Tamil instead of
  Malayalam), caught before review.
- **VER-014 blind verification (2026-12-16, experimental branch):** Claude briefed the research-verifier
  agent with the four claim statements and the data paths only, and withheld the IndicBERT scripts, the earlier
  cross-check, the tests, the notebook entry and the ledger rows. The verifier wrote 14 scripts of its own and
  confirmed E-027, E-080 and E-081 exactly. It found four problems in Claude's E-082 wording: SentencePiece
  had not been described as run on lowercased text, the "≤ 0.10%" bound was wrong (0.1008%), matching counts had
  been presented as if the ids were identical (5 sentences differ through a quote rewrite Claude had not
  noticed), and an `<unk>` effect was missing. Claude re-checked the arithmetic and two of the findings with
  its own probes before adopting them. When copying the verifier's scripts into the repository, Claude first
  set the repository root one directory too shallow; the re-run failed at the first script and the path was
  fixed. Agreement between the two agents was not used as evidence: the verdicts rest on the verifier's
  executed code, which re-runs byte-identically.
- **Pre-defence review (2026-12-16, PROC-007, experimental branch):** Claude re-checked the 34 items of
  `PRE_DEFENCE_ISSUES.md` against the repository and the assignment PDF before acting on any. It found that
  several were narrower than written: the A4 "12.4% to 36.0%" range is exact for the five other tabled languages
  (the memo's own test computes it that way), and the A2 fields exist but are hard to find. It wrote the A1
  corpus caveats, the index, the defence checklist and the AI_USAGE summary, and made three one-line memo
  wording fixes. Its own slip: the first draft of the A1 paragraph said intervals are "about ±1%"; the computed
  half-widths are 1.0–1.6%, and the text was corrected before saving.
- **Hand-in preparation (2026-12-16, PROC-008, experimental branch):** Claude prepared an E-004 review sheet
  that leaves every judgment blank, a sign-off table for this file and a migration plan, and re-ran the
  audit. Claude's errors: this file's summary had said the user "chose the inputs marked ASSUMED", which the
  Part C entries contradict (several still await the user's judgment), corrected; the VER-014 README and
  notebook entry said "17 outputs" where `rerun.sh` compares 16, corrected in a new notebook entry; and a first
  draft of the Part C defence notes gave three answers `decision.md` does not support, fixed before saving.
- **Sign-off (2026-12-16):** the boxes ticked on this date (A2-EXP-001 re-run, Hugging Face login, A3
  preprocessing decisions) were ticked by Claude on the user's confirmation in the session; the re-run is the
  user's own (`A2-EXP-001-r2`). The user also confirmed in the session: the git-history decision (still no
  rewrite), the summary's two approvals (A3 methodology, decimal GB), and that the path redactions were done
  on the user's instruction. The user accepted the A4 routing recommendation and the 10% alarm threshold as
  their own judgment (line 287). The two E-004 boxes were ticked after the user's review (2026-12-16). The "I can explain" boxes are left unticked by the user's choice: they mark
  defence preparation, not completed checks. On the same day the user accepted all Part C ASSUMED inputs
  (`partC/config/c_inputs.json`), including repeat agreement 0.85 and script correctness 99.5%, and the Letter
  11 pt rendering for the one-page rule. Boxes left unticked have not been confirmed.
- **E-004 review (2026-12-16, RECON-005, VER-015):** the user reviewed the ten sentence pairs and Claude's glosses
  in the session; Claude mapped the user's A1 words to the sheet's labels (the words are quoted beside them),
  tallied the answers, and briefed a blind verifier, which confirmed the counts with its own scripts. The user's
  reading differed from Claude's RECON-001 reading on one row (S10), so E-004's "5 of 10" became 6. Claude's
  slip: the gloss check asked for "correct, partly, wrong or unsure", not the sheet's own labels; recorded in
  the notebook.
- **Hand-in scope and starter-file check (2026-12-16, PROC-009):** the user chose the scope (the PDF's list plus
  the evidence it cites) and the option of a clear stop when the starter files are missing. Claude measured both
  layouts, wrote `conftest.py` and its tests, and the README setup note.
- **Fresh-clone fix (2026-12-16, PROC-010):** Claude's PROC-009 layout test copied the hand-in with `rsync -a`,
  which keeps file permissions, so it did not behave like a git clone; the first `git archive` build of the
  package then failed one test (FLORES files not read-only). Claude had also written that tiktoken downloads its
  files during tests; 14 tests skip instead. Both were found by Claude in the package build and reported before
  committing; the user approved the fix. PROC-009's numbers stay as recorded, with the correction in PROC-010.
