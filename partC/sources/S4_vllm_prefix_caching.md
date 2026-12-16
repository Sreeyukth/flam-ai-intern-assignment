# S4: vLLM automatic prefix caching (fetched 2026-12-14)

Fetched by a web-fetch subagent; quotes below are the subagent's verbatim extracts from the two pages. Both
pages carry a "latest developer preview" banner, so they describe the development branch, not a pinned
release. The production engine and version are ASSUMED (vLLM, version unknown; Part B E-064 context).

| page | URL | footer date |
|---|---|---|
| design | https://docs.vllm.ai/en/latest/design/prefix_caching.html | June 23, 2026 |
| feature | https://docs.vllm.ai/en/latest/features/automatic_prefix_caching.html | December 12, 2026 |

## What the pages say

- Reuse across requests (feature): "so that a new query can directly reuse the KV cache if it shares the same
  prefix with one of the existing queries". Design: "we cache the kv-cache blocks of processed requests" and
  "reuse these blocks when a new request comes in with the same prefix as previous requests".
- Prefill skipped (feature): "allowing the new query to skip the computation of the shared part." and "APC only
  reduces the time of processing the queries (the prefilling phase)".
- Enabling (feature): "Set `enable_prefix_caching=True` in vLLM engine to enable APC." No default is stated.
- Granularity (design): "We only cache full blocks." Feature: "APC reuses only the longest run of full blocks at
  the start of the prompt that is already cached." "Each block's hash covers every token before it, so a prompt
  that differs at one token recomputes that block and every block after it."
- Duplicates (design): "we will have duplicated blocks for the hash key E-H. This duplication will be
  eliminated when the request is freed."
- Eviction (design): LRU over the free queue.
- No gain (feature) "when vLLM spends most of the time generating answers" or when "new queries do not share
  the same prefix with any of existing queries."

## What it establishes for Part C

A static style prompt placed at the very start of every request (instruction + fixed few-shot examples, before
any user-specific text) is the case APC is built for: its full blocks can be reused and its prefill skipped.
The pages do not state that the shared prefix occupies KV memory only once across all concurrent requests
(they describe duplicates in some cases), and they give no default for the flag. So the concurrency cost of
prompting computed in C-CALC-001 (no sharing) is an upper bound, and how much APC recovers is UNKNOWN until
measured on the production engine.

## Limitations

Developer-preview docs; engine version in production unknown; not measured by us.

## Addendum (2026-12-14, C-FIX-001): shared blocks are reference-counted

The paragraph above says the pages "do not state that the shared prefix occupies KV memory only once". The
design page does state it; the first reading missed it (VER-010 E-068). Quotes from
https://docs.vllm.ai/en/latest/design/prefix_caching.html, fetched 2026-12-14 with `curl -L` (140,732 bytes,
sha256 096c6427447aac0703145ca09833f3929eb78d23034c898f90404ed46ca10534; the first fetch, without `-L`,
returned an empty file and was discarded):

- block field `ref_cnt`: "The number of requests using this block now."
- on a cache hit: "It increases the reference count of the computed block by one".
- worked example: "Block 0 and 1 are not added to the free queue because they are being used by Request 1."
- duplicates are transient: "This duplication will be eliminated when the request is freed."

Applicability: with APC enabled and a byte-identical per-language prefix, the prefix's full blocks are held
once across concurrent requests, so most of the few-shot KV cost computed without sharing is probably
recovered. Limits: not measured; the production engine and its version are unknown; partial last blocks are
not shared; no default for `enable_prefix_caching` is stated.
