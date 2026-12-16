# Part B: capacity reconciliation

Inputs: `bench/model_spec.md` and `bench/bench_log.csv`, unmodified (SHA-256 in NOTEBOOK RECON-000).
"Line n" means line n of `bench_log.csv`, with the header as line 1. The long-prompt sweep (prompt 3584,
gen 512) is lines 9–14.

**Conventions.** Each claim carries one status from `submission/reports/EVIDENCE_LEDGER.md` and its ledger ID.
- VERIFIED: re-derived by an independent route, survived a blind verifier, pinned by a test.
- MEASURED: read directly from the log.
- CALCULATED: arithmetic from stated inputs. This covers the inferred mechanism (consistent with the data,
  not proven by a controlled test) and the predictions (some hold only under a stated condition).
- HYPOTHESIS and UNRESOLVED: as in the ledger.

**Inputs we chose (ASSUMED):**
- 1 GB = 10^9 B. The log supports this over GiB (B1).
- Paged KV blocks of 16 tokens. The spec does not state a block size.
- The serving engine is vLLM. The spec does not name it, but its settings `max_model_len` and
  `gpu_memory_utilization` are vLLM engine-argument names (`partB/sources/vllm_metrics_2026-12-14.md`). The
  version is unknown, which matters only for metric names in B4.
- Goodput = generated tokens per wall-clock second, with no latency SLO. Every request generates exactly
  gen_len tokens (spec).

Abbreviations: TTFT = time to first token; ITL = inter-token latency, the time between successive generated
tokens of a request.

---

## B1. KV-cache size and concurrent 4096-token sequences

**(a) KV-cache bytes per token: 114,688 B (112 KiB).** VERIFIED, E-046.

2 (K and V) × 28 layers × 8 KV heads × 128 head_dim × 2 B (fp16) = **114,688 B/token**.

Only the 8 KV heads count, because the model uses grouped-query attention (24 query heads share 8 KV heads).
With one K/V per query head it would be 344,064 B. Cross-check: 2 × 28 × d_model 3072 × (8/24) × 2 B gives
the same 114,688.

**(b) Maximum concurrent 4096-token sequences: about 25.7, so 25 complete sequences.** VERIFIED, E-047.

| step | arithmetic | result |
|---|---|---|
| engine memory budget | 24 GB × 0.92 | 22.08 GB |
| weights | 4.2e9 params × 2 B | 8.4 GB |
| non-KV overhead (spec) | | 1.6 GB |
| KV pool | 22.08 − 8.4 − 1.6 | **12.08 GB** = 12.08e9 B |
| tokens | 12.08e9 B ÷ 114,688 B | **105,329 tokens** |
| sequences | 105,329 ÷ 4096 | **25.7, so 25 full sequences** |
| in 16-token blocks | 6,583 blocks ÷ 256 blocks per sequence | 25 |

Sensitivity (CALCULATED):
- 4.15–4.25 B parameters gives 25.5–25.9 sequences.
- Reading the GB figures as GiB gives 118,497 tokens (28.9 sequences), or 113,096 if the weights are also
  converted, which they should not be.

**Check against the log.** The theoretical figure (25) and the observed figures are kept separate here.

| check | theory | observed | status |
|---|---|---|---|
| peak `kv_cache_util` in unpreempted runs | N·(P+G) ÷ 105,329, e.g. line 12: 24 × 4096 ÷ 105,329 = 0.933 | 0.93; rounds to the logged value in 11/11 such runs. Either GiB reading matches only 3/11. | VERIFIED, E-048 |
| sequences never preempted (N − `preempted_seqs`) | 25 that fit to completion | 32 − 7 = 25 (line 13) and 48 − 23 = 25 (line 14) | VERIFIED, E-048 |
| peak util in the preempted runs | occupancy of 25 complete sequences: 25 × 4096 ÷ 105,329 = 0.972 | 0.97 (lines 13, 14) | VERIFIED, E-048 |
| which runs preempt | demand > capacity only at N = 32 (131,072) and N = 48 (196,608); N = 24 needs 98,304 | exactly those two | consistent, not decisive |
| capacity from the log alone (no spec) | | the rounded util of the 8 unpreempted runs with util ≥ 0.06 bounds it to 105,138–105,703 tokens (lower end set by line 12, upper by lines 8 and 9); the implied overhead is 1.557–1.622 GB against the spec's ~1.6 | VERIFIED, E-048 |

