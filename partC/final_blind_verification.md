# Final blind verification of corrected Part C (VER-012, 2026-12-15)

Scope:
- ledger rows E-065 to E-077
- the revised decision rules and probabilities
- the reviewer schedule and tiers
- adapter deployment
- `memo.md` and `memo.pdf`
- corrections D1–D14 (`correction_report.md`)

**How it was run.** A research-verifier agent was briefed with the artifacts and the claims only. It was
told not to read NOTEBOOK.md, AI_USAGE.md or the three earlier review reports. It was also told not to
import, run or copy `calculations.py`, `check_independent.py` or the VER-011 scripts. It wrote 8 scripts of
its own in exact fractions and lgamma (`[SCRATCH]/scratchpad/ver012/`, outside
the repository; listed in §B.4). It read the primary sources on the web. It reported one exception itself:
a repo-wide grep printed one line of `verification_report.md`, used only to locate a figure.

Nothing in the ledger or the deliverables has been changed by this pass; proposed corrections are in §C.
Nothing is committed.

## A. Lead's re-check of the disputed points

| finding | lead's own check | result |
|---|---|---|
| V12-04 (Major) | P(X ≥ 27 \| 36, a) at a = 0.75 / 0.80 / 0.85 / 0.90 is 0.588 / 0.832 / 0.965 / 0.998; × 0.8811 gives 0.518 / 0.733 / 0.850 / 0.879. Script rule ≥ 321 of 324 passes 0.919 at 99.5%, 0.593 at 99% | confirmed: 0.881 is the wins-and-flags probability only |
| V12-11a | C-CALC-005 `scenarios.high.memory_gb.fit.full_ft_total_8bit_adam_chunked_loss.fits_with_margin` is `true` (67.85 GB); `approach_comparison.md` l.157 high column says "LoRA only with a chunked loss" | confirmed: that table cell is wrong |
| V12-11b | `c_inputs.json` `lora_rank` low = 8; E-066 says "r = 16" for low | confirmed |
| V12-15 | `c_inputs.json` `calibration_hours` low / medium / high = 2 / 3 / 4; E-065 says "3 h calibration" | confirmed |
| V12-19a, b | `test_calculations.py` l.412 checks `range(238, 260)` as a subset; l.469 docstring names C-CALC-003/004 | confirmed |
| V12-14a | `decision.md` l.104 "10–45% of concurrency" for few-shot examples | confirmed (10% is the instruction-only low case) |
| V12-18 (D12) | `approach_comparison.md` l.221 and l.228 "most of the loss … probably", "probably small" without a HYPOTHESIS label | confirmed |
| V12-09, V12-10, V12-11c, V12-12, V12-23 | memo l.4 "it ends streaming"; l.19 tier wording stops at 37/h; l.21 "does not fit" unqualified; l.29 "Pass probability: 0.88"; l.34 adapter bar; l.38 "(3 hours)" | confirmed as worded in the memo |

None of the verifier's numbers disagreed with C-CALC-005. The discrepancies are in wording, in one table
cell, in two ledger configuration details and in test coverage.

## B. Verifier report (verbatim)

### 1. Summary verdict

None of the headline numbers in the 13 claim groups was refuted. I recomputed every probability, threshold, schedule figure, memory total, latency, adapter size and concurrency count with my own code. Each one agrees with the documents to the quoted precision. The schedule model was written from the block definitions in the prose, not from `plan_tier`. The primary sources I fetched also match the documents: ZeRO, the Hugging Face memory guide, the NVIDIA A100 datasheet, the vLLM reproducibility and batch-invariance pages, and the deviceQuery gist.

I did find 1 Major and 14 Minor discrepancies. They are wording problems, internal inconsistencies, ledger-text errors and test gaps. None of them changes the decision.

Counts across the 26 findings below:
- VERIFIED (arithmetic re-derived and wording correct): 11
- CALCULATED (arithmetic reproduces but rests on ASSUMED inputs): 3
- SOURCE-BACKED: 2
- REJECTED as worded (numbers right, wording or one table cell wrong): 10
- UNRESOLVED: 0

Under the protocol, the VERIFIED items still need the lead's regression-test gate before any status changes.

### 2. Findings

