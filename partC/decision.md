# Part C decision: staged prompt-first, LoRA adapter only if earned, no rewriter

Revision 5 (C-FIX-004, 2026-12-15), after the blind verification VER-013
(`VER-013_final_independent_verification.md`, §8b, F1–F11; changes listed in `VER-013_correction_report.md`).
Revision 4 (C-FIX-003) followed VER-012 (`final_blind_verification.md`, §C). Revision 3 (C-FIX-002) followed VER-011 (`final_verification.md`,
D1–D14); revision 2 (C-FIX-001) followed VER-010 and the quality review; revision 1 is summarised in
NOTEBOOK C-DEC-001. Revision 4's changes are listed in `final_correction_report.md`.

Status: a proposed decision resting on CALCULATED arithmetic (C-CALC-009, reproduced by C-CALC-010) and
SOURCE-BACKED literature (`research_review.md`). The decision-rule calculations (E-073) are VERIFIED at the
planning values, and the reviewer-schedule arithmetic (E-074) is VERIFIED within the fixed 10% repeat
convention (VER-013); both rest on ASSUMED inputs (win and flag rates, repeat agreement, script correctness,
reviewer speed, policy thresholds). The deployment finding (E-075) is CALCULATED. No model has
been prompted, trained or evaluated. The quantity that decides everything, whether FLM-4B writes natural
casual Hindi and Kannada when asked, is UNKNOWN until the day-1 experiment.

## Recommendation

1. **Start with prompting (C)**, measured on day 1 in Hindi and Kannada by the reviewer, each language
   decided on its own.
2. **Escalate to a LoRA adapter (A) only if it earns its maintenance**: it must match the best prompt (non-
   inferior, ≥ 45 of 100) when the prompt costs ≥ 10% concurrency with prefix caching on, or beat it (≥ 60 of
   100) when it does not. If prompting was killed, the adapter is compared with the current replies and must
   beat them (≥ 60 of 100). In every case: ≤ 5 meaning flags, a held-out capability check within 2 points, and
   gate G5 (below). Gate on day 10, while the A100 is still available.
3. **Serve any adapter unmerged, routed only to certified languages** by the app's language setting. A
   merged adapter would change Tamil, Telugu, Bengali and Marathi, which the plan keeps unchanged. Routing by
   setting protects settings, not languages: a Marathi message typed under a Hindi setting gets the adapter.
4. **Do not build the ≤1B rewriter (B).**
5. **Launch the casual register only where a native speaker has certified it.** Hindi and Kannada if each
   passes the success metric; Tamil, Telugu, Bengali and Marathi stay on current behaviour until a native
   speaker of each has run the same final evaluation (324 items plus 36 repeats, 6 hours each at 60/h,
   ASSUMED rate). The same setting-routing gap applies to the casual prompt: Marathi typed under a Hindi
   setting gets the Hindi prompt or adapter.
   Shipping them unreviewed is a product risk decision, not something our evidence supports.

**Gate G5 (the four unreviewed languages stay unchanged)** has two parts, because vLLM "does not guarantee
the reproducibility of the results by default" (VER-011 D8, vLLM reproducibility page), so byte-identical
outputs could fail with perfect routing and pass offline while failing in mixed batches:
- G5a, routing: the serving request log shows no adapter ID on any request whose language setting is not
  Hindi or Kannada (`g5_routing_ok`).
- G5b, outputs: held-out prompts in the four other languages, run on the adapter-loaded server and on the
  base server. With `VLLM_BATCH_INVARIANT=1` (beta in vLLM) any difference fails. Without it, the number of
  differing prompts is compared with the number that differ between two further base runs under the same
  batching, independent of the base run in the first count (VER-012 V12-13g); the gate fails if the excess is
  significant (exact conditional test at α = 0.05, `g5_output_ok`). It has little power against a leak on a
  few prompts.

## Decision rules (all per language; derivations in `approach_comparison.md` §2)

