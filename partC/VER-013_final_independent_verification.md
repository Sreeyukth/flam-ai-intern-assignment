# VER-013: final independent verification of E-073 and E-074, and path redaction

Date: 2026-12-15.
- **Scope:** ledger findings E-073 (decision rules and joint success probability) and E-074 (reviewer schedule
  and throughput tiers), as worded after C-FIX-003 (runs C-CALC-007 and C-CALC-008).
- **Verifier:** a Research Verifier agent. It had the claims, the config, the documents and the stored
  outputs, and wrote 11 scripts of its own in exact `Fraction` arithmetic and lgamma. It derived everything
  before reading `calculations.py` or `check_independent.py`, then read them only to compare modelling
  conventions. It neither imported nor ran them.
- **Lead re-checks:** I re-ran every point the verifier disputed (§8a).
- **This file:**
  - §1–§9 are my summary.
  - Appendix A is the verifier's report, verbatim except one redacted home path.
- **Unchanged:** no ledger row, decision rule or deliverable was changed by this verification. Proposed
  changes are in §8.

The verifier's 11 scripts are copied unchanged into `submission/reports/verification/VER-013_scripts/` (no
home path in them). No model was trained, prompted or evaluated.

## 1. Path-redaction confirmation

- **The edit:** in `final_blind_verification.md` (VER-012), line 127's absolute home directory was replaced
  with `[REDACTED_HOME]`.
- **Proof it was the only change:**
  - `diff` against a pre-edit copy shows that one line only;
  - 207 lines before and after;
  - 33,618 → 33,610 bytes;
  - SHA-256 `5f66084201db…` → `ff8444b01398…`.
- **Logged:** NOTEBOOK entry PROC-004 and AI_USAGE.

**Scan of all 521 submission files** (tracked and untracked, git-ignored files excluded):

| pattern | matches | action |
|---|---|---|
| `/Users/…`, `/home/…` | 0 | |
| email addresses, organisation domain, secrets | 0 | |
| username | 2: `partA/data/flores200/{raw,nfc}/eng_Latn.devtest` l.233, a singer's name in a FLORES news sentence | left: third-party dataset text |
| machine temp paths `/private/tmp/claude-501/…` (numeric user ID and session ID, no name) | 7 in 4 files: NOTEBOOK l.4215; `final_blind_verification.md` l.14, l.113; `final_verification.md` l.116, l.144, l.393; `reports/verification/VER-011_scripts/c1b.py` l.1 | left: historical evidence; reported for your decision |
| `~/…` | 148 in 87 files (the PROC-002 redaction of run records; two Hugging Face cache paths in NOTEBOOK) | none needed |
| git history | commits `736e7dc`–`dd912e3` contain the home path (up to 37 files); `f8e089b` to HEAD are clean | left, per your earlier decision |

Appendix A's own command line contained the home path once. It is shown below as `[REDACTED_HOME]`; that
is the only change to the verifier's text.

## 2. Independent probability derivation

The verifier's exact `Fraction` route reproduced every value to the stated precision (Appendix A §A).

**Thresholds:**

| gate | method | n = 324 | n = 298 / 293 / 295 |
|---|---|---|---|
| wins | score-test inversion, cross-checked by a direct Wilson scan | ≥ 180 | ≥ 166 / 164 / 165 |
| meaning flags | exact one-sided binomial: P(X ≤ 9 \| 0.05) = 0.0357, P(X ≤ 10) = 0.0659 | ≤ 9 | ≤ 8 |
| repeats | ⌈0.75 × repeats⌉ | ≥ 27 of 36 | ≥ 25 of 33 at 298 |
| script | ⌊0.01 × 2,000⌋ | ≤ 20 | ≤ 20 |

**Pass probabilities at 324 items** (p = 0.65, q = 0.02, a = 0.85, s = 0.995):

| quantity | value (claimed: same) |
|---|---|
| wins | 0.99982 |
| flags | 0.88127 |
| repeats | 0.96487 |
| script | 0.99846 |
| wins and flags | 0.8811 |
| all four, independent (product) | 0.84884 |
| Bonferroni bound | 0.84441 |

**Sensitivity:**

| case | values |
|---|---|
| a = 0.80 | repeat gate 0.8324, product 0.7323, bound 0.7120 |
| a = 0.75 | bound 0.4679 |
| s = 0.99 | bound 0.4050 |
| p = 0.60 | bound 0.7985 |
| break-even repeat agreement | 0.8273 (bound), 0.8230 (product) |
| script gate on 324 judged replies | 0.9189 |

**Screen, adapter and scenario values** (exact enumeration): screen go 0.0375 / 0.9456 with the meaning
kill; adapter 0.8510 / 0.0280; scenario 5 is 0.8269 using the product (0.8226 using the bound).

**Lead re-check (§8a).** My own lgamma code, separate from both routes, gives the same four gates and
0.8444.

## 3. Lower bound under dependence between the gates

**The inequality.** Let A_i be "gate i passes". Boole's inequality on the complements gives:

P(A₁ ∩ A₂ ∩ A₃ ∩ A₄) = 1 − P(A₁ᶜ ∪ … ∪ A₄ᶜ) ≥ 1 − Σ P(A_iᶜ)

That is 1 − (0.00018 + 0.11873 + 0.03514 + 0.00154) = 1 − 0.15559 = 0.84441.

**Why it needs no independence.** The union bound uses only the marginal probabilities. It holds for any
joint distribution with those marginals.

**It is sharp.** The failure probabilities sum to less than 1, so the failure events can be placed on
disjoint intervals of one uniform variable. That coupling attains 0.8444 exactly. The Fréchet upper bound
is min P(A_i) = 0.8813. Given the marginals, the joint probability therefore lies in [0.844, 0.881].

**What it does not cover.** The bound is only as good as the four marginals, each an i.i.d. binomial at
ASSUMED p, q, a, s. Dependence *within* a gate (items clustered by prompt, reviewer drift across sessions)
changes the marginals themselves. With a beta-binomial intra-class correlation (ICC) of ρ:

