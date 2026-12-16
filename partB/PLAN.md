# Part B plan: capacity reconciliation (not yet executed)

Status: proposal for the user's approval. Nothing below has been run as a Part B experiment. Numbers marked
"recon" come from Phase 0 (`reports/phase0_recon.md` §3.3, NOTEBOOK RECON-003/004). They are preliminary
CALCULATED/MEASURED values that this plan re-derives, tests and sends to a verifier.

## 1. Inputs (read-only)

| file | content used |
|---|---|
| `bench/model_spec.md` | FLM-4B-Instruct: 4.2 B params, 28 layers, d_model 3072, 24 Q heads, 8 KV heads, head_dim 128, fp16 weights and KV. L4 24 GB, 300 GB/s, ~121 TFLOPS fp16 dense, `max_model_len` 4096, `gpu_memory_utilization` 0.92, non-KV overhead "assume ~1.6 GB". Load-test protocol: N identical requests submitted at once, every request generates exactly `gen_len`, no early stop. |
| `bench/bench_log.csv` | 13 rows × 11 columns, no empty cells. Short sweep P=512, G=256, N = 1…64 (7 rows); long sweep P=3584, G=512, N = 4…48 (6 rows). `batch_size` = `num_requests` in every row. |
| `REPORT_v0.md` §2 | Claims under audit: long prompts give better throughput (bs16: 1311 vs 883 tok/s); plan on ~1600 tok/s per L4 and scale linearly, so bs48 ≈ 3200 tok/s. |
| PDF, Part B | B1 (7) a: KV bytes/token exactly; b: approximate max concurrent 4096-token sequences, arithmetic shown, checked against the log. B2 (6): the P=3584 anomaly, mechanism from specific rows and columns, one config or deployment change with a predicted quantitative effect. B3 (4): the misread column, batch-24 long-prompt goodput two independent ways, what the report should have said. B4 (3): one paragraph, one serving counter and its expected value. |

Deliverable: `partB/answers.md` (lead) plus scripts, results, tests. The PDF asks for "calculations + written answers".

## 2. Ambiguities (each resolved as ASSUMED with a sensitivity check, never silently)

