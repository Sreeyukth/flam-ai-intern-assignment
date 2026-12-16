# Part C final verification (VER-011): E-073, E-074, E-075, memory headroom, memo

Date: 2026-12-14. Scope: the seven checks the user asked for before Part C integration. Nothing in the
decision rules, the ledger, the memo or Parts A and B was changed by this verification; every correction
below is proposed, not applied.

Method:
- **Blind verifier (VER-011).** A research-verifier agent received the claims and the artifacts, not the
  authors' reasoning (NOTEBOOK, earlier reviews and C-CALC-004 were closed to it). It re-derived every
  number with its own scripts: exact integer binomials, full enumeration of the two-stage screen, its own
  scheduler, its own parameter and memory model. Its report is reproduced verbatim in Appendix A; its scripts
  are in `submission/reports/verification/VER-011_scripts/` and run from the `starter_kit/` root.
- **Lead re-check.** I re-derived each disputed number with separate code
  (`VER-011_scripts/lead_check.py`) and read the config and the revision-1 record before accepting a
  correction. Agreement between the agent and me is not evidence; the executed scripts are.
- **Rendering.** `partC/render_memo.py`, run as C-RENDER-001-r2 (`partC/results/C-RENDER-001-r2/`, run
  record included), prints the memo with WeasyPrint at four page settings and with LibreOffice, and reads
  page counts and text extents with poppler. C-RENDER-001 hung on a bug in my script (a relative LibreOffice
  profile path) and is kept with `FAILED.md`.

## Verdict per requested check

| # | check | result |
|---|---|---|
| 1 | E-073, E-074, E-075 blind verification | Thresholds and probabilities reproduce exactly. Wording and coverage problems in all three; one comparison mislabelled (D1); the power target breaks one tier rate (D2); G5 is not a valid sole test (D8). |
| 2 | five scenarios reproduced independently | All stored values reproduce to every printed digit. Two statements are wrong or unsupported: "at least one language 0.133" (D5) and scenario 4's "fails the cost condition" (D6). |
| 3 | 30-hour schedule and fallback thresholds | Block hours, weekly totals and 52 / 37 / 26 per hour reproduce under the code's rule "final n ≥ 234". Inconsistent with the stated power target (D2), with the memo's "spot-check by day 5" (D3), and the descoped tiers silently drop the fallback (D4). |
| 4 | LoRA high 78.3 GB and headroom | Number reproduces with the config's 2,048-token sequences and 18 B/param states, not the 1,024 and 16 the ledger states (D9). Headroom 1.70 GB (2.1%) against 80e9 B; about 6.9 GB against the 85.2e9 B CUDA reports for an A100-SXM4-80GB (secondary source). "Fits" is not defensible (D10). |
| 5 | full fine-tuning conditional on optimizer and configuration | Numbers reproduce. The headline "fits only with 8-bit Adam" is contradicted by the authors' own AdamW low value, 69.4 GB (D11). Three places state it without conditions. |
| 6 | memo rendered, one page | 1 page in all four WeasyPrint settings (70–97% of the page body used); 2 pages in LibreOffice's default HTML import. Fits under conventional print settings, but with little margin and depends on the renderer (D14). |
| 7 | memo findings: statuses and wording | Every memo number traces to the config, the stored run or a ledger row, except "99% language and script" and "day 5". E-073 to E-075 numbers carry no status in the sentence; "likely recovered" is a hypothesis; "≥ 10 s" is not a bound (D12, D13). |

## Discrepancies and proposed corrections (none applied)

Severity: Critical (a quoted number does not match its stated input), Major (a claim, deadline or rule
that is wrong or unsupported as written), Minor (labelling).

