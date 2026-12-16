# Part C correction report (C-FIX-002, 2026-12-15)

> **Addendum (C-FIX-003, 2026-12-15).** This report is kept as written. VER-012
> (`final_blind_verification.md`) found two of its claims wrong. First, "All fourteen discrepancies are
> corrected" (§1, §10): D4, D9, D12 and D13 were only partly carried into the documents (V12-18). Second, the
> pass probabilities and tier minimums in §3 and §5 (0.881; 53 / 37 / 26 / 20 per hour) cover only the wins
> and meaning-flag gates (V12-04). Both are corrected in `final_correction_report.md`, which supersedes this
> report's numbers (runs C-CALC-007 and C-CALC-008).

The user approved applying corrections D1–D14 from `final_verification.md` (VER-011) on 2026-12-15. This
report lists what changed. The earlier reports (`verification_report.md`, `quality_review.md`,
`final_verification.md`) are kept unchanged as the record of what each review found. No model was trained,
prompted or evaluated. Every number below is CALCULATED by `calculations.py` (run C-CALC-005) and reproduced
by the separate `check_independent.py` (run C-CALC-006), unless marked otherwise. Nothing in Part C is
VERIFIED: the corrected values have two routes and tests, but no blind verifier has re-checked them.

## 1. D1–D14 checklist

| item | VER-011 finding | correction | where |
|---|---|---|---|
| D1 | 0.405 described as the 216-item, ≤ 4-flag rule | 0.405 is the revision-1 memo rule (≥ 120 of 200, ≤ 3 flags); the 216 table variant is 0.563. Both computed and labelled | `old_rules_oc`, decision.md, approach_comparison.md §2, E-073, `test_E073_revision1_comparison_labels` |
| D2 | power is saw-toothed in n; 52/h tested n ≥ 234, not the pass probability | tiers tested by the joint pass probability at the affordable n (≥ 0.8); full plan 52 → 53/h; saw-tooth reported | `final_pass_at_n`, `power_sawtooth`, `plan_tier`; E-065, E-074; `test_D2_*`, `test_E074_52_per_hour_fails_the_power_test_original_vs_fixed` |
| D3 | spot-check "by day 5" does not fit week 1 | moved to week 2 (before the day-10 gate); day 5 fits only from 71/h (11.2 h in week 1 at 60/h); deadline day 10 in config | memo, decision.md, approach_comparison.md §3, E-074, `min_rate_spot_check_week1` |
| D4 | descoped tiers have no fallback; 26/h floor assumes both languages screened | stated: below 53/h a prompting kill means no casual launch; new tier "one language chosen before day 1" at 20/h | `TIERS`, memo kill criterion, decision.md, E-074 |
| D5 | 0.133 misquoted as "at least one language" | 0.133 per language, 0.249 at least one, 0.018 both | `old_rules_oc`, approach_comparison.md scenario 1, E-073, `test_E073_*` |
| D6 | scenario 4 (better but too expensive) asserted, not computed | labelled asserted and conditional on G1; uncached losses 0.095 / 0.314 / 0.452, low case within budget | `test_cases`, decision.md, approach_comparison.md, E-073 |
| D7 | screen go 0.039 / 0.975 counts wins only | 0.037 / 0.946 with the meaning kill quoted; wins-only kept beside it | `screen_go_with_meaning_kill`, decision.md, approach_comparison.md §2, E-073 |
| D8 | G5 "byte-identical under greedy" cannot prove routing (vLLM non-determinism) | G5a routing logs; G5b base-vs-adapter outputs, any difference fails under `VLLM_BATCH_INVARIANT=1`, else exact test against a base-vs-base floor; Marathi-under-Hindi gap stated; adapter 52–59 MB, 336 MB slack | `route_lora`, `g5_routing_ok`, `g5_output_ok`; E-075; `test_D8_G5_routing_by_setting`, `test_D8_G5_output_check_separates_noise_from_a_real_change` |
| D9 | LoRA high described as 1,024-token sequences, 16 B/param | 2,048 × 16, 18 B/param, 78.30 GB (78.07 at 16 B/param) | E-066 (old sentence REJECTED as E-077), approach_comparison.md §4, `test_E066_high_case_configuration_and_headroom` |
| D10 | 78.3 GB called "only just fits" | headroom 1.70 GB vs 80e9 B, about 6.9 GB vs the secondary-source 85.2e9 B; does not fit with a 10% margin (ASSUMED); chunked loss 28.0 GB (27.7 GB at 16 B/param) | `fit` records, memo, approach_comparison.md, research_review.md, E-066 |
| D11 | "full FT fits only with 8-bit Adam" contradicted by AdamW low 69.4 GB | conditional on optimizer and configuration: AdamW fits low only; 8-bit Adam low and medium; chunked AdamW medium 71.6 GB | E-070 (old headline REJECTED as E-076), memo, research_review.md, `test_E070_full_finetune_is_conditional_not_8bit_only` |
| D12 | memo statuses: "likely recovered", "≥ 10 s", 99% and day 5 without a source | "hypothesis: mostly recovered; test G1"; "about 10 s (6–18 s)"; 99% and day 10 now config inputs | memo, E-068, `c_inputs.json`, `test_D12_policy_inputs_have_a_config_source` |
| D13 | repeat agreement pooled; n = 303 thresholds; selection effect; sample-size bound; independence; tok_pair; kill wording; fallback gate | 27 of 36 per language; 303 → ≥ 169 wins, ≤ 8 flags, 0.843; selection effect 0.073 (0.071 with the meaning kill); exact one-sided 124 / 208 / 410; independence stated as ASSUMED; tok_pair counted as conservative; kill wording fixed; fallback adapter gate compares against current replies | `rules_from_config`, `selected_language_screen_go`, `min_n_whole_flags_exact`; memo; decision.md; approach_comparison.md; E-065, E-073 |
| D14 | one page depends on the renderer | `memo.pdf` produced at the stated submission setting; render test added; other renderers reported | `render_memo.py`, C-RENDER-002, `test_memo_renders_to_one_page_at_the_submission_setting`, `test_memo_pdf_is_one_page_and_matches_memo_md` |

