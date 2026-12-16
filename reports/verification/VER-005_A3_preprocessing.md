# VER-005: A3 preprocessing claims C1–C5 (blind Research Verifier)

Date: 2026-12-14. Brief: claim statements and artifact paths only (raw corpus, `partA/scripts/preprocess.py`,
cached tokenizers); the notebook, design doc, ledger and A3 results were withheld until the verifier
finished its own derivations. The verifier is read-only, so the lead saved its report text below,
abridged only in layout. The verifier's scratch scripts (c1.py … c5b.py) were in the session scratchpad
and are not part of the submission.

Environment: `submission/.venv` (transformers 5.27.1, tokenizers 0.23.3, regex 2026.12.10, unicodedata
15.0.0), `HF_HUB_OFFLINE=1`, `TIKTOKEN_CACHE_DIR=submission/.cache/tiktoken`.

| Claim | Ledger | Verdict |
|---|---|---|
| C1 CSV escaping is serialization; 23 lines escaped twice | E-034, E-036 | CONFIRMED (wording fix) |
| C2 edge spaces; only non-commuting pair | E-037 | CONFIRMED-WITH-CORRECTION |
| C3 tokenizer-native normalization | E-038 | CONFIRMED (incomplete list) |
| C4 Telugu ZWSP and graphemes | E-040 | CONFIRMED-WITH-CORRECTION |
| C5 byte-BPE examples | E-039 | CONFIRMED-WITH-CORRECTION |

## C1. CSV double escaping: CONFIRMED

Method: did not use `is_csv_escaped`. Its own full-match regex `"((?:[^"]|"")*)"\Z` plus ≥1 `""`, each
decode step by `csv.reader` (delimiter `\x1f`, absent from all files, `strict=True`).
- Quote-bearing lines = escaped lines: mar 64 = 64, ben 67 = 67, tam 60 = 60, tel 68 = 68, mal 58 = 58.
- Depth: ben {0:945, 1:62, 2:5}; tam {0:952, 1:59, 2:1}; tel {0:944, 1:51, 2:17}; mar {1:64}; mal {1:58};
  eng, hin, kan all 0. Depth 2 on 23 lines; none deeper.
- Quote count = English: 0/23 after one decode, 20/23 after full decoding.
- Its decoder = the artifact's `csv_decode` on all 8 files; `csv_decode` leaves all 1012 eng/hin/kan lines unchanged.
- Blind `csv.reader` on every line (delimiter `\x1f`, default `strict=False`): eng 7 lines (1, 47, 87,
  145, 161, 243, 244), hin 0, kan 12.

Attacks:
1. *Genuine nested quotation?* Depth-2 lines open with 7 quotes (tel line 1
   `"""""""ఇప్పుడు…,"""" అని ఆయన అన్నారు."""`), exactly what escaping `"X," Y.` twice produces. In eng and
   kan, never escaped, the longest run of quotes is 1. Hundreds of lines with a comma but no quote are
   not wrapped (mar 496, ben 488, tel 593): quoting was triggered only by `"`, which fits a
   minimal-quoting writer with a non-comma delimiter.
2. *Is 20/23 chance?* The depth-1 rate after decoding is similar (mar 60/64, ben 49/62, tam 53/59,
   tel 39/51, mal 52/58 = 253/294 = 86%; depth 2: 87%). The 3 misses are content: tel 667 English uses
   curly quotes; tel 87 and 188 differ in translation.
3. *Weakness.* "0 after one decode" is near-automatic: after one decode a depth-2 line holds 2f + 2
   quotes, matching English only if 2f + 2 = e. Do not present it as strong evidence.
4. *Settings.* With `strict=True`: eng 3 changed + 4 errors, kan 2 changed + 10 errors. With the default
   comma delimiter, about 600 lines per language "change" because the reader splits at commas.

Fix: state the csv settings; do not lean on 0/23. Proposed status E-036: VERIFIED-eligible.

## C2. Edge spaces, operation order: CONFIRMED-WITH-CORRECTION

| | eng | hin | mar | ben | kan | tam | tel | mal |
|---|---|---|---|---|---|---|---|---|
| raw lines ending in a space | 0 | 16 | 182 | 0 | 73 | 0 | 22 | 0 |
| after full decoding | 0 | 16 | 192 | 15 | 73 | 12 | 24 | 6 |

- Hidden inside quotes: mar 10, ben 15, tam 12, tel 2, mal 6; no leading spaces hidden.
- No non-ASCII whitespace anywhere; `str.strip()` = `strip(' ')` on every line. One edge format
  character: ben line 444 starts with a ZWNJ (raw and decoded).
- All five operations re-implemented; 10 pairs on 8 files: only csv_decode × trim_edges differs (45 lines:
  mar 10, ben 15, tam 12, tel 2, mal 6); over 120 orderings, the same 45 lines have >1 output.
  `apply_variant` with all ops = its own composition.
- Padding ruled out: runs mostly 1 (mar {1:180, 2:10, 3:1, 4:1}, kan {1:63, 2:8, 3:2}, tel {1:21, 2:3});
  mar 192 lines, 109 distinct lengths (50 to 356); of 300 padded positions, 264 have a trailing space in
  one language only, none in more than 3.
