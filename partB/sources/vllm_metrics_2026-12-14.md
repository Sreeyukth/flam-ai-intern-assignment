# vLLM Prometheus metric names: source record for B4

Fetched 2026-12-14 by a web-fetch subagent; all three pages returned HTTP 200. No commit SHA was visible
for the main-branch file or the docs page, so "main" and "latest" mean their state on that date. The v0.6.6
file is pinned by its tag in the URL. Quotes are verbatim from the pages unless marked [summary], which means
the line came from the fetch tool's summary of a truncated page and was not seen verbatim.

The serving engine is not named in `bench/model_spec.md`. vLLM is ASSUMED because the spec's config names
(`max_model_len`, `gpu_memory_utilization`) are vLLM's engine arguments, and its column definitions
(`preempted_seqs`: "sequences the scheduler preempted at least once"; `kv_cache_util`: "peak KV cache block
utilization") use paged-KV and preemption terms.

## 1. Current engine (V1), main branch
URL: https://raw.githubusercontent.com/vllm-project/vllm/main/vllm/v1/metrics/loggers.py

| metric (name in code) | type | help string (verbatim) |
|---|---|---|
| `vllm:num_requests_running` | Gauge | "Number of requests in model execution batches." |
| `vllm:num_requests_waiting` | Gauge | "Number of requests waiting to be processed." |
| `vllm:num_preemptions` | Counter | "Cumulative number of preemption from the engine." |
| `vllm:kv_cache_usage_perc` | Gauge | "KV-cache usage. 1 means 100 percent usage." |
| `vllm:prompt_tokens` | Counter | "Number of prefill tokens processed." |

- Preemption increment, verbatim (logging logger): `self.num_preemptions += scheduler_stats.num_preempted_reqs`.
  Prometheus increment [summary]: `self.counter_num_preempted_reqs[engine_idx].inc(scheduler_stats.num_preempted_reqs)`.
- Running gauge source [summary]: `self.gauge_scheduler_running[engine_idx].set(scheduler_stats.num_running_reqs)`.
- `vllm:kv_cache_usage_perc` is a plain gauge set to the current value; no peak metric exists.
- No swapped-requests metric.
- The name in code has no `_total`. prometheus_client Counters are exposed with a `_total` sample suffix, so a
  scrape shows `vllm:num_preemptions_total`. That suffix is library behaviour, not stated on these pages.

## 2. Older engine (V0), tag v0.6.6
URL: https://raw.githubusercontent.com/vllm-project/vllm/v0.6.6/vllm/engine/metrics.py

| metric (name in code) | type | help string (verbatim) |
|---|---|---|
| `vllm:num_requests_running` | Gauge | "Number of requests currently running on GPU." |
| `vllm:num_requests_waiting` | Gauge | "Number of requests waiting to be processed." |
| `vllm:num_requests_swapped` | Gauge | "Number of requests swapped to CPU." |
| `vllm:gpu_cache_usage_perc` | Gauge | "GPU KV-cache usage. 1 means 100 percent usage." |
| `vllm:num_preemptions_total` | Counter | "Cumulative number of preemption from the engine." |
| `vllm:prompt_tokens_total` | Counter | "Number of prefill tokens processed." |

- Preemption increment, verbatim: `self._log_counter(self.metrics.counter_num_preemption, stats.num_preemption_iter)`.
- Running gauge source, verbatim: `self._log_gauge(self.metrics.gauge_scheduler_running, stats.num_running_sys)`.

## 3. Docs, latest
URL: https://docs.vllm.ai/en/latest/usage/metrics.html ("General Metrics" table). Lists the V1 names above,
plus two histograms:

| metric | type | help string (verbatim) |
|---|---|---|
| `vllm:request_num_preemptions` | Histogram | "Histogram of the number of times a request was preempted." |
| `vllm:request_prefill_kv_computed_tokens` | Histogram | "Histogram of new KV tokens computed during prefill (excluding cached tokens)." |

## What this record supports
- `vllm:num_requests_running` has the same name in V0 and V1. Its meaning shifted: "running on GPU" (V0) to
  "in model execution batches" (V1), which may include requests still in prefill.
- The preemption counter is exposed as `vllm:num_preemptions_total` in both versions, but named
  `vllm:num_preemptions` in V1 code and in the V1 docs table.
- The counter counts preemption events (V1: summed `num_preempted_reqs` per scheduler step). The CSV's
  `preempted_seqs` counts sequences preempted at least once. So the counter can exceed `preempted_seqs` when a
  sequence is preempted more than once.
- Not established here: whether `vllm:prompt_tokens` or `vllm:request_prefill_kv_computed_tokens` include
  tokens recomputed after a preemption. That would need the scheduler or output-processor code, or a test run.

## Addendum (VER-009, verifier's own source reading; not re-checked by the lead)
The verifier fetched V1 `scheduler.py` and reports: `get_request_counts()` returns `len(self.running)`, which
`make_stats` passes on as `num_running_reqs`. A waiting request joins `self.running` as soon as any prefill
chunk is scheduled, and a preempted request returns to `waiting`. If correct, the V1 running gauge counts
partly prefilled and recomputing requests, and not preempted requests still queued. The docs page also says
"Counters and gauges are quantized to engine steps."

## Addendum 2: engine arguments (fetched 2026-12-14 by a web-fetch subagent, HTTP 200)
- main, `vllm/config/scheduler.py` (verbatim): `max_num_seqs: int = Field(default=DEFAULT_MAX_NUM_SEQS, ge=1)`;
  docstring "Maximum number of sequences to be processed in a single iteration." A related field
  `max_num_active_seqs` ("Maximum number of requests the scheduler admits into RUNNING.") says "`max_num_seqs`
  sizes the model runner (per-request buffers and CUDA graph capture) and is also the default admission limit."
- main, `vllm/engine/arg_utils.py` (verbatim): `max_num_seqs: int | None = None`;
  `gpu_memory_utilization: float | None = CacheConfig.gpu_memory_utilization`;
  `max_model_len: int = ModelConfig.max_model_len`. The effective default for `max_num_seqs` is set at runtime by
  usage context and hardware; the thresholds were only in the fetch tool's summary and are not relied on.
- v0.6.6, `vllm/engine/arg_utils.py` (verbatim): `parser.add_argument('--max-num-seqs', type=int,
  default=EngineArgs.max_num_seqs, help='Maximum number of sequences per iteration.')`; default set in
  `__post_init__`: `self.max_num_seqs = 256 if not envs.VLLM_USE_V1 else 1024`. Also `'--max-model-len'` and
  `'--gpu-memory-utilization'` ("The fraction of GPU memory to be used for the model executor ...").
- What this supports: the spec's `max_model_len` and `gpu_memory_utilization` are vLLM engine-argument names
  (the basis of the ASSUMED engine), and a concurrency cap is set with `max_num_seqs` (`--max-num-seqs 24`).
