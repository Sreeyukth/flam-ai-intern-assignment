# Part C approach comparison: A (LoRA SFT) vs B (≤1B rewriter) vs C (prompting)

Revision 5 (C-FIX-004, 2026-12-15), after the blind verification VER-013
(`VER-013_final_independent_verification.md`, §8b, F1–F11; changes listed in `VER-013_correction_report.md`).
Revision 4 (C-FIX-003) followed VER-012 (`final_blind_verification.md`, §C; `final_correction_report.md`).
Revision 3 (C-FIX-002)
followed VER-011 (`final_verification.md`, D1–D14; `correction_report.md`). All numbers come from run
C-CALC-009 (`results/C-CALC-009/calc/calculations.json`), produced by `calculations.py` from
`config/c_inputs.json`. Run C-CALC-010 (`check_independent.py`, separate code: closed forms, lgamma
binomials, exact fractions for the repeat count, full enumeration of the two-stage screen, pairwise
enumeration of the day-1 language choice, its own tier scan, a term-ratio beta-binomial) reproduces every
shared value. Earlier runs (C-CALC-001 to 008) are kept and marked superseded; C-CALC-009 changes no value of
C-CALC-007 and only adds the VER-013 quantities.

Labels: **S** source-backed, **C** calculated, **A** assumed, **V** verified in Part A/B, **U** unknown.
"Low" sets every input to its least demanding plausible value, "high" to its most demanding. No model has
been prompted, trained or evaluated: every number below is arithmetic on stated inputs. Reproduce:

```
submission/.venv/bin/python submission/partC/calculations.py --out <new dir>
submission/.venv/bin/python submission/partC/check_independent.py
```

## 1. Budgets

| quantity | low | medium | high | label |
|---|---|---|---|---|
| A100 wall-clock hours (14 days) | 336 | 336 | 336 | given |
| A100 usable hours (usable share 0.85 / 0.7 / 0.5) | 286 | 235 | 168 | C from A |
| reviewer hours before launch review (10 h/week × 3 weeks) | 30 | 30 | 30 | given |
| reviewer judgments/hour | 90 | 60 | 30 | A (measured on day 1) |
| unique judgments after 2–4 h calibration and 10% blind repeats | 2,268 | 1,458 | 702 | C |

Revision 1 also shortened the review window to 2.5 and 2 weeks in the medium and high scenarios. The
assignment gives three weeks, so that was a second, unstated cut on top of the slower rate (VER-010 E-065);
the window is now fixed at 30 hours and only the rate varies.

## 2. Decision rules and what they cost in judgments

Every rule is per language (Hindi and Kannada separately) and uses one item type: a blind, order-randomised
forced choice "which reply sounds more natural?" between the candidate and the current reply, plus a
separate yes/no flag "do the two replies differ in any fact, number, name, instruction or intent?". There is
no tie option; identical replies are detected automatically and replaced. Every flag counts against the
candidate, so the meaning estimate is conservative. Naturalness and meaning are scored separately and both
must pass.

| rule | sample | threshold | statistical basis | label |
|---|---|---|---|---|
| day-1 screen, stage 1 | 81 (+ 9 blind repeats = 90 judgments) | go at ≥ 50 wins with ≤ 4 flags; stop at ≤ 40 wins; meaning kill at ≥ 5 flags (overrides a win go) | 50/81 is the smallest count whose two-sided 95% Wilson lower bound (z = 1.96) exceeds 0.5; 5 flags reject a 2% flag rate at α = 0.05 (P = 0.023) | C |
| day-3 screen, stage 2 (only if 41–49 wins; day 8 if week 1 is full) | +81 (162 pooled) | go at ≥ 94 of 162 with ≤ 6 pooled flags; else kill | same tests at n = 162 | C |
| teacher spot-check (only if prompting is killed, and only at ≥ 53/h) | 60 | in week 2, before the day-10 gate: go at ≥ 38 | Wilson lower bound > 0.5 at n = 60 | C |
| adapter gate, day 10 | 100 | vs the best prompt: ≥ 45 if the adapter saves cost (non-inferior), ≥ 60 if not (superior); vs current replies if prompting was killed: ≥ 60; kill at ≥ 6 flags; G5 | Wilson lower bound > 0.35 or > 0.5 | C from A (margin 0.35 ASSUMED) |
| final success metric, day 19 | 324 (all thresholds recomputed at a smaller n) | ≥ 180 wins; ≤ 9 flags; ≥ 27 of 36 repeats agree (75%, per language); ≤ 20 wrong language or script in 2,000 automatic checks (≥ 99%, ASSUMED policy); cost within budget (G1, a precondition) | wins: two-sided 95% Wilson lower bound > 0.5; flags: exact one-sided Clopper-Pearson 95% upper bound < 5%, i.e. P(X ≤ 9 \| 0.05) ≤ 0.05; repeats: ⌈0.75 × repeats⌉; script: ⌊0.01 × 2,000⌋ | C |