| ID | finding | evidence (verifier + lead) | proposed correction | severity |
|---|---|---|---|---|
| D1 | The revision-1 comparison is mislabelled. 0.405 is right for the rule the revision-1 memo stated ("≥ 60% of ≥ 200 with ≤ 3 meaning flags", NOTEBOOK C-DEC-001), which is what `old_rules_oc` codes. `decision.md:43` and `approach_comparison.md:67` describe it instead as "216 items, ≤ 4 flags", a different table in revision 1's supporting document, for which the value is 0.563. "Failed 59% of the time" is right for the memo's rule. | verifier `old.py`: 200/120/≤3 → 0.4052, 216/123/≤4 → 0.5626; lead `lead_check.py`: same | Reword both files and E-073: "the revision-1 memo's rule (≥ 120 of 200 wins, ≤ 3 flags) passed a good candidate 0.405 of the time; the supporting table's 216-item, ≤ 4-flag variant passed it 0.563". | Major (the verifier rated it Critical because it could not see which rule revision 1 stated; the record shows the number is correct and the label wrong) |
| D2 | "n ≥ 234 gives power ≥ 0.8" is false: whole-count thresholds make power saw-toothed. 28 values of n in 234–324 fall below 0.8 (238–259, 280–285; lowest 0.737 at n = 259); every n ≥ 286 reaches it. The schedule's tier test uses n ≥ 234, so at 52/h the full plan's final n is 284 with power 0.788; the power-respecting minimum is 53/h. At 38–39/h the no-adapter tier gives 243/252 items (power 0.784/0.758). | verifier `c1b.py`, `pw.py`, `c3.py`; lead: 28 values, min 0.7367 at 259, power(284) = 0.788 | Make the tier test check power ≥ 0.8, not n ≥ 234; restate "234 is the smallest n reaching 0.8; n ≥ 286 always does". Full-plan minimum 52 → 53/h in memo, decision, comparison §3, E-065, E-074; recompute the no-adapter minimum. | Major |
| D3 | The memo's "spot-check a larger open model on 60 pairs by day 5" breaks the 10 h weekly cap in the worst case: week 1 would hold 3 + 6 + 2.22 = 11.2 h at 60/h. The stored schedule already places it in week 2. It fits by day 5 only at ≥ 71/h. | verifier `c3.py`; lead: 11.22 h; stored 60/h blocks show the spot-check in week 2 | "In week 2, before the day-10 adapter gate" (memo, decision.md), or state the ≥ 71/h condition. | Major |
| D4 | The descoped tiers (45/h, 30/h) contain no fallback block, so they are not the "stage 2 and fallback" worst case: below the full-plan rate, a prompting kill means no launch. "Below 26/h nothing fits" holds only if both languages are screened on day 1; screening one language fits down to 20/h (power 0.845). The memo's dated "day 3" kill is day 8 at 30–45/h. | verifier `c3.py`; lead: stored 45/h and 30/h block lists have no spot-check or adapter block | State that a prompting kill below 53/h means no launch; qualify the 26/h floor; write "day 3 (day 8 below 52/h)" in the kill criterion. | Major |
| D5 | "The revision-1 day-3 rule fired in at least one language 0.133" is wrong; 0.133 is per language; "at least one" is 0.249. | verifier `c2.py`; lead: 0.133 / 0.249 / 0.0177 | Use 0.249, or say "per language". | Major |
| D6 | Scenario 4 ("better but too expensive") is asserted, not computed: the cost budget is defined with prefix caching on, and that loss is UNKNOWN until G1. Without caching the losses are 0.095 / 0.314 / 0.452, and the low case is already within the 10% budget. | verifier; lead: the stored outcome string is text, not a computation | "Passes the quality screen (0.975); whether it fails the cost budget depends on the with-caching loss, measured by G1. Without caching: 0.095 / 0.314 / 0.452; the low case is within budget." | Major |
| D7 | The screen-go probabilities quoted beside the meaning kill (0.039 / 0.975) are wins-only. With the meaning kill at q = 0.02 they are 0.0375 / 0.946. | verifier `scr.py`; lead: 0.0375 / 0.9456 | Label as wins-only or quote 0.037 / 0.946 (decision.md rules table, comparison §2). | Minor |
| D8 | G5 ("byte-identical outputs on the other four languages under greedy decoding") is not valid as a sole test: vLLM "does not guarantee the reproducibility of the results by default", so it can fail with perfect routing and pass offline while failing in mixed batches. Routing by the app's language setting protects settings, not languages (Marathi text under a Hindi setting gets the adapter). Adapter size depends on the inferred MLP shape (52–59 MB at rank 16); "keeps 25 sequences" has 336 MB of slack. | verifier `c456.py`; vLLM reproducibility and batch-invariance pages (Appendix A); lead did not re-fetch these pages | Split G5: (a) request logs show no LoRA ID on requests whose setting is not hi/kn; (b) output identity checked with `VLLM_BATCH_INVARIANT=1` (beta) or against a measured base-vs-base mismatch floor. State the Marathi-under-Hindi gap, 52–59 MB, and the 336 MB slack. | Major |
| D9 | Ledger E-066 says the high case uses "1024-token sequences" and "16 B/param" adapter states; the config and code use 2,048 × 16 and 18 B/param (the high value of `full_ft_bytes_per_param`). At 16 B/param the total is 78.07 GB. | verifier `mem.py`; lead: `c_inputs.json` `train_seq_len` high 2048, `train_micro_batch` high 16 | Fix the E-066 text. | Minor |
| D10 | "LoRA fits" for the high case: 78.3 GB against 80e9 B leaves 1.70 GB (2.1%); against the 85.2e9 B CUDA reports (secondary source) about 6.9 GB (8.1%). Both are smaller than the estimate's own model error (GPT-style activation constant, guessed 14 B per logit element), and CUDA context, allocator fragmentation and loss temporaries are excluded. The unit of "80 GB" is not stated. | verifier `mem.py`; lead: arithmetic 80 − 78.3 = 1.7 | "High-case estimate 78.3 GB (CALCULATED, decimal GB): 1.7–6.9 GB headroom, below the estimate's uncertainty and before CUDA context and fragmentation. Treat as not fitting as configured; a chunked loss (2 B per element) brings it to about 27.7 GB." | Major |
| D11 | "Full fine-tuning fits only with an 8-bit optimizer" (E-070 headline; `research_review.md:227`) is contradicted by AdamW low = 69.4 GB. AdamW medium is 79.95 GB, 0.05 GB under 80e9 B: does not fit in practice. With a chunked loss AdamW medium is about 71.6 GB. The memo's "needs 80 GB with AdamW" has no scenario or configuration attached. | verifier `mem.py`; lead: stored values 69.38 / 79.95 / 143.38 and 52.58 / 63.15 / 118.18 | Restate conditionally: "Full FT (CALCULATED; checkpointing, the stated sequence lengths and batches, Hugging Face-style logits): AdamW 69.4 GB fits at low, 80.0 GB at medium does not fit in practice, 143 GB at high does not; 8-bit Adam 52.6 / 63.2 / 118.2 GB." Delete "only" in E-070 and research_review; add the scenario to the memo line. Not planned in any case, because it changes every language. | Major |
| D12 | Memo statuses: the 0.88, ≤ 0.04 and 96% figures and the schedule hours are E-073 / E-074 (CALCULATED, not yet verified) but carry no status in the sentence; "likely recovered" (prefix caching) is a hypothesis; "≥ 10 s" is the medium value, not a bound (6.1 s low); the 99% language/script threshold and "day 5" appear in no config entry or ledger row. | verifier C7; lead: grep of `c_inputs.json` for 99 and day 5 finds neither | Add status in the sentence ("calculated, not independently verified"); "hypothesis: probably recovered; G1 measures it"; "about 10 s at the assumed medium reply (6–18 s across scenarios)"; add 99% and the spot-check deadline to the config as ASSUMED policy. | Major |
| D13 | Smaller gaps: repeat agreement 54 is pooled over both languages (per language it is 27 of 36), while every rule is called "per language"; the thresholds at the reduced final n = 303 (≥ 169 wins, ≤ 8 flags, pass 0.843) are not stated; the 30/h tier's day-1 selection of the better language raises a null candidate's screen go to 0.073 (launch still ≈ 0.0017); the sample sizes 142 / 257 / 539 quoted in comparison §2 use the superseded two-sided Wilson criterion (one-sided exact: 124 / 208 / 410); the wins/flags independence assumption is not stated; the training-token count includes both replies (conservative); the memo's kill wording reads as sending ≥ 50 wins to stage 2 and omits the pooled ≥ 7 flag kill; the fallback adapter gate is undefined when prompting was killed. | verifier C2, C3, C7, aside; lead: 169 / 8 / 0.843 and 124 / 208 / 410 reproduced | State each; reword the memo kill criterion as "Day 1: go at ≥ 50 wins with ≤ 4 flags; kill at ≤ 40 wins or ≥ 5 flags; 41–49 → 81 more; day 3: go at ≥ 94 of 162 with ≤ 6 pooled flags, else kill." | Minor |
| D14 | One page depends on the renderer: WeasyPrint gives 1 page at 11–12 pt on Letter and A4 (fill 70–97%) and spills at 12.5 pt on Letter, 13 pt on A4; LibreOffice's default HTML import gives 2 pages (it ignores the page settings, uses A4 and larger paragraph spacing; 58 pt over at 11 pt, about 160 pt at 12 pt). Corrections D2–D4 and D12 add words to the memo. | C-RENDER-001-r2 `render/report.json`; lead scratch run of LibreOffice at 11 pt | Submit a rendered `memo.pdf` (11 pt, 1-inch margins: 81% of a Letter page) alongside `memo.md`, and add a render test so a later edit cannot push it to two pages; if the corrections are applied, cut an equal number of words. | Major |