| stage | sample | rule | pass probability (C, exact binomial; p = win rate, q = flag rate) |
|---|---|---|---|
| day-1 screen | 81 (+ 9 repeats) | go ≥ 50 wins with ≤ 4 flags; kill ≤ 40 wins or ≥ 5 flags; else stage 2 | go 0.946 at p = 0.65 and 0.037 at p = 0.50 with q = 0.02 (wins only: 0.975 / 0.039) |
| day-3 screen (day 8 if week 1 is full) | +81, 162 pooled | go ≥ 94 wins with ≤ 6 pooled flags; else kill | included in the screen row |
| fallback teacher (prompting killed; only at ≥ 53/h) | 60 | in week 2, before day 10: go ≥ 38 | 0.662 at p = 0.65; 0.026 at p = 0.50 |
| adapter gate, day 10 | 100 vs best prompt (vs current replies if prompting was killed) | ≥ 45 with cost benefit, ≥ 60 without; ≤ 5 flags; capability within 2 points; G5 | 0.851 for an equal adapter with cost benefit; 0.028 without |
| success metric, day 19 | 324 (fewer if the reviewer is slow; all thresholds recomputed: 298 → ≥ 166 wins, ≤ 8 flags, ≥ 25 of 33 repeats) | ≥ 180 wins (two-sided 95% Wilson lower bound > 50%); ≤ 9 flags; ≥ 27 of 36 repeats agree; ≤ 20 wrong language or script in 2,000 automatic checks (≥ 99%, ASSUMED policy); cost within budget (G1, a precondition, not a probability) | four statistical gates: 0.849 if independent, ≥ 0.844 under any dependence between the gates given independent judgments within each (0.802 at 298), at p = 0.65, q = 0.02, repeat agreement 0.85, script 99.5% (planning values, ASSUMED); wins and flags alone 0.881; ≤ 0.04 at q = 0.05 |
| kill | | nothing certified by day 19: no casual launch on day 21; current behaviour stays | |

**Joint probability (VER-012 V12-04).** Revision 3 quoted 0.881 as the success metric's pass probability;
that covered only wins and meaning flags. The repeat-agreement and language/script gates also have to pass.
Their probabilities depend on two planning values that nobody has measured: the reviewer's true repeat
agreement (0.85, ASSUMED) and the candidate's true language/script correctness (99.5%, ASSUMED). The gates
are not independent (the same reviewer judges wins, flags and repeats), so the plan uses the Bonferroni lower
bound 1 − Σ(1 − P_i): 0.844 at 324 items, against 0.849 for the product (four gates independent) and 0.881
for the best case, where the failures overlap completely. The bound holds under any dependence *between* the
four gates and is attained when their failures never overlap. It does not cover correlation *within* a gate:
each gate is modelled as independent judgments (binomial) at the planning values. If judgments within the
wins, flags and repeat gates correlate (reviewer drift across sessions, clustered prompts), the bound falls to
0.732 at an intra-class correlation (ICC) of 0.005, 0.666 at 0.01 and 0.578 at 0.02 (C-CALC-009, VER-013 F1).
So 0.844 is a bound on the model's probability at ASSUMED inputs, not a guarantee about the real evaluation.
The bound needs a true repeat agreement of at least 0.827; at 0.80 it is 0.712 (product 0.732). The reviewer's
consistency is unmeasured: day-1 repeats give the first reading. The script gate is checked automatically on
2,000 replies: on the 324 judged replies a 99.5%-correct candidate would pass only 0.919. Cost is a
precondition measured once at G1, outside the probability. The 0.8 target applies to the final evaluation:
end to end, a good candidate passes the day-1 screen 0.9456 of the time, so screen and final together give
0.9456 × 0.8444 = 0.7985 (0.776 at 53/h, where the final uses 293 items) (VER-013 F8).

Why these rules (and why revision 1's were replaced):

- **Success metric.** The win bar asks that native judgment prefer the candidate to today's reply (Wilson
  lower bound > 50%). Meaning is a separate flag with its own exact bound (< 5%). Revision 1's memo required
  ≥ 120 of 200 wins with ≤ 3 flags, which a good candidate (65% wins, 2% flags) passed only 0.405 of the time;
  the 216-item, ≤ 4-flag variant in its supporting table passed it 0.563 (VER-011 D1). At 324 items the four
  statistical gates pass with probability ≥ 0.844 (planning values; any dependence between gates).
  Whole-count thresholds make the probability saw-toothed in n: the bound first reaches 0.8 at 288, falls below
  it at 299–310 (0.79994 at 299, a miss of 6 × 10⁻⁵), and holds from 311. The schedule therefore uses, for each
  reviewer rate, the largest affordable n whose bound is ≥ 0.8, a choice fixed by the rate alone before any
  data (C-FIX-003). Because the rule takes the largest n, not the highest bound, the planned bound is not
  monotone in the rate: 53/h plans 293 items (0.820), 54–55/h plan 298 (0.802), 56/h plans 318 (0.821), and
  324 (0.844) starts at 57/h (VER-013 F3, F9). The rule was chosen after the saw-tooth was seen (disclosed in
  NOTEBOOK C-FIX-003); it is kept because it depends on the rate only.