Sample sizes. A 5% cap on meaning changes can only be shown with whole flag counts. Under the final rule's
one-sided exact test, the smallest n from which the observed flags keep the upper bound below 5% is
124 / 208 / 410 at an observed 1% / 2% / 3% (C). Revision 2 quoted 142 / 257 / 539, which come from the
superseded two-sided Wilson bound; revision 1 quoted 115 / 203 / 457, which also allowed fractional flags
(VER-010, VER-011 D13).

**Pass probability of the complete metric (C-FIX-003, VER-012 V12-04).** Revisions 2 and 3 quoted 0.881,
which covers only the wins and meaning-flag gates. The metric has four probabilistic gates; cost is a
precondition measured once at G1, not a probability. At 324 items, with p = 0.65 and q = 0.02 (policy
targets, A), a true repeat agreement a = 0.85 and a true language/script correctness s = 0.995 (planning
values, A):

| gate | threshold at 324 | P(pass) (C) |
|---|---|---|
| wins | ≥ 180 of 324 | 0.9998 |
| meaning flags | ≤ 9 of 324 | 0.8813 |
| repeat agreement | ≥ 27 of 36 | 0.9649 |
| language and script | ≤ 20 wrong of 2,000 | 0.9985 |
| all four, if independent (product) | | 0.849 |
| all four, any dependence between the gates (Bonferroni: 1 − Σ(1 − P_i)) | | 0.844 |
| all four, failures fully overlapping (Fréchet upper bound: min P_i) | | 0.881 |
| all four (Bonferroni), judgments within the wins, flags and repeat gates correlated: ICC 0.005 / 0.01 / 0.02 | | 0.732 / 0.666 / 0.578 |

Independence is not justified: wins and flags are judged on the same items by the same person, and a
reviewer who agrees with themselves less may also judge differently. The plan therefore uses the Bonferroni
bound for every tier test (≥ 0.8). It holds under any dependence between the four gates and is sharp: failures
that never overlap attain it (VER-013 §3). It rests on each gate's own model, independent judgments within the
gate at the planning values (binomial). Correlation within a gate (reviewer drift across sessions, prompts
clustered by topic, script errors clustered by prompt) is not covered: modelled as beta-binomial with an
intra-class correlation (ICC) of 0.005 in the wins, flags and repeat gates, the bound falls to 0.732
(C-CALC-009, `full_metric_icc`; VER-013 F1). The 0.844 therefore bounds the model's probability at ASSUMED
inputs; it is not a guaranteed lower bound on the real evaluation. The reviewer's consistency is unmeasured
until day 1. The bound needs a true repeat
agreement of at least 0.827 (0.823 for the product). Sensitivity: at a = 0.80 the repeat gate passes 0.832,
the product 0.732 and the bound 0.712; at a = 0.75 the bound is 0.468; at s = 0.99 (a = 0.85) the bound is
0.405, because 2,000 checks then expect exactly 20 errors. The script gate uses 2,000 automatic checks, a
change made in this revision: on the 324 judged replies alone a candidate that is 99.5% correct would pass
only 0.919.

The bound is saw-toothed in n, because all thresholds move in whole counts. Its first n reaching 0.8 is 288;
n = 234–287 and 299–310 fall below it; every n ≥ 311 reaches it. The wins-and-flags probability alone
(revision 3's quantity) first reaches 0.8 at 234, falls below it at 237–259 and 280–285 (lowest 0.735 at
259) and holds from 286. The schedule (§3) uses, for each reviewer rate, the largest affordable n whose
bound is ≥ 0.8; it depends only on the rate, so it is fixed before any data. At a smaller n every threshold
is recomputed: at 298 items, ≥ 166 wins, ≤ 8 flags, ≥ 25 of 33 repeats, bound 0.802 (V12-22). One item more is
a knife edge: n = 299 gives 0.79994 (C-CALC-009). The repeat count follows a convention: ⌊n/9⌋ whole repeats
per language at the final (10% of judgments; 36 at 324, 32 at 293), while hours are charged on n/0.9
judgments, i.e. fractional repeats, which is conservative (A; VER-013 F4). Under round(n/9) the first n whose
bound reaches 0.8 is 286 instead of 288.

