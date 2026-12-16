# Part C research review: casual-register replies in six Indic languages

Date: 2026-12-14. Scope: the evidence for choosing between (A) LoRA/SFT on synthetic casual pairs,
(B) a ≤1B inference-time rewriter and (C) prompt engineering, under the assignment's constraints (one
A100-80GB for 2 weeks; one reviewer, Hindi and Kannada only, 10 h/week; launch review in 3 weeks; no API
budget). Nothing was trained, generated or evaluated for Part C.

Revision 2 (C-FIX-001, 2026-12-14): corrections from the blind verification (VER-010) and the quality review
are marked "revised" where they change a conclusion. Revision 3 (C-FIX-002, 2026-12-15): numbers now come
from C-CALC-005 (checked by C-CALC-006) after the VER-011 corrections D1–D14
(`final_verification.md`); the changed statements are marked "(VER-011 Dn)". Revision 4 (C-FIX-003,
2026-12-15): numbers now come from C-CALC-007 (checked by C-CALC-008) after VER-012
(`final_blind_verification.md`); the changed statements are marked "(VER-012 V12-nn)". No number in this
review changed between C-CALC-005 and C-CALC-007; the new run adds the complete success-metric probability
(`decision.md`). Revision 5 (C-FIX-004, 2026-12-15): numbers now come from C-CALC-009 (checked by
C-CALC-010) after VER-013 (`VER-013_final_independent_verification.md`, F1–F11). No number in this review
changed; the evaluation section adds the within-gate limits of the pass probability (VER-013 F1, F11).
Every number below is one of:

| label | meaning |
|---|---|
| MEASURED / VERIFIED | from our own Part A/B runs (ledger ID given) |
| SOURCE-BACKED | stated in a primary source we read; quote and location in `sources/S1`–`S4` |
| CALCULATED | arithmetic in `calculations.py` (run C-CALC-009), checked by `check_independent.py` (C-CALC-010) |
| ASSUMED | our input, with a low/medium/high range in `config/c_inputs.json` |
| UNKNOWN | not established by anything we have |

Source files (each entry has authors, date, URL, verbatim quotes, location, applicability, limitations):
- `sources/S1_hardware_training.md`: NVIDIA A100 datasheet, LoRA, QLoRA, ZeRO, Kaplan scaling laws, PaLM
  (MFU), Megatron-LM, Korthikanti activation memory, FlashAttention, Chen 2016, HF PEFT/TRL/Transformers
  docs, vLLM LoRA and memory docs.
- `sources/S2_small_models.md`: model cards and configs of ≤1B candidates, IndicNLG benchmark.
- `sources/S3_literature.md`: data size, multilingual tuning, forgetting, synthetic data, Indic style
  transfer, evaluation, code-mixing, prompting evidence.
- `sources/S4_vllm_prefix_caching.md`: vLLM automatic prefix caching.

The three research files were gathered by separate research agents that read the primary sources
(downloaded PDFs, model cards, config files); I checked each headline figure against its quoted passage in
the file. Agreement between agents is not evidence; the quotes and locations are.

## 1. What the earlier Part C work established, and what was premature

`PLAN.md` and NOTEBOOK entry C-RECON-001 (same day) contained no results, only predictions. Checked against
the research and C-CALC-007:

| C-RECON-001 prediction | outcome |
|---|---|
| 1. GPU time is not binding; reviewer gives a few hundred to ~2,000 judgments | holds: A100 work for any path is 0.07–20 GPU-hours of 168–286 usable; the reviewer's 30 hours give 702–2,268 unique judgments (CALCULATED) |
| 2. Full FT ~67 GB, tight; LoRA fits | depends on the optimizer: AdamW states are 67.2 GB (ZeRO) or 75.6 GB (HF guide); with activations and the 128k-vocabulary logits full FT needs 69 / 80 / 143 GB with AdamW, which fits only the low case (80.0 GB at medium leaves 0.05 GB), and 53 / 63 / 118 GB with 8-bit Adam (12 B/param, HF guide), which fits at low and medium (VER-011 D11). LoRA 5.6 / 21.6 / 78.3 GB (revised: fp32 logits and loss buffers); the high case does not fit as configured (VER-011 D10) (CALCULATED) |
| 3. A 1B rewriter costs 25 → ~21 sequences | refined: 25 → 23, 20 or 14 in the three scenarios, which mix model and reservation; at equal settings 23 / 20 / 19 (revised, CALCULATED). Missed entirely: the rewriter delays the first visible text by the whole main reply |
| 4. Prompt-only cost is small | wrong for few-shot prompts: two in-language examples cut concurrency at a 1,500-token request from 70 to 48–50 (about −30%) if the prefix is not cached (CALCULATED); an instruction alone costs about 2–10% of context |
| 5. ~100 judgments per language give about ±9 points | holds (Wilson half-width 0.092 at p = 0.65, n = 100) but was the wrong constraint: the meaning-change guardrail sets the sample size (324 per language in the final evaluation, pass probability 0.88; 234 is the smallest n reaching 0.8, but whole-count thresholds make the probability saw-toothed, and only every n ≥ 286 is sure to reach it, VER-011 D2) |
| 6. (a) and (b) depend on what local prompting can produce | supported, still a HYPOTHESIS: no openly licensed human-written casual assistant data exists in the six languages (S3 Q9) |

Treated as fact earlier but only ASSUMED: that the main model is FLM-4B and production serving is one L4.
The assignment's Part C names neither; `bench/model_spec.md` describes "our serving stack" (assignment
line 35). Section 7 says which conclusions survive if that is wrong.

## 2. Hardware and training facts (S1)

| fact | value | status |
|---|---|---|
| A100 80GB memory bandwidth | 2,039 GB/s SXM; 1,935 GB/s PCIe | SOURCE-BACKED (datasheet p.1) |
| A100 BF16 dense peak | 312 TFLOPS (624 only with 2:4 sparsity) | SOURCE-BACKED |
| full mixed-precision Adam states | 16 B/param (ZeRO §3.1: 2Ψ+2Ψ+12Ψ); 18 B/param (HF memory guide) | SOURCE-BACKED; sources differ |
| "4B model, mixed precision, batch 16" | "roughly 85GB" | SOURCE-BACKED (HF docs; no sequence length given) |
| training compute | 6N FLOPs per token, 2N forward + 4N backward | SOURCE-BACKED (Kaplan §2.1; PaLM App. B) |
| LoRA with a frozen base | below 6N; no value in any source read | UNKNOWN; we ASSUME 4N for the passes plus 2N for checkpoint recomputation = 6N (8N high) (revised) |
| reported MFU at scale | 21.3% (GPT-3, V100), 30.2% (MT-NLG, A100), 46.2% (PaLM) | SOURCE-BACKED (PaLM Table 3) |
| MFU of a single-A100 LoRA job | no source | UNKNOWN; ASSUMED 15/30/45% |
| activation memory per layer | s·b·h·(34 + 5as/h) bytes; 2sbh per layer under full recomputation | SOURCE-BACKED (Korthikanti Eq. 1, Table 2), for a GPT-style layer |
| QLoRA 4-bit base | NF4 + 0.127 bits/param of constants; 65B tuned in <48 GB | SOURCE-BACKED |
| QLoRA LoRA memory on 7B | activation gradients 567 MB vs LoRA weights 26 MB | SOURCE-BACKED (QLoRA §2) |
| LoRA merged weights | no inference latency (W0 + BA) | SOURCE-BACKED (LoRA §4.1; PEFT docs) |
| vLLM LoRA serving | per-request adapters, "minimal overhead" | SOURCE-BACKED; overhead number UNKNOWN |
| vLLM prefix caching | reuses cached KV blocks of a shared prefix, skips its prefill, full blocks only; blocks carry a reference count of running requests, so a shared prefix is stored once | SOURCE-BACKED (S4 and its addendum; design page quotes in VER-010); default not stated |