Caveats (E-048, E-064):
- The "which runs preempt" check does not tell unit conventions apart: any capacity from 98,304 to 131,071
  tokens passes it, both GiB readings included. The util match and the 25 never-preempted sequences do.
- 25 never-preempted sequences is not the number resident at a preemption. 25 full sequences never fill the
  pool, so at each preemption at least 26 were resident (B4).
- 0.97 equals the occupancy of 25 complete sequences (6,400 of 6,583 blocks; the 183 free blocks cannot hold a
  26th prompt). The pool could hold 29 prompts at once, so a true instantaneous peak at preemption would be
  about 1.00. The logged value reads as a sampled or end-of-wave peak.
- The second and third rows read `preempted_seqs` and `kv_cache_util` as the engine's own counts. That reading
  is open (UNRESOLVED, E-064; see B2).

---

## B2. The long-prompt throughput anomaly

**The anomaly (VERIFIED, E-053).** Naively, throughput grows with batch size. In the long-prompt sweep it peaks
at N = 24 and then falls, on both the goodput and the harness counter. The log has no columns for running or
waiting requests.

| line | N | wall_clock_s | goodput (N × 512 ÷ wall) | `reported_tok_s` | `preempted_seqs` | `kv_cache_util` | ITL p50 (ms) |
|---|---|---|---|---|---|---|---|
| 11 | 16 | 49.97 | 163.9 tok/s | 1311.4 | 0 | 0.62 | 77.2 |
| 12 | 24 | 61.16 | **200.9 tok/s** | 1607.4 | 0 | 0.93 | 96.07 |
| 13 | 32 | 94.71 | 173.0 tok/s | 1384.0 | 7 | 0.97 | 101.79 |
| 14 | 48 | 151.41 | 162.3 tok/s | 1298.5 | 23 | 0.97 | 100.0 |

Each added request costs 1.40 s of wall time from 16 to 24, then 4.19 s (24 → 32) and 3.54 s (32 → 48).

**Mechanism: the KV pool fills and the run splits into waves. CALCULATED (inferred mechanism, not a controlled
test), E-054.** KV demand is N × 4096 tokens: 65,536 / 98,304 / 131,072 / 196,608 for N = 16 / 24 / 32 / 48,
against a pool of about 105,329 (B1). From N = 32 on, not every request fits.

Three columns agree that only about 25–27 sequences were running at once, far fewer than N:
- N − `preempted_seqs` = 25 in both rows, so only 25 ran to completion without interruption.
- ITL levels off near 100 ms. A straight-line fit on the unpreempted runs (43.34 + 2.183 N ms) predicts 113.2
  ms at N = 32 and 148.1 ms at N = 48 if all ran together. The observed ITL implies 26.8 and 26.0 running.
  At N = 32 about 78% of ITL samples come from the first wave, so 26.8 is a fair reading of it. At N = 48
  about half come from the second wave of 23, so 26.0 is a mixture, consistent with but not a direct reading
  of first-wave residency.
- util 0.97 = 25 complete sequences, with the sampled-peak caveat from B1.

Ruled out by the same log arithmetic (CALCULATED, E-054):
- **A bandwidth ceiling.** Decode is memory-bound throughout. Reading the weights once per step takes
  8.4 GB ÷ 300 GB/s = 28.0 ms, plus 1.468 ms per resident 3840-token sequence, and the ITL fit runs at about
  65–67% of that floor (NOTEBOOK B2-EXP-001). Adding sequences still raised tokens per step up to N = 24. Past
  that, ITL stops growing, which is what a cap on resident sequences produces, not a bandwidth limit.
- **A scheduler limit below 64 sequences.** The short-prompt N = 64 run (line 8) has util 0.47 and ran as one
  wave.
- **Prompt sharing.** N = 24 util 0.93 equals 24 unshared copies.

Not ruled out: GPU thermal throttling, since the log has no timestamps. The log shows the drop and the capacity
limit occurring together and agreeing in size, which is not proof of cause.