## 2. Files changed

All under `submission/`, uncommitted.

- Code: `partC/calculations.py`, `partC/check_independent.py`, `partC/render_memo.py`,
  `partC/config/c_inputs.json` (62 → 68 inputs).
- Tests: `partC/tests/test_calculations.py` (49 tests), `partC/tests/test_memo.py` (11 tests).
- Documents: `partC/memo.md`, `partC/memo.pdf` (new), `partC/decision.md` (revision 3),
  `partC/approach_comparison.md` (revision 3), `partC/research_review.md` (revision 3), this report (new).
- Runs: `partC/results/C-CALC-005/`, `C-CALC-006/`, `C-RENDER-002/` (new); `SUPERSEDED.md` added to
  `C-CALC-003/` and `C-CALC-004/`.
- Records: `reports/EVIDENCE_LEDGER.md` (rows E-065 to E-077, change log), `NOTEBOOK.md` (entry
  "C-FIX-002, C-CALC-005, C-CALC-006 and C-RENDER-002"), `AI_USAGE.md`.

## 3. Revised calculations and decision rules

Changes in the model:
- Tier feasibility: a tier passes if its blocks fit the hours and the success metric's pass probability at
  the final n it can afford is ≥ 0.8. Revision 2 required only n ≥ 234.
- Pass probability by n (p = 0.65, q = 0.02, wins and flags taken as independent): ≥ 0.8 first at 234;
  below 0.8 at 237–259 and 280–285 (lowest 0.735 at 259); ≥ 0.8 from 286. At 324: 0.881. At 303:
  ≥ 169 wins, ≤ 8 flags, 0.843.
- Exact one-sided sample sizes for the 5% meaning cap: 124 / 208 / 410 at an observed 1 / 2 / 3%.
- Memory: LoRA 5.6 / 21.6 / 78.3 GB, chunked loss 5.6 / 13.2 / 28.0 GB. Full fine-tuning with AdamW is
  69.4 / 80.0 / 143.4 GB, or 69.4 / 71.6 / 93.0 GB with a chunked loss; with 8-bit Adam it is
  52.6 / 63.2 / 118.2 GB. A setting "fits" only if it is ≤ 72 GB (a 10% margin on 80e9 B, ASSUMED).