The 0.8 target is the final evaluation's pass probability. End to end, a good candidate (p = 0.65, q = 0.02)
must also pass the day-1 screen (0.9456), so screen and final together give 0.9456 × 0.8444 = 0.7985, and
0.776 at 53/h, where the final uses 293 items (C-CALC-009; VER-013 F8).

Operating characteristics (exact binomial, C; p = true win rate, q = true flag rate):

| p | 0.50 | 0.55 | 0.60 | 0.65 | 0.70 |
|---|---|---|---|---|---|
| P(screen go), wins only | 0.039 | 0.280 | 0.746 | 0.975 | 1.000 |
| P(screen go), with the meaning kill at q = 0.02 | 0.037 | 0.269 | 0.718 | 0.946 | 0.975 |
| P(final naturalness pass) | 0.026 | 0.443 | 0.954 | 1.000 | 1.000 |

| q | 0.01 | 0.02 | 0.03 | 0.05 | 0.10 |
|---|---|---|---|---|---|
| P(final meaning pass) | 0.998 | 0.881 | 0.492 | 0.036 | ≈ 0 |
| P(stage-1 meaning kill, n = 81) | | 0.023 | | 0.381 | 0.917 |

Final pass, wins and flags: 0.881 at p = 0.65, q = 0.02; 0.841 at p = 0.60. All four gates (bound): 0.844
and 0.798. The revision-1 memo's rule (≥ 120 of 200
wins, ≤ 3 flags) passed a good candidate (p = 0.65, q = 0.02) 0.405 of the time, so it failed more often than
it passed; the 216-item, ≤ 4-flag variant in revision 1's supporting table passed it 0.563 (VER-010 QR-05,
VER-011 D1).

Why these thresholds. The 50% bar asks only that native judgment prefers the candidate over today's reply,
which is what the product asked for; a stricter win bar would reject useful improvements with no stated
reason. The 5% meaning cap is the one quality bar set from outside the data (A). The screen's meaning kill is
deliberately looser than the final bound (5 of 81 = 6.2% observed): its job is to stop clearly damaging
candidates early, not to certify. A screen pass therefore says "worth the final evaluation", never "safe".

### The five candidate types (C-CALC-009, `decision_rules.test_cases`; launch probabilities are products of the four gates taken as independent, with the conservative Bonferroni value beside them where quoted)

| candidate | what the rules do | probabilities (C) |
|---|---|---|
| 1. no improvement (p = 0.50, q = 0.02) | killed by day 3 (day 8 if week 1 is full) | killed 0.963; launched 0.001. Revision 1's day-3 rule killed it 0.133 of the time in one given language, 0.249 in at least one and 0.018 in both, and acted only on both (VER-011 D5) |
| 2. more natural but changes meaning (p = 0.70, q = 0.10) | killed on meaning at stage 1 even though it wins on naturalness | meaning kill 0.917; final meaning pass ≈ 0; launched ≈ 0 |
| 3. adapter of equal quality to the prompt, lower cost (p = 0.50 vs prompt) | passes the non-inferiority gate, then must pass the same final metric | gate pass 0.851, then final 0.849 as a product (bound 0.844; wins and flags alone 0.881). The same adapter passes 0.024 if clearly worse (p = 0.35), 0.050 if it damages meaning (q = 0.10), 0.028 if it brings no cost benefit. Revision 1 passed it 0.028 |
| 4. better but too expensive (p = 0.70) | ASSERTED, not calculated. It passes the quality screen (0.975); whether it fails the cost condition is not computed: the budget is defined with prefix caching on, and that loss is UNKNOWN until G1 (VER-011 D6). If G1 measures ≥ 10%, it fails the cost condition and the cost motive opens the adapter gate at the non-inferiority bar | prompt concurrency loss without caching: 0.095 / 0.314 / 0.452 (low / medium / high); the low case is within the 10% budget even without caching. A rewriter fails by design (no streaming) |
| 5. good Hindi (p = 0.70), poor Kannada (p = 0.50) | Hindi continues, Kannada is killed; Hindi can launch alone | Hindi go 0.975; Kannada killed 0.963; Hindi launches and Kannada does not: 0.827 as a product (conservative 0.822: Hindi's final by the Bonferroni bound, Kannada's launch by the Fréchet upper bound; VER-013 used the product for Kannada and got 0.823; 0.858 counting wins and flags only). Under revision 1's "both languages" rule Kannada survived day 3 almost surely (kill ≈ 0) |