Confirmed without correction: every Wilson and exact-binomial threshold (50/81, 94/162, 180/324, 38/60,
45/100, 60/100; 5/81, 7/162, 6/100, ≤ 9/324); the final-pass and adapter-gate probabilities; the five
scenarios' stored values; block hours and weekly totals; the 25 → 7 full-model and 25 → 25 adapter
sequence counts; that a merged adapter changes every language. No state was found in which two rules give
opposite instructions on the same data.

## Proposed ledger status changes (not applied)

| row | current | proposed |
|---|---|---|
| E-065 | CALCULATED | CALCULATED; reword per D2 and D13 (power wording, one-sided sample sizes) |
| E-066 | CALCULATED | CALCULATED; fix sequence length and state bytes (D9); replace "fits" for the high case with the D10 wording |
| E-070 | CALCULATED | numbers CALCULATED; headline REJECTED as worded and restated conditionally (D11) |
| E-073 | CALCULATED | CALCULATED; correct D1, D5, D6, D7; not VERIFIED until those are fixed and pinned by tests |
| E-074 | CALCULATED | CALCULATED; correct D2, D3, D4 (tier test on power, 53/h, spot-check in week 2, fallback coverage) |
| E-075 | CALCULATED | CALCULATED; G5 redesigned (D8) |

Nothing becomes VERIFIED from this pass: the corrected statements have not yet been written, tested or
re-checked.

## Rendering evidence (check 6)

Command (from `starter_kit/`):
```
submission/.venv/bin/python submission/tools/run_logged.py --exp-id C-RENDER-001-r2 --out-root submission/partC/results \
  --input submission/partC/memo.md --input submission/partC/render_memo.py \
  -- submission/.venv/bin/python submission/partC/render_memo.py --memo submission/partC/memo.md \
     --out submission/partC/results/C-RENDER-001-r2/render
```
Requires WeasyPrint, poppler (`pdfinfo`, `pdftotext`) and optionally LibreOffice, all Homebrew system tools
outside `requirements.txt`. Output (`render/report.json`; memo 39 lines, 2,998 bytes):

| renderer | page, font, margins | pages | share of the page body used |
|---|---|---|---|
| WeasyPrint | Letter, 11 pt, 1 in | 1 | 81% |
| WeasyPrint | Letter, 12 pt, 1 in | 1 | 97% |
| WeasyPrint | A4, 11 pt, 2 cm | 1 | 70% |
| WeasyPrint | A4, 12 pt, 2.5 cm | 1 | 92% |
| LibreOffice (ignores page CSS: A4, 1 in, own spacing) | from the Letter 12 pt HTML | 2 | page 2 text ends 232 pt from the top |

Scratch probes (not logged): WeasyPrint spills to 2 pages at 12.5 pt on Letter and 13 pt on A4;
LibreOffice gives 2 pages at 11 pt as well (page 2 text ends at 130 pt). Font size in LibreOffice was
confirmed by word-box height (12.18 pt boxes at 11 pt in both renderers), so the overflow comes from its
block spacing and page defaults. I viewed the Letter 12 pt page as an image: one page, all six sections, no
clipping.

## Final verdict

**Ready after minor corrections**, with that label read narrowly. No finding changes the recommendation
(prompt first, a LoRA adapter only if earned and served unmerged to certified languages, no rewriter) or
any screen, success or kill threshold. The corrections change one rate (52 → 53 per hour), one deadline
(spot-check in week 2), one gate's test design (G5), the full-fine-tuning and LoRA-high wording, one
mislabelled comparison, and status labels in the memo. They need a new calculation run, tests for the new
statements, and a memo trim with a rendered PDF.

---

## Appendix A: VER-011 verifier report (verbatim)

# Research Verifier report: Part C claims C1–C7 (blind pass)

I re-derived every number myself with Python scripts kept in `[SCRATCH]/scratchpad/`, using exact integer binomials, full enumeration of the two-stage screen, my own scheduler, and my own parameter and memory model. I did not import or run `calculations.py` or `check_independent.py`. I read `calculations.py` in three places, each only after my own number disagreed with or needed explaining against the stored output: `old_rules_oc`, the memory block, and `tok_pair`. I did not open NOTEBOOK.md, verification_report.md, quality_review.md or C-CALC-004.

Overall: almost every stored number reproduces exactly. The problems are in what the numbers are claimed to mean. Four are serious:
- The revision-1 comparison (0.405) does not match the rule the prose describes.
- n ≥ 234 does not guarantee 80% power, and this makes the "52/h" tier threshold wrong.
- "Full fine-tuning fits only with 8-bit Adam" is contradicted by the authors' own 69.4 GB.
- The "spot-check by day 5" deadline cannot be met within the 10 h weekly cap at 60/h.

## Summary table