Rules (thresholds unchanged from revision 2; wording and quoted probabilities corrected):

| rule | threshold | probability |
|---|---|---|
| day-1 screen | 81 items: go ≥ 50 wins and ≤ 4 flags; stop ≤ 40; kill ≥ 5 flags; else 81 more (day 3, or day 8 below 52/h): go ≥ 94 of 162 and ≤ 6 flags | go 0.037 / 0.946 at p = 0.50 / 0.65 with the meaning kill |
| adapter gate, day 10 | 100 items vs the best prompt (vs current replies if prompting was killed): ≥ 45 if it saves ≥ 10% concurrency, else ≥ 60; kill ≥ 6 flags; G5a and G5b | equal-quality cheaper adapter passes 0.851, 0.028 without the cost benefit |
| success, day 19 | 324 items: ≥ 180 wins, ≤ 9 flags, ≥ 27 of 36 repeats agree, ≥ 99% correct language and script, cost within budget | 0.881 at p = 0.65, q = 0.02; 0.026 at p = 0.50 |
| kill | prompting killed by day 3 (day 8 below 52/h); nothing certified by day 19 means no casual launch on day 21 | a no-effect prompt is killed 0.963 of the time |

The five candidate types (`decision_rules.test_cases`):
- no improvement: killed 0.963
- meaning-damaging: killed 0.917 at stage 1
- equal-quality cheaper adapter: passes 0.851
- better but too expensive: asserted and conditional on G1
- good Hindi, poor Kannada: Hindi launches and Kannada does not, 0.858

## 4. Updated ledger statuses

| ID | status | change |
|---|---|---|
| E-065 | CALCULATED | reworded (124 / 208 / 410, saw-tooth, 53/h, independence ASSUMED) |
| E-066 | CALCULATED | reworded (2,048 × 16, 18 B/param, does not fit at high; chunked 28.0 GB) |
| E-067 | CALCULATED | run IDs only |
| E-068 | CALCULATED | recovery under prefix caching labelled HYPOTHESIS |
| E-069 | REJECTED | unchanged |
| E-070 | CALCULATED | reworded (conditional on optimizer and configuration) |
| E-071 | REJECTED | unchanged |
| E-072 | UNRESOLVED | unchanged |
| E-073 | CALCULATED | reworded (D1, D5, D6, D7, D12, D13) |
| E-074 | CALCULATED | reworded (53 / 37 with a gap at 38–39 / 26 / 20 per hour; week-2 spot-check) |
| E-075 | CALCULATED | reworded (G5a/G5b, 52–59 MB, 336 MB slack) |
| E-076 | REJECTED (new) | revision-2 E-070 headline "fits only with an 8-bit optimizer" |
| E-077 | REJECTED (new) | revision-2 E-066 "the high case only just fits" |

No row became VERIFIED. The old wording of each reworded row is quoted in the ledger's change log.

## 5. Reviewer schedule and fallback

30 h in total, at most 10 h a week; reviewer rate ASSUMED until it is measured on day 1. Every conditional
round of a tier is counted.

| rate | tier | hours by week | total | final items per language | stage 2 | fallback |
|---|---|---|---|---|---|---|
| 90/h | full | 7.0 / 10.0 / 3.0 | 20.0 h | 324 (≥ 180, ≤ 9; 0.881) | day 3 | yes |
| 60/h | full | 9.0 / 10.0 / 8.9 | 27.9 h | 324 (≥ 180, ≤ 9; 0.881) | day 3 | yes |
| 45/h | no adapter round | 7.0 / 10.0 / 10.0 | 27.0 h | 303 (≥ 169, ≤ 8; 0.843) | day 8 | no |
| 30/h | one language | 9.0 / 10.0 / 6.0 | 25.0 h | 324 (≥ 180, ≤ 9; 0.881) | day 8 | no |

Minimum rates: full plan 53/h; no adapter round 37/h, infeasible at 38–39/h; one language 26/h (both
screened) or 20/h (chosen before day 1). Below 20/h no language can be certified.

Fallback: at 53/h or more, if prompting is killed in both languages, a larger open model is spot-checked as
a teacher on 60 pairs in week 2 (go at ≥ 38), and the adapter round follows. Below 53/h there is no
fallback: a prompting kill means no casual launch.

