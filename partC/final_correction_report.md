# Part C final correction report (C-FIX-003, 2026-12-15)

On 2026-12-15 the user approved applying the corrections proposed in §C of `final_blind_verification.md`
(VER-012). This report lists what changed and supersedes the numbers in `correction_report.md` (C-FIX-002).
That report and the four review reports (`verification_report.md`, `quality_review.md`,
`final_verification.md`, `final_blind_verification.md`) are kept unchanged; `correction_report.md` gained a
dated addendum pointing here.

> **Corrected on 2026-12-15 (C-FIX-004, VER-013 F1, F2, F3, F10).** Four lines below were corrected in
> place; the original wording is kept here. §3 said "324 from 54/h (0.844)"; the full tier uses 298 items at
> 54–55/h (0.802), 318 at 56/h (0.821) and 324 from 57/h (0.844) (ledger E-079, REJECTED). §2 said the bound
> holds "under any dependence"; it holds under any dependence between the four gates, given independent
> judgments within each gate (ledger E-078, REJECTED as worded). §3's "nothing certifiable" now reads
> "nothing certified under this plan", because the floors depend on the 10% repeat convention, and "at 20/21
> h" now reads "at 20/21/h". Nothing else in this report was changed; later changes are in
> `VER-013_correction_report.md`.

No model was trained, prompted or evaluated. Every number is CALCULATED by `calculations.py` (run
C-CALC-007) and reproduced by the separate `check_independent.py` (run C-CALC-008), unless marked otherwise.
No Part C finding is VERIFIED.

## 1. §C corrections

| §C item | finding | done | where |
|---|---|---|---|
| C.1 #1 | V12-04 (Major): the 0.88 pass probability omitted the repeat and script gates | yes, and extended: the probability is recomputed over all four gates and the tiers re-derived on it (§2–3) | `calculations.py`, `check_independent.py`, config, memo, decision, approach §2–3, E-065/E-073/E-074 |
| C.1 #2 | V12-10, V12-18 (D4): missing low-rate tiers; day 1 "3 hours" | yes: "22–25/h: Hindi only, fixed in advance; < 22/h: none" (floors moved from 20 to 22 under the complete metric); "(3 hours at 60/h)" | memo, decision, approach §3, §9 |
| C.1 #3 | V12-09, V12-18 (D13): adapter bar | yes: "vs best prompt ≥ 45 of 100 if it saves cost, else ≥ 60; vs current replies ≥ 60" | memo |
| C.1 #4 | V12-11c: LoRA high case | yes: "78 GB, over the 72 GB our assumed 10% margin allows; 28 GB with a chunked loss" | memo, decision, research review, E-066 |
| C.1 #5 | V12-12: streaming; 101.79 ms | yes: "a whole-reply rewriter ends streaming" (design assumption); 101.79 ms is the 32-request run with 7 sequences preempted, 96.07 ms the slowest without | memo, decision, approach §5, research review, E-067 |
| C.1 #6 | V12-11a: high-case fit cell | yes: "LoRA with a chunked loss; full fine-tune only with 8-bit Adam and a chunked loss (67.9 GB)", plus a new 8-bit chunked-loss row | approach §4, decision, research review |
| C.1 #7 | V12-18 (D12): prefix-caching recovery | yes: labelled HYPOTHESIS (G1) wherever stated | approach §6, §8, decision, research review, E-068 |
| C.1 #8 | V12-14a: "10–45%" | yes: "10% (instruction only, low) to 45% (four examples, high); two examples at medium 29–31%" | decision |
| C.1 #9 | V12-01: Wilson level | yes: "two-sided 95% Wilson lower bound (z = 1.96)" | memo, decision, approach §2, E-073 |
| C.1 #10 | V12-22: repeats at reduced n | yes: at 298 items ≥ 25 of 33 (303 is no longer a planned n) | decision, approach §2–3, E-073, E-074 |
| C.1 #11 | V12-23: day-1 judgments | yes: 81 prompts + 9 repeats = 90 per language | config `n_screen` source, approach §2, decision |
| C.1 #12 | V12-10a, V12-13g, V12-08 | yes: schedule readings stated; G5b's base-vs-base floor uses two further independent base runs, low power stated; selection-effect context 1 − (1 − 0.0389)² = 0.076 (0.074 with the meaning kill) | approach §3, §7, decision, E-075 |
| C.1 #13 | V12-18: "All fourteen corrected" | yes: dated addendum to `correction_report.md` naming the two wrong claims | `correction_report.md` |
| C.2 | ledger E-065, E-066, E-067, E-068, E-073, E-075 | yes; plus E-074 | §4 |
| C.3 a | saw-tooth test starts at 237 | yes: exact set equality with 237–259 ∪ 280–285 | `test_D2_pass_probability_is_sawtoothed_in_n` |
| C.3 b | stale run IDs in the docstring | yes: C-CALC-007 / C-CALC-008 | `test_two_routes_agree` |
| C.3 c | pin 0.071 | yes | `test_D13_selection_effect_and_repeat_agreement_per_language` |
| C.3 d | memory `fit` records | yes: the high-case fit set and 67.85 GB, and a check that the wrong cell is gone | `test_V12_11a_high_case_fit_row_original_vs_fixed` |
| C.3 e | repeat gate 0.832 at 0.80 | yes | `test_V12_04_complete_success_metric_probability` |