| claim | verdict | my evidence | proposed correction | severity |
|---|---|---|---|---|
| C1 (a) Wilson thresholds 50/81, 94/162, 180/324, 38/60, 45/100 (>0.35), 60/100 | CONFIRMED | c1.py: smallest k = 50, 94, 180, 38, 45, 60; lower bound at k vs k−1, e.g. 0.50841 vs 0.49605 at n=81 | none | — |
| C1 (b) meaning kills 5/81, 7/162, 6/100 | CONFIRMED | P(X≥5\|81,.02)=0.0234 (P(X≥4)=0.0796); P(X≥7\|162)=0.0453; P(X≥6\|100)=0.0155 (P(X≥5)=0.0508) | none | — |
| C1 (c) ≤9 of 324; n=234 minimum for power 0.8 | CONFIRMED WITH CORRECTIONS | c=9 (P=0.0357; c=10 gives 0.0659). 234 is the *smallest* n with power ≥ 0.8 (0.809), but power is saw-toothed: **28 values of n in [234,324] fall below 0.8** (238–259 and 280–285; worst n=259, 0.737). Power ≥ 0.8 holds for every n only from **286** upward | Replace "n must be at least 234" with "234 is the smallest n reaching 0.8; because whole-count thresholds jump, n in 238–259 and 280–285 fall below 0.8; every n ≥ 286 reaches it". Tier logic must test power, not n ≥ 234 | Major |
| C1 (d) two-stage screen OC | CONFIRMED (wins only) | Full enumeration: P(go)=0.0389/0.2801/0.7460/0.9750/0.9995; P(stage 2)=0.4776/0.5439/0.2272 at p=.50/.60/.65; Monte Carlo 0.0393/0.9752. These figures **exclude** the meaning kills. With the flag kills at q=0.02: 0.0375/0.2689/0.7182/**0.9456**/0.9748 | decision.md's screen row puts "kill at ≥ 5 flags" next to "0.975 at p=0.65; 0.039 at p=0.50". Either label those as wins-only or quote 0.946 / 0.037 | Minor |
| C1 (e) final pass probabilities | CONFIRMED | 0.8811 (.65/.02); 0.8406 (.60/.02); naturalness 0.0258/0.4430/0.9539; meaning 0.9982/0.8813/0.4920/0.0357 | none | — |
| C1 (e) revision-1 rules "n=216, wins ≥123, flags ≤4 gave 0.405" | **REFUTED as stated** | old.py: 216/≥123/≤4 gives **0.563**. The stored 0.40522 comes from `old_rules_oc`, which codes **200 items, ≥120 wins, ≤3 flags** (I get 0.40522). Under the described rule a good candidate passes 56% and fails 44%, so "failed more often than it passed" / "failed 59% of the time" is false for that rule | Lead must establish from the revision-1 text which rule was actually stated. If it was 216/≤4: replace 0.405 with 0.563 and drop "failed more often than it passed". If it was 200/120/≤3: fix the prose (approach_comparison §2, decision.md line 43, ledger E-073) to say so. Code and prose must agree | **Critical** (quoted number does not match its described input) |
| C1 (f) adapter gate and spot-check | CONFIRMED | non-inferior 0.0246/0.1789/0.8644/0.9824; superior 0.0284/0.5433/0.8750; kill 0.0155/0.3840/0.9424; spot 0.0259/0.6616/0.8959 | none | — |
| C2 five scenarios | CONFIRMED WITH CORRECTIONS | All reproduce (c2.py): 0.0375/0.9625/0.00085; 0.9173/0.0793/4.97e-7/3.94e-8; 0.8510/0.0242/0.0498/0.0280; 0.9748 and 0.095/0.314/0.452; 0.9748/0.9625/0.8583 (= Hindi launches AND Kannada does not); 6.63e-8. **But "previous rule fired in at least one language 0.133" is wrong: 0.133 is the probability for one given language; "at least one" is 0.249.** Scenario 4's "fails the cost condition" is asserted, not computed (see details) | see corrections list | Major (0.133), Major (scenario 4), Major (rule contradictions) |
| C3 schedule | CONFIRMED WITH CORRECTIONS | Block hours, 27.93 h, weekly 9.0/10.0/8.9, 19.95 h, 26.96 h with n=303, 25.0 h, and minimum rates 52/37/26 under "n ≥ 234" all reproduce (c3.py). **But:** (i) at 52/h the full plan's final n is **284, power 0.788 < 0.8**, so the power-respecting minimum is **53/h**. At 38–39/h the no-adapter tier gives n=243/252 (power 0.784/0.758). (ii) The memo's "spot-check by day 5" fits the 10 h cap only at **≥ 71/h** (week 1 would be 11.2 h at 60/h); the schedule actually puts it in week 2. (iii) The 45/h and 30/h rows do not include the fallback, so they do not show the "stage 2 and fallback" path. (iv) "Below 26/h nothing fits" holds only if both languages are screened on day 1; screening one language fits down to **20/h** at power ≥ 0.8 | see corrections | Major |
| C4 deployment | CONFIRMED WITH CORRECTIONS | 4,587,520 / 27,412,792 / 117,843,168 params → 9.2 / 54.8 / 235.7 MB. Pool 12.08e9 B → 25.72 sequences; minus 8.4 GB → 7.83 → **7**; minus adapter → 25.60 / 25.21 → **25**. The slack before dropping to 24 sequences is only **0.336 GB**. G5 is **not valid as a sole test**: vLLM states it "does not guarantee the reproducibility of the results by default". Routing by the app setting does not keep Marathi text unchanged when the setting is Hindi | Reword G5 (see corrections). Note the MLP-width dependence: 52.1–58.9 MB at rank 16 | Major (G5), Minor (rest) |
| C5 LoRA high memory | number CONFIRMED WITH CORRECTIONS; the word "fits" REFUTED | 78.30 GB reproduces only with **seq 2048 × batch 16** (config) and **18 B/param adapter states**. Ledger E-066 says "1024-token sequences" (that would give 44.2 GB) and "16 B/param" (that would give 78.07 GB). Headroom: **1.70 GB (2.1%)** against 80e9 B; ~**6.9 GB (8.1%)** against the 85.198e9 B CUDA reports for an A100-SXM4-80GB (secondary source). Excluded: CUDA context, allocator fragmentation, cross-entropy and optimizer temporaries, cuBLAS workspace. The estimate's own model error (GPT-style 34·sbh, a 14 B/element guess) is larger than 1.7 GB | Use the wording proposed in the corrections list. Fix E-066's "1024-token" and "16 B/param" | Major |
| C6 full fine-tuning | numbers CONFIRMED; headline REFUTED | 69.38 / 79.95 / 143.38 and 52.58 / 63.15 / 118.18 GB reproduce (mem.py). **"Fits only with an 8-bit optimizer" is contradicted by the authors' own AdamW low value, 69.4 GB < 80 GB.** With a chunked loss (2 B/element, which the authors already recommend for LoRA high), AdamW medium is **71.6 GB**. 80.0 GB with AdamW is 0.05 GB under 80e9 B: "does not fit in practice", not "borderline" | Restate conditionally (see list). Flag: ledger E-070 headline; research_review.md lines 41 and 227; memo line 21 | Major |
| C7 memo statuses | CONFIRMED WITH CORRECTIONS | Every memo number traces to calculations.json or c_inputs.json, except the **99% language/script threshold** and the **"day 5" deadline**, which appear in no config entry, stored output or ledger row. Status problems: E-073/E-074/E-075 are "not yet verified" but the memo states their numbers without a status. "Likely recovered" is a hypothesis. "≥ 10 s" is the medium value, not a bound (low is 6.1 s). "Needs 80 GB with AdamW" has no scenario attached | see list | Major |

## Details per claim

All commands are run as `submission/.venv/bin/python [SCRATCH]/scratchpad/<script>`.

### C1: decision thresholds

