# VER-006: blind verification of the A3 benchmark (A3-EXP-004) and E-041

- **Verifier:** research-verifier subagent, 2026-12-14. Read-only. It saved this report through the lead.
- **Brief:** claim statements C1–C10 with artifact paths only.
- **Withheld:** NOTEBOOK.md, EVIDENCE_LEDGER.md, AI_USAGE.md, the independent-route runs (A3-EXP-004c*), and
  earlier verification reports.
- **Verifier's own code:** regex CSV decoder, variant pipeline, article map, and bincount-weight bootstrap.
  None of the project's `a3_*`, `preprocess*` or `mojibake_check` code was imported. It read `preprocess.py` and
  `a3_bootstrap.py` only to look for bugs, and found none.
- **Scratch:** scripts `v1_build.py` … `v14.py` under the session scratchpad (`ver006/`). They are outside the repo,
  so the numbers below are the record.
- **Independence limit:** the tokenizer libraries themselves are shared. XLM-R was loaded through
  `tokenizers.Tokenizer.from_file` rather than transformers, but no slow XLM-R model file is cached offline and
  tiktoken is the only BPE engine available.

## Verdicts

| claim | verdict | verifier's evidence (own executed code) |
|---|---|---|
| C1 P totals (24 values) | CONFIRMED | All 24 identical. 64,768 rows of `per_sentence.csv` re-derived (bytes, graphemes, words, 3 token counts): 0 mismatches, 0 article-index mismatches. Alignment attack: digit-set overlap with English 0.969–0.995 aligned vs 0.046–0.066 shifted by one line; length correlation 0.912–0.931 vs ~0.09. Article attack: URL-slug words found in the article's English sentences for 72.2% of articles vs 6.8% shifted. |
| C2 parity + 95% CIs | CONFIRMED | All 21 points and 42 bounds match to 3 decimals. Every paired-difference CI excludes 0; the smallest single-replicate o200k−xlmr gap is 0.303. Seeds 1 and 2 move bounds by ≤ 0.004. |
| C3 specials, length, round-trip | CONFIRMED | Overhead gpt2 {0}, o200k {0}, xlmr {2} on every call. XLM-R maximum with specials is 127 tokens (cap 512). 0 tiktoken round-trip failures. No special-token strings in the text. |
| C4 denominators, ranking | CONFIRMED | eng/hin/tam/mal bytes, graphemes and words identical. Rankings by sentence and by word differ for all 3 tokenizers; they agree in 0.0000 / 0.0018 / 0.0000 of cluster replicates. Note: XLM-R's sentence totals for mal/ben/kan/tam lie within 2.1% of each other, so that order is fragile, though the disagreement is not. |
| C5 preprocessing < 2% | CONFIRMED | Maximum is 1.0815% (V0_raw, tel, xlmr, 40377 vs 39945); the next is S2 tel xlmr at 1.07%. XLM-R S3 = P and S4 = P in all languages, both as totals and sentence by sentence. |
| C6 E-041 | CONFIRMED | Token split identical in all 15 cells (e.g. gpt2 mar −92 = −80 + −12; xlmr exposed = 0). Text split identical; "exposed" counted directly. CSV attacks: every Indic line containing `"` is decoded; eng/kan quotations are real (no `""`); depth histogram ben 62×1 + 5×2, tam 59×1 + 1×2, tel 51×1 + 17×2, mar 64×1, mal 58×1. Re-escaping every decoded line reproduces the raw line (317/317). |
| C7 clustering | CONFIRMED WITH CORRECTION (wording) | Seed 20261214 reproduces median 1.160, range 1.116–1.300. Seeds 1–5: medians 1.161–1.187, minima 1.055–1.106, maxima 1.284–1.316. All 21 cells > 1 in every seed. The range endpoints depend on the seed. |
| C8 mojibake | CONFIRMED WITH CORRECTION (repair assumption) | Only hit in the 8 files: mar devtest-0520, 4 × U+00E2 U+20AC and 2 × U+FFFD (cp1252 mojibake of “ ”). Token effect, as-is minus repaired: curly 4/4/4; ASCII 8/4/4; deletion 12/8/8 (0.0216% xlmr). "< 0.011%" holds only for the curly or ASCII repair. |
| C9 XLM-R ZWNJ/ZWJ | PARTLY | 291/155/250 count sentences changed by the normalizer *for any reason*. ZWNJ/ZWJ-specific: kan 289, tel 139, mal 250. Telugu has no ZWJ; its 16 other sentences change through ZWSP or ²/½/¾. Removing ZWNJ/ZWJ before XLM-R would change its totals by −78 (kan), −17 (tel) and −158 (mal) tokens. |
| C10 per-word identity | CONFIRMED | Departures identical for all 3 tokenizers (hin −14.59% … mal +46.75%). Word-definition attack: `str.split`, `\S+` and `split(' ')` give identical results. Letter/mark/number runs move departures ≤ 2.8 pts; punctuation-as-words ≤ 5.4 pts. Signs never change, and the o200k per-word ranking is unchanged. |

**Method attacks with no defect found:**
- no non-ASCII edge whitespace left in P;
- trim touches only U+0020;
- percentile method is numpy's linear default;
- argsort is stable;
- the pairing is real: one draw matrix is used for all cells.

**Discrepancies:** C9 wording (kan 289, tel 139), C8 repair dependence, C7 seed-dependent range.
There are no numerical discrepancies in C1–C6 or C10.

**Examiner questions most likely to break a claim, ranked by the verifier:**
1. C9: "Are all 155 Telugu changes ZWNJ?" No, 139 are.
2. C8: "Which repair did you assume?"
3. C7: "Re-run with another seed."
4. C4: XLM-R's sentence order is fragile.
5. C10: "Use a different word definition."

## Lead re-check of the verifier's corrections (own code, 2026-12-14)

The checks used `a3_benchmark.load_tokenizers` / `normalize`, `preprocess.apply_variant`, and `a3_bootstrap.draw_weights`
plus `numpy.percentile`. The commands are in the NOTEBOOK VER-006 entry.

| item | verifier | lead re-derivation | agree |
|---|---|---|---|
| C9 ZWNJ/ZWJ sentences (kan, tel, mal) | 289 / 139 / 250 | 289 / 139 / 250 (of 291 / 155 / 250 changed) | yes |
| C8 curly / ASCII / delete (gpt2, o200k, xlmr) | 4/4/4, 8/4/4, 12/8/8 | 4/4/4, 8/4/4, 12/8/8; max shares 0.0108%, 0.0108%, 0.0216% | yes |
| C7 width ratio, seeds 20261214, 1–5 | median 1.160, 1.187, 1.161, 1.168, 1.166, 1.172; minima 1.116, 1.106, 1.079, 1.095, 1.055, 1.099 | identical to 3 decimals for all six seeds | yes |

## Resulting ledger action

- E-041, E-042, E-043 and E-016 become VERIFIED.
- E-042's clustering sentence is reworded: median about 1.16; every cell > 1 under six seeds; range endpoints seed-dependent (about 1.06–1.32).
- E-044 becomes VERIFIED with the repair named as ASSUMED (ASCII quotes), alternatives stated.
- E-045 becomes VERIFIED with the corrected counts.
