# Part C verification report (VER-010)

Date: 2026-12-14. Stage 1 of the Part C review.

- **Verifier:** the research-verifier agent, working blind. It received the claims, artifacts and primary-source
  pointers. It was told not to read NOTEBOOK.md, AI_USAGE.md, PLAN.md, research_review.md,
  approach_comparison.md or decision.md.
- **Its own re-derivations:** scratch scripts in the session scratchpad (`ver010/`), not `calculations.py` or
  `check_independent.py`.
- **Part A:** the verifier's report, verbatim.
- **Part B:** the lead's independent re-check of the verifier's main claims.
- **Part C:** proposed ledger changes. Not applied; they await the user's decision.

Summary of outcomes:

| Finding | Original status | Verifier result | Lead re-check | Recommended status |
|---|---|---|---|---|
| E-065 reviewer budget, sample sizes | CALCULATED | CONFIRMED WITH CORRECTIONS | agrees (257 / 539 / 142 whole-count n; P(pass) 0.566) | CALCULATED; reword, then VERIFIED-eligible |
| E-066 A100 memory and time | CALCULATED | LoRA part CONFIRMED WITH CORRECTIONS; full-FT "does not safely fit" REFUTED as a general statement | agrees (8-bit Adam states 50.4 GB; logits 10.5–14.7 GB at 10–14 B/element) | split: LoRA part CALCULATED; full-FT part REJECTED as worded, re-entered conditionally |
| E-067 rewriter on L4 | CALCULATED | CONFIRMED WITH CORRECTIONS | agrees (bench ITL 43.1–101.79 ms gives 15.8–37.2 s for a 365-token reply) | CALCULATED; re-label per scenario, call latency a floor |
| E-068 prompt overhead | CALCULATED | CONFIRMED WITH CORRECTIONS | agrees; vLLM ref-count quotes found on the primary page | CALCULATED; correct the prefix-caching sentence |
| E-069 no ≤1B conversational evidence | SOURCE-BACKED (not a protocol status) | REFUTED as worded (Tamil) | agrees; Minmini-1B card read directly | REJECTED as worded; new narrower row UNRESOLVED |

No finding is promoted to VERIFIED by this report.

---

## Part A. Verifier report (verbatim)

# VER-010 verifier report: Part C (E-065 to E-069 and the memo)

**Bottom line:**
- Every number in the five ledger rows reproduces with my own code, by a different route.
- Every primary-source quote I could reach says what the sources record.
- **E-069 is refuted as worded.** An open ≤1B model with a documented blind human test of colloquial Tamil chat exists (Minmini-1B).
- **The full-fine-tuning claim is overstated.** "Does not safely fit" and the memo's "needs ≥ 74 GB" hold only for standard mixed-precision AdamW. The source the authors cite names an 8-bit optimizer that brings it to about 57 GB.
- **The memo's "about 10 s" is a floor.** The starter kit's own bench log implies 16–37 s.
- **The day-3 kill rule almost never fires on a prompt that has no effect** (about 98% of the time it does not).

Nothing here should be VERIFIED yet. All five rows are correctly not VERIFIED.

Integrity checks:
- The input SHA-256 hashes in `partC/results/C-CALC-001/run.json` match the current files (config `ae4e7efa…`, capacity `c4c02609…`, bootstrap `7fa1aed6…`, calculations.py `0dc2a7be…`), so the outputs are not stale.
- `submission/.venv/bin/python -m pytest -p no:cacheprovider submission/partC/tests` gives 28 passed.
- I did not read the excluded files.

## 1. Findings table

