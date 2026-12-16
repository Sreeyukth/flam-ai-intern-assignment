# Part A data and tokenizer sources (provenance record)

Status: corpus downloaded and validated in A1-EXP-002 (see `flores200/manifest.json`, `flores200/validation.json`).
Tokenizer status as in A1-EXP-001; IndicBERT updated 2026-12-16 (below).

## Corpus: FLORES-200 (original Meta release)

| field | value | source of the fact |
|---|---|---|
| dataset | FLORES-200, original NLLB release (repo no longer updated; successor: openlanguagedata/flores) | facebookresearch/flores `flores200/README.md` |
| download | `https://dl.fbaipublicfiles.com/nllb/flores200_dataset.tar.gz` (official link `tinyurl.com/flores200dataset` 301-redirects here) | README line 23 + HEAD request |
| size / date | 25,585,843 B, Last-Modified 2022-07-14 04:18:34 GMT, ETag `b6580e4f865a6cad1bb83cdbbc5f662d-4` (S3 multipart, not an MD5) | HEAD request, 2026-12-14 |
| checksum | Meta publishes none. SHA-256 at download (2026-12-14T08:47:20Z, HTTP 200, 25,585,843 B): `b8b0b76783024b85797e5cc75064eb83fc5288b41e9654dabc7be6ae944011f6`. Tarball kept locally (git-ignored) at `partA/data/downloads/`, read-only. Not used: the HF parquet copy (user decision). For reference only: Optional second path: HF `facebook/flores`@71abf77d8b7beb5cfef59898d6b24d92ab7654fc per-language devtest parquet (LFS SHA-256 listed by the HF API), gated (`auto`), needs login | HF API |
| licence | CC-BY-SA 4.0 | facebookresearch/flores root README "Licenses": "FLORES-200: CC-BY-SA 4.0" |
| split | devtest, 1012 sentences per language (dev also exists; test is hidden) | README "Composition"; HF card facebook/flores@71abf77d `devtest num_examples: 1012`; metadata row count |
| languages | eng_Latn, hin_Deva, kan_Knda, tam_Taml, tel_Telu, mal_Mlym, mar_Deva, ben_Beng | README language table (all 8 codes present); HF repo has `data/language/<code>/devtest-*.parquet` for all 8 |
| domain | 3001 sentences from 842 web articles, ≈21 words per sentence (README "Composition"). devtest (1012) by `metadata_devtest.tsv` domain column: wikinews 341, wikibooks 351, wikivoyage 320 | README; metadata (A1-EXP-002). *Correction: an earlier draft of this file listed "Wikijunior"; that was written from memory, not from the README, and the metadata says wikibooks.* |

## A1 summary: size, domain, preprocessing, and what this corpus cannot tell you

Added 2026-12-16 (PROC-007) from facts recorded elsewhere; each sentence names its source.

- **Size:** 8 languages (eng, hin, mar, ben, kan, tam, tel, mal) × 1,012 parallel sentences, FLORES-200 devtest
  [E-029]. The sentences come from 281 articles (distinct URLs in `metadata_devtest.tsv`), so they are not 1,012
  independent draws: every interval in A3 resamples whole articles [E-042].
- **Domain:** wikinews 341, wikibooks 351, wikivoyage 320 sentences (metadata). Every metadata URL is an English
  Wikimedia page (en.wikinews.org, en.wikibooks.org, en.wikivoyage.org).
- **Preprocessing:** the A3 primary text is CSV-unquoting, NFC and edge-space trimming of the unchanged files
  (`config/a3_spec.json`, `P_primary`). Seven alternative pipelines move any language × tokenizer total by at most
  1.08% for gpt2, o200k_base and XLM-R [E-043], and by at most 1.60% for IndicBERT [E-080].

**What it cannot tell you.** FLORES is edited news, textbook and travel prose linked to English Wikimedia pages,
so it says nothing about chat: code-mixed Hindi-English, romanized Hindi, typos and short turns are absent, and
they are where token costs are most likely to differ. There is one translation per sentence in one standard
written variety, so translator and dialect variation are unsampled, and the non-English text is presumably
translated from English (the files we hold do not document the process), which can make it more uniform than
text written in the language. 1,012 sentences from 281 articles pin each corpus-level parity to ±1.0–1.6% (95% interval half-width, all
languages and tokenizers in A3-EXP-005b; e.g. Hindi under o200k_base 1.572, 1.554–1.590 [E-042]) but say nothing about how much one
request varies. The corpus has been public since at least July 2022 (tarball Last-Modified, above) and may overlap the tokenizers' training data, which we
cannot check. Two known data limits: Marathi line devtest-0520 is mojibake, left unrepaired [E-044], and an
adjacent two-line swap in lines without number or name anchors would not be detected [E-030].

## Tokenizers