Not to be read as throughput: the 312 TFLOPS peak. Training time in C-CALC-007 divides by peak × an ASSUMED
MFU; the result is a planning range, not a prediction of measured speed.

## 3. Option A: LoRA SFT on synthetic casual pairs

**Data volume.** LIMA (Zhou et al., NeurIPS 2023) supports style alignment from ~1,000 curated examples,
but for an English 65B model with full fine-tuning; its footnote 5 says a 7B model needed at least 2,000
for stability (SOURCE-BACKED). QLoRA's 9,209 OASST1 examples beat a 450k-example set, and AlpaGasus's
9,229 filtered pairs beat all 52,002 (SOURCE-BACKED): quality beats quantity. No source measures register
change, a 4B model or Indic languages; the 1,000 / 2,000 / 9,200 range in the config is ASSUMED, anchored on
these three papers.

**Where the pairs come from without an API.** No openly licensed, human-written, casual-register assistant
dialogue was found in any of the six languages (S3 Q9). The Aya Dataset covers all six (Apache-2.0) but its
per-language counts are NOT VERIFIED and it is not register-labelled; Bactrian-X lacks Kannada and is
non-commercial. The Aya Dataset can still seed prompts and few-shot examples, after a register check by the
reviewer in Hindi and Kannada. So training targets must be generated locally: by the main model under a casual prompt, or by a
larger open model run on the A100 (no candidate checked; UNKNOWN quality). Either way, the SFT targets can be
no better than what local prompting plus filtering produces. That makes A a follow-on to C, not an
alternative to it: SFT can make a working prompt's register consistent and remove its per-request cost; it
cannot create a register no local model can write.

**Errors in synthetic data.** Self-Instruct's audit found only 54% of generated items fully valid
(Table 2, SOURCE-BACKED; GPT-3, English). AlpaGasus filtered with ChatGPT, which we cannot use. "Model
collapse" (Shumailov et al., Nature 2024) is about recursive training on successive generations; one round
of style SFT is not that setting (NOT VERIFIED that it applies). The risk that does carry over, as a
HYPOTHESIS, is a narrow, repetitive casual style when one model writes all targets.

**Filtering capacity.** Human filtering of 2,000 pairs at 60 judgments/hour would take 33 hours, more than
the reviewer's whole budget, and is impossible for four of the six languages (CALCULATED from ASSUMED
rate). Filtering must be mostly automatic (script purity, digits and Latin-script names preserved, length
ratio, deduplication), with the reviewer spot-checking a sample in Hindi and Kannada.

**Compute and memory (CALCULATED, C-CALC-007).** Pair generation: 0.01 / 0.20 / 8.9 A100-hours; LoRA
training: 0.05 / 0.40 / 11.2 A100-hours (MFU ASSUMED, recompute counted). LoRA memory: 5.6 / 21.6 / 78.3 GB
including checkpointed activations and logits at 2 / 10 / 14 bytes per element (fp32 upcast and loss
buffers; 10.5 GB of the medium total). The high case (2,048-token sequences × 16, rank 64, 18 B/param adapter
states) is over the 72 GB our assumed 10% planning margin allows; it leaves 1.7 GB of 80e9 B, or about 6.9 GB
of the 85.2e9 B a secondary source reports CUDA exposing;
both are smaller than the estimate's own uncertainty and exclude CUDA context and allocator fragmentation, so
it does not fit as configured. A chunked loss holding only bf16 logits brings it to 28.0 GB (VER-011 D9,
D10). Full fine-tuning with gradient checkpointing and the stated sequence lengths and batches: AdamW
69.4 / 80.0 / 143.4 GB, which fits only the low case with a 10% planning margin; 8-bit Adam
52.6 / 63.2 / 118.2 GB, which fits at low and medium; with a chunked loss AdamW medium is 71.6 GB and 8-bit
Adam high is 67.85 GB, which fits (VER-011 D11, VER-012 V12-11a). Revision 1 said full FT "is not a safe plan on one 80 GB card"; that is REJECTED for the low case with
AdamW and for low and medium with 8-bit Adam. Revision 2's "fits only with 8-bit Adam" is also REJECTED (AdamW
low fits). Full FT is still not planned, because it changes every language, including the four we keep
unchanged. These estimates use a GPT-style activation formula; FLM-4B's MLP
width is not in the spec and is inferred (about 10.5–12k, ASSUMED gated MLP).