| Finding | Original status | Result | Evidence examined | Discrepancies | Recommended status |
|---|---|---|---|---|---|
| E-065 reviewer budget and sample sizes | CALCULATED | CONFIRMED WITH CORRECTIONS | My own Wilson (quadratic closed form) and an exact Clopper-Pearson by bisection on `math.comb` tails; a minute-level budget count; `c_inputs.json`; PDF Part C text | (a) 203 / 457 / 115 assume a fractional flag count. With whole-number counts, the n at which a 2% flag rate stays below the 5% bound is 257 (Wilson) or 258 (Clopper-Pearson); for 3% / 1% it is 539 / 142. (b) "Observed 3/2/1%" are assumed rates, not observations. (c) At 30 judgments/h, the 8-hour final eval gives 108 per language, below the memo's own ≥ 200 requirement; at 30/h, 200 per language alone takes 14.8 h. (d) "One candidate can be certified" is about sample size, not probability: with a true 2% flag rate, P(pass) at n = 216 is only 0.566. (e) "10% repeats" means 10% of all judgments; reading it as 10% of unique items gives 1,200 instead of 1,188 (immaterial). | CALCULATED; VERIFIED-eligible after the wording fixes |
| E-066 A100 memory and time | CALCULATED | CONFIRMED WITH CORRECTIONS. The full-FT "does not safely fit" part is REFUTED as a general statement. | Per-matrix enumeration (inferred d_ff 10,497.8 untied / 12,021.6 tied); Korthikanti PDF Eq. 1 and Table 2; HF memory guide; ZeRO PDF; QLoRA PDF | Numbers reproduce: LoRA 4.42 / 15.30 / 36.36 GB (high uses 18 B/param for adapter states, per config); full FT 69.38 / 73.66 / 101.44 GB. Five problems, listed below the table. | Split it. LoRA-fits (low/medium): CALCULATED, VERIFIED-eligible with the memory caveats. Full-FT-does-not-fit: REJECTED as worded; re-state it as conditional on 16–18 B/param AdamW. |
| E-067 ≤1B rewriter on L4 | CALCULATED | CONFIRMED WITH CORRECTIONS | Independent 16-token-block route from the raw `bench/model_spec.md` numbers (6,583 blocks; 25 full sequences); Hub metadata; `bench/bench_log.csv` ITL | (a) **Confound:** the 23 / 20 / 14 are scenario results, not per-model results. They also change concurrency (8 / 16 / 25) and reply length (120 / 200 / 350 English tokens). At equal settings (c = 16, 200 tokens): Qwen2.5-0.5B 23, gemma-3-1b-it 20, Qwen3-0.6B 19 (tied weights 19). The 14 needs Qwen3 with 25 concurrent rewrites of 350-token replies. (b) The 6.1 / 10.2 / 17.9 s figures depend only on reply length, not on the rewriter. They are floors: the benchmark's measured ITL p50 is 43.48–101.79 ms, which gives 15.9–37.2 s for the medium reply. (c) A second engine process adds its own CUDA context and workspace (ASSUMED 0.5–1.6 GB), which takes medium to 19 / 18 / 17. (d) "No text until the whole reply exists" assumes whole-reply rewriting; a sentence-chunked rewriter would show text sooner. (e) Upstream sensitivity: reading the L4's 24 GB as GiB gives 29 → 24 sequences. All corrections make the rewriter look worse or equal, so the direction of the memo's conclusion survives. | CALCULATED; VERIFIED-eligible after re-labelling per scenario and calling it a floor |
| E-068 few-shot prompt overhead | CALCULATED | CONFIRMED WITH CORRECTIONS | Block route: o200k gives hin 577 → 50, ben 610 → 49, mar 635 → 49, tel 662 → 48, kan 672 → 48, tam 674 → 48 (from 70); vLLM design doc | (a) This uses a proxy tokenizer. With the XLM-R parity from the same file, the overhead is 490–527 tokens and concurrency drops to 51–52. (b) **The vLLM design doc says more than S4 credits.** ref_cnt is "The number of requests using this block now"; a cache hit "increases the reference count of the computed block by one"; and "Block 0 and 1 are not added to the free queue because they are being used by Request 1." Physical blocks are shared across concurrent requests. Duplicates occur only transiently ("This duplication will be eliminated when the request is freed."). So with APC enabled and a byte-identical per-language prefix, the 36–42 full prefix blocks are stored once, and most of the 70 → 48–50 loss would be recovered. "Recovery unknown" should become "probably near-full if APC is enabled; not measured, and the production engine version is unknown". (c) The 1,500-token typical request is assumed: at 1,000 tokens it is 104 → 62, at 2,500 it is 41 → 33. | CALCULATED; VERIFIED-eligible for the arithmetic, with the APC sentence corrected |
| E-069 no ≤1B conversational evidence (kn/ta/te) | "SOURCE-BACKED" (not a claim status in protocol §1) | **REFUTED as worded (for Tamil).** The sub-facts are CONFIRMED. | Hub API: Llama-3.2-1B-Instruct `safetensors.total` 1,235,814,400 (sha 9213176…), so 1.236B > 1B, confirmed. IndicNLG PDF (sha256 3ef895e2…) Table 25, Multilingual IB column: kn 15.40, ta 18.52, te 16.70, confirmed (Monolingual IB: 15.25 / 18.04 / 16.78). Paraphrase data via English pivot ("Using English as the pivot language"), confirmed. | **Counterexample:** `Felamity-Technologies/Minmini-1B` (rev 366db35c…, created 2026-11-09, not gated, Gemma licence, 999,885,952 params, base `google/gemma-3-1b-it`). The card says it "chats in **colloquial Tamil**, the way people actually talk", and reports a blind test against sarvam-105b on 100 chats: "Natural spoken Tamil (1–5) \| **4.95** \| 4.82" ("two of the three raters so far, 158 ratings"). It also says the raters "agreed with each other on about half of the chats". The evidence is weak (self-reported, two raters, ~50% agreement), but it is documented, so "no documented evidence" is false for Tamil. I found no counterexample for Kannada or Telugu. S2 does not list this model. | REJECTED as worded. Re-enter a narrower row (kn/te only; Tamil has weak self-reported evidence) as UNRESOLVED, since "SOURCE-BACKED" is not a protocol claim status. |