**How much of the slowdown this explains (two-wave model: VERIFIED as arithmetic, E-055).** If at most 25 run
at once and identical requests finish together, a run takes the measured wall time of one wave of 25 plus one
wave of the remainder. Wave times come from the unpreempted runs, with T(25) extended one request past N = 24.

| N | waves | predicted | observed | difference |
|---|---|---|---|---|
| 32 | 25 + 7 | 62.56 + 34.47 = 97.03 s | 94.71 s | −2.32 s (2.4% of observed) |
| 48 | 25 + 23 | 62.56 + 59.76 = 122.32 s | 151.41 s | **+29.09 s (19.2% of observed) unexplained** |

- **N = 32:** the model accounts for the slowdown. Wave 2 runs only 7 sequences.
- **N = 48: the model does not account for the slowdown. UNRESOLVED, E-056.** It predicts 24,576 ÷ 122.32 =
  200.9 tok/s, the same as N = 24, so the whole N = 48 drop sits in the 29.09 s that the model leaves out.
  Re-processing the 23 preempted prompts would take roughly 6 s at peak compute, so it covers only part.
  Repeated preemption, throttling or a measurement artefact are all possible; the log cannot separate them.
  The cost per preempted sequence is not even consistent between rows (−0.33 s at N = 32, +1.26 s at N = 48).
- A straight-line wave model (23.15 + 1.612 N s) gives 97.87 s and 123.66 s, the same conclusion.

**Data-quality limits on this evidence:**
- `e2e_ms_p95` exceeds `wall_clock_s` in 12 of 13 rows and rises exactly linearly with N in unpreempted rows,
  so it looks generated and is not used (MEASURED, E-059).
- TTFT p50 stays near 0.5 s from N = 4 to 24. At N = 24, prefilling all 24 prompts needs at least 5.97 s at
  peak compute, so the median request should wait about 3 s (UNRESOLVED, E-013).
- The 23 distinct preempted sequences and the 0.97 peak are hard to reconcile with a plain first-come-first-served
  scheduler (UNRESOLVED, E-064). The companion metric in B4 would settle whether `preempted_seqs` is the
  engine's own count.

**Proposed change: cap concurrency at 24, e.g. `--max-num-seqs 24` in vLLM. CALCULATED (conditional
prediction), E-057.** The argument's help text in v0.6.6 is "Maximum number of sequences per iteration"; in
current vLLM it is also the default limit on admission to the running set (source record). With 24 in
flight, demand is 24 × 4096 = 98,304 < 105,329 tokens, so nothing is preempted, and the rest queue.

- **N = 48: predicted +23.8%, only if the 29.09 s excess is preemption overhead that the cap removes.** Two
  waves of the measured N = 24 run take 2 × 61.16 = 122.32 s, which gives 24,576 ÷ 122.32 = 200.9 tok/s
  against 162.3 observed. The straight-line wave model gives +22.4%. The gain is **0% if the excess has
  another cause.**
- **N = 32:** the cap is predicted neutral or slightly worse: 61.16 + 36.30 = 97.46 s, 168.1 tok/s, against
  173.0 observed (**−2.8%**).
- **A cap of 16** gives three waves, 3 × 49.97 s, 163.9 tok/s, so 24 is the best of the measured wave sizes.
- **Why recommend a change whose gain may be 0%:** it is the cheapest experiment that tells the causes of
  the 29.09 s apart, and its downside is bounded (−2.8% at N = 32).
- **Not modelled:** the queued requests' wait. Wave-2 requests start after about 61 s in either case.
- **Check after the change:** at N = 48, wall time near 122 s and `preempted_seqs` = 0. Wall time still near
  151 s would show the excess is not preemption.

**Alternative, not recommended yet: fp8 KV cache. CALCULATED (low-confidence prediction), E-058.** It halves
bytes per token to 57,344, giving 210,658 tokens and 51 sequences, so N = 48 fits in one wave. Predicted
300–336 tok/s, depending on the non-decode time per request assumed. Unmodelled: the cost of dequantising
during attention, the effect on output quality, and whether this engine version supports fp8 KV on the L4.
It needs a quality evaluation before use.

---

## B3. The misread column and the honest goodput

**The misread column is `reported_tok_s`.** It counts prompt and generated tokens. VERIFIED, E-049.