The rules do not contradict each other: every go test is the same Wilson-lower-bound-above-0.5 test at a
different n (81, 162, 324), the screen stop (≤ 40) can never coincide with a go (≥ 50), the non-inferiority
bar is used only when the adapter's cost benefit is measured, and the meaning check gets stricter as n grows
(screen 6.2% observed, final 2.8% observed). A test (`test_E073_rules_do_not_contradict`) pins this.

## 3. Reviewer schedule (worst case: every conditional round in the tier runs)

Inputs: 10 h/week cap (given), 3 h calibration in week 1 (A), 1 h launch review on day 21 (A, counted
inside the 30 h), 10% blind repeats in every block (A; hours charged on n/0.9 judgments, ⌊n/9⌋ whole repeats
in the final gate). Day-1 order (VER-013 F7): the reviewer judges Hindi first (81 + 9 repeats) and Kannada
only if the rate measured on those judgments is ≥ 26/h, the one-language-both-screened minimum; below it
Hindi is the language fixed in advance, chosen before any outcome is seen. The rule reads the rate, never the
wins (`day1_languages`). Blocks are placed in week order; a tier is dropped if
a block does not fit. The final n is the largest n the remaining hours afford whose complete-metric bound is
≥ 0.8 (C-FIX-003); a tier is also dropped when no affordable n reaches 0.8. Only the full tier contains the
fallback (teacher spot-check and adapter round); in every other tier a prompting kill means no casual launch
(VER-011 D4).

Readings of the block model (VER-012 V12-10a): week-1 slack is never used for the final evaluation
(conservative). In the full tier the final evaluation starts after the day-10 gate (days 10–14). The
fallback puts the spot-check, pair generation, filtering, training and the 100-item gate inside days 8–10:
compute fits (0.2 + 0.4 A100-hours at medium), but the calendar is tight.

| rate (A) | tier | weekly hours | total | final n per language (thresholds, pass probability) | stage 2 by | fallback |
|---|---|---|---|---|---|---|
| 90/h | full | 7.0 / 10.0 / 3.0 | 20.0 h | 324 (≥ 180, ≤ 9, ≥ 27/36, 0.844) | day 3 | yes |
| 60/h (medium) | full | 9.0 / 10.0 / 8.9 | 27.9 h | 324 (≥ 180, ≤ 9, ≥ 27/36, 0.844) | day 3 | yes |
| 53/h | full | 9.8 / 10.0 / 10.0 | 29.8 h | 293 (≥ 164, ≤ 8, 0.820) | day 3 | yes |
| 54–55/h | full | 9.7 / 10.0 / 9.9 and 9.5 / 10.0 / 9.5 | 29.5 h and 29.1 h | 298 (≥ 166, ≤ 8, 0.802) | day 3 | yes |
| 56/h | full | 9.4 / 10.0 / 10.0 | 29.4 h | 318 (0.821) | day 3 | yes |
| 57/h | full | 9.3 / 10.0 / 9.9 | 29.2 h | 324 (0.844) | day 3 | yes |
| 52/h | no adapter round | 9.9 / 10.0 / 4.8 | 24.8 h | 324 (0.844) | day 3 | no |
| 45/h | no adapter round | 7.0 / 10.0 / 9.7 | 26.7 h | 298 of 303 affordable (≥ 166, ≤ 8, ≥ 25/33, 0.802) | day 8 | no |
| 44/h | no adapter round | 7.1 / 10.0 / 10.0 | 27.1 h | 295 (≥ 165, ≤ 8, 0.816) | day 8 | no |
| 30/h (high) | one language only | 9.0 / 10.0 / 6.0 | 25.0 h | 324 (0.844) | day 8 | no |
| 22/h | Hindi only, fixed before day 1 | 7.1 / 10.0 / 10.0 | 27.1 h | 295 (0.816) | day 8 | no |