- **Kill criterion.** Revision 1 killed only if both languages were bad on day 3 (≤ 35 of 81): its rule fired
  0.133 of the time per language for a no-effect prompt, 0.249 in at least one language and 0.018 in both
  (VER-011 D5), so such a prompt survived 98% of the time. The two-stage screen kills a no-effect prompt 96%
  of the time by day 3 (day 8 if week 1 is full), and a meaning-damaging one (10% flags) 92% of the
  time on day 1. The fallback is current behaviour.
- **Adapter gate.** Revision 1 required the adapter to beat the prompt outright (≥ 60 of 100), so an adapter
  that matched the prompt's quality at lower cost passed only 3% of the time. The gate now asks what the
  adapter buys: if it removes a measured cost, matching is enough; if not, it must be better. Meaning and
  capability checks apply in both cases, so a cheap adapter with a 10% flag rate passes only 5% of the time.

The five candidate types (no improvement, natural but meaning-damaging, equal quality at lower cost, better
but too expensive, good in Hindi but poor in Kannada) and their outcomes are tabulated in
`approach_comparison.md` §2 and pinned by `test_E073_decision_rules_on_five_candidates`. Two of the quoted
launch probabilities are products of the four gates taken as independent: the equal-quality adapter's final
pass (0.849; conservative bound 0.844) and "Hindi launches, Kannada does not" (0.827; conservative 0.822)
(VER-013 F5). The "better but too expensive" outcome is asserted, not calculated: the cost budget is defined
with prefix caching on, which G1 measures (VER-011 D6).

## Why this order

- **The reviewer, not the GPU, limits what we can know.** Any path's A100 work fits in 0.07–20 of 168–286
  usable hours (C). The reviewer gives 30 hours: 702 unique judgments (high: 30/h, 4 h calibration) to 2,268
  (low: 90/h, 2 h), 1,458 at medium (60/h, 3 h), before the 1 h launch review is deducted (C). One
  certification costs 324 items per language; the full plan needs 27.9 hours at 60/h and at least 53/h to
  keep the complete metric's pass probability at 0.8, with 10% blind repeats (C, rate and repeat share
  ASSUMED; VER-012 V12-04, VER-013 F2).
- **A and B both need casual training text that does not exist openly** in these languages (S3). It must be
  generated locally, so every path starts with the same question: can a local model write it when prompted?
  That is option C's experiment.
- **B is dominated.** It needs A's training data, takes the main model from 25 to 20 full sequences in the
  medium case (23 / 20 / 19 at equal settings, C, L4 ASSUMED), and holds every reply back until the whole main
  reply exists, if the rewriter needs the whole reply (a design assumption; a sentence-by-sentence rewriter
  would shorten the wait but could change meaning across sentences): about 10 s at the assumed medium reply
  length (6–18 s across scenarios at the 28 ms floor), 16–37 s at the bench's measured latency, whose upper
  end comes from the 32-request run, where 7 sequences were preempted (C). For Kannada and Telugu no ≤1B model has documented
  conversational generation; for Tamil, Minmini-1B reports it on weak, self-reported evidence (UNRESOLVED).
- **A is cheap in compute but costs data and reviewer time.** LoRA needs 5.6 / 21.6 GB at low and medium and
  trains in 0.05–11.2 A100-hours (C). The high case (2,048-token sequences × 16, rank 64, 18 B per trainable
  parameter) needs 78.3 GB: over the 72 GB our assumed 10% planning margin allows, 1.7 GB below 80e9 B and
  about 6.9 GB below what a secondary source reports CUDA exposing, both smaller than the estimate's own
  uncertainty, so it does not fit as configured; a chunked loss brings it to 28.0 GB (VER-011 D10). Full
  fine-tuning with checkpointing fits with AdamW only in the low case (69.4 GB; 80.0 GB at medium leaves
  0.05 GB) and with 8-bit Adam at low and medium (52.6 / 63.2 GB); with a chunked loss AdamW medium is 71.6 GB
  and 8-bit Adam high is 67.85 GB, which fits (C, VER-011 D11, VER-012 V12-11a). It is not planned because it changes every language. A's other costs
  are automatic filtering of about 2,000 pairs and an unmeasured risk to other abilities (S3: LoRA forgets
  less than full fine-tuning, measured in a different setting).
- **C's cost is the prompt.** Without caching it costs 10% of concurrency (an instruction alone, low case)
  to 45% (four in-language examples, high case); two examples at medium cost 29–31% (C). vLLM's prefix caching reference-counts and reuses a shared prefix's KV blocks (S4), so
  most of that is probably recovered (HYPOTHESIS); one load test measures it (G1).

## Reviewer schedule (30 h; `approach_comparison.md` §3)

