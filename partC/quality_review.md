# Part C quality review

Date: 2026-12-14. Stage 2 of the Part C review.

- **Reviewer:** the quality-reviewer agent, read-only. It had access to all Part C files and to
  `verification_report.md`.
- **Part A:** its report, verbatim.
- **Part B:** the lead's re-check of the new figures it introduced.

No file was changed because of this review. Fixes await the user's decision.

---

## Part A. Quality-reviewer report (verbatim)

# Part C quality review (strict examiner pass)

Date: 2026-12-14. Reviewer: Quality Reviewer agent. Read-only: no repository file was changed. My scratch scripts are in `<scratchpad>/qr/` (`power.py`). Severity scale: Critical / Major / Minor / No issue. Scores are **my judgment, not evidence**.

## 0. Reproducibility and integrity (all checked by me)

| check | result |
|---|---|
| Part C tests (`PYTHONDONTWRITEBYTECODE=1 submission/.venv/bin/python -m pytest -q -p no:cacheprovider submission/partC/tests`) | **28 passed** in 0.05 s |
| `calculations.py` (no `--out`) | The stdout table matches `results/C-CALC-001/stdout.txt` line for line, and every number the memo quotes appears in it. Nothing was written. |
| `check_independent.py` | Output matches `results/C-CALC-002/stdout.txt` exactly, and agrees with C-CALC-001 on every shared row: 1,188 / 216 / 43 / 203 / 0.26 h / 73.7 GB / 15.3 GB / 25→20. |
| SHA-256 of inputs vs `run.json` | Matches: config `ae4e7efa…`, `calculations.py` `0dc2a7be…`, `check_independent.py` `5aeec7ab…`, Part B capacity `c4c02609…`, Part A bootstrap `7fa1aed6…`. The results are not stale. |
| `run.json` present | Yes, in both C-CALC-001 and C-CALC-002. |
| Independence of route 2 | Real. It uses a closed-form score-test inversion for n, sums LoRA matrix shapes explicitly, and re-derives the KV pool from the spec inputs. It shares no code with `calculations.py`. |
| Bench ITL range used by the verifier | I re-read `bench/bench_log.csv` `itl_ms_p50`: min 43.1 ms, max 101.79 ms, so 15.7–37.2 s for a 365-token reply. The verifier and lead give 15.8–37.2 s, a rounding difference that does not matter. |
| Minmini-1B quote (E-069 counterexample) | I re-read the verifier's saved card (`scratchpad/ver010/minmini/readme.md`). It contains "colloquial Tamil**, the way people actually talk", the "4.95** \| 4.82" row and "agreed with each other on about half of the chats". |
| Power figures in `verification_report.md` | All reproduced by my own `math.comb` code (table in Q6). |

No Critical issue found. No number in the memo is fabricated. Every number reproduces from code and is labelled calculated. The problems are in wording, logic and design.

---

## 1. Findings by question

### Q1. Five mandatory sections: **No issue (one Minor)**
All five are present and labelled in `one_page_memo.md`:
- **Assumptions:** L8
- **Back-of-envelope arithmetic:** L14. It covers data volume (L18), training cost (L18–19), serving cost (L20–22) and reviewer throughput (L15–17).
- **Success metric:** L24, with numeric thresholds.
- **Kill criterion:** L29, with observations and days 3, 10 and 19.
- **Day-1 experiment:** L34.

`test_memo.py:25-28` pins the labels.

- *Minor:* the dates are relative (day 3 / 10 / 19 / 21), not calendar dates. The PDF says "by when", so this is acceptable.
- *Minor:* the Assumptions section does not say how the conclusion moves if an assumption is wrong. PLAN.md:27 required this; see QR-12.

### Q2. Is the recommendation supported by the evidence? **Mostly yes. Two logic defects (Major).**
The core argument holds:
- The reviewer, not the GPU, is the constraint (E-065, CALCULATED, reproduced twice).
- Options A and B need locally generated casual text, so testing a prompt first is the cheapest way to learn whether a teacher exists.
- B gives up streaming and serving capacity.