**Damage to existing abilities.** LoRA forgets less than full fine-tuning, and forgetting grows with
training length and rank (Biderman et al., TMLR 2024; Llama-2-7B, ~100k code/math pairs; SOURCE-BACKED for
that setting). For a small style set this is UNKNOWN and must be measured with a held-out non-style check.

**Multilingual transfer.** One multilingual LoRA beats one adapter per language at equal budget (Chen et
al., Findings of EACL 2024); 40 multilingual examples improved instruction-following in other languages
(Shaham et al., Findings of ACL 2024, Hindi is the only one of ours) (SOURCE-BACKED). Neither measures
register. Whether a register learned from Hindi and Kannada data carries to Tamil, Telugu, Bengali and
Marathi is UNKNOWN.

## 4. Option B: ≤1B rewriter (S2)

**Candidates checked against model cards and configs:**

| model | params | licence | six languages listed? | conversational evidence in kn/ta/te |
|---|---|---|---|---|
| Qwen2.5-0.5B-Instruct | 0.494B | Apache-2.0 | none named | none |
| Minmini-1B (found by VER-010, not in S2) | 0.99989B (gemma-3-1b-it base) | Gemma | Tamil | Tamil only: self-reported blind test, 100 chats, "natural spoken Tamil" 4.95 vs 4.82 for sarvam-105b, two raters agreeing on about half |
| Qwen3-0.6B | 0.596B (0.752B stored) | Apache-2.0 | all six listed by vendor | aggregate scores only |
| gemma-3-1b-it | 0.99989B | Gemma | not per-language | Indic numbers for the pre-trained model only |
| gemma-3-270m | 0.268B | Gemma | not per-language | "not designed for complex conversational use cases" |
| Llama-3.2-1B-Instruct | 1.236B, over the limit | Llama 3.2 | Hindi only | n/a |
| IndicBART | 0.244B | MIT | all six | fine-tuned paraphrase BLEU kn 15.40, ta 18.52, te 16.70, hi 27.29, bn 11.57, mr 20.38 |
| sarvam-1 | 2.53B, over the limit | non-commercial | | n/a |

Revision 1 said no ≤1B open model has documented evidence of natural conversational generation in Kannada,
Tamil or Telugu (S2 conclusion). Minmini-1B refutes that for Tamil (ledger E-069 REJECTED as worded). Its
evidence is weak: self-reported, two raters, about 50% agreement. For Kannada and Telugu we found nothing
(E-072, UNRESOLVED). The closest task evidence is IndicBART's paraphrasing after fine-tuning, on pairs built by
pivoting formal text through English (no casual register), scored with BLEU (overlap, not naturalness). A
rewriter would therefore need the same synthetic casual pairs as option A, plus a second model to train,
serve and monitor.

**Serving cost on the (ASSUMED) L4, CALCULATED.** Rewriter weights 0.99 / 2.00 / 1.50 GB plus its own KV
cache (12,288 / 26,624 / 114,688 B per token from the configs) come out of the main model's 12.08 GB pool
(E-047): full 4096-token main sequences drop from 25 to 23 / 20 / 14 in the three scenarios, which also
change the reservation (8 / 16 / 25 rewrites); at the same 16 rewrites they are 23 / 20 / 19. Each decode step also reads the
rewriter's weights: +12 / 24 / 18% weight traffic per generated token.