At 60/h, worst case: calibration 3 + screens 6 + fallback spot-check 2.2 (week 2) + adapter gate 3.7 + final
12 + launch review 1 = 27.9 h, at most 10 h in any week. The day-1 rate picks the tier (C, complete metric;
VER-012 V12-04). On day 1 the reviewer judges Hindi first (81 items + 9 repeats) and Kannada only if the rate
measured on those judgments is ≥ 26/h; Hindi is therefore the language fixed in advance for the 22–25/h tier,
chosen before any outcome is seen (VER-013 F7). The minimum rates below hold with 10% blind repeats per
block, ⌊n/9⌋ whole repeats at the final, and hours charged on n/0.9 judgments (ASSUMED convention; VER-013
F2, F4):

| day-1 rate | plan | what is lost |
|---|---|---|
| ≥ 53/h | full plan, both languages | nothing |
| 44–52/h | both languages, no adapter round | the fallback: a prompting kill means no casual launch |
| 26–43/h | stage 1 in both languages, then only the better one | the second language and the fallback |
| 22–25/h | Hindi only, fixed before day 1 (Kannada is never screened) | as above, without a day-1 comparison |
| < 22/h | nothing certified under this plan | the launch review hears "no casual launch" |

Revision 3 set the two-language floor at 37/h (with gaps at 38–39/h) and the single-language floor at 20/h,
testing wins and flags only. On the complete metric two languages need 44/h and one language fixed in
advance needs 22/h; with the largest-feasible-n rule no rate above a tier's minimum is infeasible. These
floors are not design limits. With round(n/9) repeats the two-language floor is 43/h (C-CALC-009), and if the
repeat count were a free design choice the floors would be 52 / 41 / 21 per hour (VER-013, its scripts
`relax.py`, `relax2.py`; not adopted, because the 10% share was fixed before the data). The spot-check runs in week 2: by day 5 it would put 11.2 h into week 1 at 60/h, and fits only from 71/h (VER-011
D3). When only the better language continues (26–43/h), reusing its day-1 data raises a no-effect prompt's
screen-go probability from 0.039 to 0.073; the fresh final evaluation still stops it (it passes the final
naturalness test 0.026 of the time). Each block holds 10% blind repeats for self-consistency; day 1's 9
repeats per language are a sanity check, not a reliability estimate.

## Remaining uncertainties that matter

| uncertainty | effect if unfavourable | resolved by |
|---|---|---|
| FLM-4B's response to a register instruction in each language | C fails; A needs another teacher | day-1 experiment |
| reviewer speed | plan drops to a smaller tier | day-1 timing |
| reviewer self-consistency (unmeasured) | below a true agreement of about 0.83 the planned 0.8 pass probability fails; certification is unreliable (< 27 of 36) | repeats in every block, first reading on day 1 |
| dependence between the gates | the product (0.849) overstates the pass probability; the plan already uses the bound (0.844) | day-1 and final data (cross-tabulate) |
| correlation within a gate (reviewer drift, clustered prompts) | not covered by the bound: ICC 0.005 gives 0.732 | spread of win rates across sessions and prompt groups |
| unmodelled script-gate errors: the checker's false positives on names, numbers and loanwords; errors clustered by prompt | the script gate fails a good candidate more often than planned | hand-check a sample of flagged replies |
| definition of repeat agreement (forced choice only, or choice and flag) | changes the agreement rate and the 27-of-36 gate | fix it before day 1 |
| a larger open teacher's casual quality (if C fails) | no path supported | 60-pair spot-check in week 2 |
| whether "casual" includes English words or Roman script | prompts, data, rubric and the 99% script rule all change | product decision before day 1 |
| prefix-caching recovery of prompt KV (HYPOTHESIS) | decides G1 | one load test on the production engine |
| vLLM multi-LoRA overhead and engine non-determinism | adapter latency cost; G5b needs batch-invariant mode or a measured base floor | same load test |
| memory estimates (GPT-style activation constant, guessed loss buffers, no CUDA context) | LoRA high and full fine-tuning verdicts move | a measured peak-memory run on the A100 |
| production model and GPU (FLM-4B on L4 ASSUMED) | B's and C's serving numbers change | engineering confirmation |
| style LoRA damage to other abilities | adapter rejected | held-out capability check on day 10 |
| register in Tamil, Telugu, Bengali, Marathi | no human evidence | native reviewers, outside current constraints |

## Conditions that would change the decision

- Prompting passes and prefix caching removes most of its KV cost: ship C, skip A unless it is superior.
- Prompting is killed in both languages and the spot-checked teacher fails (or the reviewer is below 53/h, so
  there is no spot-check): no path is supported by evidence; recommend deferring the casual launch, not
  building more.
- A ≤1B model with credible casual generation in the target languages appears and the product accepts
  non-streamed replies: reopen B.
- Native reviewers for the other four languages become available: run the same final evaluation in each.