Defects:
- **QR-06 (Major), merged LoRA contradicts the language scoping.**
  - The memo keeps Tamil, Telugu, Bengali and Marathi on current behaviour (memo L5–6).
  - But A's stated advantage is "serving cost: none after merge" (`approach_comparison.md:118`, `decision.md:40-42`).
  - A merged adapter changes the weights for every language. Keeping the four other languages unchanged needs a per-request or per-language adapter (vLLM multi-LoRA, "minimal overhead", overhead UNKNOWN per `research_review.md:63`) or language routing. The repo never says this.
  - So either A's zero serving cost or the four-language scoping is false as written.
- **QR-04 (Major), the adapter gate tests the wrong hypothesis.**
  - Memo L3–4 escalates to the adapter when prompting "costs too much or drifts". L30–31 then kills the adapter unless it is *preferred over the best prompt* in at least 60 of 100 per language.
  - For the cost motive, a perfect distillation (true preference 0.50 against the prompt) survives only P = 0.028. A truly better adapter at 0.60 is killed with P = 0.457 (my `power.py`).
  - The gate should match the motive: non-inferiority plus automatic checks for cost, superiority for drift.

### Q3. Are the three approaches treated fairly? **Minor issues; no pre-chosen winner.**
- C-RECON-001 (NOTEBOOK:3410) records that no winner was chosen in advance.
- PLAN.md:66-70 states "(a) and (b) depend on (c)" as a HYPOTHESIS.
- All three options are scored on the same rows (`approach_comparison.md:112-124`).

Residual tilts:
- **Against B:** "ends streaming on any hardware" (`decision.md:33-34`, `research_review.md:141-142, 202`) assumes the rewriter waits for the whole reply. A sentence-by-sentence rewriter was not considered.
- **Against B:** "documented casual generation in kn/ta/te: none" (`approach_comparison.md:87`) is refuted for Tamil (QR-09).
- **Against C:** "prefix-caching recovery unknown" (`research_review.md:159-160`, `decision.md:41-42`, `approach_comparison.md:103`) is pessimistic. The vLLM design doc ref-counts shared prefix blocks across running requests, so recovery is probably near-full with APC. This is not measured.

Neither tilt changes the ranking.

### Q4. Constraints and reviewer-hour plan: **Major (QR-11).**
- **Respected:** no API is used. The A100 work is 0.05–17 of 168–286 usable hours. The adapter decision on day 10 falls inside the A100's 14 days. The launch gate on day 19 comes before the day-21 review. The scope is limited to the reviewer's two languages.
- **Not shown:** the memo gives only totals (L15–17), with no schedule by day or week. I reconstructed one at 60 judgments/h, with 10% repeats:

| block | hours |
|---|---|
| calibration | 3.0 |
| day 1: 81 × 2 languages | 3.0 |
| day 3 "best prompt" round, 81 × 2 (if it is a new round; the memo is ambiguous) | 3.0 |
| spot-check of 60 pairs × 2 languages | 2.0–2.2 |
| day 10 adapter: 100 × 2 languages | 3.7 |
| final evaluation | 8.0 |
| **total** | **22.9** of the 25 h assumed (19.9 without a separate day-3 round) |

- The plan fits 25 h only if the reviewer manages at least about 52–53 judgments/hour. That covers 1,147–1,160 judgments in 22 h, with the final evaluation at 200 per language. At the memo's own low rate of 30/h it needs about 41 h. The memo gives the 432–2,268 range (L16) but no action if day 1 measures fewer than about 53/h. Only `approach_comparison.md:134` has a fallback, and its threshold is "< 40/h".
- **Week 1 load:** 3 + 3 + 3 (+2.2 if the spot-check also falls in week 1) = 9–11 h, against a 10 h/week cap.
- **Reviewer weeks:** "2.5 weeks" (memo L15) is an assumption about reviewer weeks, but it sits in the arithmetic section rather than under Assumptions.
- **Stale plan:** `PLAN.md:130-143` still plans 30 h, with 1 h of calibration and 5 h on day 1, which contradicts the memo.

### Q5. The reviewer's limits and the four unreviewed languages: **Mostly honest. Minor plus QR-06.**
- Memo L5–6 keeps ta, te, bn and mr off casual style until a native speaker reviews them.
- Memo L26–27 makes script purity the only check that covers all six languages.
- `research_review.md:186-191` states that no casualness signal exists for those four languages.