Beyond §C, three errors I introduced while applying it were caught and fixed:
- The memo first said the 78 GB case was "inside" the margin. It is over it.
- I first attributed 101.79 ms to the 48-request run. It is the 32-request run.
- A test constant was typed as 0.799 for 0.798.

## 2. Revised joint success probability

The success metric per language at 324 items has four probabilistic gates. Cost is a fifth condition,
measured once at G1, and is not a probability.

| gate | threshold | P(pass) at p = 0.65, q = 0.02, a = 0.85, s = 0.995 |
|---|---|---|
| wins | ≥ 180 of 324 (two-sided 95% Wilson lower bound > 0.5) | 0.9998 |
| meaning flags | ≤ 9 of 324 (exact one-sided upper bound < 5%) | 0.8813 |
| repeat agreement | ≥ 27 of 36 (75%) | 0.9649 |
| language and script | ≤ 20 wrong of 2,000 automatic checks (≥ 99%) | 0.9985 |
| all four, independent (product) | | **0.849** |
| all four, any dependence between the gates, given independent judgments within each (Bonferroni 1 − Σ(1 − P_i)) | | **0.844** |
| wins and flags only (the figure quoted before) | | 0.881 |

- **Independence.** It is not justified, because the same reviewer produces wins, flags and repeats.
  Planning therefore uses the bound, which needs no independence assumption between the gates (it still
  assumes independent judgments within each gate; an intra-class correlation of 0.005 lowers it to 0.732).
- **Planning values.** p and q are policy targets. The true repeat agreement a = 0.85 and script correctness
  s = 0.995 are ASSUMED planning values, added to the config in this pass.
- **Sensitivity:**

  | condition | bound | product |
  |---|---|---|
  | a = 0.80 | 0.712 | 0.732 |
  | a = 0.75 | 0.468 | |
  | s = 0.99 (a = 0.85) | 0.405 | |
  | p = 0.60 | 0.798 | |

  - The bound reaches 0.8 only if the true agreement is ≥ 0.827 (0.823 for the product).
  - At a = 0.80 the repeat gate alone passes 0.832, matching VER-012's 0.73 joint figure.
- **Script check: a design change in this pass.** It moves from the 324 judged replies to 2,000 automatic
  checks. On 324 replies a 99.5%-correct candidate would pass only 0.919.
- **The 0.8 planning requirement is kept and now applies to the bound.** The criterion itself is unchanged
  and still measurable: four counts, each with a fixed threshold, plus the G1 cost reading.

## 3. Revised reviewer throughput tiers

Each tier's final n is the largest affordable n whose complete-metric bound is ≥ 0.8. That n depends only on
the reviewer rate, so it is fixed before any data. This rule is new in this pass. The old rule tested the
bound at the affordable n, which made some rates infeasible because their affordable n fell in a dip of
the saw-tooth. The bound first reaches 0.8 at n = 288, falls below it at 234–287 and 299–310, and stays at
or above 0.8 from 311.

