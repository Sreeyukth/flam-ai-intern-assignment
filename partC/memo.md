# Casual replies in six Indic languages: recommendation

**Decision.** Prompt engineering (c) first. A LoRA adapter (a) only if earned by day 10, served unmerged to
Hindi and Kannada settings (Marathi typed under a Hindi setting gets it too). No ≤1B rewriter (b): a
whole-reply rewriter ends streaming. Launch Hindi or Kannada only if it passes; Tamil, Telugu, Bengali and
Marathi keep current behaviour (no reviewer). Nothing has been prompted, trained or evaluated; all numbers
are calculated.

**Assumptions** (`config/c_inputs.json`)
- Production is FLM-4B on one L4 (`bench/model_spec.md`); the A100 is for development.
- Reviewer item: blind forced choice of the more natural reply, plus a flag if the two differ in fact,
  number, name or intent. 60 items/h (30–90), measured day 1; repeat agreement 85% (unmeasured).
- Policy targets: a useful candidate wins 65%, flagged 2%; meaning cap 5%; ≤ 10% concurrency loss.
- Real user prompts exist; FLM-4B is tunable; targets generated locally. Product decides before day 1
  whether casual may mix English or Roman script (the script rule assumes not).

**Back-of-envelope arithmetic** (`calculations.py`, run C-CALC-009; two routes agree)
- Reviewer: 10 h × 3 weeks = 30 h. Worst case at 60/h: calibration 3 + screens 6 + fallback 2.2 + adapter
  gate 3.7 + final 12 (324 per language) + launch review 1 = 27.9 h. With 10% blind repeats: ≥ 53/h: full
  plan; 44–52/h: two languages, no adapter or fallback; 26–43/h: one language; 22–25/h: Hindi only, fixed in
  advance; < 22/h: nothing certified under this plan.
- Data and GPU: 2,000 pairs (1,000–9,200); generation 0.2 A100-hours; LoRA 0.4 h, 22 GB (high case 78 GB,
  over the 72 GB our assumed 10% margin allows; 28 GB with a chunked loss). Full fine-tuning: 69 / 80 /
  143 GB with AdamW, 53 / 63 / 118 GB with 8-bit Adam (68 GB at high with a chunked loss); it changes every language.
- Serving: two in-language examples add 577–674 tokens (proxy tokenizer): 70 → 48–50 sequences at 1,500
  tokens unless prefix-cached (hypothesis: mostly recovered; load test G1). A 52–59 MB unmerged adapter keeps all
  25 full sequences; a 1B rewriter leaves 20 and delays first text about 10 s (6–18 s; 16–37 s measured ITL).

**Success metric** (per language, 324 items, day 19): ≥ 180 wins (two-sided 95% Wilson lower bound > 50%);
≤ 9 meaning flags (exact one-sided upper bound < 5%); ≥ 27 of 36 repeats agree; ≥ 99% correct language and
script in 2,000 automatic checks; cost within budget (G1 precondition). Pass probability, four statistical
gates: 0.85 if independent, ≥ 0.84 under any dependence between gates, given independent judgments within
each (0.73 at within-gate ICC 0.005); needs repeat agreement ≥ 83%.

**Kill criterion** (per language). Prompting, day 1: go at ≥ 50 of 81 with ≤ 4 flags; kill at ≤ 40 wins or
≥ 5 flags; else judge 81 more. Day 3 (day 8 if week 1 is full): go at ≥ 94 of 162 with ≤ 6 flags, else kill
(a no-effect prompt is killed 96%). Below 53/h a kill means no launch; otherwise spot-check a larger
open model on 60 pairs in week 2 (go at ≥ 38). Adapter, day 10: vs best prompt ≥ 45 of 100 if it saves cost,
else ≥ 60; vs current replies ≥ 60; ≤ 5 flags. Nothing certified by day 19: no casual launch on day 21.

**Day-1 experiment.** Answer 81 real prompts per language (all six) with the current prompt and an English
register instruction. The reviewer judges 81 Hindi items plus 9 repeats first, then Kannada only if the
measured rate is ≥ 26/h (both: 3 hours at 60/h). Record items/hour (it sets the tier), wins, flags, repeat
agreement; in all six: script, kept numbers and names, tokens.