| tokenizer | identifier / revision | library | licence | files needed (not weights) | status |
|---|---|---|---|---|---|
| GPT-2 BPE | tiktoken `gpt2` (vocab.bpe + encoder.json, hashes pinned in tiktoken 0.14.0) | tiktoken 0.14.0 | MIT (tiktoken; openai-community/gpt2 card: MIT) | 1.5 MB, cached | ready |
| o200k_base | tiktoken `o200k_base`, file SHA-256 446a9538cb6c348e3516120d7c08b09f57c36495e2acfffe59a5bf8b0cfb1a2d (= tiktoken's pinned `expected_hash`) | tiktoken 0.14.0 | tiktoken MIT; encoding file licence not stated by OpenAI (ASSUMED usable for measurement) | 3.6 MB, cached | ready |
| XLM-RoBERTa base | `FacebookAI/xlm-roberta-base` @ e73636d4f797dec63c3081bb6ed5c7b0bb3f2089 | transformers 5.27.1 / tokenizers 0.23.3 | MIT (model card) | tokenizer.json (SHA-256 a898ea75…), tokenizer_config.json, config.json: 8.7 MB, cached. Weights (>1 GB each) not downloaded | ready |
| IndicBERT | `ai4bharat/indic-bert` @ 4842dd258ecc0546f0d660b76a3b22a9c632f401 (ALBERT, SentencePiece) | transformers 5.27.1 + sentencepiece 0.2.3 | MIT (model card; GitHub AI4Bharat/Indic-BERT-v1 MIT) | spiece.model 5.6 MB + config.json; weights 135 MB / 400 MB not needed | **blocked: gated (`auto`), needs HF login + accepting terms**. Update 2026-12-16: access granted; run on branch `experiment/indicbert` (A3-EXP-005, E-080) |

### IndicBERT accent setting (decision needed before A3)
Outcome 2026-12-16: done as planned on branch `experiment/indicbert` (A3-EXP-005; E-027, E-080 VERIFIED).
- The repo has no `tokenizer_config.json`, so `AutoTokenizer` falls back to the ALBERT defaults
  `keep_accents=False`, `do_lower_case=True` (transformers `models/albert/tokenization_albert.py:87–88`).
- With `keep_accents=False` the tokenizer runs `NFKD()` then `StripAccents()` (same file, lines 130–132).
  MEASURED with the same `tokenizers` normalizers: it deletes Indic vowel signs (Mn and Mc), virama and
  anusvara. "भारत में विज्ञान की प्रगति" → "भरत म वजञन क परगत" (26 → 17 codepoints); "தமிழ் மொழி" → "தமழ மழ".
- The official readme (AI4Bharat/Indic-BERT-v1 `readme.md` line 53) says: "To preserve accents (vowel
  matras / diacritics) while tokenization … use `AutoTokenizer.from_pretrained('ai4bharat/indic-bert', keep_accents=True)`".
- Plan: load with `keep_accents=True` and leave `do_lower_case` at its default `True` (affects English only).
  Verify on the real files that decode(encode(x)) keeps every matra before any A3 number is computed.

### Lowercasing control (A3 plan)
Outcome 2026-12-16: the `do_lower_case=False` control was not run. The nearest measurement is raw SentencePiece
on English without lowercasing, 29,671 vs 30,363 content tokens (VER-014, E-080); it is not the same control,
because raw SentencePiece also skips the quote rewrite that transformers applies (E-082).
IndicBERT's tokenizer lowercases (`do_lower_case=True`, kept as the user decided). It is the only
candidate that does. Indic scripts have no case, so this changes English counts only. Controls for A3:
every tokenizer receives the same input text (no external lowercasing, unlike fertility.py, see E-009);
IndicBERT's lowercasing stays inside its tokenizer, as in serving; one extra control run measures
IndicBERT English token counts with `do_lower_case=False` to quantify the effect, reported next to
the main number.

## Corpus layout (A1-EXP-002)
- `flores200/raw/`: tar members byte-for-byte (8 × `<code>.devtest`, `metadata_devtest.tsv`, `README`), read-only.
- `flores200/working/`: byte-identical copies of `raw/` (what downstream reads), read-only. **Not committed to git**
  (user decision, 2026-12-14): it duplicates `raw/` byte for byte. Rebuild it with
  `submission/.venv/bin/python submission/partA/scripts/prepare_flores.py --rebuild-working submission/partA/data/flores200`,
  which checks every `raw/` file against the SHA-256 in `manifest.json` before copying and refuses on any mismatch.
- `flores200/nfc/`: line-wise NFC variant, kept separate, read-only; what NFC changes is in `normalization_report.json`.
- All generated text (`nfc/`, the JSON records) is written as UTF-8 with LF line endings on every OS (`encode_lf` refuses any CR).
- No other preprocessing. Edge whitespace (ASCII spaces in hin/mar/kan/tel lines) is left in place and
  must be handled as an explicit, recorded A3 decision (done: `trim_edges` in `P_primary`, A3_DESIGN §4).
