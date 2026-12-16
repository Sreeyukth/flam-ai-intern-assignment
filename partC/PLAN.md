> **Superseded (2026-12-14, C-FIX-001).** This is the reconnaissance plan, kept as written. Its numbers
> (e.g. the 30 h table, `scripts/backofenvelope.py`, the 81-pair rules) were replaced by `calculations.py`
> (run C-CALC-003), `approach_comparison.md`, `decision.md` and `memo.md`. Read those for current values.

# Part C plan: casual-register decision memo (reconnaissance, 2026-12-14)

Status: plan only. Nothing here is a result. Predictions are recorded in NOTEBOOK entry C-RECON-001 before
any calculation runs.

## 1. Exact requirements (assignment PDF, Part C, 15 pts)

> Scenario: the product team wants our assistant's replies to sound casual and conversational in Hindi,
> Kannada, Tamil, Telugu, Bengali and Marathi — current outputs are too formal/textbook. Three paths are on
> the table: (a) an SFT pass on synthetic "casualized" response pairs (b) a small (≤1B) inference-time
> rewriter model after the main model (c) prompt-engineering only
>
> Constraints: one A100-80GB for 2 weeks, one native-speaker reviewer (Hindi + Kannada only) for 10 h/week,
> launch review in 3 weeks, no external API budget.
>
> Write a ≤1-page recommendation containing, explicitly labelled: your assumptions, back-of-envelope
> arithmetic (data volume, training or serving cost, reviewer throughput), a success metric with a numeric
> threshold, a kill criterion (the observation that would make you abandon your chosen path, and by when),
> and the first experiment you would run on day 1. There is no single right answer; there are many wrong
> ways to reason.

Deliverable: `submission/partC/memo.md`, at most one printed page (project rule: about 450 words, a small
table allowed). Required labelled sections, using the assignment's words:

| # | label | must contain |
|---|---|---|
| 1 | Assumptions | every input we chose, with why and what changes if it is wrong |
| 2 | Back-of-envelope arithmetic | data volume; training or serving cost; reviewer throughput |
| 3 | Success metric | a numeric threshold |
| 4 | Kill criterion | the observation that would make us abandon the path, and the date |
| 5 | Day-1 experiment | the first experiment on day 1 |

The memo also has to state the recommendation itself (one of a, b, c, or a staged combination) and why.

## 2. File inventory

- **Part C starter files:** none. The scenario text above is the only Part C input. There are no datasets,
  no example "formal" outputs, no casual reference text and no model weights.
- **Our own evidence that Part C can reuse (read-only; Part A and Part B are frozen):**
  - Part A, E-042 (VERIFIED): content-token parity vs English on FLORES-200 for the six languages, e.g.
    o200k_base 1.572 (hin) to 1.977 (tam), XLM-R 1.209 (mar) to 1.361 (ben). These are proxy tokenizers;
    FLM-4B's tokenizer is not available (A4 memo).
  - Part A, E-026 (VERIFIED): a Qwen2.5 chat template adds 29 tokens per single-turn request. This is a
    proxy for template overhead, not FLM-4B's.
  - Part B, E-046 and E-047 (VERIFIED): FLM-4B (4.2 B params, fp16) on one L4 has a 12.08 GB KV pool,
    105,329 tokens, 25 concurrent 4096-token sequences; decode is memory-bound (about 28 ms per step to
    read the weights at 300 GB/s, E-054 context).
- **Not available anywhere in the repo:** FLM-4B weights, training recipe or tokenizer; any ≤1B Indic model;
  any casual-register data; the reviewer's actual speed.

## 3. Comparison framework

Each path is scored on the same rows. Every cell becomes a calculation, an ASSUMED input or an open question;
none is filled by intuition.

