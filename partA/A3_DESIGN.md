# A3 experimental design (methodology approved by the user on 2026-12-14 with refinements; the benchmark has not run)

> **Status update 2026-12-16 (PROC-007).** This document is kept as frozen before the benchmark ran (title and §8 predictions as written). The benchmark has since run: A3-EXP-004a/b, headline E-042, per-word distortion E-016; the §8 predictions are scored in NOTEBOOK "A3-EXP-004: full tokenizer benchmark (results)". IndicBERT, excluded here, was run later on branch `experiment/indicbert` (A3-EXP-005, E-080). Index: `submission/README.md`.

Evidence: A3-EXP-003 (`results/A3-EXP-003/audit/audit.json`, preprocessing audit, no tokenizer) and
A3-EXP-002-r5 (`results/A3-EXP-002-r5/probe/probe.json`, tokenizer mechanism probe on hand-made pairs and
two example sentences per operation and language; no corpus-level token totals). Machine-readable spec:
`config/a3_spec.json`. Code: `scripts/preprocess.py` (operations), tests: `tests/test_a3_preprocess.py`.
Ledger IDs in brackets; statuses as in `reports/EVIDENCE_LEDGER.md`. The preprocessing findings E-034 and
E-036 to E-040 passed the blind check VER-005 (`reports/verification/VER-005_A3_preprocessing.md`) and are
VERIFIED within the scope stated here; HYPOTHESIS marks what no run has tested.

## 1. What the corpus files are

- `raw/<lang>.devtest`: UTF-8, LF line ends, 1012 lines, one sentence per line, no header, no IDs.
  Line *n* is the same sentence in every language (FLORES README: "same order for each language").
  Sentence ID used here: `devtest-NNNN` = 1-based line number.
- `raw/metadata_devtest.tsv`: header + 1012 rows, 5 tab-separated columns (URL, domain, topic,
  has_image, has_hyperlink), same order. 281 distinct URLs; each article's sentences are contiguous;
  article sizes: 1 article of 1 sentence, 49 of 2, 85 of 3, 75 of 4, 68 of 5, 3 of 6 [E-035].
- The sentence files are plain text, not CSV. But in five languages the text inside a line carries CSV
  quoting (section 2.1).

## 2. Preprocessing audit (A3-EXP-003)

Counts are at each operation's position in the design (variant without it → with it; collapse and
ZWSP: P → P plus the operation). Net code points (cp) are negative when the operation removes text.
Every operation keeps the sentence count and order.

| operation | class | eng | hin | mar | ben | kan | tam | tel | mal |
|---|---|---|---|---|---|---|---|---|---|
| csv_decode: sentences / net cp | serialization correction | 0 | 0 | 64 / −281 | 67 / −349 | 0 | 60 / −275 | 68 / −436 | 58 / −253 |
| nfc: sentences / net cp (cp touched) | Unicode normalization | 0 | 93 / +122 (368) | 0 | 609 / +1349 (4191) | 7 / −13 (35) | 2 / −2 (6) | 1 / −5 (15) | 4 / −4 (12) |
| trim_edges: sentences / net cp | whitespace normalization | 0 | 18 / −21 | 194 / −213 | 15 / −15 | 83 / −100 | 12 / −14 | 32 / −38 | 6 / −9 |
| collapse_spaces: sentences / net cp | whitespace normalization | 0 | 6 / −6 | 57 / −79 | 71 / −80 | 208 / −377 | 74 / −98 | 136 / −238 | 54 / −68 |
| remove_zwsp: sentences / net cp | invisible-character removal | 1 / −2 | 1 / −2 | 0 | 0 | 0 | 5 / −10 | 17 / −19 | 0 |

Bytes, graphemes and whitespace-word changes per operation are in `audit.json`. Two of them change a
denominator: csv_decode removes whitespace "words" that were a lone quote (mar −10, ben −15, tam −12,
tel −2, mal −6), and remove_zwsp removes 34 graphemes in tel for 19 ZWSPs (section 2.5).