Tamil, Telugu, Bengali and Marathi get no human review in any tier. The plan certifies Hindi and Kannada
at most, and the other four keep current behaviour.

## 6. PDF rendering result (C-RENDER-002)

| renderer | setting | pages | last-page fill |
|---|---|---|---|
| WeasyPrint | US Letter, 11 pt, 1 inch (submission setting) | 1 | 87.1% |
| WeasyPrint | US Letter, 12 pt, 1 inch | 2 | 8.8% |
| WeasyPrint | A4, 11 pt, 2 cm | 1 | 75.7% |
| WeasyPrint | A4, 12 pt, 2.5 cm | 2 | 4.0% |
| LibreOffice | ignores the page rules: A4, its own block spacing | 2 | — |

`memo.pdf` is the submission rendering: 1 page, US Letter, 24,830 bytes, SHA-256
`f1763103c7e992b51c61bbf2e25b900ad9b2fbec4ac42bc3fce524293202f209`. The memo fits one page at the
submission setting. It does not fit one page in every renderer or at 12 pt, and no claim is made that it
does. `test_memo_pdf_is_one_page_and_matches_memo_md` fails if `memo.md` changes without re-rendering
`memo.pdf`.

## 7. Test results

- Full suite (Parts A, B, C and `tools`): 297 passed in 12.6 s.
- Part C: 60 passed (49 in `test_calculations.py`, 11 in `test_memo.py`).
- Both routes re-run from scratch and compared byte for byte:
  - `calculations.py` output is identical to C-CALC-005's `calculations.json`
  - `check_independent.py` stdout is identical to C-CALC-006's

## 8. Part A, Part B and starter-file integrity

- Starter files: all 7 match the RECON-000 SHA-256 values (PDF `4fe106a7e904`, `fertility.py`
  `93528e332d55`, `REPORT_v0.md` `a461006b3518`, `model_spec.md` `1544a15f1e1f`, `bench_log.csv`
  `e6081ebfb589`, `eng_sample.txt` `a9a232fdaab3`, `hin_sample.txt` `8c3c668744b3`).
- Part A and Part B: no tracked or untracked change against HEAD (`1b951b7`).
- Uncommitted files (96, all under `submission/`):
  - no home paths, username, email or secrets
  - no zero-width or soft-hyphen characters
  - no caches or compiled files
- `NOTEBOOK.md` and `AI_USAGE.md` only gain lines against HEAD.

## 9. Remaining unresolved risks

- **No model has been prompted or tested.** Whether FLM-4B can write casual Hindi and Kannada is unknown
  until day 1.
- **Targets are assumptions.** p = 0.65, q = 0.02, the 5% cap, the 0.35 margin, the 10% cost budget,
  99% language and script, and 60 items/h are all ASSUMED. So is the independence of wins and flags.
- **Prefix caching is unmeasured.** How much of the few-shot cost it recovers is a hypothesis (G1); so is
  scenario 4's outcome.
- **Engine behaviour is unknown.** That covers vLLM's multi-LoRA overhead and whether G5b can use
  batch-invariant mode (beta) on the deployed version.
- **Memory estimates are rough.** They use GPT-style activation constants and a guessed 14 B per logit
  element; 85.2e9 B is a secondary source.
- **Inputs are assumed.**
  - FLM-4B on an L4 as the production setup.
  - The code-mixing policy.
- **Gaps in coverage.**
  - Marathi typed under a Hindi setting gets the adapter.
  - Tamil, Telugu, Bengali and Marathi have no human review.
- **One-page fit holds only at the submission setting.** Other renderers and 12 pt give two pages.
- **No blind pass since the corrections.** The corrected rules and values have had no blind verifier
  pass.

## 10. Ready for final integration?

Ready, with the status of every number stated.
- All fourteen discrepancies are corrected in code, documents and ledger.
- Two routes agree and 297 tests pass.
- The memo renders to one page at the stated setting.

The one open step is optional: a blind verifier pass on the corrected rows (E-065 to E-077), which would
be needed before any of them could be called VERIFIED. The deliverables label them CALCULATED, so they do
not depend on it.