| criterion | (a) SFT on synthetic pairs | (b) ≤1B rewriter after the main model | (c) prompt engineering only |
|---|---|---|---|
| what must be built | casualized pairs; a fine-tune of the main model | casualized pairs; a fine-tune of a ≤1B model; a second serving stage | a system prompt, possibly few-shot examples |
| where the casual data comes from (no API budget) | generated locally: the main model or an open model on the A100, prompted to casualize, then filtered | same as (a) | none needed |
| A100 use | generation of pairs + LoRA or full fine-tune | generation of pairs + fine-tune of the ≤1B model | prompt iteration only (or none) |
| serving cost on the production GPU | none extra (same model, new weights or a merged adapter) | rewriter weights take memory from the L4's 12.08 GB KV pool; a second full decode per reply adds latency | longer prompt per request (prefill + KV), scaled by token parity for in-language examples |
| failure modes | meaning drift and factual regressions from synthetic data; forgetting; quality unknown in 4 of 6 languages | meaning drift during rewrite; a ≤1B model's generation quality in Kannada, Tamil, Telugu is unknown; latency | the main model may not follow register instructions reliably in all six languages |
| reversibility | redeploy old weights | remove the stage | edit the prompt |
| evaluation it needs | the same human evaluation in all three paths (section 5) | same | same |

Two structural facts to test, not assume:
1. **(a) and (b) depend on (c).** With no API budget, the casual training pairs must come from a local model
   prompted to casualize. If prompting cannot produce acceptable casual text, the synthetic data for (a) and
   (b) inherits that limit unless a stronger open model is used on the A100. HYPOTHESIS, tested by the day-1
   experiment.
2. **The binding constraint is probably reviewer hours, not GPU hours.** CALCULATED in C-CALC-001, predicted
   in C-RECON-001.

## 4. Proposed work (this submission)

No training or GPU benchmark can run here: there is no GPU and no FLM-4B. Part C evidence is therefore
arithmetic with stated inputs, reused verified measurements, and a fully specified day-1 experiment for the
real two-week window.