E-066 problems in detail:
1. **Logits peak is understated.** A Hugging Face-style loss keeps bf16 logits, an fp32 upcast and an fp32 gradient, about 10–14 B per element against the 4 assumed. LoRA totals then become: medium 21.6–25.8 GB (memo says "about 15 GB"), high 61.3–78.1 GB. "Fits 80 GB" is fragile in the high case.
2. **The QLoRA low case under-counts the base.** It assumes the embedding and lm_head are quantized. Kept in bf16, the base is 3.33 GB rather than 2.17.
3. **The time estimate ignores the recompute that the memory estimate assumes.** Korthikanti, the cited source: "we observe 30 − 40% execution time overhead when full activation recomputation is used". LoRA becomes 6N instead of 4N:
   - Medium: 0.26 → 0.40 GPU-h; 0.46 with padding to 1,024.
   - High: 8.4 → 11.2 h; 15.0 h with padding.
   - Total A100 use goes from about 17 h to about 20–24 h of 168 usable hours. This is immaterial to the decision but inconsistent.
4. **Full FT is not bounded below 80 GB in general.** The cited HF guide: "You could use a different optimizer like a quantized version of Adam from bitsandbytes to compress it to 2 bytes per parameter." That gives 6 + 2 + 4 = 12 B/param, so 50.4 GB of states and 56.9 GB with medium activations. ZeRO-style accounting with 8-bit Adam gives 42 GB. Even at 16 B/param with micro-batch 1 it is 68.0 GB. The low and medium bounds (69.4 / 73.7) are already under 80.
5. **The SwiGLU activation constant is minor.** My estimate is about 43 sbh rather than 34, adding 0.1–0.9 GB.

## 2. The memo, line by line (`submission/partC/one_page_memo.md`)

- **L3–6 (decision):** A recommendation, not a measured claim. Keeping ta/te/bn/mr on current behaviour until native review is an accurate limitation. Minmini-1B shows colloquial Tamil at 1B is feasible, but it still needs a native reviewer, so the decision stands.
- **L9 (FLM-4B on one L4):** Correctly presented under "Assumptions". OK.
- **L10 ("60 judgments/hour (30–90), measured on day 1"):** Reads as if already measured. Change to "to be measured on day 1".
- **L11 ("no open casual assistant data"):** Survives only narrowly.
  - The Aya Dataset is human-written, Apache-2.0, and covers all six languages, but has no register labels. Its card says annotators wrote "brand new prompts and completions"; S3 already notes this.
  - IndicAlign is CC-BY-4.0, with machine-generated Wiki_Conv / Wiki_Chat.
  - Open colloquial Tamil data exists: `jarvisvasu/english-to-colloquial-tamil` (Apache-2.0, sha 064bc134…) and `vishnu-n/Tanglish-Corpus-185k` (CC-BY-4.0, sha 927f5b49…). These are sentence pairs and comments, not assistant data.
  - "Must be generated locally" is too strong. Suggest: "no open assistant data labelled casual; Aya can seed prompts".