| # | ambiguity | handling |
|---|---|---|
| A1 | "24 GB", "1.6 GB": decimal (10⁹) or binary (2³⁰)? | Decimal is ASSUMED. Reason: in recon it reproduced the logged `kv_cache_util` at three rows (0.622/0.933/0.467 vs 0.62/0.93/0.47); GiB gives 0.553/0.830/0.415. Both are reported; B1-EXP-001 tests all 13 rows. |
| A2 | "4.2 B" parameters is rounded; tied or untied embeddings are not stated. | Weights = 4.2e9 × 2 B = 8.4e9 B, ASSUMED. A ±0.05 B parameter range is shown (±0.1 GB, about ±0.9 k tokens, about ±0.2 sequences). |
| A3 | Is the 1.6 GB overhead inside or outside the 0.92 budget? | Inside: vLLM's `gpu_memory_utilization` caps weights + activations + KV. ASSUMED, because the engine is never named; the spec's key names match vLLM's. |
| A4 | Tokens of KV per finished sequence: 4096, or 4095 (the last token's KV is never written); paged-block rounding (block 16 assumed). | Use 4096 = `max_model_len`; note that 4095 and block rounding change capacity by under 0.1 sequence. |
| A5 | Engine and preemption mode (recompute vs swap) not stated. | The mechanism is stated so it holds under either mode; the recompute-specific consequence is stated as conditional. |
| A6 | `reported_tok_s` is described only as "built-in throughput counter". | Its formula is derived from the data (recon: (P+G)·N/wall to ±0.2 tok/s in 13/13 rows) and re-tested in B3. |
| A7 | Oddities: `e2e_ms_p95` > `wall_clock_s` in 12/13 rows (E-011, cause E-012 UNRESOLVED); `ttft_ms_p50` ≈ 0.5 s at bs 4–24 although an all-prefill compute bound at bs24 is ≈ 5.97 s (E-013 UNRESOLVED). | No B-answer rests on `e2e_ms_p95` or on absolute TTFT. They are reported as unexplained, and where useful as consistent or inconsistent with the mechanism. |
| A8 | "Naive throughput scales with batch": scale which counter? | The anomaly is shown on both `reported_tok_s` and goodput, so it does not depend on the column that is misread in B3. |

## 3. Calculations

IDs follow `.claude/rules/evidence.md`. Each run writes `partB/results/<ID>/` through `tools/run_logged.py`.
"Route 2" is a separate implementation or a separate data path; it never imports route 1.

### B1-CALC-001: KV-cache bytes per token (B1a)
- Formula: `2 (K and V) × n_layers × n_kv_heads × head_dim × bytes_per_elem`.
- Inputs: 28 layers, 8 KV heads, head_dim 128 (model_spec rows "layers", "KV heads (GQA)", "head_dim"); fp16 = 2 B ("KV cache precision"). Units: bytes/token.
- Expected (recon): 2 × 28 × 8 × 128 × 2 = **114,688 B = 112 KiB**. Only the 8 KV heads count, not 24 (GQA: query heads share K/V heads).
- Route 2: written out by hand in the notebook; plus a check that d_model 3072 = 24 × 128 (heads × head_dim). The no-GQA counterfactual (×3 = 344,064 B) is shown as a contrast, not as an answer.

### B1-CALC-002: KV pool and maximum concurrent 4096-token sequences (B1b)
- Formula: `pool = GPU_bytes × 0.92 − weight_bytes − overhead`; `tokens = pool / 114,688`; `seqs = tokens / 4096`.
- Inputs: 24e9 B, 0.92, 8.4e9 B (A2), 1.6e9 B (A1, A3).
- Expected (recon): pool 12.08e9 B; **105,329 tokens; 25.7 sequences** (so at most 25 full-length sequences at once). GiB variant: 118,497 tokens, 28.9 sequences.
- Route 2: integer and Fraction arithmetic in a separate script, plus a sensitivity table (A1, A2, A4).

### B1-EXP-001: check against the log (B1 "then check your prediction")
- Check 1, utilisation: predicted peak `kv_cache_util` = min(1, N·(P+G)/105,329) for each row against the logged value (13 rows, both sweeps).
- Check 2, concurrency: in the preempted rows, N − `preempted_seqs`: 32 − 7 = 25 and 48 − 23 = 25, against ⌊25.7⌋ = 25. Peak utilisation with 25 full sequences = 25·4096/105,329 = 0.972, against the logged 0.97.
- Route 2 (second data path, log → capacity): each unpreempted row's logged utilisation, rounded to 2 decimals, bounds the capacity to an interval [N(P+G)/(u+0.005), N(P+G)/(u−0.005)]. Intersect the intervals and test whether 105,329 lies inside. This uses no spec input.
- Expected: agreement within rounding. A row outside its interval is reported as a misfit, not hidden.

### B2-EXP-001: the long-context anomaly (B2 identify and explain)
- Table from the log, P=3584 rows: N, `wall_clock_s`, `reported_tok_s`, goodput (N·G/wall), `preempted_seqs`, `kv_cache_util`, `ttft_ms_p50`, `itl_ms_p50`.
- Observation to establish (recon): from bs24 → 32 → 48 throughput falls (reported 1607 → 1384 → 1299; goodput 201 → 173 → 162) while N rises; wall time jumps 61 → 95 → 151 s; preemptions 0 → 7 → 23; utilisation saturates at 0.97; ITL plateaus near 100 ms.
- Mechanism hypothesis (to test, not yet a finding): demand N·4096 tokens exceeds the ~105 k-token pool above N ≈ 25. The scheduler caps the running set at about 25 and preempts the rest. Preempted sequences wait (and under recompute redo their prefill), so the run finishes in roughly two waves. Wall time grows faster than N while per-step batch size stops growing.
- Tests of the hypothesis against the log:
  - (i) running-set cap: N − preempted = 25 in both rows (B1-EXP-001).
  - (ii) wave model: a lower bound on wall time from the latency columns, TTFT + (G−1)·ITL per request (recon: bs48 ≈ 52 s), against the logged 151 s. A ratio of about 2–3 means requests did not all run at once.
  - (iii) ITL stops increasing above 25 (96.1 → 101.8 → 100.0 ms), consistent with a fixed running batch.
- Route 2: the verifier re-derives these from the CSV with its own code.

### B2-CALC-001: one change and its predicted effect (B2 propose)
Two candidates are computed; the answer picks one and labels its prediction CALCULATED with its model.
- **Option 1, cap concurrency** (`max_num_seqs` = 24, or admission control at 24 per L4). Model: identical requests run in waves of 24, each taking the measured bs24 wall time of 61.16 s. bs48 → 2 waves ≈ 122.3 s, so goodput 48·512/122.3 ≈ 201 tok/s against 162 measured (≈ +24%), with no preemption. Honest limit: at N=32 the model gives 61.16 + 36.30 (bs8 row) ≈ 97.5 s against 94.71 s measured, so the cap does not help there. This is reported, not hidden.
- **Option 2, fp8 KV cache** (halves bytes/token, so about 51 sequences fit and bs48 runs without preemption). Model: decode is memory-bound. ITL(N) ≈ a + b·N, fitted on the 4 unpreempted long rows. The KV part of b halves under fp8, and prefill time is extrapolated from the bs24 row. This rests on more assumptions (fit, fp8 quality not measured, L4 fp8 support taken from vendor documentation), so it would be the alternative, not the main pick.
- Recommendation planned: Option 1 as "the one change", because its prediction uses only measured rows. Option 2 is mentioned with its larger uncertainty.
- Check: wave arithmetic by hand in the notebook; the ITL fit (if used) cross-checked by a separate least-squares route.

### B3-CALC-001: the misread column and goodput (B3)
- Misread column: `reported_tok_s` counts prompt plus generated tokens: (P+G)·N / wall (A6). Re-tested on 13/13 rows, with the maximum absolute residual reported.
- Goodput, batch-24 long row (`bench_log.csv` data row 11: N=24, P=3584, G=512, wall 61.16 s, reported 1607.4):
  - Route A (from `wall_clock_s`): 24 × 512 / 61.16 = **200.9 tok/s**.
  - Route B (from `reported_tok_s`, without wall): 1607.4 × 512 / (3584 + 512) = **200.9 tok/s**.
  - Consistency bound (from the latency columns): N / ITL = 24 / 0.09607 s ≈ 250 tok/s is the decode-phase rate. It sits above goodput because wall time also includes prefill and scheduling. Reported as a bound, not as a third route.
- What the report should have said:
  - Long prompts give lower goodput (bs16: 163.9 vs 294.5 tok/s).
  - The best long-prompt goodput is about 201 tok/s at bs24; past about 25 concurrent 4k sequences goodput falls (bs48: 162.3 tok/s, not 3200).
  - Capacity must be planned on goodput at the workload's (P, G) mix and on the KV limit.
- Route 2: separate script plus the verifier. Every number in `answers.md` is asserted by a test.

### B4: confirming counter (no calculation)
Candidates (engine ASSUMED to be vLLM; each also named generically):
- `vllm:num_requests_running` (running-set gauge): expect a plateau at 25 during bs32/bs48 (with `num_requests_waiting` = N − 25 at peak), and = N for bs ≤ 24.
- `vllm:num_preemptions_total`: expect ≥ 7 and ≥ 23 (≥ because one sequence can be preempted more than once), and 0 for bs ≤ 24. This partly duplicates the log's `preempted_seqs` column.
- Prefill tokens processed (`vllm:prompt_tokens_total`): under recompute, expect more than N·3584 by about the recomputed contexts.

Planned pick: the running-requests gauge, because it tests the mechanism (a cap at ⌊pool/4096⌋ = 25) with information the log does not already contain. Final wording after B2.

## 4. Verification and tests

- Verifier: one blind research-verifier pass over B1–B3 claims (claim statements + CSV/spec paths only), same protocol as VER-001…007. The B2 mechanism is the claim it is asked hardest to break.
- Tests, `partB/tests/`: `kv_bytes_per_token` = 114,688 (and 344,064 without GQA); pool, tokens, sequences on hand values; decimal vs GiB; utilisation predictions per row; counter identity on all 13 rows; goodput routes A = B on row 11; wave-model numbers; one assertion per number quoted in `answers.md`. The spec values are parsed from `bench/model_spec.md`, not retyped, so a changed input changes the answer (useful in the live defense).
- Scripts (planned): `partB/scripts/capacity.py` (spec parsing, B1), `partB/scripts/bench_analysis.py` (log checks, B2 table, B3 goodput, wave model). Route 2: `partB/calculations/independent_check.py` (Fractions, log → capacity interval), sharing no code with the scripts.
- Ledger: new rows for B1a, B1b, B1-log check, B2 anomaly, B2 mechanism, B2 prediction (CALCULATED, never MEASURED), B3 counter identity, B3 goodput. E-011 and E-013 stay UNRESOLVED unless the work explains them.

## 5. Order and size

1. B1-CALC-001/002 + B1-EXP-001 (scripts, tests, notebook).
2. B3 (counter identity and goodput; needed to describe B2 on both counters).
3. B2-EXP-001 + B2-CALC-001.
4. B4 paragraph; `answers.md`.
5. Verifier pass, corrections, full test suite, report to the user. No commit without approval.

Estimate: about 1.5–2 h of work, matching the Phase 0 roadmap.