### 2.1 CSV quoting: a serialization artifact [E-034, E-036]

Evidence that the doubled quotes are how the line was stored, not what the translator wrote:
- In mar, ben, tam, tel and mal, the lines carrying an ASCII `"` are exactly the RFC-4180-escaped lines
  (wrapped in `"`, every inner quote doubled), and no other line is wrapped. This is what a CSV/TSV
  writer does when it quotes only the fields that contain a quote character.
- Python's `csv` module, given one escaped line, returns the same text as one decode step on all
  317 escaped lines.
- After a full decode, the quote count equals the English line's in mar 60/64, ben 54/67, tam 54/60,
  tel 53/68, mal 52/58. ("0 before decoding" is not evidence: an escaped line always holds 2f + 2 quotes.) In the remaining lines the
  translation has more or fewer quotation marks than the English (interpretation: a translation choice;
  not checked line by line).
- **23 lines were escaped twice** (ben 5, tam 1, tel 17). After one decode they are still a valid
  escaped field, and they open with 7 quotes (tel devtest-0001 `"""""""ఇప్పుడు…`), which is exactly what escaping
  `"X," Y.` twice produces. After full decoding their quote count matches English in 20/23, the same rate
  as depth-1 lines (253/294 = 86%). `csv_decode` therefore decodes until the line is no longer escaped. The
  maximum depth is 2. In eng and kan, which were never escaped, no line contains `""` at all.
- English (64 quote lines), Kannada (65) and Hindi (curly quotes only) carry genuine quotes and are left
  alone. Decoding every line with Python's `csv.reader` (default `strict=False`, a delimiter absent from
  the text) would wrongly alter 7 English and 12 Kannada lines that start with a genuine quotation (with
  `strict=True`: 3 + 4 errors and 2 + 10 errors). So the rule only decodes lines that are exactly
  RFC-4180-escaped.

Examples (all from `audit.json`; `␠` marks an edge space or a run of spaces):

| lang | ID | before | after |
|---|---|---|---|
| mar | devtest-0005 | `"डॅनीयस म्हणाले, ""आत्ता सध्या …` | `डॅनीयस म्हणाले, "आत्ता सध्या आ…` |
| tel | devtest-0001 (depth 2) | `"""""""ఇప్పుడు మావద్ద 4 నెలల వయస్సు …` | `"ఇప్పుడు మావద్ద 4 నెలల వయస్సు …` |
| tam | devtest-0001 | `"""எங்களிடம் இப்போது␠␠4-மாத-வயது…` | `"எங்களிடம் இப்போது␠␠4-மாத-வயது…` |

### 2.2 NFC [E-031]

NFC produces canonically equivalent Unicode text. It is used to standardize representation, but visual
rendering equivalence has not been independently tested across the selected scripts and fonts. It changes
code-point counts in different directions by script.
- hin (122 nukta letters in 92 sentences) and ben (1,373 nukta letters) get *longer*: these precomposed letters are
  Unicode composition exclusions, so NFC splits them into base + nukta (e.g. hin devtest-0006
  U+095B → U+091C U+093C; ben devtest-0001 U+09DF → U+09AF U+09BC). Hindi line 330 is also reordered, and 24 Bengali two-part vowel signs compose (1,373 − 24 = +1,349 cp).
- kan, tam, tel and mal get *shorter*: NFC merges two-part vowel signs into one code point
  (kan devtest-0215 U+0CC6 U+0CC2 U+0CD5 → U+0CCB; tam devtest-0103 U+0BC6 U+0BBE → U+0BCA;
  tel devtest-0855 U+0C46 U+0C56 → U+0C48; mal devtest-0369 U+0D47 U+0D3E → U+0D4B).
- Grapheme and word counts are unchanged in every language.

### 2.3 Edge spaces: not record padding, not serialization [E-037]

- Every edge whitespace character is an ASCII space (no NBSP or other whitespace). English has none in
  1012 lines. One invisible non-whitespace edge character exists: ben devtest-0444 starts with a ZWNJ,
  which `trim_edges` keeps.
