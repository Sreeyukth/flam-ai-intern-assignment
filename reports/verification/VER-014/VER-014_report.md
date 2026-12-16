# VER-014: independent verification of E-027, E-080, E-081, E-082 (IndicBERT tokenizer)

Directory: [SCRATCH]/VER-014/
(scripts/ = my code; out_*.txt = raw outputs; my_counts.csv = my per-sentence counts; env.txt; input_sha256.txt)
Every script was run as: `HF_HUB_OFFLINE=1 PYTHONDONTWRITEBYTECODE=1 [REPO]/submission/.venv/bin/python scripts/<s>.py scripts` from the VER-014 directory.
Blindness respected: I did not open a3_indicbert.py, a3_indicbert_crosscheck.py, test_a3_indicbert.py, the A3-EXP-005 notebook entry, AI_USAGE, or ledger rows E-027/E-080/E-081/E-082.

## Environment and hashes
- Python 3.12.11, macOS-26.6.2-arm64; transformers 5.27.1, tokenizers 0.23.3, sentencepiece 0.2.3, numpy 2.5.5, regex 2026.12.10, unicodedata 15.0.0
- Snapshot 4842dd258ecc0546f0d660b76a3b22a9c632f401: config.json bc3f3a1bb65cab6d31c22636701eb49e64d0920813b53df2703e54fec063ce8d; spiece.model 3a1173c2b6e144a02c001e289a05b5dbefddf247c50d4dcf42633158b2968fcb (snapshot holds only these two files; AutoTokenizer builds a fast AlbertTokenizer from spiece.model)
- Inputs read: see input_sha256.txt (per_sentence.csv 08a6b489…, benchmark_indicbert.json 9df7679b…, bootstrap.json ec569436…, crosscheck.json 4a95850f…, audit.json fcf19b78…, a3_spec.json 9757e60d…)
- git status --short, before and after (repo HEAD 8c98ea1): `?? .claude/skills/` and `?? submission/reports/PRE_DEFENCE_ISSUES.md`, identical both times

## Common base: corpus rebuilt independently (s1_variants.py)
I wrote my own csv_decode (regex RFC-4180 field recogniser, max 2 layers), NFC, trim, collapse, and zwsp ops. All 64/64 variant×language SHA-256 values match audit.json `variant_sha256`. metadata_devtest.tsv: 281 distinct URLs, 281 contiguous blocks.

Tokenizer pipeline as loaded (s2_inspect.py), keep_accents=True: normalizer = Replace("``"→'"'), Replace("''"→'"'), Lowercase, Precompiled(charsmap); pre-tokenizer = WhitespaceSplit + Metaspace(prepend always); Unigram, unk_id 1, no byte fallback. Defaults: same plus NFKD + StripAccents before Lowercase (keep_accents=False, do_lower_case=True). spiece.model normalizer_spec: nmt_nfkc, add_dummy_prefix, remove_extra_whitespaces, escape_whitespaces. SentencePiece does not lowercase.

## E-080 (full benchmark): CONFIRMED
- Counts (s3_count.py, s4_compare.py): my per-sentence HF keep_accents=True content counts equal per_sentence.csv on 64,768/64,768 rows (0 mismatches). P_primary totals: eng 30,363; hin 32,272; mar 28,716; ben 27,774; kan 27,455; tam 28,097; tel 27,245; mal 27,682, all as claimed.
- Second data path: raw SentencePiece on Python-lowercased P_primary text gives identical per-sentence counts in all 8 P_primary cells.
- Special tokens: with-specials minus content = 2 on 64,768/64,768; first id 2 ([CLS]), last id 3 ([SEP]) on all; content == with_specials[1:-1] (asserted). Maximum length with specials is 92, far below 512.
- Parity and bootstrap (s12_bootstrap.py, my own counts and article map). Point ratios match bootstrap.json to all printed digits. Independent RNGs (MT19937 seed 777 with multinomial weights; PCG64 seed 31337 with index resampling; B=10,000) agree with the claimed cluster CIs within 0.0004 on every endpoint (out_s12_bootstrap.txt). A replication of the declared RNG (default_rng(20261214).integers(0,281,(10000,281)), articles in first-appearance order, numpy linear percentile) reproduces all 14 endpoints with float difference 0.0.
- Determinism (s13_determinism.py): SHA-256 over all 64,768 id sequences = 9fdda2e4… for repeated calls, batch call, re-load, and two separate processes.
- Attacks tried: per-sentence instead of totals (0 mismatches); batch vs single (same); other RNG/seed (within MC noise); raw SP without lowercasing (differs: eng 29,671; the totals depend on the pre-registered do_lower_case=True).
- Notes: the tam lower bound 0.9155155 rounds to 0.916, but independent seeds give 0.9155 to 0.9156, so the third decimal of that endpoint sits at Monte Carlo resolution (about ±0.0003). Whether lowercasing is the right setting for IndicBERT is a design choice I did not test.