**Latency, CALCULATED.** A rewriter that rewrites the whole reply needs the complete formal reply before it
can start. That is a design assumption (VER-012 V12-12): a sentence-by-sentence rewriter could start earlier,
at the cost of rewriting without the rest of the reply in view, and none of the S2 candidates documents such
a mode. At the L4's
memory-bound floor (28.0 ms per main-model step, E-054 context), a 365-token reply (medium) takes 10.2 s
before the user sees any text, against roughly one prefill today. That is a floor: at the inter-token
latency the bench actually measured (43.1–101.79 ms, `bench_log.csv`) it is 15.8–37.2 s (revised); the
101.79 ms upper end is the 32-request run, where 7 sequences were preempted, and the slowest run without preemption is 96.07 ms. A
whole-reply rewriter therefore removes token streaming, which no amount of rewriter speed fixes.

## 5. Option C: prompt engineering

**Evidence that prompting changes register in these languages.** Direct evidence for instruction-tuned chat
models in the six languages: NOT FOUND (S3 Q5, Q8). Nearest: an informal Bengali prompt carried over to
informal output in 87–100% of samples for 3–7.5B base models (Ersoy et al., Findings of EMNLP 2023,
SOURCE-BACKED for that setting). Against: commercial EN→HI MT defaulted to formal 81.7% / 87.7% of the time
(CoCoA-MT 2022), and a November 2026 preprint with one rater per language reports a frontier model using
"hyper-formal Sanskrit-register vocabulary" in Hindi (S3, weak evidence). Whether FLM-4B follows a register
instruction in each language is UNKNOWN; this is the question the day-1 experiment answers.

**Token overhead (CALCULATED from ASSUMED prompt sizes and E-042 proxy parity).** An English instruction is
language-independent: 100–400 tokens, 2–10% of a 4096-token context. In-language few-shot examples scale
with parity: two 120-token-English examples cost 377–474 tokens extra on o200k_base (Hindi 1.572 to Tamil
1.977; 290–327 on XLM-R). Medium total 577–674 tokens (490–527 at XLM-R parity); concurrency at a
1,500-token request falls from 70 to 48–50 (51–52) sequences if nothing is shared. vLLM prefix caching
reuses the cached blocks of an identical prompt prefix, skips its prefill, and reference-counts each block
across the requests using it (S4 addendum). HYPOTHESIS: with caching enabled and a byte-identical
per-language prefix most of this loss is recovered (VER-012 V12-18). Not measured; the production engine and version are
UNKNOWN, so gate G1 measures it in one load test.

**Limits.** Prompts cost tokens on every request, can be overridden by long conversations, and give less
consistent register than trained weights; over-informal output (slang, unwanted English) is a symmetric risk
that the meaning and appropriateness checks must catch.

## 6. Evaluation (S3 Q6, Q7)

- **Pairwise, blind, per language.** Chatbot Arena's pairwise method and WMT's finding that ranking is more
  reliable than absolute scores support A/B judgments (SOURCE-BACKED). Even two expert raters disagreed on
  10–20% of pairs (Chatbot Arena §6.3).
- **Formality is hard to label.** Native crowdworkers agreed on formality only at Fleiss κ 0.21 (Hindi) and
  0.22 (Kannada) (Krishna et al., ACL 2022, Table 11). One reviewer's taste defines "casual" in our setup;
  blind repeats of about 10% of items (as in WMT 2007) measure their self-consistency.
- **Meaning, script, copying.** Krishna et al. score style, meaning (LaBSE similarity) and right-language
  output together, and watch for verbatim copying; style strength trades off against meaning. Our guardrails
  follow that pattern.
- **Intervals.** Wilson score intervals for proportions (Brown, Cai and DasGupta 2001; abstract only read).
- **LLM-as-judge.** Hada et al. (EACL 2024) contains no Indian language, so it cannot be cited for Indic
  judge reliability (NOT VERIFIED); it does find GPT-4 over-scores more in non-Latin-script, lower-resource
  languages. METAL (Hindi and Bengali only) recommends a native-speaker check set before trusting a judge.
  We have no judge model we may call and no native check set for four languages; no LLM judge is used.
