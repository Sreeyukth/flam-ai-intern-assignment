# A4: Indic tokenizer cost memo (replaces REPORT_v0 §1)

Bracketed IDs are VERIFIED rows of `reports/EVIDENCE_LEDGER.md`; other statuses are named inline.
Recommendation and metric are judgment.

**Recommendation.** Keep Indic traffic on FLM-4B, and budget nothing like 6× for Hindi, until FLM-4B's
tokenizer is measured.
1. Get FLM-4B's tokenizer, add a loader to the A3 harness and measure its parity on the A1 corpus.
2. Budget content tokens per language from that parity; check it on consented real chat samples.
3. Route a language to a specialised model only if its tokenizer's paired interval shows lower
   parity and its outputs pass a quality evaluation (none was run here).

**Corrected headline [E-042].** Content tokens for the same 1,012 FLORES-200 devtest sentences as a
ratio of totals to English (27,044 / 26,873 / 30,661 tokens for gpt2 / o200k_base / XLM-R). Ranges
are 95% intervals for the corpus ratio (281 articles resampled), not for single requests; one
translation per sentence leaves translator variation unsampled.

| language | o200k_base | XLM-R |
|---|---|---|
| Hindi | 1.572 (1.554–1.590) | 1.247 (1.233–1.260) |
| Marathi | 1.813 (1.793–1.833) | 1.209 (1.196–1.222) |
| Bengali | 1.708 (1.688–1.727) | 1.361 (1.347–1.376) |
| Kannada | 1.968 (1.944–1.992) | 1.352 (1.335–1.369) |
| Tamil | 1.977 (1.951–2.002) | 1.340 (1.324–1.356) |
| Telugu | 1.926 (1.900–1.953) | 1.303 (1.285–1.320) |

Most of REPORT_v0's gap is gpt2's: it puts Hindi at 7.42 (REPORT_v0: 5.89) and Tamil at 15.53,
spending 0.98–1.00 tokens per byte on Dravidian text. The script does not set the cost: Hindi
needs 1.25× or 7.42× English's tokens, depending on the tokenizer.

Translation holds content roughly fixed (assumed), so use the parallel ratio. The pooled per-word
ratio is parity × (English words ÷ language words): for every tokenizer it understates Hindi by 14.6%
and overstates the other five by 12.4% to 36.0% [E-016]. fertility.py's three smaller flaws each move
the Hindi ratio by at most 3.13% (gpt2, 10-line samples) [E-008, E-009, E-014]. Our seven
preprocessing variants change any total by at most 1.08% [E-043].

Tokens are one input to cost, alongside prefill, decode, batching and KV-cache limits. These are
content tokens: XLM-R adds 2 special tokens per sequence, chat templates more. Same-language
replies plausibly inherit the ratio (hypothesis). On average a context window holds 1/parity as much
FLORES-like content (calculated from E-042): Tamil under o200k_base, 1/1.977 = 0.51.

XLM-R is a reference only: its fast tokenizer turns every ZWNJ/ZWJ into a space (289 Kannada,
139 Telugu and 250 Malayalam sentences), at most 0.38% of its totals [E-045].

**Biggest caveat.** None of the three is FLM-4B's tokenizer. Their vocabularies (50,257 / 200,019 /
250,002) bracket its 128k, but their ratios run from 1.21× to 15.53×, and three tokenizers cannot
place FLM-4B on that range. FLORES is edited prose; chat (code-mixing, romanized Hindi) is untested.
Also: Marathi line devtest-0520 is mojibake, left unrepaired, at most 12 tokens under three trial
repairs [E-044]; IndicBERT is not in these numbers (gated at the time).

**Metric to monitor.** Per language, content tokens per UTF-8 byte of user input under the
production tokenizer, pooled weekly against that language's FLORES value; alarm on a move above 10%
(threshold assumed). It depends on language detection, which may file romanized Hindi as English,
and misses users spending more bytes on the same meaning.