Gaps:
- QR-06: a merged adapter silently changes those four languages.
- **QR-16 (Minor):** `decision.md:15-17` would launch those four languages after a native speaker judges only 81 pairs. That bar is lower than the ≥ 200-judgment success metric used for Hindi and Kannada.
- **QR-13 (Minor):** script purity cannot catch Hindi leaking into Marathi, since both use Devanagari. A language-ID check is needed. In addition, "≥ 99% correct script" (L26–27) conflicts with L12 if product allows Roman script or code-mixing.

### Q6. Are the metrics and kill criteria measurable, time-bound and discriminating? **Measurable and dated, but weakly discriminating (Major: QR-03, QR-04, QR-05).**
I recomputed these with exact binomial tails (`power.py`):

| rule (memo line) | probability | reading |
|---|---|---|
| Day-1 go, ≥ 50 of 81 (L38) | P(go) = 0.022 at true 0.50; 0.422 at 0.60; 0.770 at 0.65; 0.957 at 0.70 | Detects only large effects. Both languages pass at 0.65 with only 0.593. |
| Day-1 grey zone, 36–49 of 81 | P = 0.844 at true 0.50 or 0.55 | The memo gives no action for this outcome. |
| Day-3 kill, ≤ 35 of 81 in both languages (L29–30) | P(fire) = 0.018 if the prompt does nothing (0.133 per language); 0.76 per language only at true 0.40 | **A useless prompt survives about 98% of the time.** The rule fires only on a prompt worse than current output. |
| Day-3 meaning kill, > 4 of 81 (L30) | P(fire) = 0.023 at a true 2% rate; 0.381 at 5%; 0.917 at 10% | No stated bound (4/81 has an upper bound of 0.120). |
| Adapter, ≥ 60 of 100 (L31) | P(pass) = 0.028 at 0.50; 0.543 at 0.60; 0.875 at 0.65 | See QR-04. |
| Final win, ≥ 60% of 200 (L25) | P(pass) = 0.531 at true 0.60; 0.939 at 0.65 | Reasonable. |
| Final meaning, ≤ 3 flags of 200 (L25–26) | P(pass) = 0.431 at a true 2% rate (0.371 at n = 216) | **A candidate that meets the medium assumptions fails most of the time.** |
| Joint final pass at win 0.65 and flags 2% (treated as independent) | 0.405 per language; 0.164 for both | "Enough for one candidate" (memo L17, `approach_comparison.md:33-34`) is about sample size, not pass probability. |
| The ≤ 3 count at n = 216 | 4/216 has an upper bound of 0.0466 < 0.05 | The fixed count contradicts the stated bound at the planned n. |

- Ties are undefined.
- On day 1, 9 repeats cannot estimate agreement.
- The ≥ 80% agreement criterion (L26) rests on about 24 repeats per language.

### Q7. Can the day-1 experiment run on day 1? **Conditionally. Major gaps in the stated inputs (part of QR-12).**
The experiment needs:
- **90 real user prompts per language in all six languages.** No source is named, and privacy or log access is not listed as an assumption.
- **FLM-4B weights or an inference endpoint on the A100.** Assumed in PLAN.md:148-149 but missing from the memo.
- **The production tokenizer**, for the "real prompt token cost" in L37. The repo does not have it (PLAN.md:48).
- **Calibration first.** The 3 h of calibration (L15) plus the 3 h of judging means 6 h on day 1 alone.
- **A product decision on code-mixing** before day 1 (L12).

The generation compute is trivial. Day 1 also tests only one prompt (an English instruction), not the in-language few-shot prompt whose cost the memo quotes.

### Q8. Are assumptions kept separate from results? Is any prediction presented as a result? **Major (QR-02, QR-08), Minor (QR-14, QR-15).**
- **QR-02 (Major), memo L16 "(observed 2%)".** Nothing was observed. The config labels this input `meaning_change_observed`, "ASSUMED" (`c_inputs.json:122-130`). An examiner will ask where the 2% was observed.
- **QR-08 (Major), memo L22 "(about 10 s)".** This is the bandwidth floor of 28 ms per step, presented as a typical value. The repo's own bench log implies about 16–37 s.
- **QR-14 (Minor):**
  - Memo L10 "measured on day 1" reads as if already done.
  - The memo never says "no model was prompted, trained or evaluated". `decision.md:4-6` does.