| ρ | wins | flags | repeats | bound |
|---|---|---|---|---|
| 0 | 0.9998 | 0.8813 | 0.9649 | 0.8444 |
| 0.005 | 0.9857 | 0.7958 | 0.9517 | **0.7316** |
| 0.01 | 0.9573 | 0.7713 | 0.9392 | 0.6662 |

Both the verifier and I reproduced these.

**What belongs in the model:**
- The language/script gate is measured separately, by 2,000 automatic checks with no reviewer. Including it
  in the union bound is legitimate, because the bound needs no independence. It does leave the checker's own
  false-positive rate unmodelled.
- Cost (G1) is one deterministic measurement and is correctly kept out of the probability. The memo's "Pass
  probability, all gates" follows the cost clause and can be misread as including it.

**Verdict.** 0.844 is a correct, attainable lower bound for the planning model under any dependence
*between the four gates*. "≥ 0.844 under any dependence", unqualified, overstates it. It must not be called
a guaranteed lower bound on the true pass probability.

## 4. Independent reviewer schedule

**The verifier's model** (Appendix A §C):
- Week 1: calibration 3 h, stage 1, then stage 2 if it fits.
- Week 2: stage 2 otherwise, the spot-check and adapter gate (full tier), and part of the final.
- Week 3: the rest of the final and the 1 h launch review.
- A block that does not fit its week drops the tier.
- The final n is the largest n ≤ min(324, affordable) with a four-gate bound ≥ 0.8.

**Scan of 15–95/h,** with asserts that every week is ≤ 10 h, the total is ≤ 30 h and the bound is ≥ 0.8:
- the minimums are 53 / 44 / 26 / 22;
- no rate above a minimum is infeasible;
- the longest week is 10.0 h;
- the largest total is 29.79 h (53/h);
- the lowest planned bound is 0.8021.

It also reproduced revision 3's wins-and-flags-only rule (53, then 37 with gaps at 38–39, then 26, then 20),
which confirms what the old numbers were.

**The tiers are conditional.** They hold only under the ASSUMED fixed 10% repeat share, with ⌊n/9⌋ repeats
in the gate:
- With round(n/9) or ceil(n/9) repeats the bound first reaches 0.8 at n = 286, not 288, and the
  two-language floor becomes 43/h. 53 and 22 do not move.
- If the repeat count is chosen freely, the floors become 52 / 41 / 21. For example, at 41/h: 260 unique
  items + 36 repeats, bound 0.8090. I checked it fits: at 41/h the tier's hours allow 269 unique items,
  i.e. about 299 judgments.

The code charges fractional repeats in hours (n/0.9) while the gate counts ⌊n/9⌋. This is conservative, but
both routes share it, so their agreement does not test it.

## 5. Tier-by-tier feasibility