- Fixed-width padding would put padded lines at one or a few lengths. Instead the lines with a trailing
  space have almost all-different lengths (mar: 192 lines, 109 lengths; kan: 73 lines, 59 lengths).
  Trailing runs are mostly 1 space (mar 180 of 192) and follow sentence-final punctuation (mar: 187 of
  192 after `.`; hin: 16 of 16 after `”`). This looks like typing residue, which is a measured pattern,
  not a proven cause.
- **Some edge spaces were hidden inside CSV quoting.** Decoding exposes trailing spaces in ben 15,
  tam 12, mal 6, mar +10 and tel +2 lines. This is why `csv_decode` and `trim_edges` do not commute (on
  these 8 files the only non-commuting pair; after decoding, all 24 orders of the other four operations
  give identical text), and why `csv_decode` runs first. On other text `collapse_spaces` and
  `remove_zwsp` would not commute either (`"a ⟨ZWSP⟩ b"`), which is why the order is fixed in code.
- Examples: mar devtest-0003 `…संबध नाही.␠` → `…संबध नाही.`; tel devtest-0024 `␠సినిమా నుండి…` →
  `సినిమా నుండి…`; mal devtest-0047 `…പറഞ്ഞു.␠␠␠␠` → `…പറഞ്ഞു.`

### 2.4 Repeated spaces

Interior runs of 2+ ASCII spaces after trimming: hin 6 sentences (6 runs), mar 57 (77), ben 71 (79),
kan 208 (352), tam 74 (80, including one run of 19 spaces), tel 136 (230), mal 54 (64); eng 0.
Examples: kan devtest-0001 `ಈಗ␠␠ಡಯಾಬೆಟಿಕ್`; mal devtest-0042 `802.11എൻ␠␠സ്റ്റാൻഡേർഡ്`. Kept in the primary
pipeline (your decision 4) and collapsed only in S4.

### 2.5 Zero-width characters [E-040]

- U+200B ZWSP: eng 2, hin 2, tam 10, tel 19; none elsewhere. In eng, hin and tam they come in pairs right
  after a space (eng devtest-0683 `The AI ⟨ZWSP⟩⟨ZWSP⟩system`), which looks like editing residue.
- In tel, 17 of the 19 come right after a virama, 15 of them directly before a consonant (devtest-0047
  `యూనిట్⟨ZWSP⟩కు`). Removing them lets those consonants join: Unicode grapheme segmentation (`regex`
  `\X`) then counts 34 fewer graphemes, which is the 19 ZWSPs themselves plus 15 merged clusters. The 15 merges
  come from the Unicode 15.1 grapheme rule GB9c (consonant + virama + consonant is one cluster), which
  `regex` 2026.12.10 implements; under pre-15.1 rules the drop would be 19 (CALCULATED, VER-005).
  So in Telugu this operation changes the text's segmentation, and probably its rendering (HYPOTHESIS: not render-tested; a Telugu reader or a shaping engine would settle it).
- U+200C ZWNJ and U+200D ZWJ are frequent (kan 458 + 70, mal 302 + 147, tel 228 ZWNJ, mar 27 ZWJ). In Indic
  scripts they control conjunct and half-form display (Unicode Standard, South and Central Asia chapter), so
  they are part of the spelling. No operation touches them: `remove_zwsp` deletes U+200B only, and a test pins that.

## 3. How each tokenizer reacts (A3-EXP-002-r5: examples only) [E-038, E-039]

Content-token change per sentence when the operation is applied, over the example sentences
(n = 4–14 per cell). This shows mechanisms; corpus-level effects are what S1–S5 will measure.

