# Part C correction report: VER-013 F1–F11 (C-FIX-004, 2026-12-15)

On 2026-12-15 the user approved applying corrections F1–F11 from §8b of
`VER-013_final_independent_verification.md` and the proposed ledger changes. This report lists what changed.
`VER-013_final_independent_verification.md` and all earlier verification reports are unchanged.
`final_correction_report.md` was corrected in four places, under a dated note at its top that keeps the old
wording.

No model was trained, prompted or evaluated. New numbers come from `calculations.py` (run C-CALC-009) and
are reproduced by the separate `check_independent.py` (run C-CALC-010). Every value of C-CALC-007 is
unchanged in C-CALC-009 (compared key by key); C-CALC-007 and C-CALC-008 are marked SUPERSEDED.

## 1. F1–F11 checklist

| # | correction | done | where | pinned by |
|---|---|---|---|---|
| F1 | 0.844 holds under any dependence *between* the gates, given independent judgments *within* each; within-gate ICC sensitivity added | yes | memo (Success metric), `decision.md` (table, Joint-probability paragraph, uncertainties), approach §2, `research_review.md` §6, E-065, E-073, `final_correction_report.md` §2; new `full_metric_icc` | `test_E078_bound_holds_between_gates_not_within_original_vs_fixed`, `test_success_metric_numbers` |
| F2 | tier floors stated as holding with 10% blind repeats; "< 22/h: nothing certified under this plan"; alternative conventions named | yes | memo tier sentence, `decision.md` schedule, approach §3 and §9, E-074, `final_correction_report.md` §3; config `repeat_rule` | `test_E074_fixed_10pct_repeat_convention_and_its_sensitivity`, `test_reviewer_schedule_numbers` |
| F3 | "324 from 54/h" → 298 at 54–55/h (0.802), 318 at 56/h (0.821), 324 from 57/h (0.844) | yes | `final_correction_report.md` §3, approach §3 table, `decision.md`, E-074; E-079 REJECTED | `test_E079_full_tier_rows_53_to_58_original_vs_fixed` |
| F4 | ⌊n/9⌋ repeat convention and n/0.9 hours stated; 288 is 286 under rounding | yes | approach §2–3, E-065, E-074, `repeats_for` docstring | `test_E074_fixed_10pct_repeat_convention_and_its_sensitivity` |
| F5 | scenario 5's 0.827 and candidate 3's 0.849 labelled products; conservative values given | yes | E-073, `decision.md`, approach §2; `test_cases` basis fields | `test_E073_probability_labels_scenario5_candidate3_scenario4` |
| F6 | memo: "four statistical gates (cost is a G1 precondition)" | yes | memo | `test_success_metric_numbers` (`lacks("Pass probability, all gates")`) |
| F7 | day-1 order rule: Hindi first, Kannada only if the measured rate is ≥ 26/h | yes | memo Day-1, `decision.md` schedule, approach §3; `day1_languages`; config `day1_first_language`, `day1_second_language` | `test_E074_preselected_language_rule`, `test_day1_numbers` |
| F8 | 0.8 is the final-evaluation target; end to end 0.7985 (0.776 at 53/h) | yes | `decision.md`, approach §2, E-073 (not in the memo: VER-013 placed F8 in decision and approach) | `test_E073_end_to_end_probability_vs_the_final_target` |
| F9 | non-monotone plan disclosed (53/h 0.820 vs 54–55/h 0.802); rule kept | yes | approach §3, `decision.md`, E-074, `final_n_for_plan` docstring | `test_E074_non_monotone_plan_and_n299_knife_edge` |
| F10 | "at 20/21 h" → "at 20/21/h" | yes | `final_correction_report.md` §3 | (text) |
| F11 | unmodelled: checker false positives, clustered script errors, definition of repeat agreement | yes | `decision.md` uncertainties, `research_review.md` §6, E-073 limitations | (text) |

## 2. Corrected probability statements

At 324 items per language, p = 0.65, q = 0.02, repeat agreement 0.85, script correctness 99.5% (all
ASSUMED planning values):