(Verifier's own model; the 53–58/h rows are re-run by me with `plan_tier`.)

| rate | tier | weeks (h) | total | affordable / final n | thresholds at final n | bound |
|---|---|---|---|---|---|---|
| 90 | full | 7.0 / 10.0 / 2.95 | 19.95 | 324 / 324 | 180, 9, 27 of 36 | 0.844 |
| 60 | full | 9.0 / 10.0 / 8.93 | 27.93 | 324 / 324 | 180, 9, 27 of 36 | 0.844 |
| 57 | full | 9.32 / 10.0 / 9.87 | 29.19 | 324 / 324 | | 0.844 |
| 56 | full | 9.43 / 10.0 / 9.97 | 29.40 | 318 / 318 | | 0.821 |
| 55 | full | 9.55 / 10.0 / 9.51 | 29.05 | 310 / 298 | | 0.802 |
| 54 | full | 9.67 / 10.0 / 9.85 | 29.51 | 301 / 298 | | 0.802 |
| 53 | full | 9.79 / 10.0 / 9.99 | 29.79 | 293 / 293 | 164, 8, 24 of 32 | 0.820 |
| 52 | full | infeasible (affords 284) | | | | < 0.8 |
| 52 | two languages | 9.92 / 10.0 / 4.85 | 24.77 | 324 / 324 | | 0.844 |
| 45 | two languages | 7.0 / 10.0 / 9.72 | 26.72 | 303 / 298 | 166, 8, 25 of 33 | 0.802 |
| 44 | two languages | 7.09 / 10.0 / 9.99 | 27.08 | 295 / 295 | 165, 8, 24 of 32 | 0.816 |
| 43 | two languages | infeasible (affords 286) | | | | < 0.8 |
| 26–43 | one language, both screened | e.g. 9.92 / 10.0 / 8.31 at 26 | 28.23 at 26 | 324 | | 0.844 |
| 25 | one language, both screened | infeasible: week 1 = 10.2 h | | | | |
| 22–25 | one language, fixed in advance | 7.09 / 10.0 / 9.99 at 22 | 27.08 at 22 | 295 at 22, 324 at 24–25 | | 0.816–0.844 |
| 20–21 | one language, fixed in advance | infeasible (affords 261 / 278) | | | | < 0.8 |

Stage 2 lands on day 3 from 52/h (two languages) or 39/h (one language), otherwise day 8. The spot-check
fits week 1 only from 71/h.

## 6. Decision-rule consistency

| check | result |
|---|---|
| day-1 screen vs day-19 metric | consistent: every go uses the same Wilson test (81 / 162 / 324); stop ≤ 40 and go ≥ 50 cannot coincide; the meaning rule tightens with n |
| the 0.8 target | applied to the four-gate final metric everywhere (memo, decision, approach §2–3, ledger, config). It covers the final evaluation only: for a good candidate, screen go × final bound = 0.9456 × 0.8444 = **0.7985** end to end (0.776 at 53/h). No document claims an end-to-end 0.8, but none states this either |
| adapter gate vs cost and quality | consistent: ≥ 45 only with a measured cost benefit, else ≥ 60; ≥ 60 against current replies; ≤ 5 flags; capability check and G5 in all cases |
| 22–25/h language fixed before day 1 | **not operational as written**: the day-1 experiment has the reviewer judge both languages; at 22/h that is 3 + 8.2 = 11.2 h in week 1. A day-1 order rule is missing (§8, F7) |
| four unreviewed languages | no document implies they passed human review ("no reviewer", "keep current behaviour", "no human review in any tier") |
| fallback when nothing passes | current behaviour, stated in the memo, decision and approach |
| largest-feasible-n rule | well defined and fixed by the rate alone, before outcome data. It is not monotone in rate: 53/h plans 0.820, 54–55/h plan 0.802, because the rule picks the largest n, not the highest bound. It was chosen after the saw-tooth was seen (disclosed in C-FIX-003) |

## 7. Evidence classification by subclaim

VERIFIED-eligible means: the blind verifier re-derived the value with its own executed code; C-CALC-008 is a
second route; a regression test pins it. Under the protocol a row becomes VERIFIED only when every subclaim
in its wording passes. So neither row is promoted while §8's wording fixes are open.

| subclaim | how checked | classification | remaining assumptions |
|---|---|---|---|
| win thresholds 50 / 94 / 180 / 38 / 45 / 60; 166 / 164 / 165 | score inversion and direct Wilson | VERIFIED-eligible | z = 1.96, two-sided |
| flag allowances ≤ 9 at 324, ≤ 8 at 293–298 | exact Fraction cumulative binomial | VERIFIED-eligible | 5% cap (policy, ASSUMED) |
| repeat and script thresholds | arithmetic | VERIFIED-eligible | ⌊n/9⌋ repeats |
| gate marginals, product 0.849, bound 0.844, wins and flags 0.881 | exact Fraction and lgamma, plus lead lgamma | VERIFIED-eligible | i.i.d. binomial gates; p, q, a, s ASSUMED |
| "≥ 0.844 under any dependence" | Boole proof, sharp coupling, beta-binomial | **REJECTED as worded**: true for between-gate dependence only | marginal models |
| break-even 0.827 / 0.823; sensitivities 0.712 / 0.732 / 0.468 / 0.405 / 0.798 | bisection, recomputation | VERIFIED-eligible | |
| bound first ≥ 0.8 at 288; dips 234–287 and 299–310; ≥ 0.8 from 311 (to n = 1200) | scan | VERIFIED-eligible under ⌊n/9⌋; 286 under round or ceil | repeat convention |
| wins-and-flags saw-tooth (234; 237–259, 280–285; 0.735 at 259) | scan | VERIFIED-eligible | |
| screen, adapter, spot-check, meaning-kill probabilities | exact enumeration | VERIFIED-eligible | wins and flags independent within the screen |
| scenario 5 0.827, candidate 3 0.849 | enumeration × product | VERIFIED-eligible as products; the ledger does not say they are products | |
| selection effect 0.073 / 0.071; 0.076 / 0.074 | exact distribution of the maximum | VERIFIED-eligible | |
| revision-1 comparisons 0.405 / 0.563 / 0.133 / 0.249 / 0.018 | binomial | VERIFIED-eligible | |
| uncached concurrency losses 0.095 / 0.314 / 0.452 | not in scope | CALCULATED (not re-derived here) | |
| tier rows 90 / 60 / 53 / 52 / 45 / 44 / 30 / 26 / 22: weekly hours, totals, n | own week model, scan of 15–95/h | VERIFIED-eligible | 3 h calibration, 1 h launch review, 10% repeats (ASSUMED) |
| minimums 53 / 44 / 26 / 22, no gaps | scan; alternative conventions | CALCULATED: correct within the fixed-10%-repeat model | repeat rule |
| "< 22/h nothing certifiable", "no affordable n at 37–43/h" as absolute limits | free repeat count; round convention | **REJECTED as absolute** (52 / 41 / 21 with more repeats; 43 under round) | |
| "52/h affords 284"; "20/21/h afford 261/278" | own model | VERIFIED-eligible | |
| "324 from 54/h (0.844)" (`final_correction_report.md` §3) | own model and lead re-run | **REJECTED**: 298 at 54–55/h (0.802), 318 at 56/h (0.821), 324 from 57/h | |
| stage 2 days, spot-check from 71/h, 11.2 h at 60/h | arithmetic | VERIFIED-eligible | |
| 702 / 1,458 / 2,268 unique judgments | arithmetic | VERIFIED-eligible | |
| no unreviewed language implied certified; current behaviour as fallback | reading | SOURCE-BACKED (document text) | |

## 8. Discrepancies and proposed corrections (not applied)

### 8a. Lead re-checks of the disputed points

All were executed with `calculations.plan_tier` for the tier rows, and my own lgamma and beta-binomial code
for the probabilities.

| point | my result | agrees with the verifier? |
|---|---|---|
| full tier 53–58/h | (53, 293, 0.8201), (54, 298, 0.8021), (55, 298, 0.8021), (56, 318, 0.8206), (57, 324, 0.8444), (58, 324, 0.8444) | yes; "324 from 54/h" was my error in C-FIX-003 |
| ICC 0 / 0.005 / 0.01 | bound 0.8444 / 0.7316 / 0.6662 | yes |
| free repeat count | n 260 with 36 / 48 / 56 repeats: 0.8090 / 0.8224 / 0.8282; the 41/h two-language tier affords 269 unique ≈ 299 judgments ≥ 296 | yes |
| first n ≥ 0.8 | 286 with round(n/9), 288 with ⌊n/9⌋ | yes |
| end to end | 0.9456 × 0.8444 = 0.7985 | yes |

### 8b. Proposed corrections

| # | severity | where | proposed change |
|---|---|---|---|
| F1 | Major | memo (Success metric), `decision.md` (table and Joint-probability paragraph), approach §2, E-065, E-073, `final_correction_report.md` §2 | "≥ 0.844 under any dependence between the four gates (each gate an i.i.d. binomial at the planning values)". Add the within-gate sensitivity: ICC 0.005 → 0.732. Never call 0.844 a guaranteed bound on the true probability |
| F2 | Major | memo tier sentence, decision tier table, approach §3, §9, E-074, final report §3 | state that the floors hold "with 10% blind repeats (ASSUMED)". Either keep that and say "< 22/h: nothing certifiable under this plan", or make the repeat count a design variable and recompute (floors 52 / 41 / 21) |
| F3 | Major | `final_correction_report.md` §3 table | "324 from 54/h (0.844)" → "298 at 54–55/h (0.802), 318 at 56/h (0.821), 324 from 57/h (0.844)"; add a test pinning 53–57/h |
| F4 | Minor | approach §2–3, E-065, E-074 | state the ⌊n/9⌋ repeat convention, and that hours charge n/0.9 (conservative); "288" is 286 under rounding |
| F5 | Minor | E-073 | scenario 5's 0.827 and candidate 3's 0.849 are products of the four gates (bound: 0.823 for scenario 5) |
| F6 | Minor | memo | "Pass probability, all four statistical gates (cost is a G1 precondition)" |
| F7 | Minor | memo Day-1, decision, approach §3 | day-1 order rule: "the reviewer judges Hindi first; Kannada only if the measured rate is ≥ 26/h", so the 22–25/h tier is fixed before Kannada is seen |
| F8 | Minor | decision, approach §2 | state that 0.8 is the final-evaluation pass probability; end to end for a good candidate it is 0.7985 (0.776 at 53/h) |
| F9 | Minor | approach §3, E-074 | disclose that the rule is non-monotone (53/h 0.820 vs 54–55/h 0.802), or switch to "the affordable n with the highest bound ≥ 0.8" |
| F10 | Minor | `final_correction_report.md` l.91 | "at 20/21 h" → "at 20/21/h" |
| F11 | Minor | limitations | unmodelled: the script checker's false positives, clustered script errors, the definition of repeat agreement (choice only, or choice and flag) |

**Proposed ledger changes (for approval):**
- **E-073:** apply F1 and F5. After that, every subclaim in its wording is VERIFIED-eligible, so it could
  become **VERIFIED**: a blind CONFIRMED with an executed re-derivation, a second route (C-CALC-008),
  regression tests. The scope would stay "at the planning values".
- **E-074:** apply F2, F3 and F4 and the F9 disclosure. It could then become **VERIFIED within the
  fixed-10%-repeat model**.
- **Rejected wordings:** add REJECTED rows for "≥ 0.844 under any dependence" (unqualified) and for "324 from
  54/h".
- **Until approved:** both rows stay CALCULATED.

## 9. Recommendation

**Is 0.844 defensible?**
- **Yes, as a bound:** it is the exact, attainable lower bound for any dependence between the four gates,
  given their binomial models at the planning values. The arithmetic is confirmed on three implementations.
- **No, as worded:** "under any dependence" without that qualifier is not defensible. A small within-gate
  correlation (ICC 0.005) gives 0.732. That needs a one-sentence fix.

**Are the tiers defensible?**
- **Within the model:** the minimums 53 / 44 / 26 / 22, no gaps, ≤ 30 h, ≤ 10 h/week, and every final n at
  ≥ 0.8 on all four gates are independently confirmed by a full scan.
- **As absolute limits:** no. They depend on the ASSUMED fixed 10% repeat share (43/h under rounding;
  52 / 41 / 21 with a free repeat count).
- **A numeric error:** the report's "324 from 54/h" line is wrong.

**Ready for integration?** Part C is ready after corrections. No number in the memo is wrong; the open items
are wording and scope, plus one wrong line in `final_correction_report.md`. Applying F1–F3 (and preferably
F5–F7) would leave E-073 and E-074 eligible for VERIFIED.

---

## Appendix A. Research Verifier report (verbatim; one home path replaced with `[REDACTED_HOME]`)

# VER-013: Research Verifier report on E-073 and E-074 (Part C decision rules, joint probability, reviewer tiers)

**Overall verdict:** E-073 is CONFIRMED-WITH-CORRECTION. E-074 is CONFIRMED-WITH-CORRECTION, and one subclaim in it is REJECTED as worded.
- Every number I re-derived matches to the stated precision, with one exception: "324 from 54/h" in `final_correction_report.md` §3 is wrong.
- Two wordings overstate what the model shows:
  - "≥ 0.844 under any dependence"
  - the tier floors read as absolute limits ("nothing certifiable below 22/h")

I did not modify any repository file. My scripts are in `[SCRATCH]/scratchpad/ver013/`: `prob.py`, `prob2.py`, `screen.py`, `scan_big.py`, `sched.py`, `extra.py`, `scan.py`, `dep.py`, `relax.py`, `relax2.py`, `rev3.py`. Each was run as `cd [SCRATCH]/scratchpad/ver013 && [REDACTED_HOME]/starter_kit/submission/.venv/bin/python -I <script>`. The venv has no scipy; everything is pure Python (`math`, `fractions`).

How I kept the derivation independent: I worked out all probabilities and the schedule before reading `calculations.py` or `check_independent.py`. Two of my modelling conventions I inferred from the documents' own numbers:
- hours charged at n/0.9 per block;
- the repeat gate using floor(n/9) repeats.

After that I read the code only to confirm those conventions (`repeats_for`, `block_hours`, `plan_tier`). The agreement on these two conventions is therefore not independent. I tested the alternatives separately (round and ceil repeats).

---

## (A) Independent probability derivation

### Methods

- **Win thresholds.** I used the score-test inversion: the Wilson lower bound is above p0 exactly when k > n·p0 + z·√(n·p0·(1−p0)). I cross-checked this against a direct Wilson-formula scan.
- **Flag thresholds.** Exact `Fraction` cumulative binomial, built by recursion on the pmf. The threshold is the largest k with P(X ≤ k | n, 0.05) ≤ 0.05.
- **Gate probabilities, two routes:**
  1. exact `Fraction` recursion;
  2. lgamma log-pmf in floating point.
- **Two-stage screen.** Full exact enumeration over (W1, F1, W2, F2) with `Fraction`s, treating wins and flags as independent.

### Thresholds (`prob.py`)

| n | win threshold (score / direct) | flags allowed | P(X ≤ c \| 0.05) | P(X ≤ c+1 \| 0.05) |
|---|---|---|---|---|
| 81 | 50 / 50 | | | |
| 162 | 94 / 94 | | | |
| 324 | 180 / 180 | 9 | 0.0357 | 0.0659 |
| 298 | 166 | 8 | | |
| 293 | 164 | 8 | | |
| 295 | 165 | 8 | | |
| 60 | 38 | | | |

Adapter gate (100 items): 45 against a lower bound of 0.35 and 60 against 0.50.

Repeats: ⌈0.75 × 36⌉ = 27 and ⌈0.75 × 33⌉ = 25. Script gate: ⌊0.01 × 2000⌋ = 20.

### Complete metric at 324 items, p = .65, q = .02, a = .85, s = .995

Output of the exact `Fraction` route (the float route agrees to 1e-12):

```
EXACT 324 P [0.99981843, 0.88126675, 0.96486549, 0.99845801] prod 0.84883857 bon 0.84440869
```

- Gate marginals: 0.9998 / 0.8813 / 0.9649 / 0.9985 (claimed: same).
- Product 0.849; Bonferroni bound 0.844 (claimed: 0.849 / 0.844).
- Wins and flags together: 0.8811 (claimed 0.881).

### Sensitivity (`prob2.py`)

| case | my value | claimed |
|---|---|---|
| a = .80 | repeat gate 0.8324, product 0.7323, bound 0.7120 | 0.832 / 0.732 / 0.712 |
| a = .75 | bound 0.4679 | 0.468 |
| s = .99 | bound 0.4050 | 0.405 |
| p = .60 | bound 0.7985; wins and flags 0.8406 | 0.798 / 0.841 |
| break-even a (bisection) | bound 0.8273, product 0.8230 | 0.827 / 0.823 |
| script gate on 324 judged replies (≤ 3 wrong) | 0.9189 | 0.919 |
| final meaning pass, q = .05 | 0.0357 | 0.036 |
| final naturalness pass, p = .50 | 0.0258 | 0.026 |
| meaning pass, q = .01 / .03 / .10 | 0.9982 / 0.4920 / 0.0000 | as claimed |

### Bound as a function of n (floor(n/9) repeats; `prob2.py`, `scan_big.py`)

- The bound first reaches 0.8 at **288**. It is below 0.8 for n = 200–287 and 299–310. Every n from 311 to 1200 is ≥ 0.8; the minimum in that range is 0.8123 at n = 323.
- Exact values:

  | n | bound |
  |---|---|
  | 287 | 0.79055 |
  | 288 | 0.82973 |
  | 293 | 0.82007 |
  | 298 | 0.80205 |
  | 299 | 0.79994 (knife edge, but below) |

- Wins and flags alone: first ≥ 0.8 at 234. Below 0.8 at 237–259 and 280–285, with the lowest value 0.7355 at n = 259. From 286 on it holds. All as claimed.
- **Convention sensitivity.** With round(n/9) or ceil(n/9) repeats, the bound first reaches 0.8 at **286**, not 288:
  - round: 293 gives 0.8119 and 295 gives 0.8080;
  - ceil: the dip is 298–310.

  The stated "288" holds only under the floor convention. That convention is in the code but not in the prose.

### Screen and adapter probabilities (`screen.py`, exact enumeration)

| p | screen go, wins only | screen go, with meaning kill |
|---|---|---|
| .50 | 0.0389 | 0.0375 |
| .55 | 0.2801 | 0.2689 |
| .60 | 0.7460 | 0.7182 |
| .65 | 0.9750 | 0.9456 |
| .70 | 0.9995 | 0.9748 |

All match the claimed 0.039/0.037 … 0.975/0.946 … 1.000/0.975.

Other values:
- Selection effect (better of two null languages continues): 0.0733 wins only, 0.0707 with the meaning kill. Two independent languages: 0.0763 / 0.0735. Claimed 0.073 / 0.071 and 0.076 / 0.074.
- Stage-1 meaning kill: 0.0234 at q = .02, 0.3811 at q = .05, 0.9173 at q = .10.
- Adapter gate:
  - equal-quality adapter with a cost benefit: 0.8510;
  - same adapter without a cost benefit (needs ≥ 60): 0.0280;
  - clearly worse (p = .35): 0.0242;
  - meaning-damaging (q = .10): 0.0498.
- Spot-check: 0.6616 at p = .65, 0.0259 at p = .50.
- Candidate 1: killed 0.9625, launched 0.0008.
- Scenario 5 (Hindi p = .7, Kannada p = .5):
  - with the product of the four gates: **0.8269** (claimed 0.827);
  - wins and flags only: 0.8583 (claimed 0.858);
  - with the Bonferroni bound for Hindi: 0.8226.
- Revision-1 comparisons:
  - 120 of 200 wins with ≤ 3 flags: 0.4052;
  - 216-item variant with the Wilson threshold 123 and ≤ 4 flags: 0.5626;
  - old day-3 kill: 0.1332 for one language, 0.2487 for at least one, 0.0177 for both.

---

## (B) The Bonferroni bound and its wording

### The inequality

Let A_i be "gate i passes". Boole's inequality on the complements gives:

P(∩A_i) = 1 − P(∪A_iᶜ) ≥ 1 − Σ P(A_iᶜ)

**What it assumes:**
- only the four marginals P(A_i);
- nothing about how the gates depend on each other.

**What it does not cover:**
- whether those marginals are right. Each one comes from an i.i.d. binomial model at the assumed p, q, a, s.

**Sharpness (`dep.py`).** The failure probabilities are 0.000182, 0.118733, 0.035135 and 0.001542, which sum to 0.155591. Because the sum is below 1, a joint distribution with disjoint failure events exists:
- one uniform U, with each gate failing on its own interval;
- joint pass = 0.844409 (Monte Carlo check: 0.8443).

The comonotone coupling gives the Fréchet upper bound, 0.881267. So, given the marginals, the true joint value lies in [0.844, 0.881], and 0.844 is attained.

### Wording verdict

"≥ 0.844 under any dependence" is mathematically correct **only as "under any dependence between the four gates, given each gate's binomial model at the planning values"**.

It is **not** robust to dependence *within* a gate, such as:
- reviewer drift across sessions;
- prompt clusters;
- script errors clustered by prompt.

I modelled within-gate overdispersion as beta-binomial with intra-class correlation (ICC) ρ (`dep.py`):

| ICC | wins | flags | repeats | Bonferroni bound |
|---|---|---|---|---|
| 0 | 0.9998 | 0.8813 | 0.9649 | 0.8444 |
| 0.005 | 0.9857 | 0.7958 | 0.9517 | **0.7316** |
| 0.01 | 0.9573 | 0.7713 | 0.9392 | 0.6662 |
| 0.02 | 0.9029 | 0.7599 | 0.9169 | 0.5782 |

An ICC of only 0.005 drops the planning value below 0.8. That makes this as important a sensitivity as repeat agreement, and the documents do not mention it.

**Calling 0.844 a bound on the true pass probability would overstate it.** It bounds the model probability at the ASSUMED p, q, a, s. `decision.md` and `approach_comparison.md` state those planning values next to the number, which is acceptable. But "which holds under any dependence" (decision.md, Joint probability paragraph; approach §2) needs the qualifier.

### Do all the gates belong in one model?

- **Language/script gate.** It uses 2,000 automatic checks on separate replies, with no reviewer involved. Putting it in the same Bonferroni sum is legitimate, since the bound needs no independence.
- Two things about that gate are unmodelled:
  1. the checker's own false-positive rate on names, numbers and loanwords, since s is "correct as judged by the checker";
  2. prompt clustering of errors.
- **Cost (G1).** It is a single deterministic measurement and is correctly kept out of the probability in decision.md, approach §2 and the correction report.
- **The memo** says "cost within budget (G1). Pass probability, all gates: 0.85 …". Here "all gates" can be read as including cost (Minor).

### Other unmodelled dependence

- Repeats are drawn from the judged items, and agreement varies with item difficulty: items near 50/50 agree less.
- "Agreement" is not defined as covering only the forced choice or also the flag.
- Reviewer noise shrinks the observed p toward 0.5. The planning p = 0.65 must therefore be the reviewer-observed rate.

---

## (C) Independent schedule model and tier table

### My model (`sched.py`)

- **Week 1:** 3 h calibration, then stage 1 for the screened languages, then stage 2 if it fits.
- **Week 2:** stage 2 if it did not fit in week 1, then the spot-check and the adapter gate (full tier only), then part of the final.
- **Week 3:** the rest of the final, plus the 1 h launch review.
- **Rules:**
  - a block must fit in its week, or the tier is dropped;
  - week-1 slack is not used for the final;
  - final n = largest n ≤ min(324, affordable) whose bound is ≥ 0.8.

Tier order is full → two languages without the adapter round → one language with both screened → one language fixed before day 1.

### Rows

| rate | tier | weeks (h) | total | affordable n / final n | thresholds | bound | stage 2 |
|---|---|---|---|---|---|---|---|
| 90 | full | 7.0 / 10.0 / 2.95 | 19.95 | 324 / 324 | 180 / 9 / 27 of 36 | 0.8444 | day 3 |
| 60 | full | 9.0 / 10.0 / 8.93 | 27.93 | 324 / 324 | 180 / 9 / 27 of 36 | 0.8444 | day 3 |
| 57 | full | 9.32 / 10.0 / 9.87 | 29.19 | 324 / 324 | | 0.8444 | day 3 |
| 56 | full | 9.43 / 10.0 / 9.97 | 29.40 | 318 / 318 | | 0.8206 | day 3 |
| 55 | full | 9.55 / 10.0 / 9.51 | 29.05 | 310 / **298** | | 0.8021 | day 3 |
| 54 | full | 9.67 / 10.0 / 9.85 | 29.51 | 301 / **298** | | 0.8021 | day 3 |
| 53 | full | 9.79 / 10.0 / 9.99 | 29.79 | 293 / 293 | 164 / 8 / 24 of 32 | 0.8201 | day 3 |
| 52 | full | infeasible | | 284 | | < 0.8 | |
| 52 | two languages | 9.92 / 10.0 / 4.85 | 24.77 | 324 / 324 | | 0.8444 | day 3 |
| 48–51 | two languages | | 25.2–26.5 | 324 | | 0.8444 | day 8 |
| 47 | two languages | | 26.79 | 320 | | 0.8173 | day 8 |
| 46 | two languages | | 26.90 | 312 | | 0.8402 | day 8 |
| 45 | two languages | 7.0 / 10.0 / 9.72 | 26.72 | 303 / 298 | 166 / 8 / 25 of 33 | 0.8021 | day 8 |
| 44 | two languages | 7.09 / 10.0 / 9.99 | 27.08 | 295 / 295 | 165 / 8 / 24 of 32 | 0.8161 | day 8 |
| 43 | two languages | infeasible | | 286 | | < 0.8 | |
| 26–43 | one language, both screened | e.g. 26: 9.92 / 10.0 / 8.31 | 28.23 at 26; 25.0 at 30 | 324 | | 0.8444 | day 8 below 39, day 3 from 39 |
| 25 | one language, both screened | infeasible: week 1 would be 3 + 7.2 = 10.2 | | | | | |
| 24–25 | one language, fixed | | 25.6 at 25 | 324 | | 0.8444 | day 8 |
| 23 | one language, fixed | | 26.9 | 312 | | 0.8402 | day 8 |
| 22 | one language, fixed | 7.09 / 10.0 / 9.99 | 27.08 | 295 | | 0.8161 | day 8 |
| 21 / 20 | one language, fixed | infeasible | | 278 / 261 | | < 0.8 | |

### Full scan of 15–95/h (`scan.py`, with asserts that every week is ≤ 10 h, the total is ≤ 30 h and the bound is ≥ 0.8)

| rates | outcome | n used | lowest bound | longest week | largest total |
|---|---|---|---|---|---|
| 15–21 | no tier | | | | |
| 22–25 | one language, fixed | {295, 312, 324} | | | |
| 26–43 | one language, both screened | 324 | | | |
| 44–52 | two languages, no adapter round | {295, 298, 312, 320, 324} | 0.8021 | | |
| 53–95 | full | {293, 298, 318, 324} | 0.8021 | 10.0 h | 29.79 h |

There are no gaps, and the minimums are 53 / 44 / 26 / 22, as claimed.

Other checks:
- Stage 2 fits in week 1 from 52/h with two languages and from 39/h with one.
- The spot-check fits in week 1 only from 71/h; at 60/h, week 1 would hold 11.2 h.
- The revision-3 rule (wins and flags at the affordable n, `rev3.py`) gives 53, then 37 with gaps at 38–39, then 26, then 20. That reproduces the historical claim.

### Attacks on the thresholds

1. **Repeat convention (`sched.py`).**
   - With whole round(n/9) or ceil(n/9) repeats in both hours and gate, the two-language floor becomes **43/h**: at 43/h, 286 items + 32 repeats gives bound 0.8334.
   - 53 and 22 are unchanged under every convention I tried.
   - With whole floor(n/9) repeats, 53/h affords 294 and 44/h affords 296 (bounds 0.8182 and 0.8143). The tiers are unchanged.
2. **Repeat count as a free design choice (`relax.py`, `relax2.py`).** The documents tie repeats to exactly ⌊n/9⌋. If a few more repeats are allowed on fewer unique items, the floors drop to **full 52/h, two languages 41/h, fixed one language 21/h**:
   - at 52/h: n = 260, r = 56, bound 0.8282;
   - at 41/h: n = 260, r = 36, bound 0.809;
   - at 21/h: n = 260, r = 48, bound 0.8224.

   So "< 22/h nothing certifiable" and "at 37–43/h no affordable n reaches 0.8" hold only under the ASSUMED fixed 10% repeat share. They are not a design limit.
3. **Full tier at 52/h.** It is infeasible under all four conventions with 10% repeats: it affords 283–286 items, below the first feasible n.

### Differences between my model and the code (read after my derivation)

- `plan_tier` and `check_independent.tier_plan` use the same conventions as my "cont" model:
  - hours = n/(0.9·rate);
  - n_afford = int(capacity·rate·0.9/langs);
  - gate repeats = floor(n/9).
- So hours charge fractional repeats (32.56 at n = 293) while the gate counts 32. This is conservative and harmless, but it is not stated in the prose.
- Both routes share this convention, so their agreement does not test it.

---

## (D) Decision-rule consistency

- **Screen and final use the same test.** Every go uses the Wilson lower bound > 0.5 (81 / 162 / 324 items). A stop (≤ 40) cannot coincide with a go (≥ 50). The meaning rule tightens as n grows. Consistent.
- **The 0.8 target covers the final evaluation only.** For a good candidate (p = .65), screen go × final pass is:

  | n | with bound | with product |
  |---|---|---|
  | 324 | **0.7985** | 0.8027 |
  | 293 (53/h) | 0.7755 | |
  | 298 | 0.7584 | |

  The documents do not claim an end-to-end 0.8, but a defence question is likely here (Minor).
- **Non-monotone tier result.** 53/h plans 0.820, while 54–55/h plans 0.802. The "largest n" rule picks 298 even though 293 is affordable and gives 0.820. The rule is well defined and depends only on the rate, so it is fixed before outcome data. It was chosen after the saw-tooth was seen, which is disclosed. It is also fixed at the worst-case path and must not grow when conditional rounds are skipped; the documents imply this ("depends only on the rate").
- **Adapter gate and cost.** ≥ 45 is allowed only with a measured cost benefit (≥ 10% concurrency with prefix caching). Otherwise ≥ 60. Against current replies, ≥ 60. ≤ 5 flags. Consistent across the memo, decision, approach and ledger.
- **The 22–25/h tier, "fixed before day 1".** No document specifies the day-1 order needed for this. The memo's day-1 experiment has both Hindi and Kannada judged. At 22/h, that would put 3 + 8.2 = 11.2 h into week 1. A rule is needed: "Hindi is judged first; Kannada only if the running rate is ≥ 26/h". Without it, the "no peeking" claim is not operational (Minor).
- **The 0.8 target is applied to the complete metric everywhere** (memo, decision, approach §2–3, ledger E-073/E-074, config `power_target`). Wins-and-flags figures (0.881, 0.841) are labelled as such.
  - Scenario 5 (0.827) and candidate 3 (0.849) use the independent **product**, not the bound. Approach §2 labels this ("independent"); ledger E-073 does not.
- **Unreviewed languages and fallback.** No document implies that Tamil, Telugu, Bengali or Marathi passed human review: "no reviewer", "keep current behaviour", "no human review in any tier". Current behaviour is the stated fallback when nothing passes.

---

## (E) Subclaim table

| claim | what I checked | how | verdict | remaining assumptions |
|---|---|---|---|---|
| Win thresholds 50 / 94 / 180 / 38 / 45 / 60; 166 / 164 / 165 at 298 / 293 / 295 | thresholds | score-test inversion plus a direct Wilson scan | VERIFIED-eligible | z = 1.96, two-sided |
| Flags ≤ 9 at 324, ≤ 8 at 293–298 | exact Clopper-Pearson | `Fraction` cumulative binomial | VERIFIED-eligible | 5% cap (ASSUMED policy) |
| Repeats ≥ 27 of 36, ≥ 25 of 33; script ≤ 20 of 2,000 | arithmetic | ceil / floor | VERIFIED-eligible | floor(n/9) repeat count |
| Marginals 0.9998 / 0.8813 / 0.9649 / 0.9985; product 0.849; bound 0.844; wins and flags 0.881 | values | exact `Fraction` plus lgamma | VERIFIED-eligible | i.i.d. binomial per gate; p, q, a, s ASSUMED |
| "≥ 0.844 under any dependence" | inequality, sharpness, within-gate dependence | Boole proof, explicit coupling, beta-binomial | **REJECTED as worded** (true for between-gate dependence only) | marginal models |
| Break-even a 0.827 / 0.823; sensitivity 0.712 / 0.732 / 0.468 / 0.405 / 0.798 | values | bisection and recomputation | VERIFIED-eligible | |
| Bound first ≥ 0.8 at 288; dips at 234–287 and 299–310; all n ≥ 311 | scan | scan to n = 1200 | VERIFIED-eligible **under floor(n/9)**; 286 under round / ceil | repeat convention |
| Wins-and-flags saw-tooth 234; 237–259, 280–285; low 0.735 at 259 | scan | scan | VERIFIED-eligible | |
| Screen go 0.037 / 0.946 (wins only 0.039 / 0.975); table rows | values | exact enumeration | VERIFIED-eligible | wins and flags independent |
| Adapter 0.851 / 0.028 / 0.024 / 0.050; spot-check 0.662 / 0.026; meaning kill 0.023 / 0.381 / 0.917 | values | lgamma binomial | VERIFIED-eligible | |
| Scenario 5 0.827 (0.858 wins and flags) | value | enumeration × product | VERIFIED-eligible; uses the product (bound 0.823), say so in the ledger | full tier |
| Selection effect 0.073 / 0.071; 0.076 / 0.074 | value | distribution of the maximum, exact | VERIFIED-eligible | tie handling symmetric |
| Revision-1 0.405 / 0.563 / 0.133 / 0.249 / 0.018 | values | binomial | VERIFIED-eligible | 216-item threshold taken as Wilson 123 |
| Uncached losses 0.095 / 0.314 / 0.452 | not checked | outside VER-013 scope | UNRESOLVED (not re-derived here) | |
| Tier rows at 90 / 60 / 53 / 52 / 45 / 44 / 30 / 26 / 22; weekly hours; totals | all rows | own week model | VERIFIED-eligible | 3 h calibration, 1 h launch review, 10% repeats (ASSUMED) |
| Minimums 53 / 44 / 26 / 22; no gaps; < 22/h nothing | scan of 15–95/h | own model; alternative conventions; free repeat count | CALCULATED, correct **within the fixed-10%-repeat model**; "nothing certifiable" **REJECTED as an absolute** (52 / 41 / 21 with more repeats; 43 under round repeats) | repeat rule |
| "52/h affords only 284"; "20/21/h affords 261/278" | values | own model | VERIFIED-eligible | |
| "324 from 54/h (0.844)" (`final_correction_report.md` §3 line 87) | value | own model | **REJECTED**: 298 at 54–55/h (0.802), 318 at 56/h (0.821), 324 from 57/h | |
| Stage 2 day 3 from 52/39/h; spot-check in week 1 from 71/h, 11.2 h at 60/h | values | arithmetic | VERIFIED-eligible | |
| 702 / 2,268 / 1,458 unique judgments | arithmetic | (30−4)·30·0.9, etc. | VERIFIED-eligible | |
| No unreviewed language implied certified; current behaviour as fallback | document text | reading | SOURCE-BACKED (text) | |

---

## (F) Discrepancies

### Major

1. **"Under any dependence" is overstated.**
   - Where: decision.md (Joint probability paragraph and decision table), approach §2, memo "≥ 0.84 under any dependence", ledger E-073.
   - Problem: a within-gate ICC of 0.005 gives a bound of 0.732.
   - Fix: say "under any dependence between the four gates, given i.i.d. binomial gates at the planning values". Add the overdispersion sensitivity to the limitations.
2. **The tier floors are stated as absolute.**
   - Problem: "< 22/h nothing certifiable" and "at 37–43/h no affordable n reaches 0.8" depend on the ASSUMED fixed 10% repeats (floor(n/9)). With a freely chosen repeat count, the floors are 52 / 41 / 21. With round(n/9), the two-language floor is 43.
   - Fix: add "with 10% blind repeats (ASSUMED)" to the floors. Alternatively, make the repeat count a design variable and recompute.
3. **`final_correction_report.md` §3 table, "324 from 54/h (0.844)", is wrong.**
   - Correct values: 298 at 54–55/h (0.802), 318 at 56/h (0.821), 324 from 57/h.
   - Fix that row. I found no other file with this claim.

### Minor

4. "288", "44" and the 293 / 295 bounds depend on the floor(n/9) convention, which is in the code but not in the prose. Both routes share it. Fix: state it.
5. Scenario 5 (0.827) and candidate 3 (0.849) are products. Ledger E-073 should say so (bound: 0.823 for scenario 5).
6. Memo "Pass probability, all gates" sits right after the cost condition. Fix: "all four statistical gates (cost is a G1 precondition)".
7. The day-1 protocol does not order Hindi first, so the 22–25/h "fixed before day 1" tier is not operational. Fix: add "Hindi judged first; Kannada only if the rate is ≥ 26/h".
8. The end-to-end launch probability for a good candidate is 0.7985 with the bound (0.776 at 53/h). The 0.8 target is for the final only. Fix: state it.
9. Non-monotone plan: 53/h gives 0.820, 54–55/h give 0.802. Disclose it, or choose the n with the highest bound.
10. Hours charge fractional n/9 repeats while the gate uses floor(n/9). Conservative; state it.
11. Typo in `final_correction_report.md` line 91: "at 20/21 h" should read "at 20/21/h".
12. n = 299 is a knife edge (0.79994). Thresholds are correct, but a rounding question in the live session is possible.
13. Not modelled: the script-checker's own false positives; clustered script errors; the definition of repeat agreement.

### Critical

None. No fabricated or irreproducible number.

---

## (G) Overall verdict and proposed ledger status

- **E-073: CONFIRMED-WITH-CORRECTION.** All numbers reproduce on my independent exact routes. Fix the "any dependence" wording (F1) and the product label (F5). After that it is VERIFIED-eligible, pending the other gate conditions (tests exist per the ledger). Until then, keep it CALCULATED.
- **E-074: CONFIRMED-WITH-CORRECTION.** The ledger row's numbers all reproduce in my own model. Fix the "324 from 54/h" error in the correction report (F3, REJECTED as stated) and the conditional wording of the floors (F2, F4). After that it is VERIFIED-eligible. Until then, keep it CALCULATED.

### Ranked by defence risk (most fragile first)

1. "Nothing certifiable below 22/h" / "no affordable n at 37–43/h": broken by allowing more repeats (21/h, 41/h) or by round(n/9) (43/h).
2. "≥ 0.844 under any dependence": broken by a within-gate ICC of 0.005 (0.732).
3. "324 from 54/h": a plain numeric error (298).
4. "First n reaching 0.8 is 288": 286 under the round / ceil repeat convention.
5. "0.8 pass probability" read as the end-to-end launch probability: it is 0.7985.
6. The 22–25/h "fixed before day 1" claim without a day-1 ordering rule.
7. The scenario 5 figure of 0.827 is the product, not the bound.
8. All remaining thresholds and probabilities: robust.