| ID | Claim | Docs / ledger | My status | Evidence (my route) | Discrepancy | Proposed correction |
|---|---|---|---|---|---|---|
| V12-01 | Thresholds: 50/81, 94/162, 180/324, 169/303, 38/60, adapter 45 and 60 of 100; flags allowed ≤9/324, ≤8/303; screen kill ≥5/81, ≥7/162, adapter kill ≥6/100 | memo, decision, approach §2, E-073 | VERIFIED (numbers) | `stats.py`: win threshold by inverting the score test (k/n > p0 and n(k/n−p0)² > z²p0(1−p0)), plus a direct Wilson check: 49/81 → 0.4961, 50/81 → 0.5084. Exact rational pmfs. Clopper-Pearson upper bound by bisection: 9/324 → 0.04797 (<5%), 10/324 → 0.05179; 8/303 → 0.04713. Kill tails: P(X≥5\|81,.02)=0.0234, P(X≥4)=0.0796; P(X≥7\|162)=0.0453; P(X≥6\|100)=0.0155, P(X≥5)=0.0508. | The code uses z = 1.95996, the two-sided 95% Wilson interval. That is a one-sided 97.5% test on wins, while the meaning test is one-sided 95%. approach_comparison l.44 says "Wilson 95% lower bound", and the memo states no level. If "95% lower bound" were read as one-sided (z = 1.645), the thresholds would be 48/81 and 177/324. | Write "lower end of the two-sided 95% Wilson interval (z = 1.96, one-sided 97.5%)" once, in approach §2 and the memo. **Minor** |
| V12-02 | Screen P(go) 0.037 / 0.946 with the meaning kill (0.039 / 0.975 wins only); a no-effect prompt is killed 0.963; P(5 flags) = 0.023 | memo, decision, approach, E-073 | VERIFIED | `oc.py`: full joint enumeration over (w1, f1, w2, f2). With the kill: 0.0375 / 0.2689 / 0.7182 / 0.9456 / 0.9748 at p = .50/.55/.60/.65/.70. Wins only: 0.0389 / 0.2801 / 0.7460 / 0.9750 / 0.9995. Killed: 0.9625. | 0.023 is P(X ≥ 5), not P(X = 5), which is 0.0177. approach l.44 words this correctly as a rejection probability. | none |
| V12-03 | Final metric: 0.881 at p .65; 0.841 at p .60; naturalness 0.026 at p .50; meaning 0.036 at q .05; at 303 items ≥169 wins, ≤8 flags, 0.843; 27 of 36 repeats | memo, decision, approach, E-065, E-073 | VERIFIED (arithmetic) | `oc.py`: 0.8811, 0.8406, 0.0258, 0.0357, 0.8427. Meaning pass by q: .9982 / .8813 / .4920 / .0357 / ≈0. Repeats: 324/0.9×0.1 = 36, ceil(27.0) = 27. | none in the arithmetic | — |
| V12-04 | Memo: "Pass probability: 0.88 at 65% wins and 2% flags", placed right after the five-condition success metric | memo l.27–29; decision row; tier feasibility | REJECTED as worded | `extra.py`: 0.881 is P(wins) × P(flags) only. The repeat gate (≥27 of 36) passes with P = 0.588 / 0.832 / 0.965 at true agreement 0.75 / 0.80 / 0.85, which makes the joint 0.518 / 0.733 / 0.850. The 99% script rule at n = 324 (≥321 correct) passes 0.919 at a true rate of 99.5% and 0.593 at 99%. | The figure is an upper bound on passing the metric, not the probability of passing it. The ≥0.8 tier-feasibility test also ignores these two gates. config `power_target` words this correctly ("wins and meaning tests"), but the memo does not. | Write "wins-and-flags pass probability 0.88 (repeat-agreement and script gates not included)" in the memo and decision.md, and say the tier test covers only those two tests. **Major** (a likely live question; the answer "0.88" overstates it) |
| V12-05 | Saw-tooth: first ≥0.8 at n = 234; below at 237–259 and 280–285; lowest 0.735 at 259; ≥0.8 for all n ≥ 286; n = 284 → 0.788, 293 → 0.863, 243 / 252 → 0.782 / 0.756 | decision, approach, E-065 | VERIFIED | `saw.py` (separate lgamma route, every n up to 1000): first 234 (0.8070). Runs below 0.8: (237–259), (280–285). Always from 286. Worst 259 (0.7355). 284: 0.7879; 293: 0.8630; 243: 0.7823; 252: 0.7564. Step at 286: flags allowed go 7 → 8. | none | — |
| V12-06 | Exact one-sided n: 124 / 208 / 410 (two-sided Wilson: 142 / 257 / 539) | approach §2, E-065 | VERIFIED | `saw.py`: "ok for all n ≥" 124 / 208 / 410; Wilson 142 / 257 / 539, checked to n = 3000. The first n that passes at all is 93 / 181 / 361, so the "keep from" definition matters. | none | — |
| V12-07 | Revision-1 rules: 0.405 (200 items, ≥120, ≤3 flags); 0.563 (216 items, ≥123, ≤4 flags); old day-3 rule 0.133 / 0.249 / 0.018 | decision, approach, E-073 | VERIFIED | `old_rules_oc` defines the old day-3 kill as ≤35/81, acting only when both languages fail. Mine: 0.4052, 0.5626; P(≤35\|81,.5) = 0.1332; at least one 0.2487; both 0.0177. Under the old rule Kannada is killed only if Hindi at p = .7 also has ≤35, so ≈0. | none | — |
| V12-08 | Selection effect: 0.073 wins only / 0.071 with the meaning kill, vs 0.039 for one pre-chosen language | decision, approach §3, E-073 | VERIFIED | `select.py` (pairwise enumeration of the max): 0.0733 / 0.0707; single language 0.0389 / 0.0375. | Context: if both languages continued, P(at least one go) = 0.0763 / 0.0735. Selection therefore does not raise the plan's familywise false-go rate. It only inflates the selected language's rate. The model also ignores the case where the better-by-wins language is then flag-killed, and does not say whether the other language would be substituted. | Optional sentence. **Minor** |
| V12-09 | Adapter gate: 0.851 equal and cheaper; 0.028 without the cost benefit; 0.024 at p .35; 0.050 at q .10; old rule 0.028; spot-check 0.662 / 0.026; scenario 5 0.858; scenario 2: kill 0.917, launch ≈0; no-effect launch 0.001 | decision, approach, E-073 | VERIFIED | `oc.py`: 0.8510, 0.0280, 0.0242, 0.0498, 0.0284; spot 0.6616 / 0.0259. Scenario 5: 0.9748 × 0.8811 × (1 − 0.0375 × 0.0258) = 0.8583. Scenario 2: 0.9173, final meaning 5e-7. No-effect launch 0.00085. | Memo l.34: "Adapter, day 10, vs best prompt (or current replies): ≥ 45 of 100 if it saves cost". This reads as if the ≥45 non-inferiority bar applies against current replies. decision.md l.19 says the comparison against current replies requires ≥60, and an adapter cannot "save cost" against current replies. | Memo: "vs best prompt: ≥ 45 if it saves cost, else ≥ 60; vs current replies (prompting killed): ≥ 60". **Minor** |
| V12-10 | Reviewer schedule and tiers | memo l.17–19, decision, approach §3, correction §5, E-074 | VERIFIED (numbers) | Own model in `sched.py`, exact Fractions. 90/h full: 7.00 / 10.00 / 2.95, total 19.95, n 324, day 3. 60/h full: 9.00 / 10.00 / 8.93, 27.93. 45/h no-adapter: 7.00 / 10.00 / 9.96, 26.96, n 303 (0.843), day 8. 30/h one language: 9 / 10 / 6, 25.0, n 324, day 8. Minimum rates: full 53 (52 → n 284, P 0.788; 53 → n 293); no-adapter 37, infeasible at 38 and 39 (n 243 / 252, 0.782 / 0.756), feasible 40+; one language, both screened 26; one language, chosen before day 1 20 (19 → n 243, 0.782). Stage 2 in week 1 needs rate ≥ 360/7 = 51.43, so 52/h. Spot-check in week 1 needs 71/h (9.95 h); at 60/h week 1 would hold 11.22 h. | Memo wording "Below 53/h: no adapter round or fallback. Below 40/h: one language (two fit at exactly 37/h)" is correct at 37 (two languages), 38–39 (one), 40–52 (two, no adapter) and 26–36 (one). It is incomplete below 26/h: at 20–25/h one language is screened, chosen before day 1, and below 20/h nothing can be certified. The memo omits both, although D4 introduced the 20/h tier. Two related points. (a) The Day-1 experiment ("81 Hindi and 81 Kannada … (3 hours)") takes 3 h only at 60/h, and at 20–25/h both-language screening does not fit week 1 at all. (b) The rate is "measured on day 1", so the 20–25/h tier cannot literally be "chosen before day 1". It only works if the language order is fixed in advance and Kannada is dropped once the rate is seen. | Memo: add "below 26/h: one language fixed in advance (Hindi first); below 20/h: none", and "(3 hours at 60/h)". **Minor** |
| V12-10a | Ambiguities in the block definitions (not errors) | `plan_tier` / approach §3 | — | My model reproduces theirs under these readings. Week-1 slack is never used for the final evaluation (conservative). In the full tier the final evaluation starts in week 2, which means after the day-10 gate, in days 10–14. The fallback has teacher spot-check, pair generation, filtering, training and the 100-item gate all inside days 8–10: compute fits (0.2 + 0.4 h at medium), but the calendar is tight. The launch-review hour is counted inside the 30 h. | — | State these readings in approach §3. **Minor** |
| V12-11 | Memory: LoRA 5.6 / 21.6 / 78.3 (78.07 at 16 B/param); chunked loss 5.6 / 13.2 / 28.0 (27.7); headroom 1.70 GB vs 80e9 B and 6.9 GB vs 85.198e9 B; full fine-tune AdamW 69.4 / 80.0 / 143.4, chunked 69.4 / 71.6 / 93.0; 8-bit Adam 52.6 / 63.2 / 118.2 | memo, decision, approach §4, research_review, E-066, E-070 | CALCULATED (arithmetic VERIFIED; rests on ASSUMED logits at 10 / 14 B per element, the live factor of 34, the inferred d_ff of 10,498 untied / 12,022 tied, and the 10% margin) | `gpu.py`: LoRA params 4.59M / 27.41M / 117.84M; totals 5.59 / 21.59 / 78.30; at 16 B/param 78.07; chunked 5.59 / 13.20 / 27.97, at 16 B/param 27.73. Full fine-tune AdamW 69.38 / 79.95 / 143.38, chunked 69.38 / 71.56 / 93.05. 8-bit 52.58 / 63.15 / 118.18, chunked high 67.85. Headroom 1.70 / 6.90. | (a) approach_comparison l.157, high column: "LoRA only with a chunked loss". But 8-bit Adam full fine-tuning with a chunked loss at high is 67.85 GB ≤ 72 GB, and C-CALC-005's own `fit` record has `fits_with_margin: True`; E-070 itself quotes 67.85. (b) E-066 describes low as "r = 16". The config and C-CALC-005 use r = 8, attention only (4,587,520 params). At r = 16 the low total would be 5.66, about 5.7 GB, not 5.6. (c) Memo l.21 says "does not fit" with no qualifier, although 78.3 < 80. The verdict rests on the ASSUMED 10% margin, which decision.md states but the memo omits. | (a) High column: "LoRA with a chunked loss; full fine-tune only with 8-bit Adam + chunked loss (67.9 GB)". (b) E-066: "r = 8 (attention only)". (c) Memo: "78 GB: under 80 GB but inside the 10% planning margin (ASSUMED), so not planned". **Minor** ×3 |
| V12-11s | Bytes per parameter and A100 facts | S1, c_inputs | SOURCE-BACKED | **ZeRO** (arXiv 1910.02054; PDF text extracted, p.7–8): "Mixed-precision Adam has K = 12. In total, this results in 2Ψ + 2Ψ + KΨ = 16Ψ bytes of memory requirement." **Hugging Face guide** (https://huggingface.co/docs/transformers/main/model_memory_anatomy): "This equates to 6 bytes per parameter." … "an additional 8 bytes per parameter." … "a quantized version of Adam from bitsandbytes to compress it to 2 bytes per parameter." … "This is kept in fp32 so that's 4 bytes per parameter." This gives 18, and 12 with 8-bit Adam. **NVIDIA A100 datasheet** (nvidia-a100-datasheet-us-nvidia-1758950-r4-web.pdf, p.1): "GPU Memory 40GB 80GB 40GB 80GB / HBM2 HBM2e HBM2 HBM2e"; "GPU Memory Bandwidth 1,555GB/s 1,935GB/s 1,555GB/s 2,039GB/s"; "BFLOAT16 Tensor Core 312 TFLOPS \| 624 TFLOPS*". **Gist** (https://gist.github.com/gengwg/3520df2ebf8872e5ee4818367e3a4122): "Device 0: "NVIDIA A100-SXM4-80GB"" … "Total amount of global memory: 81251 MBytes (85198045184 bytes)". | Labelling the gist as a secondary source is correct. | none |
| V12-12 | Rewriter: 6.1 / 10.2 / 17.9 s at the 28.0 ms floor; 15.8–37.2 s at measured ITL; "about 10 s (6–18 s; 16–37 s measured ITL)"; 25 → 20 (23 / 20 / 19 at equal settings) | memo, decision, approach §5, research_review, E-067 | CALCULATED | `gpu.py`: floor 8.4e9 B / 300e9 B/s = 28.0 ms. Replies at mean six-language parity 1.8272: 219 / 365 / 640 tokens. Latency 6.14 / 10.25 / 17.93 s (prefill 4–27 ms). bench_log.csv ITL p50 min 43.1 (batch 2), max 101.79: 15.8–37.2 s at medium. Pool after the rewriter 11.04 / 9.73 / 6.62 GB, giving 23 / 20 / 14; at equal settings 23 / 20 / 19. Extra weight read 11.8 / 23.8 / 17.9%. | "About 10 s" scales linearly with the ASSUMED 200-English-token reply. Hindi parity gives 8.8 s, Kannada 11.0 s. The 101.79 ms ITL comes from an overloaded run (32 requests at 3,584 + 512 tokens, 7 sequences preempted, KV utilisation 0.97); 96.07 ms is the worst run without preemption. The memo ("it ends streaming") and research_review l.162 ("removes token streaming, which no amount of rewriter speed fixes") state as fact what is a whole-reply design ASSUMPTION. E-067's own limitation says a sentence-streaming rewriter was not modelled. | Memo: "a whole-reply rewriter ends streaming". Note that the upper ITL bound is a preempted run. **Minor** |
| V12-13 | Deployment: adapter 52.1–58.9 MB at medium, 9.2 MB low, 208–236 MB high; 25 sequences kept, 336 MB slack; second full model 25 → 7 | approach §7, E-075 | VERIFIED | `gpu.py`: KV 114,688 B/token; pool 24e9 × 0.92 − 8.4e9 − 1.6e9 = 12.08e9 B; 25 sequences, slack 335.95 MB. Adapter MB over 4 shapes: 52.1–58.9 (medium), 208.3–235.7 (high), 9.2 (low). Every adapter size still leaves 25 sequences. Second full model: 7. | The pool uses Part B's decimal convention: reading "24 GB" as 24 GiB gives 13.71e9 B and 29 sequences. Out of scope here; the comparison does not change. | none |
| V12-13v | G5: vLLM "does not guarantee the reproducibility of the results by default"; `VLLM_BATCH_INVARIANT=1` is beta | decision, approach §7, E-075 | SOURCE-BACKED | https://docs.vllm.ai/en/latest/usage/reproducibility.html: "vLLM does not guarantee the reproducibility of the results by default, for the sake of performance." https://docs.vllm.ai/en/stable/features/batch_invariance/: "Batch invariance is currently in beta"; enabled "by setting the `VLLM_BATCH_INVARIANT` environment variable to `1`"; "NVIDIA GPUs with compute capability 8.0 or higher". Search snippets say the v0.14–0.15 docs required CC ≥ 9.0; I did not open those pages. | On older vLLM versions G5b's batch-invariant branch may not exist on an L4 (the L4's CC 8.9 is from memory, not a primary source I read). The correction report already lists "whether G5b can use batch-invariant mode on the deployed version" as open. | none beyond what is stated |
| V12-13g | G5b exact test: 5 vs 0 fails, 4 vs 0 and 8 vs 3 pass; routing by setting; the Marathi-under-Hindi gap | approach §7, decision | VERIFIED (arithmetic) | `extra.py`: P = 0.03125 / 0.0625 / 0.1133. | (a) If the "reference base run" in m_a is one of the two base runs in m_b, the two counts are correlated and the conditional binomial test assumes otherwise. (b) Power is low against partial leaks (a few prompts). (c) The memo says the four languages "keep current behaviour" but does not mention the Marathi-under-Hindi gap. That gap applies to the prompt path too, not only the adapter. decision.md and approach state it. | Say m_a and m_b use independent base runs; add the gap to the memo if space allows. **Minor** |
| V12-14 | Prompting cost: 577–674 tokens, 70 → 48–50, XLM-R 490–527 → 51–52; uncached losses 0.095 / 0.314 / 0.452 | memo, approach §6, E-068, D6 | VERIFIED | `gpu.py`: medium overhead hi 577, kn 672, ta 674, te 662, bn 610, mr 635; 70 → 48–50. XLM-R 490–527 → 51–52. Losses 0.095 / 0.314 / 0.452. | (a) decision.md l.104: "In-language few-shot examples cost 10–45% of concurrency". The 10% is the low case, which is instruction only with 0 examples. With few-shot examples the cost is 29–45%. (b) E-068's limitations give "(at 1,000: 104 → 62; 2,500: 41 → 33)". These are 16-token-block figures from VER-010. C-CALC-005 counts in tokens, giving 105 and 42 (and 33–34 after); no Part C run produces 104 or 41. | (a) "10% (instruction only) to 45%". (b) Restate in C-CALC-005's convention or name the block route. **Minor** |
| V12-15 | E-065: "702 / 1,458 / 2,268 unique judgments (… 3 h calibration …)" | E-065, decision l.84 | REJECTED as worded | Recomputed: 702 = 26 h × 30 × 0.9 (4 h calibration); 2,268 = 28 × 90 × 0.9 (2 h); 1,458 uses 3 h. With 3 h fixed they would be 729 / 1,458 / 2,187. None of them deducts the 1 h launch review that the schedule takes from the 30 h; at medium that is 1,404. | Calibration differs by scenario (2 / 3 / 4 h), but E-065 says 3 h. | "2–4 h calibration (low / medium / high); launch-review hour not deducted". **Minor** |
| V12-16 | memo.pdf matches memo.md; 1 page; renderer and setting stated | memo.pdf, C-RENDER-002, correction §6 | VERIFIED | `pdfinfo`: Pages 1, 612 × 792 pt (Letter), WeasyPrint 70.0. memo.pdf SHA-256 f1763103…f209 = render/letter_11pt_1in.pdf, 24,830 bytes. memo.md SHA 16da7baf… matches C-RENDER-002 run.json. `cmp_pdf.py` (normalised text diff): only difference is "no-effect" vs "noeffect", a pdftotext line-break dehyphenation artefact (the layout text shows "no-" at the line end). | memo.md is 573 words against the ~450-word house guideline; it still fits one page at the stated setting. | none |
| V12-17 | Required labels and honesty of status | memo | VERIFIED, with V12-04, 09, 10, 11c, 12 | All five labels present: Assumptions; Back-of-envelope arithmetic; Success metric (numeric thresholds); Kill criterion (observations with days 1 / 3 / 8 / 10 / 19 / 21); Day-1 experiment. The memo says no model was prompted, trained or evaluated, and that the numbers are calculated and not verified. There is no claim of human review for ta / te / bn / mr; the "all six" checks are labelled automatic. | Minor wording items listed above. | — |
| V12-18 | D1–D14 reflected in the named documents | correction_report §1 | REJECTED as worded ("All fourteen corrected") | D1, D2, D3, D5, D6, D7, D8, D9, D10, D11 and D14 are reflected. **D4** is partial: the memo omits the 20/h tier and the "<20/h none" case (V12-10). **D12** is partial: approach §6 l.221 and l.227 still say "most of the loss … is probably recovered" and "the realistic cost is probably small", labelled "S (S4) + U", not HYPOTHESIS. **D13** is partial: the memo's adapter wording (V12-09). **D9** is partial: E-066 still has the low-case "r = 16" error (V12-11b). | — | Fix as listed. **Minor** |
| V12-19 | Tests assert what they claim | tests/ | REJECTED in part | Read only, not run (running them imports calculations.py). The pinned values match my numbers. | (a) `test_D2_pass_probability_is_sawtoothed_in_n` checks `set(range(238, 260))`, which never pins n = 237, the start of the stated 237–259 band, and it is a subset check, not equality. (b) `test_two_routes_agree` docstring still says "C-CALC-004 … C-CALC-003", while the variables point to 005 / 006 (`C3`, `C4` names kept). (c) `test_D13_*` does not pin the 0.071 "with meaning kill" value. (d) No test pins the approach §4 fit row (V12-11a), which is how that error got through. | Make (a) exact equality with `range(237, 260)` ∪ `range(280, 286)`; fix the docstring; add 0.071; add a fit-row test. **Minor** |
| V12-20 | A100 hours 0.07–20 of 168–286; generation 0.2 h; LoRA 0.4 h; filtering 33 h at 60/h | decision, memo, approach §4, research_review | CALCULATED (on ASSUMED MFU, oversampling and efficiency) | By hand: generation 0.013 / 0.196 / 8.87 h (rates 9,321 / 3,107 / 921 tok/s); LoRA 0.054 / 0.395 / 11.22 h; totals 0.067 and 20.1. Usable hours 286 / 235 / 168. 2,000 / 60 = 33.3 h. | none | — |
| V12-21 | Config "62 → 68 inputs"; 49 + 11 tests | correction §2 | VERIFIED | 68 inputs in `c_inputs.json`; 49 `def test_` in test_calculations.py, 11 in test_memo.py. | none | — |
| V12-22 | Five-condition success metric at a reduced n (303 items) | decision table | REJECTED as worded | At 303 items the repeats are 33 (303/0.9 × 0.1 = 33.7), so the gate would be ≥25 of 33. The documents recompute wins and flags at 303 but keep "27 of 36". | — | State the repeat threshold at reduced n. **Minor** |
| V12-23 | "90 real prompts per language … 81 items plus 9 repeats" | memo Day-1, config n_screen | REJECTED as worded (trivial) | 81 unique + 9 repeats means 81 distinct prompts judged. The config's "= 90 prompts per language" counts repeats as prompts. | Conflates judgments with prompts. | "90 judgments (81 prompts + 9 repeats)". **Minor** |

### 3. Severity

**Critical:** none.

**Major:** V12-04. "Pass probability 0.88" is presented as the probability of passing the success metric, but it covers only wins × flags. The repeat-agreement gate alone takes it to 0.73 at a true agreement of 0.80. Tier feasibility (≥0.8) inherits the same omission.

**Minor:**
- V12-01: Wilson level not stated
- V12-08: selection-effect context
- V12-09: memo adapter bar against current replies
- V12-10: memo omits the 20–25/h and <20/h tiers; "3 hours" holds only at 60/h; the "chosen before day 1" logic
- V12-10a: unstated schedule readings
- V12-11a: approach §4 high-column fit row is wrong
- V12-11b: E-066 says r = 16 for low
- V12-11c: memo's unqualified "does not fit"
- V12-12: streaming stated as fact; the ITL upper bound is from an overloaded run
- V12-13g: G5b independence and power; Marathi gap missing from the memo
- V12-14a: "10–45%" few-shot
- V12-14b: E-068 104 / 41 block-route numbers
- V12-15: E-065 calibration wording
- V12-18: D4 / D12 / D13 / D9 partial
- V12-19: test gaps
- V12-22: repeat threshold at 303 items
- V12-23: prompts vs judgments

### 4. Scripts and commands

Scratch directory: `[SCRATCH]/scratchpad/ver012/` (outside the repository;
not part of the submission).

| script | what it does | key output |
|---|---|---|
| `stats.py` | exact Fraction pmfs, score-test win thresholds, CP bisection, kill thresholds | win thresholds 50/94/180/169/38/123/159/164/137/142/146/132; flag allowances 0/3/9/8/…; adapter 45 and 60; CP 9/324 = 0.04797 |
| `oc.py` | screen by joint enumeration, final, old rules, adapter, scenarios | values quoted in V12-02, 03, 07, 09 |
| `saw.py` | lgamma route, saw-tooth to n = 1000, sample sizes to 3000 | 234; runs (237–259), (280–285); 286; worst 259 = 0.7355; 124/208/410; Wilson 142/257/539 |
| `select.py` | better-of-two selection | 0.0733 / 0.0707 vs 0.0389 / 0.0375; either-of-two 0.0763 |
| `sched.py` | own schedule from prose block definitions, rates 10–120 | per-rate table; minimums 53 / 37 (gaps 38, 39) / 26 / 20; spot-check 71/h; 11.22 h; stage-2 threshold 51.43 |
| `gpu.py` | memory, adapter size, KV, rewriter, prompting | values quoted in V12-11 to V12-14 |
| `extra.py` | repeat gate, script gate, G5b examples | 0.588 / 0.832 / 0.965 / 0.998; 0.919 / 0.593; 0.031 / 0.0625 / 0.113 |
| `cmp_pdf.py` | PDF text vs memo.md | one dehyphenation artefact only |

Commands, all run with `[REDACTED_HOME]/starter_kit/submission/.venv/bin/python -I <script>` from the scratch directory:
- `stats.py`, `oc.py`, `saw.py`, `select.py`, `sched.py`, `gpu.py`, `extra.py`, `cmp_pdf.py`
- `pdfinfo`, `pdftotext [-layout] memo.pdf`, `shasum -a 256`

Inputs I read directly, not through their code:
- Parity, from `partA/results/A3-EXP-004b/boot/bootstrap.json`: o200k hi 1.5721, kn 1.9680, ta 1.9768, te 1.9260, bn 1.7077, mr 1.8126; XLM-R 1.2466–1.3613
- `bench/model_spec.md` and `bench/bench_log.csv`

C-CALC-005 `calculations.json` and C-CALC-006 `stdout.txt` were read only to compare: every compared value equals mine. Downloaded PDFs are in `ver012/dl/`.

I did not import, run or copy calculations.py, check_independent.py or the VER-011 scripts. I did not read NOTEBOOK.md, AI_USAGE.md, verification_report.md, quality_review.md or final_verification.md. One exception: a repo-wide grep for "104 →" printed one line of verification_report.md (the E-068 row). I used it only to find where the 104 / 41 figures come from; it does not enter any re-derivation.

### 5. Not checked, and why

- **The Part C test suite was not run.** It imports calculations.py, which the brief forbids; I read the tests instead.
- **vLLM v0.14–0.15 batch-invariance pages:** I saw only search snippets (CC ≥ 9.0). The L4's compute capability (8.9) is from memory; I did not read a primary source for it.
- **Part B's 24 GB L4 and pool convention** was taken as given (Part B E-046 / E-047). I re-derived the pool from model_spec only under the decimal convention.
- **S2 / S3 / S4 literature claims** (Minmini-1B, Aya licence, prefix-caching design doc, LIMA / QLoRA counts) are outside this brief's claim list and were not re-fetched.
- **Activation constant (34, Korthikanti) and the 10 / 14 B per logit element** are ASSUMED; I reproduced the arithmetic, not their validity.

Sources:
- [ZeRO, arXiv 1910.02054](https://arxiv.org/pdf/1910.02054)
- [Hugging Face, GPU memory usage](https://huggingface.co/docs/transformers/main/model_memory_anatomy)
- [NVIDIA A100 datasheet](https://www.nvidia.com/content/dam/en-zz/Solutions/Data-Center/a100/pdf/nvidia-a100-datasheet-us-nvidia-1758950-r4-web.pdf)
- [vLLM Reproducibility](https://docs.vllm.ai/en/latest/usage/reproducibility.html)
- [vLLM batch invariance (stable)](https://docs.vllm.ai/en/stable/features/batch_invariance/)
- [vLLM batch invariance v0.14.1 (search snippet only)](https://docs.vllm.ai/en/v0.14.1/features/batch_invariance/)
- [deviceQuery gist, A100-SXM4-80GB](https://gist.github.com/gengwg/3520df2ebf8872e5ee4818367e3a4122)

## C. Proposed corrections (not applied)

### C.1 Documents

| # | finding | file | proposed change |
|---|---|---|---|
| 1 | V12-04 (Major) | memo.md l.29, decision.md, approach §2–3, correction_report §3 | "wins-and-flags pass probability 0.88 (repeat-agreement and language/script gates not included)". State that the 0.8 tier test covers wins and flags only. Optionally quote the repeat gate: 0.83 at a true agreement of 0.80, so the joint is 0.73. |
| 2 | V12-10, V12-18 (D4) | memo.md l.17–19, l.38 | add "20–25/h: one language fixed in advance (Hindi first); < 20/h: none"; "(3 hours at 60/h)" |
| 3 | V12-09, V12-18 (D13) | memo.md l.34 | "vs best prompt: ≥ 45 if it saves cost, else ≥ 60; vs current replies (prompting killed): ≥ 60" |
| 4 | V12-11c | memo.md l.21 | "78 GB: under 80 GB but inside the 10% planning margin (ASSUMED)" |
| 5 | V12-12 | memo.md l.4, research_review l.162 | "a whole-reply rewriter ends streaming"; note that the 101.79 ms ITL bound is a preempted run (96.07 ms without preemption) |
| 6 | V12-11a | approach_comparison l.157 | high column: "LoRA with a chunked loss; full fine-tune only with 8-bit Adam and a chunked loss (67.9 GB)" |
| 7 | V12-18 (D12) | approach_comparison l.221, l.228 | label the recovery under prefix caching as HYPOTHESIS (G1) |
| 8 | V12-14a | decision.md l.104 | "10% (instruction only) to 45%"; few-shot examples 29–45% |
| 9 | V12-01 | approach §2, memo | "lower end of the two-sided 95% Wilson interval (z = 1.96)" |
| 10 | V12-22 | decision.md, approach §2 | at 303 items the repeat gate is ≥ 25 of 33 |
| 11 | V12-23 | memo.md Day-1, c_inputs `n_screen` source | "90 judgments (81 prompts + 9 repeats)" |
| 12 | V12-10a, V12-13g, V12-08 | approach §3, §7 | state the schedule readings; say G5b's m_a and m_b use independent base runs; optional selection-effect context sentence |
| 13 | V12-18 | correction_report §1 / §10 | "All fourteen corrected" becomes "D4, D9, D12 and D13 partially; completed in the next pass" until items 2, 3, 7 and 14 are done |

Memo space: the memo is at 87% fill at the submission setting. Items 1–5 add about 150 characters net
if the other wording is tightened. The PDF must be re-rendered (a new C-RENDER run) after any memo change.

### C.2 Ledger (proposed; status changes need the user's approval)

| ID | current | proposed |
|---|---|---|
| E-065 | CALCULATED | reword: "2–4 h calibration (low / medium / high); launch-review hour not deducted" (V12-15); state that the pass probability covers wins and flags only (V12-04). Stays CALCULATED. |
| E-066 | CALCULATED | reword low case to "r = 8, attention only" (V12-11b). Stays CALCULATED: rests on ASSUMED logit bytes, activation constant and margin. |
| E-068 | CALCULATED | restate "104 → 62 / 41 → 33" as C-CALC-005's token-count values "105 → 62 / 42 → 33–34", or name the 16-token-block route (V12-14b). Stays CALCULATED. |
| E-073 | CALCULATED | add "pass probability covers wins and flags; repeat and script gates not included" (V12-04); repeat gate ≥ 25 of 33 at 303 items (V12-22). Arithmetic independently re-derived by VER-012. Could become VERIFIED after the wording fix and the test fixes below, since the verifier confirmed every value; it rests on ASSUMED targets, which the row already states. |
| E-074 | CALCULATED | the arithmetic is confirmed by VER-012's own schedule model. Could become VERIFIED after the memo's tier wording (C.1 #2) and the test fix (C.3a). |
| E-075 | CALCULATED | arithmetic and the vLLM quotes are confirmed. Add "m_a and m_b from independent base runs". Stays CALCULATED: the L4 is ASSUMED. |
| E-067, E-070 | CALCULATED | no change to the numbers. E-067: note that 101.79 ms comes from a preempted run. |
| E-069, E-071, E-076, E-077 | REJECTED | no change |
| E-072 | UNRESOLVED | no change (outside VER-012's scope) |

### C.3 Tests

a. `test_D2_pass_probability_is_sawtoothed_in_n`: assert exact equality of the below-0.8 set with
   `range(237, 260)` ∪ `range(280, 286)`.
b. `test_two_routes_agree`: docstring references to C-CALC-005 / C-CALC-006.
c. `test_D13_*`: pin 0.071 (selection effect with the meaning kill).
d. New test pinning the memory `fit` records per scenario, including the 8-bit chunked high case (67.85 GB, fits).
e. New test for the repeat-gate probability (0.832 at agreement 0.80), if item C.1 #1 quotes it.

## D. Verdict

The numbers survived an independent re-derivation: no value was refuted, and the primary sources match.
The submission is ready for final integration after the C.1 wording corrections. Only one of them is
material for the defense: V12-04, the meaning of "pass probability 0.88". The rest are Minor. No ledger
row should change status until the corrections and test fixes are applied and the user approves.