| quantity | value | status |
|---|---|---|
| gates: wins / flags / repeats / script | 0.9998 / 0.8813 / 0.9649 / 0.9985 | VERIFIED (E-073) |
| four gates, independent (product) | 0.849 | VERIFIED |
| four gates, any dependence between them (Bonferroni; sharp) | 0.844 | VERIFIED, given independent judgments within each gate |
| four gates, best case (Fréchet upper bound = min gate) | 0.881 | VERIFIED |
| Bonferroni bound with within-gate ICC 0.005 / 0.01 / 0.02 (wins, flags, repeats beta-binomial) | 0.732 / 0.666 / 0.578 | VERIFIED (VER-013 `dep.py`; C-CALC-009 and C-CALC-010 agree) |
| end to end, good candidate: screen go × final bound | 0.9456 × 0.8444 = 0.7985; 0.776 at 53/h | VERIFIED |
| n = 299 (knife edge) | 0.79994 (< 0.8; 298 gives 0.8021) | VERIFIED |
| candidate 3, final pass | 0.849 product; 0.844 bound | VERIFIED |
| scenario 5, Hindi launches and Kannada does not | 0.827 product; 0.823 with Hindi by the bound (VER-013); 0.822 fully conservative (Kannada by the Fréchet upper bound) | 0.827 and 0.823 VERIFIED; 0.822 CALCULATED (not blind-checked) |
| scenario 4 (better but too expensive) | asserted, not calculated: its cost failure is UNKNOWN until G1 | ASSERTED |
| individual-language vs at-least-one vs both (revision-1 day-3 rule, no-effect prompt) | 0.133 / 0.249 / 0.018 | VERIFIED |

Cost is a precondition measured once at G1 and sits outside every probability. The reviewer's consistency
(true repeat agreement) is unmeasured until day 1; the bound needs it to be at least 0.827.

## 3. Reviewer tiers (fixed 10% repeat convention)

| measured rate | plan | final n (bound) |
|---|---|---|
| ≥ 57/h | full plan | 324 (0.844) |
| 56/h | full plan | 318 (0.821) |
| 54–55/h | full plan | 298 (0.802) |
| 53/h | full plan | 293 (0.820) |
| 44–52/h | two languages, no adapter round, no fallback | 295 at 44/h (0.816) … 324 at 52/h |
| 26–43/h | both screened on day 1, one language certified | 324 (0.844) |
| 22–25/h | Hindi only, fixed before day 1 (Kannada never screened) | 295 at 22/h (0.816), 324 at 24–25/h |
| < 22/h | nothing certified under this plan; current behaviour | none |