## E-027 (normalization under defaults): CONFIRMED
- Probes (s9_e027_probes.py): "भारत में विज्ञान की प्रगति" → defaults normalize to 'भरत म वजञन क परगत' (8 tokens) vs 5 tokens with keep_accents=True and with raw SP. In all 7 scripts the defaults delete Mn and Mc vowel signs (e.g. ा U+093E Mc, े U+0947 Mn, ো U+09CB Mc, ೇ U+0CC7 Mc, ொ U+0BCA Mc, ై U+0C48 Mn, ൊ U+0D4A Mc), viramas (U+094D/09CD/0CCD/0BCD/0C4D/0D4D), anusvara (U+0902 Mn, U+0982/0C82/0C02/0D02 Mc), visarga, nukta, and candrabindu. keep_accents=True and raw SP keep every one. The deletion comes from the HF/ALBERT NFKD+StripAccents step, not from the SP model. Defaults also strip Latin accents ('café naïve' → 'cafe naive').
- Exhaustive scan (consonant + each assigned Mn/Mc/Me mark in the 6 blocks): defaults delete all but 7 recently encoded marks (U+09FE, U+0CF3, U+0C04, U+0C3C, U+0D00, U+0D3B, U+0D3C). None of them occurs in the corpus.
- Corpus (s10_corpus_e027_e081.py), keep_accents=True → defaults: eng 30,363→30,338; hin 32,272→43,480; mar 28,716→44,486; ben 27,774→47,476; kan 27,455→51,587; tam 28,097→56,449; tel 27,245→48,219; mal 27,682→56,102, all exact. Defaults leave 0 Mn and 0 Mc after decode in every language. With keep_accents=True, decoded Mn/Mc equal the input's in every language (e.g. hin 20,529/19,916; kan 25,543/21,585), with or without clean_up_tokenization_spaces.
- Attack: does the corpus figure hide surviving marks? No: decoded defaults text has 0/0 everywhere.

## E-081 (ZWNJ/ZWJ, round trip): CONFIRMED
- Minimal pairs (s11_probes_zw_e082.py) in mal, kan, tel, ben, hin, mar: the HF normalizer turns every U+200C/U+200D into U+0020. The HF normalized string for 'with ZW' is identical to the one for 'ZW replaced by space', and the HF normalizer does not itself collapse spaces (norm('a  b')='a  b'). Raw SP also maps them to whitespace, then folds them into ▁ and collapses or trims them. Example: ಕನ್‌ನಡ → ['▁ಕನ್','▁ನಡ'] (2 tokens) vs ಕನ್ನಡ → 1 token in both libraries. Decoding shows a visible space. Next to a space or at the edges, the effect is nil.
- Corpus P_primary (s10): ZWNJ kan 458/284, mal 302/214, tel 228/139, ben 9/8; ZWJ mal 147/53, kan 70/60, mar 27/27, hin 2/2, ben 2/2. Kept 0; in every sentence norm(s)==norm(s with ZW→space), so none are deleted. Token deltas HF = SP: ZWNJ mal +234, kan +177, tel +83, ben +1; ZWJ mal +36, mar +31, kan +6, hin +3, ben +2, all as claimed.
- Round trip (decode(encode(x))==x, keep_accents=True; "own normalization" = ' '.join(backend_normalizer.normalize_str(x).split())): exact eng 0, hin 965, mar 875, ben 882, kan 524, tam 876, tel 649, mal 696. All remaining sentences equal their own normalization, except eng 26, 118, 747, 752, 938, 943 and ben 26, 747, 752, all of which contain <unk>. Same result with clean_up_tokenization_spaces=False (the default is False).