`reported_tok_s` = (prompt_len + gen_len) × num_requests ÷ wall_clock_s holds in all 13 rows to the log's
rounding (largest residual 0.19 tok/s). For line 12: (3584 + 512) × 24 ÷ 61.16 = 1607.3, logged 1607.4. Four
alternative readings fit 0 of 13: generated only, prompt only, (P+G)·N ÷ e2e_p95, and N ÷ ITL.

For long-prompt rows, 3584/4096 = 87.5% of the counter is prompt tokens. Prompt tokens are processed in a
burst at the start (prefill); they are not generated output. A longer prompt therefore inflates the counter
whether or not more useful output is produced. REPORT_v0 §2 read the counter as output throughput.

**Goodput of the batch-24 long-prompt row (line 12): 200.9 tok/s.** VERIFIED, E-050.
- **Route A, from `wall_clock_s`:** 24 requests × 512 tokens ÷ 61.16 s = **200.9 tok/s** (200.92).
- **Route B, from `reported_tok_s`, without the wall-clock column:** 1607.4 × 512 ÷ (3584 + 512) = **200.9
  tok/s** (200.93).

The two routes agree to 0.009 tok/s, and within rounding on all 13 rows. They read different columns, but the
harness built `reported_tok_s` from the same wall-clock time, so they are two data paths sharing one time base:
an error in `wall_clock_s` would move both. Route B is valid only because the formula above holds.
`e2e_ms_p95` cannot serve as a third time base (E-059).

**What the report should have said.** VERIFIED, E-051.

1. *"Longer prompts give better throughput"* is reversed under goodput:

   | batch | short prompts (512 → 256) | long prompts (3584 → 512) | counter, short vs long |
   |---|---|---|---|
   | 4 | 87.0 tok/s (line 4) | 70.7 tok/s (line 9) | 261.0 vs 565.4 |
   | 8 | 165.2 (line 5) | 112.8 (line 10) | 495.4 vs 902.6 |
   | 16 | 294.5 (line 6) | 163.9 (line 11) | 883.2 vs 1311.4 |
   | 32 | 496.5 (line 7) | 173.0 (line 13) | 1489.6 vs 1384.0 |

   The long-prompt workload produces less output per second at every shared batch size. The counter showed the
   opposite at batch 4, 8 and 16 (REPORT_v0's 1311 vs 883 at batch 16) because it counts the longer prompts.
   Caveat: the two sweeps differ in generation length (512 vs 256) as well as prompt length, so this compares
   the two workloads, not prompt length alone.

2. *"Batch 48 will deliver ~3200 tok/s"* is wrong twice. REPORT_v0 took the best counter value (~1600 at
   batch 24) and doubled it for twice the batch. The counter is not output, and batch 48 was measured: 24,576
   tokens ÷ 151.41 s = **162.3 tok/s goodput** (counter 1298.5), about 1/20 of the claim. Goodput peaks at
   batch 24 (200.9 tok/s) and falls beyond it (B2).

Corrected wording for REPORT_v0 §2: *"Measured as generated tokens per second, long-prompt requests (3584 →
512) give lower goodput than short ones (512 → 256) at every shared batch size, e.g. 164 vs 294 tok/s at batch
16. The harness counter includes prompt tokens and overstates useful output by 8× on long prompts. Long-prompt
goodput peaks at about 200 tok/s at batch 24 and falls to 162 tok/s at batch 48, where more 4k-token sequences
are requested than the KV cache holds (about 25) and sequences are preempted (mechanism inferred, see B2). Plan
capacity on goodput for the expected mix of prompt and generation lengths, with concurrency kept within the KV
cache."*

---

## B4. The serving metric that would confirm the B2 mechanism

I would pull **`vllm:num_requests_running`**, the scheduler's running-requests gauge, scraped every 1–5 s
during the long-prompt runs. Its name is the same in vLLM v0.6.6 and current vLLM; the engine itself is
ASSUMED, and the CSV contains no such gauge (E-060, E-061). It shows directly how many sequences run at once,
which B2 only infers. Expected values (CALCULATED predictions, not observations, E-062): at N = 16 and 24 it
should read 16 and 24 once all are admitted. At N = 32 and 48 it should peak at only 26–29 while the rest
wait, step down to 25 as each sequence's cache grows, and then fall to about 7 or 23 for a second, shorter
phase. The mechanism is confirmed if the gauge stays far below N while requests wait and a second phase
follows, and refuted if all 32 or 48 run at once. The preemption counter (`vllm:num_preemptions_total` as
scraped) is a useful companion because its run total needs no fine sampling. Neither metric explains the
29.09 s gap at N = 48; the gauge only shows where in the run that time falls (HYPOTHESIS, E-063).