- **QR-15 (Minor), memo L11.** "Must be generated locally; we found no open casual assistant data" holds only narrowly. Aya is human-written in all six languages and can seed prompts, and open colloquial-Tamil sentence data exists (verifier L72–76).
- **Prediction as fact:** `NOTEBOOK.md:3510` records "Hypothesis about a ≤1B candidate: REJECTED (negative search)". That negative search has now been overturned (QR-09).

### Q9. Contradictions between files: **Major (several).**

| topic | file A | file B | status |
|---|---|---|---|
| full fine-tuning bound | memo L19: "needs ≥ 74 GB" | `decision.md:36`: 69–101 GB; `approach_comparison.md:62`: low 69.4 | 74 is the medium value, not a floor. The whole bound holds only for 16–18 B/param AdamW; 8-bit Adam gives about 57 GB (verifier L64). **QR-07** |
| "full FT does not safely fit" | `approach_comparison.md:71`, `research_review.md:100-101, 200`, ledger E-066 (`EVIDENCE_LEDGER.md:85`) | `verification_report.md:19, 52` | Refuted as a general statement; the ledger is not updated. **QR-07, QR-10** |
| ≤1B conversational evidence | `decision.md:31`, `approach_comparison.md:87`, `research_review.md:128`, ledger E-069 (`:88`) | Minmini-1B card (re-checked) | Refuted for Tamil. **QR-09** |
| ledger status "SOURCE-BACKED" | `EVIDENCE_LEDGER.md:88` | root CLAUDE.md §1 (six statuses) | Not a protocol status. **QR-09** |
| verifier column | ledger rows 84–88: "pending" | VER-010 is done | Not recorded; the change log stops at L153. **QR-10** |
| reviewer allocation | `PLAN.md:130-143` (30 h) | memo L15 (25 h) | Stale. **QR-20** |
| script name | `PLAN.md:82`: `partC/scripts/backofenvelope.py` | actual file: `partC/calculations.py` | Stale. **QR-20** |
| meaning-flag rule | memo L25: "≤ 3" | `approach_comparison.md:46`: 4 allowed at 216 | **QR-05** |
| four-language launch bar | memo L5–6: "until a native speaker reviews them" | `decision.md:17`: 81 pairs | **QR-16** |
| A's serving cost and language scoping | `approach_comparison.md:118` | memo L5–6 | **QR-06** |

### Q10. Does the memo fit one page? **No issue now, but no room for additions.**
- Size: 472 words, 2,923 bytes, 38 source lines of at most 109 characters. `test_memo.py:31` caps it at 480.
- Rendered at 11 pt with 1-inch margins, I estimate about 42–46 printed lines, roughly 85–95% of a page.
- No renderer is installed (no pandoc or wkhtmltopdf), so this is an estimate.
- The fixes below must be word-neutral. Cut words as you correct them.

### Q11. File naming: **Major (QR-01).**
- The PDF deliverables tree requires `your-submission/partC/memo.md`. So do `AGENTS.md:13`, `reports/phase0_recon.md:35`, `PLAN.md:22` and `.claude/rules/documentation.md`.
- `submission/partC/memo.md` does not exist. The memo is `one_page_memo.md`, at the user's request (`NOTEBOOK.md:3635`).
- `partC/` also holds eight other `.md` files, so an examiner following the tree will look for `memo.md` and may grade `decision.md` or nothing.
- Renaming needs the user's decision. Keep a single copy, not two.

### Special-attention items
- **FLM-4B on the L4 is an assumption:** labelled in memo L9, `decision.md:53` and `research_review.md:43-45, 193-203`. Good. The memo does not say which numbers depend on it (L20–22). Minor.
- **Whether LoRA fits under the actual training configuration:** the conclusion holds for the low and medium cases.
  - Medium: micro-batch 8 × 1,024 tokens, 128k vocabulary. Logits at 10–14 B per element give 21.6–25.8 GB (verifier; lead agrees).
  - High: 61–78 GB, which is fragile. Memo L19 "about 15 GB" is understated. Recompute raises 0.26 h to about 0.40 h (QR-17, Minor).
  - The memo does not state that FLM-4B weights are available for fine-tuning (QR-12).