| operation | gpt2 | o200k_base | xlm-roberta-base | why |
|---|---|---|---|---|
| csv_decode | −4 to 0 | −3 to 0 | −12 to −3 | XLM-R often gives each `"` its own token |
| nfc (hin, ben) | +2 to +8 | 0 to +3 | 0 | NFC lengthens nukta letters; XLM-R's normalizer unifies both forms |
| nfc (kan, tam, tel, mal) | −15 to −3 | −8 to 0 | −10 to 0 | XLM-R's normalizer does *not* compose these vowel signs |
| trim_edges | −4 to −1 | −1 to **+3** | 0 | o200k has word-initial tokens that include the space; XLM-R's pre-tokenizer splits on whitespace |
| collapse_spaces | −3 to −1 | −3 to −1 | 0 | same XLM-R reason |
| remove_zwsp | −2 to −1 | −1 to 0 | 0 | XLM-R's normalizer turns ZWSP into a space, so removing it joins words: 0 on these examples, but −4 over all 17 tel sentences (eng, hin, tam 0) |

Native normalization, measured:
- gpt2 and o200k_base (tiktoken) apply none. Decoding the tokens gives back the exact input for every
  probe, so every preprocessing choice reaches these tokenizers unchanged.
- XLM-R applies its `Precompiled` character map and then `WhitespaceSplit` + `Metaspace`. Its map turns
  **ZWNJ, ZWSP and ZWJ (also NBSP, tab, U+FEFF) into ordinary spaces** (`ಗುಡ್⟨ZWNJ⟩ಬೈ` → `ಗುಡ್ ಬೈ`);
  VER-005 confirmed this by decoding the character map independently. So for XLM-R, each of the hundreds
  of ZWNJs in kan, tel and mal becomes a word break. This is the tokenizer's behaviour in serving too,
  so it is documented and left in place. Tested path: the fast (tokenizers) implementation, which
  transformers 5 uses; the slow SentencePiece path is untested (its model file is not cached).
- IndicBERT: not run (gated). Its documented ALBERT preprocessing (strip edges, collapse whitespace,
  `keep_accents=True`, lowercase) is a HYPOTHESIS until the tokenizer files are inspected [E-027].

## 4. Primary pipeline and sensitivity variants

**Primary pipeline P = `csv_decode` → `nfc` → `trim_edges`**, applied to `raw/` in memory. Corpus files
are never rewritten; each variant's text is identified by SHA-256 (in `audit.json`, pinned by
`test_variant_hashes_match_recorded_audit`).

Each step and why it's there:
1. `csv_decode` is a serialization correction (2.1; VERIFIED, VER-005). Leaving it out would charge 5 of
   the 8 languages for quote characters the translators never wrote. It decodes at most 2 layers
   (`MAX_CSV_DEPTH`), and each layer must pass two independent parsers: the manual RFC-4180 rule, and
   Python `csv` with `strict=True` and U+001F as delimiter. A line still escaped after 2 layers, or one
   that fails validation, raises an error. Text that is not exactly an escaped field is never decoded.
2. `nfc` follows your decision 1. Raw Unicode is kept as S1.
3. `trim_edges` (approved). Ordinary leading and trailing ASCII spaces are excluded from the primary
   measurement as a documented input-cleaning policy. Their effect is separately measured in S3; their
   original cause is not established. Context: English has none, and fertility.py also strips lines,
   a step A2 verified as correct for its purpose [E-020].

Repeated spaces (your decision 4) and ZWSP (your decision 5) stay as they are in P.

| variant | operations (always run in fixed order) | differs from P by | answers |
|---|---|---|---|
| V0_raw | none | everything | how far all preprocessing moves the numbers (context only) |
| **P_primary** | csv_decode, nfc, trim_edges | — | headline numbers |
| S1_no_nfc | csv_decode, trim_edges | − nfc | raw vs NFC |
| S2_no_csv_decode | nfc, trim_edges | − csv_decode | **combined serialization-and-exposed-whitespace effect** (S2 → P removes the quoting *and* trims the spaces decoding exposes, see 2.3) |
| S3_edges_kept | csv_decode, nfc | − trim_edges | trimmed vs preserved edges |
| S4_spaces_collapsed | P + collapse_spaces | + collapse | preserved vs collapsed repeated spaces |
| S5_zwsp_removed | P + remove_zwsp | + remove_zwsp | preserved vs removed ZWSP |
| S6_serialized_untrimmed | nfc | − csv_decode, − trim_edges | contrast partner of S3: **S6 → S3 is the pure serialization effect** (decoding only, no trimming on either side) |