At 60/h: calibration 3 + stage 1 3.0 + stage 2 3.0 (week 1) + spot-check 2.2 + adapter gate 3.7 + final 4.1
(week 2) and 7.9 (week 3) + launch review 1 = 27.9 h. Minimum rate for each tier (C):

| tier | minimum rate | note |
|---|---|---|
| full plan | 53/h | at 52/h it affords 284 items, below 288, the first n whose bound reaches 0.8 (unchanged from revision 3, now on the complete metric) |
| no adapter round (two languages) | 44/h | revision 3 said 37/h on wins and flags alone; at 37–43/h no affordable n reaches 0.8 on the complete metric |
| one language (both screened on day 1) | 26/h | |
| one language chosen before day 1 (Hindi) | 22/h | revision 3 said 20/h; at 20/21/h it affords 261/278 items, all below 0.8 |
| none | < 22/h | nothing certified under this plan: no casual launch |

These minimums hold under the fixed 10% repeat convention (A). They are not design limits: with round(n/9)
repeats the two-language minimum is 43/h (the others unchanged; C-CALC-009), and if the repeat count were
chosen freely per rate the minimums would be 52 / 41 / 21 per hour for the full plan, two languages and one
fixed language (VER-013, `VER-013_scripts/relax.py`, `relax2.py`; not adopted, because the 10% share was fixed
before any data). No rate above a tier's minimum is infeasible (revision 3's gaps at 38–39/h came from
testing a fixed n on a saw-toothed curve). The plan is not monotone in the rate: the largest affordable n with
bound ≥ 0.8 gives 0.820 at 53/h but 0.802 at 54–55/h, because 299–310 fall below 0.8 and 298 is the largest
usable n until 56/h (VER-013 F9). A switch to "the affordable n with the highest bound" was considered and not
made: it would be a second rule change after seeing the saw-tooth.

Stage 2 lands in week 1 (day 3) when week 1 has room: from 52/h in the two-language tiers, from 39/h in
the one-language tier; otherwise day 8. The spot-check sits in week 2: putting it by day 5
would load week 1 with 3 + 3.0 + 3.0 + 2.2 = 11.2 h at 60/h, and fits only from 71/h (VER-011 D3). When only
the better language continues, its day-1 data are reused, which raises a no-effect prompt's screen-go
probability from 0.039 to 0.073 (wins only; 0.071 with the meaning kill); the fresh final evaluation still
stops it, since it passes the final naturalness test 0.026 of the time (VER-011 D13). Context (VER-012
V12-08): if both languages continued independently, P(at least one go) would be 1 − (1 − 0.0389)² = 0.076
(0.074 with the meaning kill, from 0.0375), so
selection inflates only the chosen language's rate, not the plan's chance of a false go. Tamil, Telugu,
Bengali and Marathi get no human review in any tier.

## 4. Option A: LoRA SFT

| quantity | low | medium | high | label |
|---|---|---|---|---|
| SFT pairs (LIMA 1k; LIMA 7B footnote ≥2k; QLoRA/AlpaGasus ~9.2k) | 1,000 | 2,000 | 9,200 | A anchored on S |
| reply length, English-equivalent tokens | 120 | 200 | 350 | A |
| mean target-language reply (× mean six-language parity) | 219 | 365 | 640 | C from V (E-042 proxy) |
| candidates generated per kept pair | 2 | 3 | 5 | A |
| offline generation rate on the A100 | 9,321 tok/s | 3,107 tok/s | 921 tok/s | C from S + A |
| pair generation | 0.01 h | 0.20 h | 8.9 h | C |
| training tokens (pairs × example × 2/3/4 epochs) | 1.08 M | 5.29 M | 56.3 M | C |
| LoRA training at 6N FLOPs/token (8N high, recompute counted), MFU 45/30/15% | 0.05 h | 0.40 h | 11.2 h | C from S + A |
| trainable LoRA parameters (r = 8 attention / 16 all / 64 all) | 4.6 M | 27.4 M | 117.8 M | C |
| training sequences × micro-batch | 1,024 × 4 | 1,024 × 8 | 2,048 × 16 | A |
| LoRA memory: base + adapter states (16 / 16 / 18 B/param) + checkpointed activations + logits | 5.6 GB (4-bit base, bf16 embeddings) | 21.6 GB | 78.3 GB | C |
| of which logits (fp32 logits + loss buffers, 2 / 10 / 14 B per element) | 1.0 GB | 10.5 GB | 58.7 GB | C from A |
| LoRA memory with a chunked loss (bf16 logits only, 2 B per element) | 5.6 GB | 13.2 GB | 28.0 GB | C from A |
| full fine-tune, AdamW (16 / 16 / 18 B/param + activations) | 69.4 GB | 80.0 GB | 143.4 GB | C from S |
| full fine-tune, AdamW, chunked loss | 69.4 GB | 71.6 GB | 93.0 GB | C |
| full fine-tune, 8-bit Adam (12 B/param + activations) | 52.6 GB | 63.2 GB | 118.2 GB | C from S |
| full fine-tune, 8-bit Adam, chunked loss | 52.6 GB | 54.8 GB | 67.85 GB | C |
| fits 80e9 B with a 10% planning margin (≤ 72 GB; A) | LoRA, AdamW, 8-bit | LoRA, 8-bit, AdamW only with a chunked loss | LoRA with a chunked loss; full fine-tune only with 8-bit Adam and a chunked loss (67.9 GB) | C |