- **No native validation for ta/te/bn/mr:** handled honestly in the memo, apart from QR-06, QR-13 and QR-16.
- **Do 81 blind pairs per language justify day-1 go/no-go?** Only for large effects (win rate ≥ 0.65; table in Q6). They cannot bound the meaning-change rate: 0 of 81 is the only count with an upper bound < 5%. The memo does not say this.
- **Predictions presented as results:** QR-02, QR-08 and QR-14 in the memo; QR-09 in the notebook and supporting docs.

---

## 2. Estimated Part C score (my judgment, not evidence)

- **Now: 10–11 / 15.** Arithmetic, labelling, reproducibility and honest scoping are strong. The deductions come from:
  - a kill criterion that does not discriminate;
  - an adapter gate that tests the wrong hypothesis;
  - an assumed rate worded as "observed";
  - the overstated "≥ 74 GB" and "10 s";
  - the merged-adapter contradiction;
  - the missing `partC/memo.md`.
- **After the fixes below: 13–14 / 15.** "No single right answer" leaves some marks to taste.
- **Defense (15 points, shared across parts):** Part C currently has at least five questions the user cannot answer from the memo (section 4).

## 3. Blocking issues, prioritised, with fixes

1. **QR-01, file path (Major).** Move the memo to `submission/partC/memo.md`. The user must confirm, since they asked for `one_page_memo.md`. Update `tests/test_memo.py:1,15` and add a dated NOTEBOOK entry. Do not keep two copies.
2. **QR-02, memo L16 (Major).** Replace "(observed 2%)" with "(if 2% are flagged; ASSUMED)". Rename the config key's description or note it in `c_inputs.json:122-130`.
3. **QR-03, day-3 kill (Major).** Make the kill fire on "no evidence of improvement", not only on "worse":
   - Suggested wording: "Day 3: abandon prompting-only in a language if its best prompt is not preferred in ≥ 50 of 81 (Wilson lower bound > 50%). For 36–49, run one more 81-pair round; go at ≥ 94 of 162 pooled. More than 4 of 81 meaning flags kills regardless."
   - Decide per language, not "both".
   - Quote the error rate: P(go | 0.65) = 0.77 per round.
   - State what follows a kill: a larger-teacher spot-check, or deferral (as in `decision.md:59-61`).
4. **QR-04, adapter gate (Major).** Tie the gate to the motive:
   - for cost or consistency, "not worse than the best prompt, plus automatic checks";
   - for drift, "preferred in ≥ 60 of 100".
   - State that at n = 100 a formal non-inferiority test with margin 0.40 needs ≥ 50 of 100, with power of only 0.54 at parity. So it is a screen, not a certification.
5. **QR-05, success metric (Major).**
   - State the rule as the bound: "Wilson upper bound < 5% (≤ 3 of 200, ≤ 4 of 216)".
   - Add one clause: "a candidate at the assumed 2% passes this with P ≈ 0.4–0.57; [relax the cap to X% / allocate 9.5 h for 257 per language]". Pick one and recompute in `calculations.py`.
   - Change "enough for one candidate" (memo L17, `approach_comparison.md:33-34`) to "sample size for one candidate".
   - Define ties.
6. **QR-06, merged LoRA vs the four languages (Major).** In the memo's decision line add "adapter applied only to Hindi and Kannada requests (per-request LoRA; overhead unmeasured)". Change `approach_comparison.md:118` from "none after merge" to "none if merged for all languages; per-request overhead UNKNOWN if language-scoped". Add to the day-10 capability check that ta/te/bn/mr outputs stay unchanged.
7. **QR-07, full fine-tuning (Major).**
   - Memo L19: "Full fine-tuning needs about 69–101 GB with standard AdamW (16–18 B/param) plus activations; feasible with 8-bit Adam (~57 GB) but not needed".
   - Apply the same wording to `decision.md:36`, `approach_comparison.md:62, 71`, `research_review.md:37, 100-101, 200` and ledger E-066 (split it as VER-010 proposes).
   - Update the pinned string in `test_memo.py:55`.