- **Code-mixing.** Informal Hindi on Facebook was mostly Roman script, with 17.2% of posts code-mixed (Bali
  et al. 2014, small and dated). No source says what register assistant users want. Whether "casual" may
  include English words or Roman script is a product decision to make before any prompt or data is written.

**The decision rules this plan uses** (derivations and pass probabilities in `approach_comparison.md` §2):
one item type per language, a blind forced choice for naturalness (no tie option) plus a separate meaning
flag. Day-1 screen of 81 items (go at ≥ 50, stop at ≤ 40, kill at ≥ 5 flags), a second stage of 81 if
undecided, and a final evaluation of 324 items per language (≥ 180 wins, ≤ 9 flags, ≥ 75% repeat
agreement). The 81-item screen cannot certify meaning; it only stops clearly damaging candidates. Day 1's 9
repeats per language are a sanity check; reliability is estimated from the 36 repeats per language in the
final evaluation. Until then the reviewer's consistency is unmeasured.

**Limits of the planned pass probability (VER-013 F1, F11).** The 0.844 planning bound covers any dependence
between the four gates, but each gate is modelled as independent judgments at ASSUMED rates. Three things are
not modelled: correlation within a gate (reviewer drift, prompts clustered by topic; an intra-class
correlation of 0.005 already lowers the bound to 0.732, CALCULATED); the automatic script checker's own false
positives on names, numbers and loanwords, and script errors clustered by prompt; and the definition of
repeat agreement, which must be fixed before day 1 (forced choice only, or choice and meaning flag). Reviewer
noise also pulls the observed win rate toward 0.5, so the planning win rate of 65% has to be read as the
rate the reviewer will observe.

**Language identification.** Hindi and Marathi share Devanagari, so a script check cannot tell them apart;
the "correct language" rule needs a language-ID model or word-list check, and the 99% script rule holds only
if the product decides that casual replies stay in native script (no Roman script or English words).

**The four languages without a reviewer.** Nothing in the literature or our resources gives a valid human
naturalness signal for Tamil, Telugu, Bengali or Marathi. What can be measured for them: script purity,
preservation of digits and Latin-script names, length ratio, and (with a local translation model, e.g.
IndicTrans2, not yet checked for licence or quality) back-translation to English for an English-speaking
meaning check. None of these measures casualness. Marathi shares Hindi's script but not its register; the
Hindi reviewer's judgments do not transfer.

## 7. If FLM-4B on the L4 is not our production setup

| conclusion | depends on FLM-4B/L4? |
|---|---|
| reviewer hours are the binding constraint; one final candidate per language can be certified | no (assignment constraints only) |
| four languages have no human quality signal | no |
| GPU time is not binding for LoRA on a ~4B model | scales linearly with parameters; at 10× the size the high scenario (20 h → ~200 h) would exceed the 168 usable hours (CALCULATED) |
| full FT fits 80 GB with 8-bit Adam (low, medium) or AdamW (low only), at the stated sequences and batches (VER-011 D11) | depends on model size; at ~4B it fits, at 8B it would not (CALCULATED from 12 B/param) |
| rewriter concurrency loss (25 → 19–23 at equal settings) | yes: depends on the production GPU's KV pool |
| a whole-reply rewriter removes streaming | no: holds on any hardware (a design assumption, not a property of every rewriter) |
| prompt overhead in tokens | depends on the production tokenizer (A4 caveat); E-042 parity is a proxy |

## 8. What the literature does not tell us

From S3's closing section, plus our own gaps: data needed for a 4B model to learn casual Indic register;
whether a local model can write or filter casual Kannada, Tamil, Telugu, Bengali or Marathi; register
transfer to languages without training data; ≤1B rewriter quality on assistant replies; FLM-4B's response
to register prompts; damage from a small style LoRA; how to evaluate the four unreviewed languages; the
reviewer's self-agreement, its stability across sessions, and real speed; FLM-4B's actual tokenizer cost.