S1–S5 each differ from P by exactly one operation; S6 differs from S3 by `csv_decode` only. Tests check both.

**Serialization effect, split in two (A3-EXP-003, sentences / net code points; [E-041]).** Combined (S2 → P)
= pure decoding (S6 → S3) + exposed whitespace (edge spaces that sat inside the quotes, counted directly):

| | mar | ben | tam | tel | mal |
|---|---|---|---|---|---|
| combined S2 → P | 64 / −281 | 67 / −349 | 60 / −275 | 68 / −436 | 58 / −253 |
| pure decoding S6 → S3 | 64 / −269 | 67 / −334 | 60 / −261 | 68 / −433 | 58 / −244 |
| exposed whitespace | 10 / −12 | 15 / −15 | 12 / −14 | 2 / −3 | 6 / −9 |

eng, hin and kan: 0 throughout. The benchmark reports both token effects separately: S6 → S3 (pure
serialization) and (S2 → P) − (S6 → S3) (exposed whitespace), each with a paired bootstrap interval.

## 5. Measurement convention

- **Same text for every tokenizer**: the same 1012 sentence IDs, the same split (devtest) and the same
  variant text. Before tokenizing, the benchmark recomputes the SHA-256 of the exact sentence list it
  passes in and refuses to run if it differs from `audit.json`.
- **One sentence per call**: no newline is appended and sentences are never concatenated, so there are
  no token merges across sentence boundaries.
- **Content tokens** (primary): tiktoken `encode_ordinary(text)`; HF `tok(text, add_special_tokens=False)`.
  XLM-R's leading `▁` is part of its encoding of the sentence and is counted.
- **Special-token overhead**, reported separately: k = len(with specials) − len(without), per tokenizer
  (0 for tiktoken and 2 for XLM-R as measured in A1-EXP-001-r2; IndicBERT to be measured; why
  content-only is the right primary count: [E-017]).
- **No truncation**: if any sentence exceeds `model_max_length`, the run aborts.
- **Unmodified input**: tiktoken must round-trip every sentence exactly. For XLM-R and IndicBERT the
  benchmark records, per language, how many sentences the tokenizer's own normalizer changes and by
  which character classes. That is documented behaviour, not ours.
- **Recorded per run**: tokenizer id, revision or file hash, library versions, settings (IndicBERT
  `keep_accents=True`, `do_lower_case` default true), and a control run with `do_lower_case=False` on
  English [SOURCES.md].
- **Tokenizers**: gpt2, o200k_base, xlm-roberta-base, and indic-bert once unblocked. The production
  FLM-4B tokenizer is not available, so every result is about these proxies.

## 6. Metrics

Pooled ratios over the sentence set (sum of tokens ÷ sum of the denominator), never a mean of
per-sentence ratios [E-014]:
- **tokens per parallel sentence relative to English**: T_L / T_eng over the same IDs. This is the
  primary routing and cost metric (approved): the same content costs this multiple of English tokens.
- **absolute content-token totals** per language × tokenizer × variant, each with its article-bootstrap
  interval, reported next to every ratio.
- tokens per UTF-8 byte, per grapheme and per whitespace word: diagnostic denominators. The test of the
  per-word conceptual flaw (H5, E-016) is whether the language ranking by tokens per word disagrees
  with the ranking by tokens per parallel sentence.

## 7. Statistics: cluster bootstrap by article

The 1012 sentences come from 281 articles. Sentences of one article share topic, vocabulary and named entities, so they
are not independent. A sentence-level bootstrap would understate the uncertainty.

- Draw 281 URLs with replacement, take all sentences of each drawn URL, recompute every pooled sum,
  and form the ratios. Repeat B = 10,000 times with seed 20261214. Report the 2.5 and 97.5 percentiles.