Revision 1 counted logits at 4 B per element and LoRA FLOPs at 4N. With fp32 logits and loss buffers, and the
recomputed forward pass that gradient checkpointing adds, medium LoRA memory is 21.6 GB (was 15.3). The high
case is 78.3 GB: 1.7 GB below 80e9 B (2.1%), about 6.9 GB below the 85.2e9 B a secondary source reports CUDA
exposing on an A100-SXM4-80GB. Both margins are smaller than the estimate's own uncertainty (GPT-style
activation constant, guessed 14 B per logit element) and exclude CUDA context, cuBLAS workspace and allocator
fragmentation, so the high case does not fit as configured; a chunked loss brings it to 28.0 GB (27.7 GB at
16 B/param adapter states). Revision 2 called it "only just fits" (VER-011 D10). The planning margin of 10%
is ASSUMED; the unit is decimal (80e9 B), as in every estimate here.

Full fine-tuning depends on the optimizer and the configuration (gradient checkpointing, the sequence lengths
and batches above, Hugging Face-style fp32 logits). With AdamW it fits only the low case (69.4 GB); 80.0 GB at
medium leaves 0.05 GB and does not fit in practice; with a chunked loss AdamW medium is 71.6 GB. With 8-bit
Adam it fits at low and medium (52.6 / 63.2 GB), and at high only with a chunked loss as well (67.85 GB;
AdamW with a chunked loss is 93.0 GB at high). Revision 3's fit row called the high case "LoRA only with a
chunked loss", which missed this (VER-012 V12-11a). Revision 1's "does not safely fit" (≥ 74 GB) and revision 2's
"fits only with 8-bit Adam" are both wrong (VER-010 E-066, VER-011 D11). Full fine-tuning is not planned for
a different reason, in §7: it changes every language.

Training tokens count both the formal and the casual reply per example (`tok_pair = 2 × reply + prompt`); a
prompt → casual-reply example would be about 515 tokens instead of 881 at medium, so the training hours are
conservative (VER-011 D13).

LoRA FLOPs factor (A): PaLM App. B splits training compute into 2N forward and 4N backward per token (S). With
the base frozen, weight gradients are needed only for the adapters, leaving ≈ 4N; gradient checkpointing
recomputes the forward pass (+2N), so 6N (8N in high). No source states the LoRA factor directly.

Reading: compute is not the obstacle; data and reviewer time are. Even the high scenario uses 20 of 168
usable A100-hours.

## 5. Option B: ≤1B rewriter on the production GPU (L4 ASSUMED)

| quantity | low: Qwen2.5-0.5B-Instruct | medium: gemma-3-1b-it | high: Qwen3-0.6B | label |
|---|---|---|---|---|
| parameters | 0.494 B | 0.99989 B | 0.752 B stored | S |
| fp16 weights | 0.99 GB | 2.00 GB | 1.50 GB | C |
| concurrent rewrites reserved | 8 | 16 | 25 | A |
| main-model KV pool (12.08 GB, V E-047) after rewriter | 11.04 GB | 9.73 GB | 6.62 GB | C |
| full 4096-token main sequences | 25 → 23 | 25 → 20 | 25 → 14 | C |
| same, every model at the medium reservation (16 rewrites) | 23 | 20 | 19 | C |
| extra weight bytes read per generated token | +11.8% | +23.8% | +17.9% | C |
| first visible text, at the 28.0 ms/step floor | 6.1 s | 10.2 s | 17.9 s | C |
| first visible text, at the bench's measured ITL (43.1–101.79 ms, `bench_log.csv`; 101.79 ms is the 32-request run with 7 sequences preempted, 96.07 ms the slowest without preemption) | 9.5–22.3 s | 15.8–37.2 s | 27.6–65.1 s | C from V |
| documented casual or conversational generation, ≤1B | Kannada, Telugu: none found. Tamil: Minmini-1B, self-reported, 2 raters at about 50% agreement | | | S (S2), UNRESOLVED |