**c1.py** (Wilson with z = NormalDist().inv_cdf(0.975) = 1.9599639845; exact binomials using Fraction and math.comb):
```
Wilson n=81 thr=0.5: smallest k=50, lo(k)=0.50841, lo(k-1)=0.49605
Wilson n=162 thr=0.5: smallest k=94, lo(k)=0.50325, lo(k-1)=0.49708
Wilson n=324 thr=0.5: smallest k=180, lo(k)=0.50111, lo(k-1)=0.49803
Wilson n=60 thr=0.5: smallest k=38, lo(k)=0.50683, lo(k-1)=0.49018
Wilson n=100 thr=0.35: smallest k=45, lo(k)=0.35615, lo(k-1)=0.34672
Wilson n=100 thr=0.5: smallest k=60, lo(k)=0.50200, lo(k-1)=0.49201
meaning kill n=81: k=5 P(X>=k)=0.0234 P(X>=k-1)=0.0796
meaning kill n=162: k=7 P(X>=k)=0.0453 P(X>=k-1)=0.1079
meaning kill n=100: k=6 P(X>=k)=0.0155 P(X>=k-1)=0.0508
final c 9 0.03572555380425585 0.06590297939932911
first n with pass>=.8: (234, 6, 0.8091388317679813)  and all n>=that pass?  False
(233, 5, 0.676) (234, 6, 0.809) ... (238, 6, 0.798) ... (245, 6, 0.778)
```
**c1b.py / pw.py** (the saw-tooth):
```
n in [234,324] with power<0.8: [238..259, 280..285]
power>=0.8 for every n from 286 to 799; power(324)= 0.8812667549163561
min power n in [234,324]: (259, 6, 0.7367)
(237,6,0.801) (238,6,0.798) (259,6,0.737) (260,7,0.847) (279,7,0.801) (280,7,0.799) (284,7,0.788) (285,7,0.786) (286,8,0.877) (303,8,0.843)
```
**c1c.py** (two-stage screen by full enumeration over (k1, k2), plus a Monte Carlo check):
```
p=0.5: P(go)=0.0389 P(stage2)=0.4776
p=0.55: P(go)=0.2801 P(stage2)=0.6831
p=0.6: P(go)=0.7460 P(stage2)=0.5439
p=0.65: P(go)=0.9750 P(stage2)=0.2272
p=0.7: P(go)=0.9995 P(stage2)=0.0428
MC 0.5 0.039275 ; MC 0.65 0.9752
nat pass 0.5 0.0258 / 0.55 0.443 / 0.6 0.9539 / 0.65 0.9998
mean pass 0.01 0.99819 / 0.02 0.88127 / 0.03 0.49201 / 0.05 0.035726 / 0.1 4.97e-07
joint .65/.02 0.88111  .60/.02 0.84061
rev1 smallest Wilson k at 216: 123
rev1 joint 0.5626 (wins 0.9941 x flags<=4 0.5660)
NI pass .35 0.0246 / .40 0.1789 / .50 0.8644 / .55 0.9824
sup pass .5 0.0284 / .6 0.5433 / .65 0.875
adapter kill .02 0.0155 / .05 0.384 / .10 0.9424
spot .5 0.0259 / .65 0.6616 / .7 0.8959
```
**old.py** (revision-1 variants):
```
200/120/<=3: 0.4052213785512087   <- equals the stored old_rules_final_pass_at_target
216/123/<=4: 0.5626418667117472   <- the rule the prose describes
216/123/<=3: 0.3690117040040918
```
`calculations.py` lines 456–462 (read after my result disagreed) define revision 1 as `binom_sf(120, 200, p) * binom_cdf(3, 200, q)`, with the docstring "final >= 120/200 wins and <= 3 flags". The prose (approach_comparison.md line 67 "n = 216, ≤ 4 flags"; decision.md line 43 "216-item evaluation with a ≤ 4-flag cap ... failed 59% of the time") describes a different rule. The superseded C-CALC-001/002 outputs show final_per_lang = 216 in the medium scenario. I cannot see which flag cap revision 1 stated, because that is in the notebook, which is closed to me.

**scr.py** (screen go with meaning kills at q=0.02): 0.0375 / 0.2689 / 0.7182 / 0.9456 / 0.9748.

Attacks tried:
- Wilson monotonicity in k (asserted; holds).
- Off-by-one at every threshold (k−1 shown).
- Exact versus normal binomial (exact integer arithmetic used).
- Whether "n ≥ 234 ⇒ power ≥ 0.8" (fails).
- Whether 0.405 matches the described rule (fails).
- Whether screen-go figures include the meaning kill (they do not).

The wins/flags independence assumption is untested. If meaning-changed replies also read as more natural, wins and flags are positively correlated, and the joint pass probability is not the product. This has to be stated as an assumption.

**Aside (E-065, quoted in approach_comparison §2).** misc2.py and misc3.py show that 142/257/539 reproduce exactly only as "smallest n such that, for every larger n, the **two-sided Wilson 95%** upper bound with ceil(observed × n) flags is < 5%". That is the superseded criterion. Under the final rule's one-sided exact test (α = 0.05, same ceil and monotone convention) the values are **124/208/410**. The paragraph sits right next to the new rule, so it uses an inconsistent criterion.

### C2: five scenarios and contradictions

**c2.py**:
```
S1 go 0.037476 killed 0.962524 launch 0.000853
old day3 kill one-lang 0.133206 both 0.017744 at least one 0.248668
S2 meaning kill st1 0.917295 go 0.079256 final meaning 4.97e-07 launch 3.94e-08
S3 gate 0.850990 p.35 0.024222 q.10 0.049768 nocost 0.028004
S4 go(q=.02) 0.974758 ; pool tokens 105329.24
  1000+100: 105->95 loss 0.0952 ; 1500+577: 70->50 (0.286) ; 1500+672/674: 70->48 (0.314) ; 2500+1658: 42->25 (0.405) ; 2500+1974/1981: 42->23 (0.452)
S5 Hindi go 0.974758 Kannada killed 0.962524 Hindi launch 0.859022 (x (1-0.000853) = 0.858289)
old both-lang kill (H p=.7,K p=.5) 6.63e-08
```
My screen model: stage-1 kill at F1 ≥ 5, which overrides a win go; stage 2 only if 41 ≤ W1 ≤ 49 and F1 ≤ 4; pooled go if W ≥ 94 and F1+F2 ≤ 6. Under that model all stored scenario values match to every printed digit. 0.858 is "Hindi launches and Kannada does not"; "Hindi launches" alone is 0.859.

Contradictions and gaps found:
1. **"In at least one language 0.133" is wrong.** The correct value is 0.249. 0.133 is P(≤ 35 of 81 | p = 0.5) for one language (the stored key `day3_kill_one_language`).
2. **Scenario 4 is not demonstrated.**
   - The cost rule is defined "with prefix caching on". The quoted losses are without caching, and the with-caching loss is UNKNOWN until G1.
   - In the low case the no-cache loss (0.095) is already under the 10% budget, so that candidate is not "too expensive" at all.
   - The stored outcome string ("fails the cost gate as measured with prefix caching on") is an assertion, not a computation.
   - Correct statement: the rules route it correctly *if* G1 measures ≥ 10%; whether it does is unknown.