## E-082 (SentencePiece vs transformers): CONFIRMED-WITH-CORRECTION
- Counts (s4_compare.py, s14): HF minus SP(lowercased text) = ben +28, kan +26, tel +9, mal +5, tam +4 in both V0_raw and S1_no_nfc, and 0 in the other 54 cells. All of these per-sentence differences are non-negative, and NFC cells have no per-sentence count differences, so nothing cancels. My SP totals equal crosscheck.json.
- Affected sentences (identical in V0_raw and S1_no_nfc, per-sentence delta): ben 539(+1) 542(+3) 543(+4) 544(+1) 546(+4) 549(+7) 563(+3) 567(+2) 577(+1) 580(+1) 858(+1); kan 215(+10) 321(+3) 730(+1) 879(+3) 881(+4) 898(+3) 972(+2); tam 103(+1) 868(+3); tel 855(+9); mal 369(+1) 468(+2) 559(+1) 1000(+1). Total: 25 sentences.
- Code-point spans (s8, S1_no_nfc occurrences), HF-normalized vs SP-normalized: ben 09C7 09BE→09CB ×22, 09C7 09D7→09CC ×2; kan 0CC6 0CD5→0CC7 ×3, 0CC6 0CC2→0CCA ×3, 0CC6 0CC2 0CD5→0CCB ×2, 0CBF 0CD5→0CC0 ×3; tam 0BC6 0BBE→0BCA ×2; tel 0C46 0C56→0C48 ×5; mal 0D47 0D3E→0D4B ×3, 0D46 0D3E→0D4A ×1. Each is a canonically decomposed two- or three-part vowel sign that NFC composes. HF leaves it split; SP's nmt_nfkc composes it.
- Minimal pairs: ಕೇಳಿ as 0C95 0CC6 0CD5 0CB3 0CBF gives HF 3 tokens ['▁ಕೆ','ೕ','ಳಿ'] vs SP 1 ['▁ಕೇಳಿ']; after NFC both give 1. Bengali কো split gives HF 2 vs SP 1; NFC gives 1 vs 1. Tamil, Telugu and Malayalam behave the same way. HF does not compose the pair in any context I tried (alone, after a space, after Latin, after ZWNJ).
- Cause isolation (s7_crossfeed.py): (a) the HF pre-tokenizer + Unigram model run on SP's normalized string gives SP's ids on 64,768/64,768; (b) SP with an in-memory identity normalizer run on HF's normalized string gives HF's ids on 64,768/64,768. Normalization therefore explains every difference. I detected no differences from pre-tokenization, dummy prefix, whitespace handling, or unigram tie-breaking on this corpus. HF Lowercase vs Python str.lower(): HF-normalized strings are identical on 64,768/64,768.
- Corrections required:
  1. "SentencePiece" must mean SP applied to lowercased text. Raw SP without lowercasing differs in every cell (eng 29,671 vs 30,363; hin P 32,260 vs 32,272).
  2. "≤ 0.10%" is slightly wrong: S1_no_nfc ben = 28/27,774 = 0.1008% (0.1007% of HF). Write "≈0.10% (max 0.101%)".
  3. "Zero in every NFC variant" holds for counts only. Segmentation differs in 5 sentences in all 8 variants (mar 334, 344, 533; mal 49, 520), from a second normalization difference: the HF normalizer rewrites '' (0027 0027) and `` to " (0022) and SP does not (pieces '▁"' vs "▁''"). It is count-neutral here by coincidence; probe ``x`` gives HF 3 vs SP 4 tokens.
  4. Additional effect not in the claim: the split path also yields <unk> in HF (ben 2: isolated U+09D7; tel 5: isolated U+0C56) where SP has none.
- Limitation: the reason inside the tokenizers library (why Precompiled does not apply the multi-code-point charsmap entries) was not determined. It would need the Rust source, which I did not fetch.

## Could not test
- Library source internals (tokenizers Precompiled, transformers AlbertConverter), because network reading is excluded.
- Whether do_lower_case=True / keep_accents=True matches IndicBERT's training-time preprocessing (needs model card or paper).
- The slow (pure-SP) AlbertTokenizer path in transformers 5 was not exercised. Raw sentencepiece stood in for it.

## Ranking by defense risk (most fragile first)
1. E-082: wording needs corrections 1–3; mechanism and numbers are solid.
2. E-080: the tam lower CI endpoint is at the rounding boundary; the totals depend on the lowercasing choice.
3. E-081: round-trip categories depend on how "own normalization" is defined (my definition reproduces them exactly).
4. E-027: all numbers exact; scope note on 7 rare marks only.