Revision 1's "25 → 14" row compared three models at three reservations; at equal reservations the spread is
23 / 20 / 19 (VER-010 E-067). The 28.0 ms floor understates latency: the bench's measured inter-token latency
gives 16–37 s before the first word in the medium case. Revision 1 also said "no ≤1B model has documented
casual generation in Kannada, Tamil or Telugu"; Minmini-1B reports Tamil conversational results, so that was
too strong (VER-010 E-069). Its evidence is weak (self-reported, two raters, about 50% agreement), and nothing
was found for Kannada or Telugu.

Reading: B costs serving capacity, removes streaming, and needs the same synthetic pairs as A to train. An
unmerged LoRA adapter on the main model (§7) gives the same "base untouched" property without the second
generation pass.

## 6. Option C: prompting

| quantity | low (instruction only, XLM-R parity) | medium (200-tok instruction + 2 shots, o200k parity) | high (400 + 4 shots) | label |
|---|---|---|---|---|
| extra prompt tokens, Hindi | 100 | 577 | 1,658 | C from A + V |
| extra prompt tokens, Kannada | 100 | 672 | 1,974 | C |
| extra prompt tokens, Tamil | 100 | 674 | 1,981 | C |
| same at XLM-R parity (medium, six languages) | | 490–527 | 1,367–1,489 | C |
| sequences at a typical request (1,000 / 1,500 / 2,500 tokens), before → after | 105 → 95 | 70 → 48–50 (51–52 at XLM-R parity) | 42 → 23–25 | C |
| with vLLM automatic prefix caching (APC) of a fixed prefix | the shared prefix's KV blocks are reference-counted and reused across requests (S4); HYPOTHESIS: most of the loss above is recovered; not measured, gate G1 tests it | | | S (S4) + HYPOTHESIS |
| evidence that prompting moves register in instruction-tuned chat models, six languages | none found | | | S (S3) |

Both proxy tokenizers bracket the unknown FLM-4B tokenizer (A3, E-042); which one it resembles is UNKNOWN.

Reading: an English instruction alone is cheap. In-language few-shot examples cost about 30% of concurrency
at a 1,500-token request without prefix caching. With APC the shared prefix is stored once; that the remaining cost
is small is a HYPOTHESIS, and one load test measures it (gate G1, §2).

## 7. Deploying an adapter without changing the four unreviewed languages (QR-06)

The plan launches casual replies only in languages a native speaker has certified and leaves Tamil, Telugu,
Bengali and Marathi unchanged. Any deployment must preserve that.

| option | unreviewed languages unchanged? | serving cost (C, L4 ASSUMED) | operations | verdict |
|---|---|---|---|---|
| shared merged adapter | no: merged weights change every language | none | one model | rejected |
| full fine-tune, one per language group | only with a second full model | 25 → 7 full sequences (second 8.4 GB copy) | two models | rejected |
| one hi+kn adapter, unmerged, applied only to Hindi and Kannada settings | yes for other settings, if routing is exact (G5a, G5b below); not for Marathi text typed under a Hindi setting | adapter 9 / 52–59 / 208–236 MB bf16 depending on the inferred MLP shape; keeps 25 sequences (336 MB of slack before the 25th is lost); multi-LoRA compute overhead UNKNOWN | route by the app's language setting, not script detection (Hindi and Marathi share Devanagari) | chosen if an adapter is earned |
| separate hi and kn adapters | yes | 2 × the above | two adapters, two gates | only if one shared adapter fails one language |
| prompt-only, per-language prompts | yes: the casual prompt is attached only to certified languages | §6 | prompt table per language | default |

Revision 1's "serving cost: none after merge" assumed a merged adapter, which contradicts the four-language
rule (VER-010 QR-06).