| day-1 rate | plan | final n per language | hours |
|---|---|---|---|
| ≥ 53/h | full plan (fallback and adapter round included), two languages | 293 at 53/h (0.820), 298 at 54–55/h (0.802), 318 at 56/h (0.821), 324 from 57/h (0.844) | 29.8 h at 53/h, 27.9 h at 60/h |
| 44–52/h | two languages, no adapter round, no fallback | 295 at 44/h (0.816); 298 of 303 at 45/h (0.802); 324 at 52/h | 27.1 / 26.7 / 24.8 h |
| 26–43/h | both screened on day 1, one language certified | 324 (0.844) | 28.2 h at 26/h, 25.0 h at 30/h |
| 22–25/h | one language (Hindi) fixed before day 1 | 295 at 22/h (0.816), 324 at 25/h | 27.1 h at 22/h |
| < 22/h | nothing certified under this plan (10% blind repeats); the launch review hears "no casual launch" | at 20/21/h it affords 261/278, all below 0.8 | |

- **Change from revision 3:** two languages now need 44/h, up from 37/h with gaps at 38–39/h, and a
  single fixed language needs 22/h, up from 20/h. The full-plan floor holds at 53/h, because at 52/h the
  plan affords only 284 items, below 288.
- **No gaps:** no rate above a tier's minimum is infeasible.
- **Constraints:** every feasible plan stays within 30 h in total and at most 10 h in any week.
- **Stage 2:** it lands on day 3 when week 1 has room (from 52/h with two languages, from 39/h with one),
  otherwise on day 8.
- **Fallback:** only the full tier has one. Below 53/h, a prompting kill means no casual launch.
- **Other languages:** Tamil, Telugu, Bengali and Marathi get no human review in any tier.

## 4. Updated ledger statuses

| ID | status | change |
|---|---|---|
| E-065 | CALCULATED | 4 / 3 / 2 h calibration; launch-review hour not deducted (1,404 at medium if it were); complete-metric probability and saw-tooth |
| E-066 | CALCULATED | low case r = 8 on attention only; high case "over the 72 GB the 10% margin allows" |
| E-067 | CALCULATED | 101.79 ms is the 32-request preempted run; whole-reply rewriting is a design assumption |
| E-068 | CALCULATED | limitation figures 105 → 62–66 / 42 → 33–34 (new test); recovery stays HYPOTHESIS |
| E-073 | CALCULATED (not promoted) | complete metric, Bonferroni bound, Wilson level, 2,000 script checks, thresholds at 298, scenario 5 0.827 |
| E-074 | CALCULATED (not promoted) | largest-feasible-n rule; minimums 53 / 44 / 26 / 22 per hour |
| E-075 | CALCULATED | independent base runs for G5b; low power stated |
| E-069, E-071, E-076, E-077 | REJECTED | unchanged |
| E-070 | CALCULATED | unchanged |
| E-072 | UNRESOLVED | unchanged |

**Why E-073 and E-074 stay CALCULATED.**
- **What VER-012 confirmed:** it re-derived every revision-3 threshold, probability and schedule value with
  its own code.
- **What is new:** this pass changed the claims themselves. The pass probability now covers four gates, the
  tiers come from a new rule, and the minimums moved.
- **What VERIFIED requires:** the protocol's gate needs a blind verifier's executed re-derivation of the
  claim as worded. Promoting the whole finding on the strength of subclaims that were verified in an
  earlier form is not allowed.

The old wording of every changed row is quoted in the ledger's change log (seven rows dated 2026-12-15).

## 5. Tests

- **Full suite:** 303 passed (Parts A, B, C and the harness). Part C has 66 tests: 11 for the memo and
  55 for the calculations. Before this pass there were 297 tests, 60 of them Part C.
- **New tests:**
  - `test_V12_04_complete_success_metric_probability`
  - `test_V12_04_tier_minimums_on_the_complete_metric_original_vs_fixed`
  - `test_V12_11a_high_case_fit_row_original_vs_fixed`
  - `test_V12_11b_low_case_lora_rank_is_8`
  - `test_V12_12_bench_itl_upper_end_is_the_preempted_32_request_run`
  - `test_E068_other_request_lengths`
- **Extended tests:** the saw-tooth test, the five-candidate test, the D13 test, the schedule-sensitivity
  test, the two-routes test, and the memo tests for the new wording and C-CALC-007.
- **Checks on the old wording:** the memo tests assert that the old phrases are gone, for example "Pass
  probability: 0.88 at 65% wins", "inside our assumed 10% margin", and "Below 40/h: one language (two fit at
  exactly 37/h)".