### Supporting calculation (not part of the one-paragraph answer)

CALCULATED predictions from B4-CALC-001-r2 and B4-CALC-002-r2, two routes that agree (E-062):

| N | running: peak → just before wave 1 ends → after | waiting during wave 1 | two-wave model (s) | preemption counter increase |
|---|---|---|---|---|
| 16 | 16 | 0 (after the admission ramp) | 49.97 | 0 |
| 24 | 24 | 0 (after the admission ramp) | 61.16 | 0 |
| 32 | 26–29 → 25 → 7 | 3–7 | 62.56 + 34.47 | ≥ 7 |
| 48 | 26–29 → 25 → 23 | 19–23 | 62.56 + 59.76 | ≥ 23 |

- **Why the peak is at least 26:** 25 full sequences use at most 102,400 of the 105,329 tokens, so the logged
  preemptions need 26 or more running.
- **Why at most 29:** only 29 full prompts fit. The bound counts fully prefilled requests; with chunked
  prefill, partly prefilled requests can briefly show more.
- **The step-down:** if all sequences grow one token per decode step, 29 fit up to step 48, 28 up to step 177,
  27 up to step 317, 26 up to step 467, and 25 up to step 512. These boundaries are counted in tokens;
  counting in blocks moves them by 1–13 steps. At the median decode step 27 are running, which is consistent
  with the 26.8 running implied by ITL at N = 32.
- **Phase lengths:** these come from the two-wave model, about 62.6 s for wave 1, then 34.5 s (N = 32) or
  59.8 s (N = 48). They are not levels the gauge holds flat.
- **Metric names:** current vLLM code names the counter `vllm:num_preemptions`; v0.6.6 names it
  `vllm:num_preemptions_total`. Both are scraped as `vllm:num_preemptions_total` (the prometheus_client
  `_total` suffix; source lines read by VER-009, not re-checked by us).
- **Reading the counter:**
  - It should rise by at least 7 and 23 if the CSV's `preempted_seqs` is the engine's own count, and a total
    above 23 would mean repeated preemption.
  - If the requests admitted first were simply preempted down to 25, with no readmission, the staircase
    alone would give 29 − 25 = 4 preemptions. A total near 4 would mean the CSV column measures something
    else (E-064).
- **Where the 29.09 s should appear:** the model predicts after the drop from 25, since N = 32 fits within
  2.4% (HYPOTHESIS, E-063).
- **What finding its cause would also need:** per-request preemption counts
  (`vllm:request_num_preemptions`), GPU clock and throttle telemetry, and per-request start and finish times
  from the harness.

---

## Reproduce

From `starter_kit/`, with `submission/.venv/bin/python`:

| part | route 1 | route 2 (no shared code) | stored results |
|---|---|---|---|
| B1 | `partB/scripts/capacity.py`, `partB/scripts/log_check.py` | `partB/calculations/independent_check.py` | B1-CALC-001, B1-EXP-001, B1-CALC-002 |
| B2 | `partB/scripts/b2_anomaly.py` | `partB/calculations/b2_check.py` | B2-EXP-001, B2-CALC-001 |
| B3 | `partB/scripts/goodput.py` | `partB/calculations/goodput_check.py` | B3-CALC-001, B3-CALC-002 |
| B4 | `partB/scripts/b4_metric.py` | `partB/calculations/b4_check.py` | B4-CALC-001-r2, B4-CALC-002-r2 |

Exact commands are in the NOTEBOOK entry for each result ID. Tests:
`PYTHONDONTWRITEBYTECODE=1 submission/.venv/bin/python -m pytest -q -p no:cacheprovider submission/partB/tests`.
Blind verification reports: `submission/reports/verification/VER-008_partB.md` (B1–B3, B2) and
`VER-009_B4.md` (B4).
