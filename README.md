# Submission index

Where each part of the assignment is answered. Claims carry the status given in
`reports/EVIDENCE_LEDGER.md` (one row per finding, `E-NNN`); `NOTEBOOK.md` is the chronological log, and
`AI_USAGE.md` says where AI helped and misled. Every results folder (`part*/results/<ID>/`) holds the exact
command and input hashes in `run.json`. The AI instruction files used during the work (`CLAUDE.md`,
`AGENTS.md`, and the subagent and rule files under `.claude/`), which `AI_USAGE.md` describes, are not included;
they are available on request.

## Part A: tokenizer audit

| req | answer | evidence |
|---|---|---|
| A1 corpus | `partA/data/SOURCES.md`, section "A1 summary … what this corpus cannot tell you" | E-029 (integrity), E-030 (alignment), E-043, E-044; `partA/scripts/prepare_flores.py`; A1-EXP-002, A1-EXP-003-r2 |
| A2 audit | ledger rows below; each row gives the fertility.py line, the experiment, the original and corrected numbers | experiments `partA/results/A2-EXP-*`, diffs `partA/experiments/` |
| A3 analysis | headline E-042; why the parallel-sentence ratio and not tokens per word: E-016 and `partA/memo.md` ("Translation holds content roughly fixed …") | `partA/results/A3-EXP-004a` (counts), `A3-EXP-004b/boot/bootstrap.json` (parity, per word, per byte, per grapheme, with article-bootstrap intervals); design `partA/A3_DESIGN.md` |
| A4 memo | `partA/memo.md` | `partA/A4_evidence_map.md`; numbers re-derived by `partA/scripts/a4_memo_numbers.py` |

A2 claims (fertility.py line → ledger row):

| kind | claim | line | row |
|---|---|---|---|
| code bug | H1 `split(" ")` counts empty strings as words | :62 | E-008 |
| validity defect | H2 lowercasing before counting | :60 | E-009 |
| estimator vs purpose | H3 mean of per-line ratios | :64–67 | E-014 |
| conceptual flaw | H5 tokens per whitespace word is not a cross-language cost metric | :62–67, :100 | E-016 |
| looks wrong, is fine | F1 `add_special_tokens=False`; F2 NFC; F3 dead `random.seed`; F4 strip + skip | :33, :49, :25, :45–47 | E-017–E-020 |

E-004 (the starter samples are not parallel line by line) is VERIFIED from the user's language review
(RECON-005: 6 of 10 Hindi lines have no English counterpart; blind check VER-015).
Not claimed: E-015 (H4, characters as codepoints) was not tested.

**Experimental extension (branch `experiment/indicbert`):** IndicBERT as a fourth A3 tokenizer, A3-EXP-005,
ledger E-027, E-080–E-082, blind verification `reports/verification/VER-014/`. It is an encoder, not FLM-4B's
tokenizer; the A4 recommendation does not use it.

## Part B: serving

`partB/answers.md` (B1–B4); scripts in `partB/scripts/`, outputs in `partB/results/`, sources in `partB/sources/`.

## Part C: memo

`partC/memo.md` and its hand-in rendering `partC/memo.pdf`; arithmetic in `partC/calculations.py` (inputs in
`partC/config/`); the full argument in `partC/decision.md`.

## Reproduce

**Setup.** Run every command from `starter_kit/`.

1. **Starter files.** They are not included in this hand-in. Place this folder at `starter_kit/submission/`,
   beside `fertility.py`, `REPORT_v0.md`, `corpus_sample/` and `bench/`; every script, test and recorded command
   reads them from there. If they are missing, pytest stops at once and names them (`conftest.py`).
2. **Environment:** `submission/.venv`, built from `submission/requirements.txt`.
3. **FLORES corpus.** Git does not keep the read-only permission of `partA/data/flores200/raw/` and `nfc/`, and
   `working/` is not committed. After cloning, run once:

   ```
   submission/.venv/bin/python submission/partA/scripts/prepare_flores.py --rebuild-working submission/partA/data/flores200
   ```

   It checks every `raw/` and `nfc/` file against its SHA-256 in `manifest.json`, makes them read-only (changing
   nothing if any file is missing or differs), and regenerates `working/` from `raw/`. Running it again is safe.
   Without it, `test_E029_raw_and_nfc_readonly_working_identical` fails.
4. **tiktoken encodings.** The tests read the gpt2 and o200k_base files only from `submission/.cache/tiktoken/`
   (not included); without them 14 tests skip. Populating the cache needs network access once:

   ```
   TIKTOKEN_CACHE_DIR=$PWD/submission/.cache/tiktoken submission/.venv/bin/python -c "import tiktoken; tiktoken.get_encoding('gpt2'); tiktoken.get_encoding('o200k_base')"
   ```

   This writes three files (gpt2 `vocab.bpe` and `encoder.json`, `o200k_base.tiktoken`), named by tiktoken after
   the SHA-1 of their URLs. After that, the test command below runs offline.
5. **Not included, and what skips without them:** the 25 MB FLORES-200 tarball (2 tests skip; URL and SHA-256 in
   `partA/data/SOURCES.md`) and the Hugging Face tokenizer files (XLM-R, Qwen2.5, IndicBERT; their tests skip
   without a local Hugging Face cache).

With the setup done:

```
HF_HUB_OFFLINE=1 TIKTOKEN_CACHE_DIR=$PWD/submission/.cache/tiktoken PYTHONDONTWRITEBYTECODE=1 \
  submission/.venv/bin/python -m pytest -q -p no:cacheprovider \
  submission/partA/tests submission/partB/tests submission/partC/tests submission/tools
```

Tokenizer files come from the local caches (no downloads during tests). Rendering `partC/memo.pdf` also needs
WeasyPrint and poppler (`pdfinfo`, `pdftotext`), which are system tools, not in `requirements.txt`; the tests
that need them skip when they are missing.