- **Reproducibility:** re-running `calculations.py` and `check_independent.py` reproduces C-CALC-007 and
  C-CALC-008 byte for byte. Superseded runs C-CALC-005 and C-CALC-006 carry `SUPERSEDED.md`.

## 6. PDF rendering (C-RENDER-003)

| renderer and setting | pages | last-page fill |
|---|---|---|
| WeasyPrint, US Letter, 11 pt, 1-inch margins (submission setting) | **1** | 0.892 |
| WeasyPrint, US Letter, 12 pt | 2 | 0.044 |
| WeasyPrint, A4, 11 pt, 2 cm | 1 | 0.793 |
| WeasyPrint, A4, 12 pt, 2.5 cm | 2 | 0.040 |
| LibreOffice (ignores the page settings) | 2 | |

- **`memo.pdf`:** 1 page, 612 × 792 pt, SHA-256 `4c4cbf0da4f86409b1058b75b85ead71f3d13e7b2ac19faf983a3a93f58b30da`.
- **Text match:** `pdftotext` matches `memo.md` word for word except one line break inside "44–52/h".
  `test_memo_pdf_is_one_page_and_matches_memo_md` checks that the PDF is not stale.
- **Fill:** to keep the fill at or below the 0.90 test limit, the memo was trimmed twice (0.953, then 0.932,
  then 0.892).
- **Scope of the one-page claim:** it holds for the submission setting only. Other renderers and sizes
  produce 2 pages.

## 7. Integrity

- **Starter files:** all 7 match the SHA-256 values recorded in RECON-000: PDF `4fe106a7e904`,
  `fertility.py` `93528e332d55`, `REPORT_v0.md` `a461006b3518`, `bench/model_spec.md` `1544a15f1e1f`,
  `bench/bench_log.csv` `e6081ebfb589`, `corpus_sample/eng_sample.txt` `a9a232fdaab3`,
  `corpus_sample/hin_sample.txt` `8c3c668744b3`.
- **Parts A and B:** no changes against the last commit (`1b951b7`).
- **Uncommitted files (119):** no secrets, invisible characters, caches or files over 1 MB.
  - One home path is in `final_blind_verification.md` l.127, the verifier's command log. That report was to
    stay unchanged, so I did not edit it. Redacting it to `~` before any commit is your decision.
- **Tracked-file diff against `1b951b7`:** `NOTEBOOK.md`, `AI_USAGE.md` and `EVIDENCE_LEDGER.md` only gain
  lines.

## 8. Remaining unresolved risks

- **Untested core question:** no model has been prompted. Whether FLM-4B writes natural casual Hindi and
  Kannada is unknown until day 1.
- **Reviewer self-consistency now matters most.** Below a true repeat agreement of about 0.83 the planned
  0.8 pass probability fails (0.712 at 0.80). The day-1 repeats give the first reading.
- **ASSUMED values:** the policy targets (65% wins, 2% flags, 5% cap, 0.35 adapter margin, 10% cost budget,
  99% script) and the planning values (agreement 0.85, script 99.5%).
- **Design choices made in this pass, after the saw-tooth was seen:** the largest-feasible-n rule and the
  2,000-check script gate. They are disclosed and pinned by tests.
- **Unmeasured costs:** prefix-caching recovery (HYPOTHESIS, G1) and the multi-LoRA serving overhead.
- **Production setup:** FLM-4B on an L4 is ASSUMED.
- **Code-mixing:** whether casual replies may mix English or Roman script is still a product decision.
- **Memory estimates:** GPT-style activation constant, guessed loss buffers, no CUDA context. The LoRA high
  and full fine-tuning verdicts could move.
- **Unreviewed languages:** Tamil, Telugu, Bengali and Marathi have no human quality signal. Marathi typed
  under a Hindi setting gets the Hindi prompt or adapter.
- **Unverified findings:** E-073 and E-074 in their complete-metric form have had no blind verifier.

## 9. Readiness

Ready for final integration, with no Part C claim stated as VERIFIED. Every number in the memo has a status,
is reproduced by two routes and is pinned by a test, and the PDF is the current render. Two optional steps
remain:
1. A blind verifier pass on the complete-metric claims in E-073 and E-074. It is needed before either could
   become VERIFIED.
2. Your decision on redacting the one home path in the VER-012 report before any commit.
