# VER-008: blind verification of Part B (B1, B2, B3)

- Date: 2026-12-14
- Verifier: research-verifier subagent, blind brief (claim statements and artifact paths only; the ledger,
  NOTEBOOK, PLAN and AI_USAGE were withheld and it reports not reading them).
- Claims checked: B1-1 to B1-3 (ledger E-046 to E-048), B3-1 to B3-3 (E-049 to E-051), B2-1 to B2-5 (new
  rows E-053 to E-058).
- The report below is the verifier's hand-back, transcribed verbatim from the agent's output file. Only its
  scratchpad paths are shortened to `<verifier scratchpad>`; its scripts lived in a temporary directory and
  are not part of the submission.

---

# VER-008 verdicts: Part B (B1, B2, B3)

I rebuilt every number from `bench/model_spec.md` and `bench/bench_log.csv` with three scripts of my own. They do not import the project scripts:
- `<verifier scratchpad>/v1.py` (B1)
- `<verifier scratchpad>/v3.py` (B3 and log-consistency checks)
- `<verifier scratchpad>/v2.py` (B2)

Each was run with `PYTHONDONTWRITEBYTECODE=1 submission/.venv/bin/python <script>` from `starter_kit/`. The ledger, NOTEBOOK, PLAN and AI_USAGE files were not read.

**Bottom line:** B1 and B3 hold. Two B1 sentences and the B3 "two independent ways" wording need correcting. B2's measured facts hold. The B2 mechanism explains the N=32 drop but not the N=48 drop, and the +23.8% from a cap of 24 is the weakest number in Part B.

## B1-1: KV bytes per token = 114,688 B. CONFIRMED
- 2 x 28 x 8 x 128 x 2 = 114,688 B.
- Second route: 2 x 28 x d_model 3072 x (8/24) x 2 B = 114,688.0. The spec's internals agree (24 x 128 = 3072).
- **Attack:** without GQA (24 KV heads instead of 8) it would be 344,064 B. The spec states 8 KV heads, so the claim stands.

## B1-2: pool 12.08e9 B, 105,329 tokens, 25.7 sequences, 25 full. CONFIRMED (under the stated 1 GB = 1e9 B assumption)
My exact fractions give 105,329.2 tokens, 25.715 sequences and 6,583 blocks of 16 tokens.

**Attack (unit conventions):**