3. **Spot-check "by day 5" (memo line 33, decision.md line 95) contradicts the schedule and the cap.** At 60/h, week 1 already holds 3 + 3.0 + 3.0 = 9.0 h; adding the 2.22 h spot-check gives 11.2 h > 10. The authors' own schedule places it in week 2.
4. **The memo states the day-3 kill unconditionally.** At 30–45/h, stage 2 ends on day 8 (approach_comparison §3). The memo's dated kill criterion should name the rate condition.
5. **Memo kill wording.** "kill on day 1 at ≤ 40 ... or ≥ 5 flags; otherwise judge 81 more" read literally sends ≥ 50 wins to stage 2 too. The day-1 section says "Go at ≥ 50". The memo also omits the pooled kill at ≥ 7 of 162 flags and does not say the meaning kill overrides a win go.
6. **Undefined gate in the fallback path.** If prompting is killed and the teacher route is taken, "adapter vs best prompt, ≥ 45 if it saves cost" compares against a killed prompt, and "cost benefit" is undefined there. Final-metric protection still applies, so this is a gap, not a safety hole.
7. **Repeat agreement is pooled, not per language.** The stored `repeat_agreement_needed` = 54 = ceil(0.75 × 36 × 2), i.e. pooled over 72 repeats across two languages. The memo and decision call every rule "per language". Per language it would be 27 of 36.
8. **Thresholds at reduced final n are not stated.** At 45/h, final n = 303 needs ≥ 169 wins and ≤ 8 flags (my values; pass probability 0.843 at .65/.02). No deliverable states the 303 thresholds; all quote 180/9.
9. **Selection effect at 30/h.** At 30/h the better language on day 1 is kept, and stage-1 data are reused in the pooled test. Under the null, screen go for the selected language is **0.073** versus 0.039 for one language (misc2.py). The fresh final evaluation still protects launch: 0.073 × 0.026 × 0.881 ≈ 0.0017. State this.

No state was found where two rules give *opposite* instructions on the same data. The problems are wording, deadline and coverage gaps.

### C3: schedule

**c3.py** (my own week-by-week placement; judgments = items / 0.9):
```
judgments: S1 180.00 S2 180.00 spot 133.33 adapter 222.22 final324x2 720.00
full plan total h: 90/h 19.951 ; 60/h 27.926 ; 45/h 35.901 ; 30/h 51.852
rate | full n (power) | full n if spot by day5 | no-adapter n (power) | one-lang (both screened) | one-lang (one screened)
19  -  -  -  -  243(0.784)
20  -  -  -  -  261(0.845)
26  -  -  141(0.463)  324(0.881)  324(0.881)
37  -  -  235(0.806) ...
38  -  -  243(0.784)
39  -  -  252(0.758)
45  -  -  303(0.843)
52  284(0.788)  -  324 ...
53  293(0.863)  -
57  324(0.881)  -
71  324  324(0.881)   <- first rate at which spot-check fits in week 1
```
The authors' stored blocks (calculations.json `decision_rules.schedule`) match mine: 60/h puts the spot-check in week 2; 45/h gives n = 303; 30/h is one language. Their tier test rejects only on "final n < 234".

Attacks tried and results:
- **Is the "worst case" the worst?** For the full tier, yes: every block is included, and no path needs two final evaluations.
- **The descoped tiers drop the fallback silently.** At 45/h and 30/h, a prompting kill means no candidate (the teacher route needs the adapter round). Their totals are therefore for "stage 2, prompting survives", not "stage 2 and fallback". State that below 52/h (53/h) a prompting kill means no launch.
- **A different reasonable placement changes the minimums.** Requiring the spot-check by day 5 raises the full-plan minimum to **71/h**. Screening one language on day 1 when the rate is low lowers the floor from 26/h to **20/h** (n = 261, power 0.845). The 26/h floor holds only if both languages are screened.
- **The power target breaks two stated rates.** 52/h gives n = 284 (power 0.788); 38–39/h give 243/252.
- **Day loading (realism, not arithmetic).** Calibration 3 h + stage 1 3 h = 6 h, if both are on day 1. With stage 2 by day 3, 9 of the week's 10 h fall in three days. Not a cap violation, but an examiner will ask.
- **Fallback timing.** In the worst case the week-2 spot-check, teacher generation, filtering, training and the 3.7 h adapter gate must all happen by day 10. This is feasible in GPU hours only for a teacher the size of FLM-4B. The 3,107 tok/s generation rate is computed for 8.4 GB of weights, not for a "larger open model".

### C4: deployment

**c456.py**:
```
tied=0: attn/layer=25,165,824 MLP total=2,708,924,928 -> SwiGLU f=10497.8, 2-matrix f=15746.6
tied=1: ... SwiGLU f=12021.6
r8 attn: 4,587,520 params, 9.2 MB ; r16 all untied: 27,412,792, 54.8 MB ; r16 all tied: 29,460,792, 58.9 MB
r64 all tied: 117,843,168, 235.7 MB ; r64 all untied: 109,651,168, 219.3 MB ; r16 all 2-matrix MLP: 26,036,536, 52.1 MB
pool 12080000000.0 seqs 25.715
2nd full model 7.834 -> 7 (blocks16: 7) ; r16 adapter 25.598 -> 25 ; r64 adapter 25.213 -> 25
slack before dropping to 24 seqs: 0.336 GB
```
Findings:
- The inferred MLP width is non-integer (10,497.8), which shows it is a back-solve.
- The high case switches to tied embeddings, so its 235.7 MB mixes a rank change with an architecture change. The untied value is 219.3 MB.
- Adapter size depends on the MLP assumption: 52.1–58.9 MB at rank 16.
- "Keeps 25" holds only if the adapter plus any multi-LoRA runtime buffers stay under 336 MB. At rank 64 the margin is about 100 MB.
- "A merged adapter changes all languages": correct, since merged weights apply to every input.