- **L15–17 (reviewer budget):** Numbers CONFIRMED (25 h; (25 − 3) × 60 × 0.9 = 1,188; 432–2,268; 203; 216). Wording fixes:
  - "(observed 2%)" should read "(if 2% are flagged, assumed)".
  - "Enough for one candidate" holds only at 60/h; at 30/h it is 108.
  - Even at 216, P(pass the 5% bound | true 2%) is 0.57.
- **L18–19 (data volume):**
  - Anchors CONFIRMED against the primary sources. LIMA: "only 1,000 carefully curated prompts and responses" on 65B. LIMA footnote 5: "While preliminary experiments show that it is possible to tune the 7B model with only 1,000 examples, we also found that using at least 2,000 examples improved stability in this setting." QLoRA App. B.1: "This limits the dataset to 9,209 examples." AlpaGasus: "a subset S of 9,229 samples".
  - None of these measured register, a 4B model, or Indic languages. The memo does not say so; it should, briefly.
  - "0.26 h" should be about 0.40 h with recompute (Korthikanti's 30–40% overhead).
  - "About 15 GB" is more like 15–26 GB once the logits peak is counted.
  - **"Full fine-tuning needs ≥ 74 GB … not planned" is overstated.** It is conditional on 16 B/param AdamW; 8-bit Adam gives about 57 GB; and 74 is the medium value, not a floor (69.4 is the low value, 68.0 at micro-batch 1). Fix: "≈ 67–76 GB of optimizer state with standard AdamW alone; would need 8-bit Adam or offload; not planned".
- **L20–21 (prompting):** Numbers CONFIRMED (577–674; 70 → 48–50). Two missing qualifiers:
  - The o200k proxy (XLM-R gives 490–527 tokens and 51–52 sequences).
  - "Unless prefix-cached" is correct, but per the vLLM design doc, caching would likely recover most of the loss, not an unknown share.
- **L21–22 (rewriter):** "Removes 5 of 25" is CONFIRMED for gemma-3-1b-it at 16 concurrent rewrites. **"(About 10 s)" is the 28.0 ms bandwidth floor.** The kit's own `bench/bench_log.csv` `itl_ms_p50` is 43.48 ms at batch 1, giving 15.9 s; at 16–32 concurrent long requests it is 77–102 ms, giving 28–37 s. Write "≥ 10 s (floor)".
- **L24–27 (success metric):** Numbers CONFIRMED.
  - 120/200: Wilson [0.5308, 0.6654].
  - 3/200: upper 0.0432 < 0.05; 4/200: upper 0.0503.
  - A fixed "≤ 3" is only exact at n = 200–202. At n = 203–249, 4 flags pass the 5% bound (4/216 upper = 0.0466), so the count rule is stricter than the stated bound at the planned 216.
  - Ties in pairwise judgments are not defined.
  - "≥ 80% agreement on repeated items" rests on about 24 repeat pairs per language at 216, which is a wide interval.
- **L29–32 (kill criterion):** Bounds CONFIRMED: 35/81 upper 0.5406 (36/81 gives 0.5527); 60/100 lower 0.5020 (59/100 gives 0.4920). But:
  - **The day-3 rule almost never kills a useless prompt.** At a true win rate of 0.50, P(≤ 35/81) is 0.133 per language, so about 0.018 for both Hindi and Kannada. It fires only if the prompt is worse than current. The day-19 backstop is the real kill.
  - "More than 4 of 81 meaning changes" has no stated bound: P(fire | true 5%) = 0.38; P(fire | true 2%) = 0.023.
  - The adapter rule kills a truly 60%-better adapter with probability 0.46 (P(≥ 60/100 | 0.6) = 0.543).
- **L34–38 (day-1):**
  - Arithmetic CONFIRMED: 3 h × 60 = 180 judgments, of which 18 repeats and 162 unique, so 81 per language. The 90 prompts per language are consistent (81 unique + 9 repeats).
  - Go at ≥ 50/81 is CONFIRMED (Wilson lower 0.5084; 49/81 gives 0.4961).
  - **Is 81 enough?** For detecting a large preference only:
    - P(go | 0.65) = 0.770; P(go | 0.60) = 0.422.
    - At p = 0.50–0.55, P(36–49 grey zone) = 0.844, and the memo gives no day-1 action for the grey zone.
    - 81 cannot bound meaning change (that needs 115–457).
    - 9 repeats cannot estimate agreement.
  - The memo does not over-claim here, but it should state the grey-zone action and that day 1 tests one prompt.
- **Limitations representation:** The memo says no native review for ta/te/bn/mr (L5–6), and its arithmetic is labelled "calculated" (L14). Nowhere does it state that no model was prompted, trained or evaluated; add one line. Packaging: the assignment asks for `partC/memo.md`; the file is `one_page_memo.md` (472 words).

## 3. Commands run (all scratch work under <scratchpad>/ver010/)

- **`python3 <scratchpad>/ver010/stats_check.py`**
  - n for upper < 5%: 457 / 203 / 115. With whole-number counts: 539 / 257 / 142 (Wilson) and 540 / 258 / 142 (Clopper-Pearson).
  - Win-rate n: 25 / 43 / 97.
  - All memo thresholds, plus the power figures quoted above.
- **`python3 <scratchpad>/ver010/budget_check.py`**
  - Minute-level count: 480 / 1,320 / 2,520 judgments, giving 432 / 1,188 / 2,268 unique.
  - Final eval: 108 / 216 / 324 per language.
  - Largest flag count allowed: n = 200 → 3; n = 216 → 4; n = 108 → 0.
  - Whole plan at 60/h: 20.7 h (fits 25 h; over the 20 h high scenario).
- **`python3 <scratchpad>/ver010/mem_check.py`**
  - Reproduces the LoRA and full-FT totals.
  - Logits attack: medium 21.59 / 25.78 GB; high 61.29 / 78.07 GB.
  - No checkpointing: high 122.9 GB.
  - Recompute: medium 0.395 h; high 11.2 h.
- **`python3 <scratchpad>/ver010/serve_check.py`**
  - Pool 12.080 GB, 6,583 blocks; 25 sequences before.
  - Per-model × concurrency grid; scenario results 23 / 20 / 14.
  - Extra-process overhead gives 19 / 18 / 17; GiB reading gives 29 → 24.
  - Prompting: o200k 577–674 → 48–50; XLM-R 490–527 → 51–52.
- **`python3 <scratchpad>/ver010/corrections.py`**
  - Full FT with 8-bit Adam: 56.9 GB (HF accounting) or 48.5 GB (ZeRO accounting).
  - Reply at bench ITL: 10.2 / 15.9 / 28.2 / 37.2 s.
- **Primary-source checks**
  - PDFs fetched and read with `pdftotext -layout` from `<scratchpad>/ver010/pdfs/`: LIMA, QLoRA, AlpaGasus, Korthikanti, ZeRO ("2Ψ + 2Ψ + KΨ = 16Ψ"), A100 datasheet ("BFLOAT16 312 TFLOPS | 624 TFLOPS*", "1,935GB/s … 2,039GB/s", "* With sparsity"), IndicNLG.
  - Hub API reads for the Llama, Qwen3, gemma and Qwen2.5 parameter counts: 1,235,814,400 / 751,632,384 / 999,885,952 / 494,032,768.
  - Minmini-1B README and API JSON fetched with curl into `<scratchpad>/ver010/minmini/` (README sha256 8213dd7e…).
- **Tests:** `submission/.venv/bin/python -m pytest -q -p no:cacheprovider submission/partC/tests` gives 28 passed.

## 4. Questions an examiner is most likely to use to break each claim

- **E-065:** "203 judgments at 2% means 4.06 flags; what if you see 5?" "At 30/h your final eval gives 108; how do you meet your own ≥ 200?" "What is the chance you pass if the true rate is 2%?" (0.57)
- **E-066:**
  - "Why not 8-bit Adam? Your own HF source says 2 bytes/param."
  - "69 GB is under 80; why doesn't it fit?"
  - "You assumed checkpointing for memory; where is the recompute in your FLOPs?"
  - "How big is the fp32 logits gradient at 128k vocab?"
- **E-067:** "Is the 14 caused by Qwen3, or by 25 concurrent 350-token rewrites?" "Your bench log says ITL is 43–102 ms; why is it 10 s?" "Why not rewrite sentence by sentence?"
- **E-068:** "Read the vLLM design doc: are prefix blocks ref-counted across running requests?" "Which tokenizer does FLM use?" "Where does 1,500 come from?"
- **E-069:** "What about Minmini-1B (Gemma-3-1B-IT, colloquial Tamil, blind human test)?" "Why isn't SOURCE-BACKED a protocol status?"
- **Memo:**
  - "Your day-3 kill: what is the probability it fires if the prompt does nothing?" (about 2%)
  - "What happens on day 1 at 45/81?"
  - "Aya is human-written in all six languages; why generate everything locally?"

## 5. Ranked by defence risk (most fragile first)

1. **E-069:** Refuted as worded by Minmini-1B for Tamil.
2. **E-066 full-FT part and memo L19 "needs ≥ 74 GB":** The cited HF guide names 8-bit Adam (about 57 GB), and 69.4 / 73.7 GB are already under 80.
3. **Memo kill criterion and day-1 rule:** Statistically correct, but a no-effect prompt survives day 3 about 98% of the time, and the 36–49 grey zone has no action.
4. **Memo L22 "about 10 s" and E-067 per-model attribution:** A floor presented as a typical value (bench ITL gives 16–37 s); the 23 / 20 / 14 confounds model choice with concurrency and reply length.
5. **E-068 "recovery unknown":** The vLLM design doc documents ref-counted block sharing; the result rests on a proxy tokenizer.
6. **Memo L11 "no open casual assistant data":** Aya and the open colloquial Tamil datasets exist; true only in its narrowest reading.
7. **E-065:** Fractional-count n, "observed" wording for assumed rates, and the 30/h scenario failing the ≥ 200 requirement.
8. **E-066 LoRA memory:** Logits and QLoRA embeddings are under-counted; the "fits" conclusion is robust for low and medium, fragile for high.

Sources:
- [LIMA arXiv 2305.11206](https://arxiv.org/pdf/2305.11206)
- [QLoRA arXiv 2305.14314](https://arxiv.org/pdf/2305.14314)
- [AlpaGasus arXiv 2307.08701](https://arxiv.org/pdf/2307.08701)
- [Korthikanti et al. arXiv 2205.05198](https://arxiv.org/pdf/2205.05198)
- [ZeRO arXiv 1910.02054](https://arxiv.org/pdf/1910.02054)
- [NVIDIA A100 datasheet](https://www.nvidia.com/content/dam/en-zz/Solutions/Data-Center/a100/pdf/nvidia-a100-datasheet-us-nvidia-1758950-r4-web.pdf)
- [HF GPU memory usage](https://huggingface.co/docs/transformers/model_memory_anatomy)
- [vLLM prefix caching design](https://docs.vllm.ai/en/latest/design/prefix_caching.html)
- [IndicNLG arXiv 2203.05437](https://arxiv.org/pdf/2203.05437)
- [Llama-3.2-1B-Instruct Hub API](https://huggingface.co/api/models/meta-llama/Llama-3.2-1B-Instruct)
- [Qwen3-0.6B Hub API](https://huggingface.co/api/models/Qwen/Qwen3-0.6B)
- [gemma-3-1b-it Hub API](https://huggingface.co/api/models/google/gemma-3-1b-it)
- [Qwen2.5-0.5B-Instruct Hub API](https://huggingface.co/api/models/Qwen/Qwen2.5-0.5B-Instruct)
- [Minmini-1B](https://huggingface.co/Felamity-Technologies/Minmini-1B)
- [english-to-colloquial-tamil](https://huggingface.co/datasets/jarvisvasu/english-to-colloquial-tamil)
- [Tanglish-Corpus-185k](https://huggingface.co/datasets/vishnu-n/Tanglish-Corpus-185k)
- [Aya Dataset](https://huggingface.co/datasets/CohereForAI/aya_dataset)
- [IndicAlign](https://huggingface.co/datasets/ai4bharat/indic-align)
- [IndicTalk arXiv 2607.23242](https://arxiv.org/abs/2607.23242)

---

## Part B. Lead re-check of the verifier's main claims

I re-derived each point that would change a finding or the memo. My code is separate from the verifier's and from
`calculations.py`. I only reused the `wilson_interval` function, for the threshold checks; the binomial
probabilities come from `math.comb`.

| claim | lead result | agrees |
|---|---|---|
| whole-count n for upper bound < 5% at 3/2/1% | 539 / 257 / 142 (smallest n from which ceil(p·n) flags stay below the bound) | yes |
| P(≤ 35/81 \| 0.5), both languages | 0.133; 0.018 | yes |
| P(≥ 50/81 \| 0.65), \| 0.60 | 0.770; 0.422 | yes |
| P(≥ 60/100 \| 0.6) | 0.543 | yes |
| P(≤ 4 flags of 216 \| true 2%) | 0.566 | yes |
| full-FT states with 8-bit Adam (12 B/param) | 50.4 GB | yes |
| logits tensor at medium (1024 × 8 × 128,000 elements) at 4 / 10 / 14 B | 4.19 / 10.49 / 14.68 GB | yes |
| bench ITL p50 range | 43.1–101.79 ms (43.48 ms is the batch-1 row; 43.1 ms is batch 2), so 15.8–37.2 s for a 365-token reply | yes (minor: the minimum is 43.1) |
| Minmini-1B exists, ≤1B, colloquial Tamil, blind test | Hub API: rev 366db35c, created 2026-11-09, not gated, 999,885,952 params, base gemma-3-1b-it, licence gemma. README: "chats in **colloquial Tamil**"; v7 blind test "two of the three raters so far, 158 ratings", natural spoken Tamil 4.95 vs 4.82; raters "agreed with each other on about half of the chats"; v6 lost to sarvam-105b 10 to 49 chats | yes |
| vLLM ref-counted prefix blocks | design page (fetched 2026-12-14, 140,732 bytes): "The number of requests using this block now. ref_cnt"; "It increases the reference count of the computed block by one"; "Block 0 and 1 are not added to the free queue because they are being used by Request 1."; "This duplication will be eliminated when the request is freed." | yes |

One check of mine failed and was redone. My first fetch of the vLLM page returned 0 bytes because the
command did not follow the redirect. With `curl -L` it returned the full page, and all four quotes were found.

## Part C. Proposed ledger changes (NOT applied)

| ID | current | proposed | reason |
|---|---|---|---|
| E-065 | CALCULATED | CALCULATED, wording corrected: rates are ASSUMED ("if 2% are flagged"); add whole-count n (257 at 2%); "can certify one candidate" → "has the sample size for one candidate; P(pass \| true 2%) ≈ 0.57 at 216"; the 30/h scenario falls below the ≥ 200 requirement | VER-010 (a)–(d) |
| E-066 | CALCULATED | split: E-066 LoRA fits (low/medium), CALCULATED, with logits at 10–14 B/element (medium 21.6–25.8 GB) and recompute in time (6N); new row for full FT, "does not fit with standard 16–18 B/param AdamW; fits with 8-bit Adam (~57 GB)", CALCULATED; the original "does not safely fit" → REJECTED as worded | VER-010 E-066 items 1–4 |
| E-067 | CALCULATED | CALCULATED, re-labelled per scenario (model × concurrency × reply length); equal-settings result 23 / 20 / 19; latency "≥ 6–18 s floor; 16–37 s at measured ITL"; whole-reply rewriting stated as an assumption | VER-010 E-067 (a)–(d) |
| E-068 | CALCULATED | CALCULATED, prefix-caching sentence corrected: vLLM ref-counts shared prefix blocks across running requests, so with APC enabled most of the loss is probably recoverable (not measured; engine version unknown); add XLM-R range 490–527 → 51–52 | VER-010 E-068 (a)–(c) |
| E-069 | SOURCE-BACKED | REJECTED as worded; new row: "for Kannada and Telugu no ≤1B model with documented conversational evidence was found; for Tamil, Minmini-1B has weak self-reported blind-test evidence (2 raters, ~50% agreement)", UNRESOLVED | VER-010 counterexample, re-checked by the lead |

No finding becomes VERIFIED here. Each would still need the wording fixes, a regression test of the corrected
values, and, for the memo, the corrections listed in `quality_review.md`.