Gate G5 (VER-011 D8). Revision 2's G5, "byte-identical outputs on the other four languages under greedy
decoding", cannot prove that those languages are unchanged: vLLM "does not guarantee the reproducibility of
the results by default", so outputs can differ with perfect routing (a false alarm), and an offline pass says
nothing about mixed adapter/base batches in production. The gate is now two checks:
- G5a, routing: the request log shows no adapter ID on any request whose setting is not Hindi or Kannada
  (`calculations.g5_routing_ok`). This tests the property directly.
- G5b, outputs: held-out prompts in the other four languages on the adapter-loaded server and on the base
  server. With `VLLM_BATCH_INVARIANT=1` (beta) any difference fails. Without it, the differing prompts are
  compared with those differing between two further base runs under the same batching, independent of the
  base run used for m_adapter (otherwise the two counts are correlated; VER-012 V12-13g), and the gate fails if the
  excess is significant: P(X ≥ m_adapter | X ~ Bin(m_adapter + m_base, 0.5)) ≤ 0.05 (`g5_output_ok`; e.g.
  5 vs 0 fails, 4 vs 0 and 8 vs 3 pass). Its power against a leak on a few prompts is low.
Setting-based routing protects settings, not languages: a Marathi message under a Hindi setting gets the
adapter. That gap is accepted and stated; detecting the message's language would not separate Hindi from
Marathi reliably either, since both use Devanagari.

## 8. Comparison matrix

| criterion | A: LoRA SFT | B: ≤1B rewriter | C: prompting |
|---|---|---|---|
| quality potential | bounded by the teacher (local prompting + filtering); can be more consistent than C | bounded by the same teacher and by a ≤1B model with weak or no evidence in kn/ta/te | bounded by FLM-4B's instruction-following in each language (U) |
| implementation complexity | data generation, automatic filters, training, unmerged routing, regression check | everything in A plus a second serving stage | prompt variants only |
| data required | 1k–9k filtered pairs (A); none exists openly (S) | same as A | 0–4 examples per language |
| GPU (A100) | 0.07–20 h of 168–286 (C) | similar to A for a ≤1B model | minutes, for evaluation generation |
| serving cost | unmerged adapter: no KV cost, multi-LoRA overhead U | 25 → 20 full sequences at medium (C) | −10% (instruction only) to −45% concurrency without caching (C); small with APC is a HYPOTHESIS (G1) |
| latency | unchanged except multi-LoRA overhead (U) | first text after the whole main reply: 10–37 s at medium (C) | prefill of 100–2,000 extra tokens; largely skipped with APC (S4) |
| risk | meaning drift, narrow style, forgetting (U for small style sets) | meaning drift in rewrite, streaming loss, two models | inconsistent register, long prompts, over-informal output |
| time to launch | data day 3–5, candidate by day 10 | longer than A | days |
| evaluation difficulty | same human budget plus the gate and a capability check | same plus latency checks | same human budget |
| reversibility | drop the adapter or its route | remove the stage | edit the prompt |
| four unreviewed languages | unchanged for their settings by routing (G5a, G5b) | unchanged only if the stage is routed | unchanged if the prompt is routed |

## 9. What would change the ranking

| observation | effect |
|---|---|
| day 1: prompted FLM-4B reaches ≥ 50 of 81 in a language | C goes to the final evaluation in that language; A only if G1 shows a real cost |
| day 1–3: prompting is killed in both languages | at ≥ 53/h, spot-check a larger open model as teacher in week 2; if it fails (< 38 of 60), or the rate is below 53/h, no path is supported and launch is deferred |
| prefix caching recovers most of the few-shot KV cost | G1 fails, the adapter must be superior (≥ 60 of 100) to justify itself |
| a ≤1B model shows credible casual generation in kn/ta/te AND the product accepts no streaming | B could be reconsidered |
| the reviewer measures < 53 judgments/hour | drop the adapter round and the fallback; 44–52/h two languages; 26–43/h certify one language; 22–25/h Hindi only, fixed before day 1; < 22/h nothing certified under this plan (all with 10% blind repeats) |
| judgments within a gate correlate (reviewer drift, clustered prompts) | the 0.8 planning probability fails at a small ICC (0.732 at 0.005); session-level win rates on day 1 and in week 2 show it |
| true repeat agreement below about 0.83 | the planned 0.8 pass probability no longer holds (0.712 at 0.80); calibration on day 1 shows the reviewer's agreement early |
| production is not FLM-4B on an L4 | serving rows change; the reviewer-bound conclusion does not |