- **Within the convention:** every tier stays ≤ 30 h in total and ≤ 10 h in any week, counts every
  conditional round, and has no gaps (C-CALC-009, C-CALC-010, VER-013's scan of 15–95/h).
- **Convention:** blocks hold 10% blind repeats; hours charge n/0.9 judgments; the final gate counts ⌊n/9⌋
  whole repeats.
- **Alternatives:** round(n/9) gives two languages from 43/h (the other floors unchanged). A freely chosen
  repeat count gives 52 / 41 / 21 per hour (VER-013; not adopted, because the 10% share was fixed before any
  data).
- **Day-1 rule:** the reviewer judges Hindi first. Kannada is screened only if the rate measured on Hindi's
  judgments is ≥ 26/h. The rule reads the rate, never the wins.

## 4. Evidence-ledger changes

| ID | before | after | why |
|---|---|---|---|
| E-065 | CALCULATED | CALCULATED (reworded: F1 scope, F4 convention) | its sample-size and budget subclaims were outside VER-013's scope |
| E-073 | CALCULATED | **VERIFIED** at the planning values, within-gate independence assumed | independent route C-CALC-010; blind CONFIRMED-WITH-CORRECTION (VER-013) with F1, F5, F6, F8 applied; regression tests. The uncached concurrency losses (0.095 / 0.314 / 0.452) were removed from the row: VER-013 did not re-derive them (they stay CALCULATED in C-CALC-009) |
| E-074 | CALCULATED | **VERIFIED** within the fixed 10% repeat convention | as above, with F2, F3, F4, F7, F9 applied |
| E-078 | — | REJECTED as worded | the unqualified "≥ 0.844 under any dependence" |
| E-079 | — | REJECTED | "324 from 54/h (0.844)" |

The change log records each change. The previous wording of E-073 and E-074 is in the appendix below. E-065's
previous phrases are quoted in its change-log row.

Not promoted: E-065, E-066, E-067, E-068, E-075 (CALCULATED); the day-1 order rule is a policy choice, not a
calculated claim; the 0.822 conservative scenario-5 value has had no blind check.

## 5. Tests

- **Full suite:** 310 tests passed (Parts A, B, C and the harness).
- **Part C:** 73 tests. Seven are new in `test_calculations.py`:
  - `test_E079_full_tier_rows_53_to_58_original_vs_fixed`;
  - `test_E074_non_monotone_plan_and_n299_knife_edge`;
  - `test_E073_end_to_end_probability_vs_the_final_target`;
  - `test_E078_bound_holds_between_gates_not_within_original_vs_fixed`;
  - `test_E073_probability_labels_scenario5_candidate3_scenario4`;
  - `test_E074_preselected_language_rule`;
  - `test_E074_fixed_10pct_repeat_convention_and_its_sensitivity`.
- **Extended:** `test_two_routes_agree` and the memo tests.
- **Mutation check:** 5 of 5 deliberate breaks in `calculations.py` were caught, and the file was restored.
  Its SHA-256 equals C-CALC-009's input record.
- **Reproducibility:** fresh runs of both routes are byte-identical to C-CALC-009 and C-CALC-010.

## 6. PDF rendering (C-RENDER-004)

| renderer and setting | pages | fill |
|---|---|---|
| WeasyPrint, US Letter, 11 pt, 1 in margins (**submission setting**) | 1 | 89.2% of the page body |
| WeasyPrint, US Letter, 12 pt | 2 | — |
| WeasyPrint, A4, 11 pt, 2 cm | 1 | 79.3% |
| WeasyPrint, A4, 12 pt, 2.5 cm | 2 | — |
| LibreOffice (ignores @page; own spacing) | 2 | — |

- **Submission file:** `memo.pdf` is the WeasyPrint rendering at the submission setting.
- **Match:** a test checks that it is one page and that its text matches a fresh rendering of `memo.md`.
- **Fill:** the first draft filled 93.2%, which broke the test's ≤ 90% guard. The memo was trimmed by
  moving the end-to-end sentence to `decision.md` and shortening wording; no number was dropped from the
  documents.
- **Limit:** one-page fit is claimed for the submission setting only.

## 7. Remaining assumptions and risks

- **Planning values (ASSUMED):** p = 0.65, q = 0.02, repeat agreement 0.85, script correctness 99.5%, and
  60 items/h. The reviewer's speed and consistency are unmeasured until day 1.
- **Within-gate correlation:** reviewer drift or clustered prompts at ICC 0.005 take the planning bound to
  0.732, below 0.8. Day-1 and week-2 session-level win rates give the first evidence.
- **Unmodelled:** the script checker's false positives, clustered script errors, and the definition of
  repeat agreement. The last must be fixed before day 1.
- **Saw-tooth:** the planned bound is not monotone in the rate (54–55/h plan 0.802), and n = 299 misses 0.8
  by 6 × 10⁻⁵.
- **Not blind-checked:** the corrected wording, the day-1 order rule and the 0.822 value.
- **Unchanged:**
  - no model has been prompted, trained or evaluated;
  - Tamil, Telugu, Bengali and Marathi have no human review in any tier;
  - FLM-4B on an L4 is ASSUMED.

## 8. Readiness for final integration

Part C is ready for final integration.
- **Verification:** E-073 and E-074 are VERIFIED within their stated scope.
- **Numbers:** every number in the memo is reproduced by two routes and asserted by tests.
- **Integrity:** Parts A and B and the starter files are unchanged (checks in NOTEBOOK C-FIX-004).
- **Open items:** the remaining risks are assumptions to be measured on day 1. None is an open error.
- **Commit:** nothing is committed.

## Appendix: previous ledger wording (as of C-FIX-003)

**E-073 (CALCULATED):** Part C decision rules and their operating characteristics (revised). Per language, blind forced choice plus a separate meaning flag. Screen: 81 items, go ≥ 50 with ≤ 4 flags, stop ≤ 40, kill ≥ 5 flags; else 81 more, go ≥ 94 of 162 with ≤ 6 flags. Adapter gate, day 10: 100 items vs the best prompt (vs current replies if prompting was killed), ≥ 45 if it saves ≥ 10% concurrency (with APC), else ≥ 60; kill ≥ 6 flags; G5a and G5b (E-075). Success, day 19: 324 items, ≥ 180 wins (two-sided 95% Wilson lower bound > 0.5), ≤ 9 flags (exact upper bound < 5%), ≥ 27 of 36 repeats agree per language (revision 2 quoted 54, the two-language total), ≤ 20 wrong language or script in 2,000 automatic checks (≥ 99%, ASSUMED policy; the 2,000-check sample is new in C-FIX-003); all thresholds recomputed at a smaller n (298: ≥ 166, ≤ 8, ≥ 25 of 33). Exact probabilities: screen go 0.037 / 0.946 at p = 0.50 / 0.65 with the meaning kill at q = 0.02 (0.039 / 0.975 counting wins only); final pass at p = 0.65, q = 0.02: wins and flags 0.881; all four gates 0.849 if independent, ≥ 0.844 under any dependence (Bonferroni, used for planning), at repeat agreement 0.85 and script correctness 99.5% (ASSUMED); the bound needs agreement ≥ 0.827 and is 0.712 at 0.80 (VER-012 V12-04: revisions 2–3 quoted 0.881 as the metric's pass probability); final meaning pass 0.036 at q = 0.05; final naturalness pass 0.026 at p = 0.50. Revision-1 comparison: its memo rule (≥ 120 of 200, ≤ 3 flags) passed a good candidate 0.405 of the time, its 216-item, ≤ 4-flag table variant 0.563 (revision 2 mislabelled 0.405 as the 216 rule); its day-3 rule killed a no-effect prompt 0.133 per language, 0.249 in at least one, 0.018 in both. Five candidates: no improvement killed 0.963; meaning-damaging killed 0.917 at stage 1; equal-quality cheaper adapter passes 0.851 (0.028 without the cost benefit); better but too expensive is asserted, not computed (its cost failure is UNKNOWN until G1 measures the cached loss; uncached losses 0.095 / 0.314 / 0.452, the low case within budget); good Hindi, poor Kannada: Hindi launches and Kannada does not 0.827 (0.858 on wins and flags only). When only the better language continues (one-language tier), reusing its day-1 data raises a no-effect prompt's screen go to 0.073 (0.071 with the meaning kill).

**E-074 (CALCULATED):** Part C reviewer schedule and descoping (revised). Within 30 h and 10 h/week, every conditional round in the tier counted; a tier is feasible if its blocks fit and some affordable final n has a complete-metric pass bound ≥ 0.8; the plan uses the largest such n, fixed by the rate before any data (C-FIX-003). 90/h full plan 20.0 h; 60/h full plan 27.9 h (9.0 / 10.0 / 8.9 by week); 53/h full plan 29.8 h, 293 items (0.820); 45/h no adapter round, 26.7 h, 298 of 303 affordable items (≥ 166 wins, ≤ 8 flags, ≥ 25 of 33 repeats, 0.802); 30/h one language, 25.0 h. Minimum rates on the complete metric: full 53/h; no adapter round 44/h; one language 26/h if both are screened on day 1, 22/h if the language (Hindi) is chosen before day 1; below 22/h no language can be certified. No rate above a minimum is infeasible. Revision 3's minimums (53 / 37 with gaps at 38–39 / 26 / 20) tested wins and flags only (VER-012 V12-04). Stage 2 lands on day 3 when week 1 has room (from 52/h with two languages, 39/h with one), otherwise day 8. The teacher spot-check is in week 2 (revision 2's memo said day 5, which fits only from 71/h: 11.2 h in week 1 at 60/h). Only the full tier contains the fallback (spot-check and adapter round); below 53/h a prompting kill means no casual launch. Tamil, Telugu, Bengali and Marathi get no human review in any tier.
