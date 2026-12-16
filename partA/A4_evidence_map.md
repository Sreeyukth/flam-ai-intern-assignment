# A4 evidence map: what each memo claim rests on

Supporting file for `partA/memo.md`, built before the memo was drafted (2026-12-14).
- **Status column:** from `reports/EVIDENCE_LEDGER.md` at commit `1877deb`.
- **Recommendation rows:** these are engineering judgment, not findings. They carry no status and are labelled as
  recommendations in the memo.
- **Admission rule (protocol §9):** only VERIFIED rows are stated as fact. Any other status appears in the sentence.
- **Update 2026-12-16 (PROC-007, branch `experiment/indicbert`):** two memo wordings changed, no number or
  recommendation. Row 8: "the others" → "the other five" (the memo tables six languages; Malayalam, not tabled, is
  +46.8% in E-016). Row 19: "IndicBERT was not run (gated)" → "IndicBERT is not in these numbers (gated at the
  time)", because IndicBERT was run later on this branch (A3-EXP-005, E-080); its results are not in the memo.
  E-027 is now VERIFIED (VER-014). The status column below is otherwise left as at `1877deb`.

## Findings used

| # | memo claim | evidence | status | establishes | does not establish |
|---|---|---|---|---|---|
| 1 | Parity (content tokens relative to English, same 1012 sentences) for hin, mar, ben, kan, tam, tel under gpt2 / o200k_base / xlm-roberta-base, with 95% article-bootstrap CIs | E-042 (A3-EXP-004a/b; VER-006) | VERIFIED | The numbers, for these three tokenizers, on FLORES-200 devtest text after the P_primary pipeline. CIs cover resampling of the 281 source articles. | Anything about FLM-4B's tokenizer. Chat traffic. Latency or dollar cost. Output quality of any model. |
| 2 | gpt2 > o200k > XLM-R for every Indic language; paired-difference CIs exclude 0 | E-042 | VERIFIED | The ordering of these three tokenizers on this corpus. | That a larger vocabulary always gives lower parity (only three tokenizers were measured). |
| 3 | Identical Hindi text costs 1.247× to 7.421× English depending on the tokenizer, so "a property of the script; any tokenizer will struggle" (REPORT_v0 §1) does not hold | E-042 | VERIFIED (numbers); the contradiction is a direct reading of them | The script does not fix the cost: the same text varies about 6× across tokenizers. | What does determine it (vocabulary coverage is a plausible mechanism, see #4). |
| 4 | Marathi (also Devanagari) costs more than Hindi under o200k (1.813 vs 1.572) and less under XLM-R (1.209 vs 1.247) | E-042 | VERIFIED | Two languages in the same script can rank differently under different tokenizers. | Why: the text differs as well as the language, so script and language effects are not separated. |
| 5 | gpt2 has 1 Devanagari vocabulary piece and 0 for the other Indic scripts | E-028 | MEASURED (not independently verified) | Mechanism consistent with gpt2's high counts. | Verified status; the counts are lower bounds for byte-level pieces. |
| 6 | gpt2 spends 0.98–1.00 tokens per UTF-8 byte on kan/tam/tel/mal (byte fallback; kan 0.979) | E-042 | VERIFIED | gpt2 has almost no merges for these scripts. | — |
| 7 | Tokens per parallel sentence relative to English is the routing-and-cost number: it holds content constant | A3_DESIGN.md §6 (approved), E-042 | method decision (approved by the user), numbers VERIFIED | Why the denominator is the sentence pair: the same meaning in each language. | That FLORES content matches production content. |
| 8 | Per-word ratio = parity × (English words ÷ language words): it misstates parity by −14.6% (hin), +15.1% (mar), +12.4% (ben), +36.0% (kan), +30.7% (tam), +29.3% (tel), the same for every tokenizer; rankings disagree | E-016 | VERIFIED (identity CALCULATED, word counts MEASURED) | The conceptual flaw in fertility.py's metric, with its size. Robust to four word definitions (VER-006). | — |
| 9 | fertility.py's three smaller flaws (E-008 code bug, E-009 invalid design choice, E-014 averaging method) each move the hin/eng ratio by at most 3.13% (E-009 pooled; gpt2, 10-line samples) | E-008, E-009, E-014 | VERIFIED (sizes, scoped to gpt2 and the samples) | Each flaw's isolated effect on the toy samples. | Their size on FLORES; a common direction (E-010 is only MEASURED, and E-024 shows H3 reverses sign under Qwen2.5). The memo states sizes only. |
| 10 | Four suspicious-looking lines are correct or harmless (special tokens off, NFC, seed, strip + skip) | E-017 – E-020 | VERIFIED | Effect on the reported numbers is exactly 0. | — |
| 11 | Preprocessing choices (CSV unescaping, NFC, edge or repeated spaces, ZWSP) change any total by ≤ 1.08% | E-043 | VERIFIED | The headline does not depend on these choices. | That production text needs no cleaning (a different genre may). |
| 12 | Content tokens only; special tokens counted separately (tiktoken 0, XLM-R exactly 2 per sentence) | E-042, E-017 | VERIFIED | The ratios exclude fixed per-request overhead. | The production model's overhead. |
| 13 | One chat template (Qwen2.5-0.5B-Instruct) adds 29 tokens to a single-turn request with the default system prompt, the same in all 8 languages | E-026 (A2-EXP-009a/b/c, VER-007) | VERIFIED (scoped) | Fixed overhead exists and is language-independent for that template and request shape. | FLM-4B's template or overhead; other shapes (system message 13, +5 per extra message, tools). The memo keeps "chat templates add more" without the number: the figure belongs to a model that is not FLM-4B. |
| 14 | A fixed context window holds 1/parity as much content (e.g. Tamil under o200k: 1/1.977 = 0.51 of English) | E-042 + arithmetic | CALCULATED from VERIFIED parity | The capacity consequence for the proxy tokenizer. | FLM-4B's capacity. Real requests mix languages and lengths. |
| 15 | XLM-R maps every ZWNJ/ZWJ to a space (kan 289, tel 139, mal 250 sentences); its counts come from a lossy normalization | E-045, E-038 | VERIFIED | XLM-R does not see the text as written in these sentences. Removing ZWNJ/ZWJ changes its totals by −78 / −17 / −158 tokens. | Whether the rendering or meaning of the text changes (a language judgment, not checked). |
| 16 | One Marathi source line (devtest-0520) is corrupted (mojibake), left unrepaired; effect ≤ 12 tokens under any repair | E-044 | VERIFIED | The defect and its bound. | The original characters (not guessed). |
| 17 | FLORES is Wikinews / Wikibooks / Wikivoyage prose (341 / 351 / 320 sentences); CIs cover article-to-article variation within this genre | E-033, E-042, A1 docs | VERIFIED | The domain of the evidence. | Behaviour on chat, code-mixed or romanized text: untested. |
| 18 | The production tokenizer is unknown: `bench/model_spec.md` gives FLM-4B "vocab 128k" and nothing else | model_spec.md | input fact | The gap. | — |
| 19 | IndicBERT was not run (gated; tokenizer files not inspected) | E-027, a3_spec.json | E-027 MEASURED | That the "Indic-aware" slot is filled by XLM-R (multilingual), not by an Indic-specific tokenizer. | Anything about IndicBERT's counts. |
| 20 | The three proxy vocabularies are 50,257 / 200,019 / 250,002; FLM-4B's is "128k"; three tokenizers cannot place FLM-4B on the 1.21×–15.53× range | A3-EXP-004a `benchmark.json` (`tokenizers`), model_spec.md, E-042 | input facts + VERIFIED range | That the proxies bracket FLM-4B's vocabulary size. | That vocabulary size predicts parity: the three are monotone, so they neither confirm nor refute it. |
| 21 | Removing ZWNJ/ZWJ moves XLM-R's totals by at most 0.38% (mal: 158 / 41,949) | E-045 | VERIFIED (inputs); share CALCULATED by `a4_memo_numbers.py` | The size of XLM-R's lossy normalization on its counts. | Rendering or meaning change. Fast tokenizer only; the slow path is untested. |
| 22 | Same-language replies inherit the input ratio | none | HYPOTHESIS (output tokens never measured) | — | Labelled "(hypothesis)" in the memo. |