| ID | what | status it can reach | inputs |
|---|---|---|---|
| C-CALC-001 | `partC/scripts/backofenvelope.py`: every number the memo quotes, from a config file of ASSUMED inputs, with a sensitivity table | CALCULATED | config; A3 parity (E-042); B1 capacity (E-047) |
| C-CALC-002 | second route: hand derivation in NOTEBOOK plus a separate implementation of the key quantities | CALCULATED, independent route | same inputs, separate code |
| C-SRC-001 | primary-source check of hardware and method facts the arithmetic uses (A100-80GB memory, bandwidth and bf16 peak from NVIDIA's datasheet; bytes per parameter for mixed-precision Adam from the ZeRO paper; the LoRA paper for adapter size) | source record | **needs your approval for network access** |
| C-VER-001 | blind verifier pass on the arithmetic and the reasoning | verdicts | memo + script |
| C-TEST | tests pinning every memo number to the script output | | |

Quantities C-CALC-001 will compute (each from named inputs):
- **Data volume:**
  - pairs needed for a style fine-tune: ASSUMED range, from the literature on small style SFT, to be cited;
  - pairs generated per A100-hour: decode throughput at bandwidth, ASSUMED efficiency;
  - pairs the reviewer can spot-check.
- **Training cost:**
  - memory for a full fine-tune of 4.2 B params (about 16 B/param for mixed-precision Adam, plus
    activations) vs LoRA;
  - training FLOPs ≈ 6 × params × tokens;
  - A100 hours at an ASSUMED utilisation.
- **Serving cost (rewriter):**
  - weights of a ≤1B model in fp16 (≤ 2 GB) taken from the 12.08 GB KV pool, and the resulting concurrent
    sequences (B1 arithmetic);
  - extra decode time per reply from reading ≤ 2 GB per step vs 8.4 GB for the main model;
  - the rewriter must prefill the main reply and regenerate it in full.
- **Serving cost (prompting):** extra prompt tokens per request for an instruction (English, so
  language-independent) and for k in-language few-shot examples (scaled by E-042 parity, proxy tokenizers),
  as a share of the 4096-token context and of the KV pool.
- **Reviewer throughput:**
  - 10 h/week × 3 weeks = 30 h before the launch review;
  - judgments per hour ASSUMED (to be measured on day 1);
  - judgments per language and per comparison, and the confidence-interval width they buy.

## 5. Evaluation metrics (shared by all three paths)

- **Primary: casualness preference.** The reviewer compares two outputs blind (current vs candidate), with
  order randomised, and answers "which sounds more natural and conversational?". Report the win rate per
  language with a Wilson 95% interval. The threshold is set in the memo after the C-CALC-001 interval-width
  arithmetic, e.g. "lower 95% bound above 50% with a point estimate of at least 65%".
- **Guardrail 1: meaning preserved.** The reviewer flags any change of meaning, fact or instruction-following.
  The threshold is a maximum share of flagged outputs.
- **Guardrail 2: language and script correctness.** The output stays in the target script. This is
  automatable from Unicode script ranges, so it applies to all six languages, including the four without a
  reviewer.
- **Guardrail 3: cost.** Added prompt tokens (c), added latency and lost concurrency (b), measured against
  the C-CALC-001 predictions.
- **Consistency check for a single reviewer:** about 10% of items repeated blind; report test–retest
  agreement. With one reviewer there is no inter-rater agreement to compute; this is stated as a limitation.
- **Tamil, Telugu, Bengali, Marathi:** no human judgment is available. Only guardrail 2, length and cost can
  be measured. The memo must say what that means for launching them, e.g. staged: Hindi and Kannada first,
  the other four behind a flag until a reviewer exists. This is a decision for the memo, not assumed here.

## 6. Human-review allocation (draft; the real rate is measured on day 1)

Budget: 10 h/week × 3 weeks = 30 h, Hindi and Kannada only. Judgments per hour are ASSUMED for planning, with
a sensitivity range in C-CALC-001.

| week | hours | use |
|---|---|---|
| 1 | 1 | rubric calibration: 20 examples per language, discussed, rubric fixed |
| 1 | 5 | day-1 experiment: blind pairwise, current vs prompted, Hindi and Kannada; measures the real rate |
| 1 | 4 | spot-check of generated casual pairs (if a or b continues) or of more prompt variants (if c) |
| 2 | 8 | blind evaluation of the chosen candidate on a held-out prompt set, Hindi and Kannada |
| 2 | 2 | repeated items for test–retest; meaning-flag review |
| 3 | 8 | launch-review evaluation set |
| 3 | 2 | buffer |

## 7. Risks and assumptions

**ASSUMED inputs (each will carry a sensitivity range):**
- **The main model is FLM-4B-Instruct** from `bench/model_spec.md`, and its weights are available for
  fine-tuning. The scenario says "our assistant" and does not name it.
- **The production GPU is the L4** in the spec. The A100 is a development machine for 2 weeks.
- **Instructions are written in English,** so their cost does not depend on the language.
- **FLORES-like text stands in for reply text** when token parity is used. FLORES is news and wiki prose, not
  chat (Part A caveat).
- **The reviewer's speed:** pairwise judgments per hour.
- **Utilisation and efficiency:** A100 training utilisation (MFU) and decode efficiency.
- **Pairs needed for a style shift.**
- **"Casual" may include code-mixing** (e.g. Hindi-English). This is a product decision the memo must name,
  not settle.

**Risks:**
- **Quality and safety:**
  - casual rewriting changes meaning or facts;
  - synthetic pairs carry the generator's errors;
  - the casual register is wrong for some contexts (medical, legal, complaints).
- **Coverage:** quality is unverifiable in 4 of 6 languages.
- **Reviewer:** a single point of failure; one person's taste defines "casual"; fatigue over 30 h.
- **Timeline:** the A100 is available for 2 of the 3 weeks, so anything that needs GPU after day 14 cannot
  happen.
- **Unknown model capabilities, to be stated as unknown and never invented:**
  - how well FLM-4B follows register instructions in each language;
  - whether any ≤1B open model generates fluent Kannada, Tamil or Telugu.

## 8. Timeline (this submission's Part C work, about 2 h of the 10 h timebox)

| step | output | gate |
|---|---|---|
| 1 | C-RECON-001 predictions (done with this plan) | |
| 2 | C-SRC-001 source checks (network, if approved) | your approval |
| 3 | C-CALC-001 script + config + tests; C-CALC-002 independent route | |
| 4 | draft `partC/memo.md` from the calculations | |
| 5 | C-VER-001 blind verifier; quality review against the PDF | |
| 6 | fixes, notebook, ledger, AI_USAGE; full test suite | stop for your approval before commit |