| reading | tokens | sequences |
|---|---|---|
| all GiB, weights included | 113,096 | 27.6 |
| GiB memory and overhead, weights 8.4e9 B from the parameter count (the project's "GiB" figure) | 118,497 | 28.9 |

The log favours the decimal reading (see B1-3). One more check, from memory only and not against a primary source: if the L4's usable memory were 23,034 MiB, the pool would hold 106,556 tokens. That is also outside the log's bound. Do not cite this number.

## B1-3: checked against the log. CONFIRMED-WITH-CORRECTION
**Reproduced:**
- Utilisation predicted from the spec rounds to the logged value in 11 of 11 unpreempted rows.
- N minus preempted_seqs = 25 in both preempted rows (32-7 and 48-23).
- 25 x 4096 / 105,329 = 0.9722.
- Bounds from the log alone: 105,137.97 to 105,703.23 tokens (identical to the claim).
- 118,497 lies outside that range, and so does the pure-GiB 113,096.

**Corrections:**
1. "Demand > capacity predicts preemption in 13/13" does not tell the unit conventions apart. Any capacity between 98,304 and 131,072 tokens scores 13/13, and the project's own `log_check` output shows the GiB reading also scoring 13/13. Call it "consistent". What actually tells them apart is the rounded utilisation and N - preempted = 25 (the GiB readings would give 27-28).
2. The "0.97 = 25 full sequences" match is arithmetic, not an explained peak.
   - The pool can hold 29 prompts at once (6,583 // 224 blocks), which is 0.987 occupancy.
   - A scheduler that preempts when block allocation fails (vLLM semantics) should briefly reach about 1.00.
   - A logged peak of 0.97 together with preemption means one of two things: the metric is sampled or end-of-wave and misses short peaks, or the logged run did not behave like vLLM.
   - Say: "0.97 equals the occupancy of 25 complete sequences (6,400 of 6,583 blocks; the 183 free blocks cannot hold a 26th prompt). A true instantaneous peak at preemption would be about 1.00, so the logged value reads as a sampled or end-of-wave peak."
3. Name both GiB variants, not only 118,497.

## B3-1: the misread column is reported_tok_s = (P+G) x N / wall. CONFIRMED
- 13 of 13 rows agree within rounding. The largest residual is 0.193 tok/s.
- Working backwards, the wall time implied by reported_tok_s matches wall_clock_s to within 0.02% in every row.
- **Attack:** alternative formulas (generated tokens only, prompt only, e2e as the time base, N/ITL) all fail; the artifact shows 0/13 for each, and I found no other formula that fits.

## B3-2: goodput of the batch-24 long-prompt row = 200.9 tok/s, two ways. CONFIRMED-WITH-CORRECTION (wording)
- Route A: 24 x 512 / 61.16 = 200.92. Route B: 1607.4 x 512 / 4096 = 200.93.
- **Correction:** route B is a second data path (a different column), but not an independent timing measurement. The harness built reported_tok_s from the same wall-clock time, so any error in wall_clock_s carries into both routes equally. Say "two data paths sharing one time base".
- Route B also depends on B3-1: the ratio G/(P+G) is only valid because the counter includes prompt tokens.
- **Attack (time base):** e2e_ms_p95 is larger than wall_clock_s in 12 of 13 rows (69.2 s against 61.16 s at N=24). That is physically impossible if all requests start together and wall_clock_s covers the whole run.
  - The e2e_p95 column is also exactly linear in N in the unpreempted rows: 25,363.7 + 1,827.4N ms for the long prompts (residual 0), and 12,681.9 + 181.9N ms for the short prompts (residual at most 0.06). It looks generated.
  - If e2e_p95 were trusted as the time base instead, goodput would be about 177.5 tok/s. Keep 200.9, which is the defined goodput over wall time, but be ready to say why e2e_p95 cannot be the time base.

## B3-3: long prompts slower at every shared batch size; batch 48 = 162.3 tok/s. CONFIRMED
- At batch 4: 87.0 (short) vs 70.7 (long). At batch 8: 165.2 vs 112.8. At batch 16: 294.5 vs 163.9. At batch 32: 496.5 vs 173.0.
- At N=48: 24,576 / 151.41 = 162.3 tok/s.
- REPORT_v0 got its figure by scaling 1607.4 linearly to batch 48 (2 x 1607.4 = 3214.8, "~3200"), and the counter it scaled counts prompt tokens.

## B2-1: measured facts. CONFIRMED
- Goodput: 163.9 / 200.9 / 173.0 / 162.3 tok/s.
- Extra wall time per added request: 1.399 s, 4.194 s, 3.544 s (also 1.83 s for 4->8 and 1.71 s for 8->16).
- Preemption appears only at N=32 (7) and N=48 (23). Utilisation is 0.97 in both.
- The harness's own column also falls (1607 to 1384 to 1298), so the anomaly shows even without the goodput correction.

## B2-2: the mechanism. CONFIRMED-WITH-CORRECTION. As written it overclaims; the log shows co-occurrence plus quantitative consistency, not causation.

**What survived my attacks:**
- **(iii), second route.** I fitted ITL = c0 + c1 x N x mean context across all 11 unpreempted rows (short and long prompts together): c0 = 43.39 ms, c1 = 5.72e-4 ms per token. If every sequence were decoding at once it predicts 113.7 ms (N=32) and 148.8 ms (N=48). The observed ITL implies 26.6 and 25.8 sequences running, which agrees with the 4-point fit (26.8 and 26.0).
- **Compute or bandwidth saturation, ruled out.** A decode step at N=48 needs 3.3 ms of compute at peak, against a 100 ms ITL. Bandwidth saturation would make ITL keep growing in a straight line, not plateau.
- **A max_num_seqs-style cap below 64, ruled out.** The short-prompt N=64 row has utilisation 0.47, so all 64 were resident at once and ran as one wave.
- **Prefix caching of identical prompts, ruled out.** N=24 utilisation of 0.93 equals 24 separate full copies, so no blocks were shared.
- **Thermal throttling, cannot be ruled out.** The log has no timestamps or clock readings. If rows ran in file order, the two anomalous runs were the last and longest. Weak evidence against: ITL at N=48 (100.0) is below N=32 (101.79).
- **TTFT problem, does not hurt (ii).** TTFT_p50 is about 0.5 s at N=4 through 24. Prefilling 24 x 3584 tokens needs at least 6.4 s at 121 TFLOPS, so a median TTFT of 0.5 s is impossible if requests are submitted together (it matches one prompt's prefill, about 0.27 s at peak). Ratio (ii) is robust to this: with a 6 s TTFT the ratios become about 1.11 / 2.63, still rising.

**The serious problem: "this is why goodput falls after N24" holds for N=32 only.**
- Two-wave model at 25 for N=32: 97.03 s against 94.71 s observed (within 2.4%). So the capacity geometry fully explains the N=32 drop: wave 2 runs only 7 sequences, which amortise the weight reads poorly.
- For N=48 the same model gives 122.32 s, which is 200.9 tok/s, i.e. no drop at all. The whole N=48 drop is the unexplained 29.1 s.
- Preemption overhead per preempted sequence is inconsistent: -0.33 s at N=32 against +1.26 s at N=48.
- Re-prefilling 23 prompts costs roughly 6 s at peak compute, perhaps 10-12 s in practice, which covers only part of the 29 s.
- The log does not show whether the N=48 excess comes from repeated preemption (thrashing), throttling, or a measurement artefact.

**Further corrections:**
- **e2e_p95 at N=48 contradicts the two-wave picture.** If 23 of 48 requests (48%) finish in wave 2 near 122-151 s, the p95 latency should be close to the wall time. It is 105.4 s against a 151.4 s wall. The column is unusable for this (see B3-2), so do not cite e2e in B2 at all.
- **(iii) should say about 26-27 sequences running, not 25.** That is consistent with 25 sequences plus re-prefill steps interleaved into decode.
- **(iv) needs the sampled-peak caveat** from B1-3.

## B2-3: two-wave model. CONFIRMED (arithmetic and robustness)
Wave times interpolated from the measured runs give 97.03 s and 122.32 s, with 29.09 s (19.2%) unexplained at N=48. The result holds under other ways of estimating wave time:

| wave-time model | N=32 | N=48 |
|---|---|---|
| interpolation (the claim) | 97.03 s | 122.32 s |
| straight-line fit on the 4 unpreempted runs (23.15 + 1.612N) | 97.87 s | 123.66 s |
| TTFT + 511 x ITL-fit, scaled by the mean overhead ratio 1.173 | 94.99 s | 115.92 s |

## B2-4: cap at 24 gives +23.8% at N=48 and -2.8% at N=32. CONFIRMED-WITH-CORRECTION
**Arithmetic reproduced:**
- N=48: 2 x 61.16 = 122.32 s, 200.9 tok/s, +23.8%.
- N=32: 61.16 + 36.30 = 97.46 s, 168.1 tok/s, -2.8%.
- Other wave models give +22.4% (straight-line fit) and +30.6% (TTFT + ITL model) at N=48.

**Unstated assumptions:**
1. The predicted time equals the two-wave-at-25 prediction, which is what the uncapped scheduler would ideally achieve anyway. So the whole gain assumes the 29.1 s N=48 excess is preemption or re-prefill overhead that the cap removes. The N=32 row shows no such overhead (-2.3 s), so nothing in the log calibrates it.
2. Identical requests finish together, so the waves do not overlap.
3. Wave 2 behaves like a fresh N=24 run (no queueing cost beyond the wall time).
4. The 61.16 s from N=24 is reproducible; there is one run per configuration and no repeats.
5. A cap of 25 gives the same prediction. The point of 24 is only to keep demand (98,304 tokens) safely below capacity.

**Required wording:** "Predicted, conditional on the N=48 excess being preemption overhead: about 122 s, about 200 tok/s (+24%, range +22% to +31% depending on the wave-time model, and 0% if the excess has another cause). At N=32 the cap is predicted to be neutral or slightly worse." Also, cap 16 gives three waves, about 164 tok/s, so 24 is the best of the measured wave sizes.

## B2-5: fp8 KV cache, about 51 sequences, about 73 s, about 336 tok/s. CONFIRMED-WITH-CORRECTION (arithmetic right, highly model-dependent)
- Capacity: 210,658 tokens, 51 sequences (confirmed). The 73.1 s / 336.4 tok/s figure reproduces.
- The non-decode time per request is 0.50 s at N=24 but 0.56 to 0.69 s at N=4, 8 and 16:
  - At 0.69 s it becomes about 82 s, about 300 tok/s.
  - My overhead-ratio model gives 58 s, about 424 tok/s.
- State the range (about 300 to 420 tok/s). Also unmodelled: fp8 dequantisation cost and the effect on accuracy.

## Strongest defensible B2 statement
"In the P=3584 sweep, goodput peaks at N=24 (200.9 tok/s) and falls at N=32 and N=48. The fall starts exactly where KV demand (N x 4096 tokens) exceeds the roughly 105,329-token pool (N > 25).

Three of the log's own counters agree that about 25 sequences were resident:
- N - preempted_seqs = 25 in both rows;
- ITL plateaus near 100 ms, where 113-149 ms would be expected if all sequences decoded together, implying about 26 running;
- utilisation is 0.97 = 25 full sequences.

At N=32 a two-wave model at 25 reproduces the wall time within 2.4%. At N=48 it leaves 29 s (19%) unexplained, which we attribute, unproven, to preemption and re-prefill overhead. The log shows co-occurrence and quantitative consistency, not a controlled test. A cap at 24 is predicted to give about 200 tok/s at N=48 if that attribution holds."

## Examiner question most likely to break B2
**Question:** "Your own two-wave model predicts 200.9 tok/s at N=48, the same as N=24. So capacity alone does not explain the N=48 drop. What does, and why does the same model fit N=32 with zero preemption cost?"

**Answer that survives:** "Correct. Capacity geometry explains N=32 quantitatively. For N=48 it explains why concurrency is stuck at about 25, but not the extra 29 s. Re-prefilling 23 preempted prompts accounts for roughly 6-12 s; the rest could be repeated preemption, throttling, or a measurement artefact, and the log cannot separate them. It cannot even be checked against latency, because e2e_p95 exceeds wall_clock_s in 12 of 13 rows. The test is a rerun with max_num_seqs=24, or with fp8 KV. That is also why the +24% is labelled a conditional prediction."

**Second likely question:** "If 23 requests finish in wave 2 near 151 s, how is p95 e2e only 105 s?" Answer: the e2e column is internally impossible (larger than the wall time in 12 of 13 rows, and exactly linear in N), so it supports neither side.

## Claims ranked by defense risk (most fragile first)
1. **B2-4:** +23.8% depends on attributing the 29 s residual, which nothing in the log calibrates.
2. **B2-2:** causal wording; the N=48 drop is not explained by the mechanism; (iii) implies about 26-27 running, not 25; the 0.97 caveat.
3. **B2-5:** prediction depends on the model (about 300-424 tok/s).
4. **B1-3:** the 13/13 preemption match does not discriminate, and the 0.97 peak needs the sampled-metric caveat.
5. **B3-2:** "two independent ways" shares one time base; the e2e > wall inconsistency.
6. **B2-3:** robust as an arithmetic and model result.
7. **B2-1, B3-3, B3-1, B1-2, B1-1:** robust.

## Proposed ledger status
- **VERIFIED-eligible** (pending tests and the other gate conditions): B1-1, B1-2, B3-1, B3-3, B2-1, B2-3.
- **VERIFIED-eligible after the wording fixes:** B1-3, B3-2.
- **B2-2:** stays CALCULATED/inferred. The N=48 attribution is UNRESOLVED.
- **B2-4, B2-5:** stay CALCULATED predictions with explicit conditions. Never VERIFIED, since there is no GPU to run them on.

---

## Lead re-derivation of the verifier's new claims (2026-12-14)

Protocol section 6: a verdict counts only with its own executed re-derivation, and two agents agreeing is not
evidence. So every number the verifier introduced was recomputed by the lead with a separate inline script
that reads only `bench/bench_log.csv` (command and output in NOTEBOOK entry VER-008). Each is now pinned by a
test in `submission/partB/tests/test_b2_ver008.py`.

| verifier claim | lead result | agrees |
|---|---|---|
| any capacity in 98,304 to 131,072 tokens scores 13/13 on "who preempts"; the GiB figure 118,497 is inside | 24 x 4096 = 98,304; 32 x 4096 = 131,072; 118,497 inside | yes |
| the pool holds 29 prompts at once (0.987) | 6,583 // 224 = 29; 29 x 224 / 6,583 = 0.9868 | yes |
| the two-wave model at 25 gives no drop at N=48 | 24,576 / 122.32 = 200.9 tok/s (same as N=24) | yes |
| e2e_ms_p95 is exactly linear in N in unpreempted rows | long residuals 0.0 on all 4; short residuals -0.1 to 0.2 ms (at 1 decimal) | yes |
| preemption cost per preempted sequence is inconsistent | (94.71 - 97.03) / 7 = -0.33 s; 29.09 / 23 = +1.26 s | yes |
| non-decode time per request is 0.50 to 0.69 s | {4: 0.688, 8: 0.561, 16: 0.658, 24: 0.503} s | yes |
| straight-line wave model gives +22.4% for the cap | fit 23.15 + 1.612N; cap-24 N=48 = 123.66 s, +22.4% | yes |
| fp8 at the high non-decode time is about 300 tok/s | 81.9 s, 300.0 tok/s unrounded (299.9 in the first re-derivation, which rounded 0.688 s first) | yes |
| a cap of 16 gives about 164 tok/s at N=48 | 3 waves x 49.97 s: 163.9 tok/s | yes |

Not re-derived by the lead, and therefore not used in any deliverable: the overhead-ratio wave model
(94.99 s / 115.92 s, +30.6%, fp8 about 424 tok/s), the verifier's prefill floor of 6.4 s for 24 prompts (the lead's own
earlier figure is 5.97 s, from the recon report and NOTEBOOK RECON-004), and the remembered L4 MiB figure (the verifier itself says
not to cite it). The +31% upper end of the cap range and the 424 upper end of the fp8 range rest on the
overhead-ratio model; they are quoted only as the verifier's range, labelled as such.

## Outcome (ledger)

- VERIFIED: E-046, E-047, E-049, E-051, E-053 (B2 measured facts), E-055 (two-wave arithmetic).
- VERIFIED with corrected wording: E-048 (13/13 is "consistent", not discriminating; 0.97 read as a sampled
  or end-of-wave peak; both GiB variants named), E-050 ("two data paths sharing one time base").
- CALCULATED (inferred, not causal): E-054 (mechanism: about 25 to 27 resident; explains N=32).
- UNRESOLVED: E-056 (the 29.1 s N=48 excess).
- CALCULATED predictions, conditional: E-057 (cap 24), E-058 (fp8). Never VERIFIED: no GPU to run them.
- MEASURED: E-059 (e2e_ms_p95 exactly linear in N; looks generated; joins E-011 and E-052).