8. **QR-08, rewriter latency (Major).**
   - Memo L22: "(≥ 10 s floor; about 16–37 s at the bench log's measured ITL)".
   - `decision.md:33-34` and `research_review.md:141-142, 202`: add "assumes whole-reply rewriting; a sentence-chunked rewriter was not evaluated".
   - Update `test_memo.py:71`.
9. **QR-09, E-069 refuted for Tamil (Major).**
   - Narrow the claim to Kannada and Telugu in `decision.md:31`, `approach_comparison.md:87` and `research_review.md:128`.
   - Mention Minmini-1B as weak, self-reported Tamil evidence.
   - Ledger: mark E-069 REJECTED as worded, add an UNRESOLVED narrow row, and replace "SOURCE-BACKED" with a protocol status.
   - Add a dated NOTEBOOK entry revising C-RES-001 (`NOTEBOOK.md:3498, 3510`).
   - The decision against B still stands on streaming, capacity and training data.
10. **QR-10, ledger and notebook after VER-010 (Major, protocol §5).** Record the VER-010 verdicts in `EVIDENCE_LEDGER.md:84-88` and append to the change log after L153. Add a NOTEBOOK VER-010 entry covering the corrections accepted and rejected, and this review.
11. **QR-11, reviewer schedule (Major).**
    - Add one line to the memo arithmetic: "Plan by day at 60/h: calibration 3 h, day 1 3 h, day 3 3 h, spot-check 2 h, day 10 3.7 h, final 8 h = 22.9 of 25 h. This needs ≥ ~53 judgments/h; below that, the adapter round is dropped."
    - Pin it in `test_memo.py`.
    - Mark `PLAN.md:130-143` as superseded.

## 4. Non-blocking improvements, ranked by points per hour

1. **QR-12 (Minor, 10 min):** add the missing assumptions in about 25 words:
   - real user prompts are available;
   - FLM-4B weights can be fine-tuned;
   - reviewer weeks = 2.5;
   - the 5% cap and the 60% win threshold are policy choices;
   - proxy tokenizer and a 1,500-token request behind 577–674 / 70→48–50.
   Cut the same number of words elsewhere.
2. **QR-14 (Minor, 2 min):** memo L10 "to be measured on day 1". Add "No model was prompted, trained or evaluated" as one clause at L14.
3. **QR-13 (Minor, 5 min):** add a language-ID check alongside script purity (Hindi vs Marathi). Make "≥ 99% correct script" conditional on product's code-mixing decision.
4. **QR-16 (Minor, 2 min):** make `decision.md:17` use the same success metric as Hindi and Kannada.
5. **QR-15 (Minor, 3 min):** memo L11: "no open assistant data labelled casual; Aya (human-written, all six languages) can seed prompts".
6. **QR-17 (Minor, 5 min):** memo L18–19: "LoRA training ~0.3–0.4 h, ~15–26 GB" (recompute and fp32 logits).
7. **QR-18 (Minor, 5 min):** prefix-caching sentence: "vLLM ref-counts shared prefix blocks; probably near-full recovery with APC enabled; not measured".
8. **QR-19 (Minor):** define ties. Give the bound for the meaning kill at 81. Say that day 1's 9 repeats are a timing and sanity check only.
9. **QR-20 (Minor):** PLAN.md script name and allocation table: mark as superseded.
10. **QR-21 (Minor, 15 min):** add tests pinning the error rates of the decision rules (e.g. P(kill | 0.5)), so the defense numbers are asserted, not only in `verification_report.md`.

Not applicable to Part C: Devanagari or Dravidian test inputs (no text processing), and regression tests named after a bug ID (no bug claimed).

## 5. Defense question bank (top five)

1. **"What is the probability your day-3 kill fires if the prompt does nothing?"**
   - Answer: 0.018 for both languages, 0.133 per language.
   - Today only `verification_report.md:98` has it. The memo does not, and the rule as written is indefensible. Fix QR-03.
2. **"Where did you observe a 2% meaning-change rate?"**
   - Nowhere: it is ASSUMED (`config/c_inputs.json:122-130`). Memo L16 says "observed". Fix QR-02.
3. **"If you merge the LoRA, how do Tamil, Telugu, Bengali and Marathi keep current behaviour?"**
   - The repo does not answer this. Fix QR-06.