**G5 attack.** vLLM docs (https://docs.vllm.ai/en/latest/usage/reproducibility.html): "vLLM does not guarantee the reproducibility of the results by default, for the sake of performance." Batch invariance (https://docs.vllm.ai/en/latest/features/batch_invariance.html) is enabled by `VLLM_BATCH_INVARIANT=1`, "is currently in beta", and "may impact performance". It lists compute capability ≥ 8.0 (the L4 qualifies) and describes batch-invariant LoRA kernels.

Consequences:
- Byte-identity under greedy decoding can **fail with perfect routing**, because batch composition changes reduction order. That is a false alarm.
- A pass on an offline test set does **not** show production identity in mixed LoRA/base batches. So G5 is neither valid as stated nor sufficient.
- Routing by the app's language setting guarantees "unchanged" per *setting*, not per *language*. A Marathi message under a Hindi setting gets the adapter.

### C5: LoRA high memory

**mem.py**:
```
high: tokens/microbatch=32768 act=9.060 logits=58.720
LoRA high total 78.07 GB with 16 B/param adapter states (authors' 78.30 uses 18 B/param: 2.121 GB states)
  if seq were 1024 (batch 16): 44.18 GB
  with chunked loss 2 B/elem: 27.73 GB
80e9 B: LoRA-high headroom 1.70 GB (2.1%)
80 GiB = 85.90e9 B: headroom 7.60 GB (8.8%)
```
- CUDA-visible memory: deviceQuery output for "NVIDIA A100-SXM4-80GB" reads "Total amount of global memory: 81251 MBytes (85198045184 bytes)" (https://gist.github.com/gengwg/3520df2ebf8872e5ee4818367e3a4122; a secondary source, not NVIDIA). That gives 85.198 − 78.30 = **6.90 GB (8.1%)**.
- NVIDIA's datasheet says only "80GB HBM2e" (S1). The authors' arithmetic is in decimal GB, and nowhere states which unit "80 GB" means.
- S1's own HF quote, "Training a 4B parameter model in mixed precision on a batch size of 16 requires roughly 85GB", is a warning in the same direction.
- Left out of 78.3 GB: CUDA context and cuBLAS workspace, allocator fragmentation (large when 58.7 GB of logits buffers are allocated and freed each step), cross-entropy peak temporaries beyond 14 B/element, AdamW step temporaries, and framework overhead. The 34·sbh constant is GPT-style, not SwiGLU or GQA.
- Verdict on "fits": not defensible. Proposed wording is in the corrections list.

### C6: full fine-tuning

mem.py: low 69.38 / 52.58; medium 79.95 / 63.15; high 143.38 / 118.18 (AdamW / 8-bit). With logits at 2 B/element, medium AdamW is 71.56 GB.

Sentences stated unconditionally:
- Ledger **E-070** headline: "fits 80 GB only with an 8-bit optimizer". Its own row gives AdamW low = 69.4.
- research_review.md **line 227**: "full FT fits 80 GB only with 8-bit Adam (low, medium)".
- research_review.md **line 41**: "so it fits at low and medium" is correct for 8-bit, but omits that AdamW low also fits.
- memo **line 21**: "Full fine-tuning needs 80 GB with AdamW (63 GB with 8-bit Adam)", with no scenario, sequence, batch, checkpointing or logits condition.
- decision.md lines 72–73 and approach_comparison.md lines 129–132 say "8-bit Adam in the low and medium cases" without claiming "only", so they are acceptable. They also omit AdamW low.

### C7: memo statuses

- A script matched each memo number to a stored or config value within ±3%; this is loose, so I then checked each by hand.
- **99%** language/script threshold and **day 5**: no source in c_inputs.json, calculations.json or the ledger.
- **Pass probabilities** in the success-metric and kill sections (0.88, ≤ 0.04, 96%) are E-073, "not yet verified", and are given without status. The "Back-of-envelope (calculated...)" header covers only that section.
- **"Likely recovered"** (APC) is a HYPOTHESIS; E-068 says "probably" and "not measured".
- **"Delays first text by ≥ 10 s"**: the floor scales with the ASSUMED reply length. It is 6.1 s in the low scenario and 10.2 s in medium, so "≥ 10 s" is not a bound.
- **"55 MB adapter keeps all 25"** (E-075, not yet verified): the multi-LoRA overhead is unknown and the slack is 336 MB.
- **"Two routes agree"**: I could not check C-CALC-004 by design. My own route agrees with every stored value I tested except the revision-1 comparison, which is a definitional mismatch rather than an arithmetic one.
- Part A/B rows E-042, E-046 and E-047 are VERIFIED, and my recomputations of the parity-scaled tokens and the pool match: 577.3 / 672.3 / 674.5 tokens; 105,329 tokens.
- **Training tokens (aside)**: `tok_pair = 2 × reply + prompt` (calculations.py line 561) counts both the formal and the casual reply per SFT example. A prompt → casual-reply example would be about 515 tokens, not 881. This is conservative (it overstates hours) and does not change any conclusion, but it should be stated.

## Proposed corrections for the lead

1. **Revision-1 comparison (Critical).** Reconcile code and prose. If revision 1 was 216 items, ≥ 123 wins, ≤ 4 flags, then 0.405 becomes **0.563**, and "failed more often than it passed" / "failed 59%" must go. Otherwise fix the described rule to 200 / ≥ 120 / ≤ 3. Places: approach_comparison.md line 67, decision.md line 43, ledger E-073. The old-rule final_pass of 0.0012 in scenario 1 uses the same coded rule.
2. **Power wording.** "234 is the smallest n with power ≥ 0.8. Because flag thresholds are whole counts, n = 238–259 and 280–285 give < 0.8; every n ≥ 286 gives ≥ 0.8." Make the tier test check power ≥ 0.8, not n ≥ 234. This moves the full-plan minimum from 52/h to **53/h** and flags 38–39/h in the no-adapter tier. Update memo line 18, decision.md lines 62 and 83, approach_comparison §3, and ledger E-065/E-074.
3. **Spot-check deadline.** Change "by day 5" to "in week 2, before the day-10 adapter gate" (memo line 33, decision.md line 95), or state that day 5 needs ≥ 71/h in the worst case.
4. **Rate-conditional day-3 kill.** In the memo: "day 3 (day 8 if the day-1 rate is below 52/h)".
5. **Memo kill wording.** "Day 1: go at ≥ 50 wins with ≤ 4 flags; kill at ≤ 40 wins or ≥ 5 flags; 41–49 → judge 81 more; day 3: go at ≥ 94 of 162 with ≤ 6 pooled flags, else kill."
6. **"At least one language".** Use 0.249; 0.133 is per language.
7. **Scenario 4.** "Passes the quality screen (0.975); whether it fails the cost budget depends on the with-APC loss, UNKNOWN until G1. Without caching the loss is 0.095 / 0.314 / 0.452, and the low case is already within budget."
8. **Screen-go table labels.** Mark 0.039 / 0.975 as wins-only, or quote 0.037 / 0.946 with the meaning kill at q = 0.02.
9. **Repeat agreement.** State 27 of 36 per language, or say explicitly that it is pooled (54 of 72).
10. **Reduced-n thresholds.** State them for 303: ≥ 169 wins, ≤ 8 flags, pass 0.843.
11. **Descoped tiers.** State that below 53/h a prompting kill means no launch (no fallback). Qualify "below 26/h nothing fits" with "if both languages are screened on day 1; screening one language fits down to 20/h".
12. **E-066 ledger text.** The high case is 2048-token sequences × 16 and uses 18 B/param adapter states, not 1024 and 16.
13. **C5 wording.** "High-case LoRA estimate 78.3 GB (CALCULATED, decimal GB) against 80e9–85.2e9 bytes usable: 1.7–6.9 GB of headroom, which is smaller than the estimate's uncertainty, before CUDA context and fragmentation. Treat as not fitting as configured. A chunked loss (2 B/element) brings it to about 27.7 GB."
14. **C6 wording.** "Full fine-tuning (CALCULATED, with checkpointing, the stated sequence lengths and batches, and Hugging Face-style logits): AdamW 69.4 GB fits at low, 80.0 GB at medium does not fit in practice, 143 GB at high does not fit; 8-bit Adam 52.6 / 63.2 / 118.2 GB; with a chunked loss AdamW medium is about 71.6 GB." Delete "only with an 8-bit optimizer" from E-070 and research_review.md line 227. Give memo line 21 its scenario and conditions.
15. **G5.** Split into (a) a routing test asserting that requests whose language setting is not hi/kn carry no LoRA ID, checked in request logs; and (b) an output test run with `VLLM_BATCH_INVARIANT=1` (beta), or against a base-vs-base mismatch floor measured under the same batching. Add the gap: a setting-based route does not protect Marathi text under a Hindi setting.
16. **C4 adapter size.** State 52–59 MB at rank 16 depending on the inferred MLP shape, and the 336 MB slack behind "keeps 25".
17. **Memo statuses.** Put a status in the sentence for E-073/E-074/E-075 numbers ("calculated, not yet independently verified"). "Likely recovered" becomes "hypothesis: probably recovered; G1 measures it". "≥ 10 s" becomes "about 10 s at the assumed medium reply length (6–18 s across scenarios at the 28 ms floor)". Add the 99% threshold and the day-5 deadline (or its replacement) to c_inputs.json as ASSUMED policy.
18. **E-065 sample sizes.** Label 142/257/539 as the two-sided Wilson criterion, or replace them with the one-sided exact values 124/208/410 so they match the final rule.

## Questions an examiner is most likely to ask

1. **"Re-derive 0.405 for the old rules."** You cannot do it from the rule the prose describes: 216 / ≥ 123 / ≤ 4 gives 0.563. 0.405 comes from 200 / ≥ 120 / ≤ 3. Fix this before the defense; it is the one place where a quoted number does not match its stated input.
2. **"Is 234 enough?"** It is the smallest n reaching 0.8 power at q = 2% under the one-sided exact cap, but power is saw-toothed: 0.737 at n = 259. Only n ≥ 286 is always enough, and 324 gives 0.881.
3. **"Why 52/h?"** Week 1 must hold 3 h calibration plus 360 screen judgments: 3 + 360/r ≤ 10 → r ≥ 51.4. But at 52/h the final shrinks to 284 items (power 0.788), so the honest minimum is 53/h.
4. **"How can the spot-check be done by day 5 at 60/h?"** It cannot within 10 h/week in the worst case: week 1 would be 11.2 h. It is in week 2.
5. **"Does LoRA high fit?"** The estimate is 78.3 GB, with 1.7 GB of headroom against 80e9 B and about 6.9 GB against the 85.2e9 B CUDA reports. Both are smaller than the model's uncertainty, and fragmentation and the CUDA context are excluded. Use a chunked loss (about 27.7 GB).
6. **"Full fine-tuning fits only with 8-bit Adam?"** No: AdamW at low is 69.4 GB, and with a chunked loss AdamW medium is about 71.6 GB. The real reason not to full fine-tune is that it changes every language, not memory.
7. **"What does G5 prove?"** As written, little. vLLM is not batch-invariant by default, so byte-identity can fail without any routing bug and pass offline while failing in production. Test routing directly, and test outputs in batch-invariant mode or against a measured noise floor.
8. **"What if a user writes Marathi with the app set to Hindi?"** They get the Hindi adapter. Setting-based routing protects settings, not languages.
9. **"Are wins and flags independent?"** That is assumed and not tested. If meaning-changing replies also read as more natural, the joint pass probability is not the product of the two.
10. **"What happens below 26/h?"** Under the authors' placement, nothing fits. Screening one language from day 1 fits down to 20/h at power ≥ 0.8, so "nothing fits" depends on a placement choice.
11. **"Where does 99% language and script come from?"** It is an unrecorded ASSUMED policy; add it to the config.
12. **"Is scenario 4 actually handled?"** Only conditionally. The budget is defined with APC on, and that loss is unmeasured. The low case is within budget even without caching.

## Claims ranked by defense risk (most fragile first)

1. **C1(e) revision-1 comparison (0.405)**: the quoted number does not match the described rule.
2. **C6 "fits only with 8-bit Adam"**: contradicted by the authors' own 69.4 GB.
3. **C3 minimum rates and the day-5 deadline**: 52/h violates the authors' own power target; day 5 breaks the weekly cap.
4. **C1(c) "n ≥ 234"**: saw-tooth power.
5. **C5 "fits"**: 2.1% headroom; the unit convention is unstated; the ledger text has the wrong sequence length.
6. **C4 G5**: invalid as a sole test (vLLM non-determinism; setting-based routing).
7. **C2 scenario 4 and "at least one language 0.133"**.
8. **C7 memo statuses**: unlabelled E-073/074/075 numbers, "likely", "≥ 10 s", untraced 99% and day 5.
9. **C2 remaining scenario numbers**: reproduce exactly.
10. **C1(a)(b)(d)(f), C4 arithmetic (25 → 7, adapter MB)**: reproduce exactly; low risk.

Proposed ledger status:
- E-073 stays CALCULATED, not VERIFIED-eligible until correction 1 (revision-1 rule) and the power-wording fix are made.
- E-074 stays CALCULATED; correct 52 → 53/h, the day-5 deadline and the tier labels.
- E-075 stays CALCULATED; G5 needs rewording.
- E-066: number CONFIRMED-WITH-CORRECTION (2048-token sequences, 18 B/param), wording "fits" REJECTED.
- E-070: numbers CONFIRMED, headline REJECTED as worded (replace with the conditional statement in correction 14).

Scripts (all in `[SCRATCH]/scratchpad/`): `c1.py`, `c1b.py`, `c1c.py`, `old.py`, `c2.py`, `scr.py`, `c3.py`, `pw.py`, `c456.py`, `mem.py`, `misc2.py`, `misc3.py`.

Sources:
- [vLLM: Reproducibility](https://docs.vllm.ai/en/latest/usage/reproducibility.html)
- [vLLM: Batch invariance](https://docs.vllm.ai/en/latest/features/batch_invariance.html)
- [deviceQuery output, A100-SXM4-80GB (secondary source, gist)](https://gist.github.com/gengwg/3520df2ebf8872e5ee4818367e3a4122)
- [NVIDIA A100 80GB datasheet](https://www.nvidia.com/content/dam/en-zz/Solutions/Data-Center/a100/pdf/a100-80gb-datasheet-update-a4-nvidia-1485612-r12-web.pdf) (via S1: "80GB HBM2e")

Note added by the lead: the scratch paths above are the verifier's working copies; the same scripts are
kept in `submission/reports/verification/VER-011_scripts/` (paths in the report left as written).