- **Paired**: each replicate uses one set of drawn articles for all languages, tokenizers and variants.
  Differences (tokenizer A vs B, variant S vs P) therefore get intervals that remove the variation
  shared by the same articles.
- Point estimates come from the full corpus. The interval reflects variation across articles of this
  kind (Wikinews, Wikibooks, Wikivoyage), not how far the result transfers to chat traffic.
- Diagnostic: the sentence-level bootstrap width is reported next to the cluster width; their ratio
  shows how much the clustering matters.
- No p-values: 7 languages × 4 tokenizers × several metrics would need multiple-comparison corrections.
  Intervals and effect sizes are reported.
- Implementation uses `numpy`, declared and pinned in `requirements.txt` (numpy==2.5.5, approved).

## 8. Predictions to check when the benchmark runs (HYPOTHESIS)

Still blind (no count of these exists):
1. For each Indic language, gpt2's parity ratio is the highest of the tokenizers run.
2. The language ranking by tokens per whitespace word differs from the ranking by tokens per parallel
   sentence (Dravidian words are long, so per-word fertility penalises them) [H5 / E-016].
3. S3 raises gpt2 totals in every language that has edge spaces; XLM-R is unchanged (0).

No longer blind, and why:
- S1 direction for gpt2 (hin/ben up, kan/tam/tel/mal down): VER-005 measured corpus-level NFC deltas as
  a side observation while checking C5. Those numbers are not used here and will be re-measured by the
  benchmark, but this prediction can no longer count as a blind test.
- My earlier prediction "S4 and S5 change XLM-R totals by exactly 0" was **wrong for S5**: VER-005 found,
  and I reproduced, −4 XLM-R tokens in tel, because XLM-R treats ZWSP as a word break. For S4 it holds:
  VER-005 found identical XLM-R token IDs on every line under collapse and trim. Both are now known
  facts, not predictions.
- The o200k sign under S3 depends on leading spaces (E-039); VER-005 counted 7 of 11 tel lines with a
  leading space getting more tokens when trimmed. This too is known rather than predicted.

## 9. How to reproduce (from `starter_kit/`)

```
submission/.venv/bin/python submission/partA/scripts/preprocess_audit.py --spec submission/partA/config/a3_spec.json \
  --corpus submission/partA/data/flores200 --out /tmp/a3_audit
TIKTOKEN_CACHE_DIR=submission/.cache/tiktoken HF_HUB_OFFLINE=1 submission/.venv/bin/python \
  submission/partA/scripts/tokenizer_probe.py --spec submission/partA/config/a3_spec.json \
  --corpus submission/partA/data/flores200 --out /tmp/a3_probe
HF_HUB_OFFLINE=1 submission/.venv/bin/python -m pytest -q submission/partA/tests/test_a3_preprocess.py
```

## 10. Decisions and open questions

Decided by the user (2026-12-14): Q1 trim_edges in P (with the input-cleaning wording above); Q2 decode at
most 2 strictly validated layers; Q3 tokens per parallel sentence relative to English as the primary
metric, with absolute totals and intervals; Q4 numpy pinned; S6 added and S2 relabelled; NFC and
edge-space wording revised.

Still open:
- **Q5**: IndicBERT: `hf auth login` and accepting its terms, then download `spiece.model` + `config.json`
  only (about 5.6 MB)? Until then A3 runs with 3 tokenizers, and one of them (XLM-R) is multilingual,
  which meets the assignment's minimum but not the "Indic-aware" intent.
- **Q6**: Telugu ZWSP after virama: can you, or a Telugu reader, confirm whether `యూనిట్⟨ZWSP⟩కు` and
  `యూనిట్కు` render differently? It does not change the design (ZWSP is kept in P); it changes how S5 is
  described.
- **Q7**: approval to run the benchmark (gpt2, o200k_base, xlm-roberta-base, and IndicBERT if Q5) over
  V0, P and S1–S6 with the article bootstrap.