4. **"Why not full fine-tuning with 8-bit Adam? 69 GB is under 80."**
   - Answered only in `verification_report.md:64, 86`. Memo L19 and E-066 contradict it. Fix QR-07.
5. **"Minmini-1B chats in colloquial Tamil at 1B parameters. Why is B dominated, and why does your notebook say this was rejected?"**
   - Answered in `verification_report.md:55, 160`. `decision.md:31` and `NOTEBOOK.md:3510` are not updated.
   - Defensible answer: streaming loss (whole-reply design), 25 → 20 concurrency, and the same training data as A. Fix QR-09.

Runners-up:
- "At 30 judgments/hour your final evaluation gives 108 per language; what do you do?" (`approach_comparison.md:134`, partly answered; QR-11)
- "Where do the 90 real user prompts per language come from?" (not answered; QR-12)
- "A candidate at your own medium assumptions passes the final metric with what probability?" (0.405 per language; QR-05)
- "Re-derive 1,188." (memo L15; `calculations.py`, `check_independent.py`; easy)

## 6. Final verdict

**Ready after minor corrections.**

The Part C analysis is sound at its core:
- every number reproduces from two independent implementations whose input hashes match;
- the five required sections are present and labelled;
- the assumptions (FLM-4B on the L4, reviewer speed, data volume) are labelled as assumptions;
- the recommendation (prompt first, adapter only if earned, no rewriter, launch only where a human has judged) follows from the reviewer-bound arithmetic and survives every verifier correction.

None of the corrections changes the decision, and each is a sentence-level edit that fits the one-page budget. But they are not optional:
- the memo is at the wrong path;
- an assumed rate is worded as observed;
- two figures are overstated ("≥ 74 GB", "about 10 s");
- the day-3 kill criterion almost never fires on a useless prompt;
- the adapter gate tests superiority where the stated motive needs non-inferiority;
- the merged-adapter story contradicts the four-language scoping;
- the supporting files, ledger and notebook still state the refuted E-069 and the "full FT does not fit" claims.

The kill-criterion and success-metric changes are design fixes, small in text but real in substance. Apply blocking items 1–11 before final integration, re-run the Part C tests, and record the changes in the ledger and notebook.

Relevant files:
- submission/partC/one_page_memo.md
- submission/partC/decision.md
- submission/partC/approach_comparison.md
- submission/partC/research_review.md
- submission/partC/PLAN.md
- submission/partC/config/c_inputs.json
- submission/partC/tests/test_memo.py
- submission/partC/verification_report.md
- submission/reports/EVIDENCE_LEDGER.md (rows 84–88, change log 153)
- submission/NOTEBOOK.md (3399–3638)
- My power and schedule script: <scratchpad>/qr/power.py

---

## Part B. Lead re-check of the new figures

Recomputed with my own `math.comb` code, not the reviewer's script:

| figure | lead result | agrees |
|---|---|---|
| P(≤ 3 of 200 flags \| true 2%) | 0.431 (≤ 4 of 216: 0.566; ≤ 3 of 216: 0.371) | yes |
| P(≥ 120 of 200 \| 0.65), \| 0.60 | 0.939; 0.531 | yes |
| joint final pass at win 0.65 and flags 2% | 0.405 per language; 0.164 for both | yes |
| adapter P(≥ 60 of 100 \| 0.50) | 0.028 | yes |
| day-1 P(go) at 0.70; both languages at 0.65 | 0.957; 0.593 | yes |
| P(36–49 of 81) at 0.50 and 0.55 | 0.844; 0.844 | yes |
| P(> 4 of 81 flags) at 2 / 5 / 10% | 0.023 / 0.381 / 0.917 | yes |
| reviewer schedule at 60/h | 3 + 3 + 3 + 2.2 + 3.7 + 8 = 22.9 h | yes |

**A note on the verdict, from the lead.** The reviewer's label is "Ready after minor corrections", but its own
list has 11 Major blocking items and no Critical ones. The edits are short and none changes the decision.
Three of them are real design changes, not wording:
- the day-3 kill rule (QR-03);
- the adapter gate (QR-04);
- the meaning-change pass rule and sample size (QR-05).

In my reading, "Ready after corrections, three of them substantive" describes the state more accurately than
"minor".