- Not general: on synthetic text, `remove_zwsp` × `collapse_spaces` fails to commute (`"a ⟨ZWSP⟩ b"`), and
  so does csv_decode × trim_edges on `' """a"" b" '`.

Fix: "only non-commuting pair **on these 8 devtest files**"; optionally note the ben 444 ZWNJ.
Proposed status E-037: VERIFIED-eligible after the wording fix.

## C3. Tokenizer-native normalization: CONFIRMED (incomplete)

1. The normalizer maps U+200B, U+200C, U+200D, U+00A0, U+0009, U+3000 to a space; the pre-tokenizer is
   WhitespaceSplit + Metaspace (prepend always), matching tokenizer.json.
2. Independent route: base64-decoded `precompiled_charsmap` from tokenizer.json, walking the darts-clone
   trie in its own code: U+200B, U+200C, U+200D, U+00A0, U+0009, U+FEFF → U+0020; U+0958 → U+0915 U+093C;
   U+0020 and U+2060 have no entry.
3. All 8 files, raw and decoded: trim, collapse and trim+collapse change XLM-R content-token counts by 0,
   with identical ID sequences on 8096/8096 lines; `tokenizers.Tokenizer.from_file` gives the same IDs as
   transformers on 8096/8096.
4. tiktoken gpt2/o200k_base round-trip 16,192/16,192 strings, plus synthetic NFC/NFD pairs and NBSP;
   NFC-distinct inputs get distinct IDs.

Gaps: the slow SentencePiece path is UNTESTED (`sentencepiece.bpe.model` not cached). ZWSP removal is not
neutral for XLM-R: tel −4 tokens; eng, hin, tam 0 (their ZWSPs sit next to spaces).
Fix: list ZWJ, NBSP, tab and U+FEFF too. Proposed status E-038: VERIFIED-eligible, slow path a limitation.

## C4. Telugu ZWSP: CONFIRMED-WITH-CORRECTION

- 19 U+200B; preceded by VIRAMA 17, VOWEL SIGN AA 1, VOWEL SIGN I 1.
- `\X` count 76,602 → 76,568 (−34); same on decoded + NFC text. Per ZWSP: 15 × −2 (virama + consonant:
  KA 3, LA 8, NA, TA, TTA, VA), 4 × −1. Total −34 = −19 − 15. eng −2, hin −2, tam −10 (no merges).
- Calculated, not run: the merges come from GB9c (added in Unicode 15.1, implemented by this regex);
  under pre-15.1 rules removal gives −19.

Fix: "−34 under Unicode 15.1+ rules; −19 under pre-15.1"; segmentation changes only for the 15
virama + consonant cases; rendering stays a HYPOTHESIS. Proposed status E-040: VERIFIED-eligible.

## C5. Byte-BPE examples: CONFIRMED-WITH-CORRECTION

- o200k: `" సినిమా నుండి"` = 2 tokens [59409, 97530]; `"సినిమా నుండి"` = 5 [7647, 8613, 24421, 1569, 97530].
  From tel line 24. Stripping leading spaces raises o200k tokens on 7 of 11 tel lines (net +8) and 5 of
  13 kan lines (net +2).
- gpt2 Hindi: +2 only with precomposed U+095B (NFC decomposes it, a composition exclusion); 0 with the
  decomposed form; o200k 0 in all cases. The probe string had a Latin `e` (typo for U+0947).

Fix: give the Hindi example as code points; fix the `e`. Proposed status E-039: VERIFIED-eligible as examples.

Side observation (verifier, outside the brief; not used by the lead): corpus-level NFC token deltas
gpt2 / o200k: hin +221 / −29, ben +1323 / +419, kan −39 / −18, tel −15 / −8, tam −6 / −4, mal −12 / −4.

## Lead re-check (executed by the lead, own code, before entering anything)

| verifier finding | lead result |
|---|---|
| blind csv.reader, `strict=False`: eng 7, kan 12 changed | eng 7 / 0 errors, kan 12 / 0 errors |
| `strict=True`: eng 3 + 4 errors, kan 2 + 10 errors | eng 3 + 4, kan 2 + 10 |
| ben devtest-0444 starts with ZWNJ; only such line | U+200C; 1 line in all 8 files |
| XLM-R maps U+200D, U+00A0, tab, U+FEFF to space; U+2060 kept | all four → `a b`; U+2060 kept |
| XLM-R S5 − P: tel −4; eng, hin, tam 0 | tel −4 over 17 sentences; eng/hin/tam +0 |
| GB9c active in this `regex` | `క్ష` = 1 cluster; with ZWSP = 3 |
| Hindi probe typo | confirmed; fixed to U+0947, re-run as A3-EXP-002-r4 (+2 unchanged) |

Not re-checked and not entered: the verifier's corpus-level NFC deltas (benchmark territory) and the
"7 of 11 tel lines" leading-space count. The pre-15.1 figure (−19) is CALCULATED from UAX #29, not run.

Actions taken: wording fixes in `A3_DESIGN.md`; tests pin the csv settings, the extra XLM-R mappings and
the tel −4; invisible characters in source replaced by `\uXXXX` escapes (the defense risk the verifier
raised under C5); prediction 5 in the design withdrawn as already refuted.
