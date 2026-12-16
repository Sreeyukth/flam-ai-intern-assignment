# S2: Open models with at most 1B parameters as a same-language "casual rewriter" for hin, kan, tam, tel, ben, mar

Retrieved: 2026-12-14. Method: model cards read with WebFetch; `config.json` files downloaded with
`curl` from `https://huggingface.co/<repo>/resolve/main/config.json` (configs only, no weights);
parameter counts cross-checked against the Hugging Face Hub API safetensors metadata
(`https://huggingface.co/api/models/<repo>`, field `safetensors.parameters`, which is public metadata
and is returned even for gated repos). Papers read as arXiv HTML, or as PDF text via `pdftotext`.

Status conventions (root `CLAUDE.md`): quotes from model cards, configs and papers are
**primary-source facts**. Parameter counts, weight bytes and KV bytes that I derived are
**CALCULATED**, with the arithmetic shown and a script in Appendix A. Nothing here is MEASURED: no model
was run, so nothing in this file says anything about actual output quality. Where a primary
source is silent, the entry says **NOT STATED**.

Gated repos: `meta-llama/Llama-3.2-1B-Instruct`, `google/gemma-3-1b-it`, `google/gemma-3-270m(-it)` and
`ai4bharat/indictrans2-*` returned HTTP 401 for `config.json` without an accepted licence. For Llama and
Gemma I took architecture hyperparameters from the vendors' own public reference code on GitHub
(Meta `llama-models/models/sku_list.py`, Google DeepMind `gemma/gm/nn/_gemma.py`). The parameter counts
recomputed from those hyperparameters match the Hub safetensors metadata exactly (Appendix A), which is
an independent check that the hyperparameters are the right ones. I did not get IndicTrans2's config.

---

## 1. Per-candidate records

### 1.1 Qwen2.5-0.5B-Instruct (Qwen / Alibaba)

- Card: https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct (revision `7ae557604adf67be50417f59c2c2f167def9a775`)
- Config: https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct/resolve/main/config.json (sha256 of the downloaded file: `18e18afcaccafade98daf13a54092927904649e1dd4eba8299ab717d5d94ff45`)
- **Parameters**: card: "Number of Parameters: 0.49B"; "Number of Paramaters (Non-Embedding): 0.36B" (sic). Hub metadata: 494,032,768 (BF16). Recomputed from config: 494,032,768 (exact match). **≤1B: yes.**
- **Architecture** (config): `Qwen2ForCausalLM`, decoder-only; `num_hidden_layers` 24; `num_attention_heads` 14; `num_key_value_heads` 2; `hidden_size` 896, so head_dim = 896/14 = 64; `max_position_embeddings` 32768; `tie_word_embeddings` true; `vocab_size` 151936. Card: "Full 32,768 tokens and generation 8192 tokens"; "Number of Attention Heads (GQA): 14 for Q and 2 for KV".
- **License**: "License: apache-2.0".
- **Languages**: card: "Multilingual support for over 29 languages". Qwen2.5 blog (https://qwenlm.github.io/blog/qwen2.5/): "over 29 languages, including Chinese, English, French, Spanish, Portuguese, German, Italian, Russian, Japanese, Korean, Vietnamese, Thai, Arabic, and more." None of hin/kan/tam/tel/ben/mar is named. Status per language: **NOT STATED** for all six.
- **Indic evaluation**: **NOT STATED**. The blog reports no benchmarks for the 0.5B size.
- **Instruction-tuned / chat**: yes: "This repo contains the instruction-tuned 0.5B Qwen2.5 model".
- **Tokenizer**: vocab 151,936 (config); Indic coverage NOT STATED.

### 1.2 Qwen3-0.6B (Qwen / Alibaba)

- Card: https://huggingface.co/Qwen/Qwen3-0.6B (revision `c1899de289a04d12100db370d81485cdf75e47ca`)
- Config: https://huggingface.co/Qwen/Qwen3-0.6B/resolve/main/config.json (sha256 `660db3b73d788119c04535e48cf9be5f55bc3100841a718637ae695b442f27dd`)
- Tech report: Qwen3 Technical Report, arXiv:2505.09388, https://arxiv.org/html/2505.09388
- **Parameters**: card: "Number of Parameters: 0.6B"; "Number of Paramaters (Non-Embedding): 0.44B" (sic). The Hub header shows "0.8B params" because the safetensors file holds 751,632,384 values. Recomputed: unique parameters with tied embeddings = 596,049,920. The checkpoint additionally stores an `lm_head` copy of the 155,582,464-value embedding matrix: 596,049,920 + 155,582,464 = 751,632,384, an exact match. Non-embedding = 440,466,432, which matches the card's 0.44B. **≤1B: yes** (0.60B unique; 0.75B as stored).
- **Architecture** (config): `Qwen3ForCausalLM`, decoder-only; `num_hidden_layers` 28; `num_attention_heads` 16; `num_key_value_heads` 8; `head_dim` 128 (explicit; note that 16×128 = 2048 ≠ `hidden_size` 1024); `max_position_embeddings` 40960; card "Context Length: 32,768"; tech report Table 1: Layers "28", Heads (Q / KV) "16 / 8", Tie Embedding "Yes", Context Length "32K".
- **License**: "License: apache-2.0".
- **Languages**: card: "Support of 100+ languages and dialects". The Qwen3 blog (https://qwenlm.github.io/blog/qwen3/) says "Qwen3 models are supporting 119 languages and dialects". Its Dravidian row is "Tamil, Telugu, Kannada, Malayalam", and its Indo-European row includes "Nepali, Marathi, …" and "Hindi, Punjabi, Bengali, Oriya". Status: all six **listed as supported** (a family-level list, not per-size).
- **Indic evaluation** (tech report):
  - Aggregate multilingual for Qwen3-0.6B (Tables 19/20, thinking / non-thinking): Multi-IF 36.1 / 33.3; INCLUDE 35.9 / 34.4; MMMLU (14 languages) 43.1 / 37.1; MT-AIME2024 7.8 / 1.5; PolyMath 11.4 / 4.6; MLogiQA 40.9 / 37.3. Table 10 shows that INCLUDE covers hi, ta and te, and MT-AIME2024 covers bn, kn, mr, ta and te. The report gives these only as aggregates, with **no per-language numbers for 0.6B**.
  - Belebele (Tables 36–37) gives family-level averages only, and **omits Qwen3-0.6B**. For reference, the smallest Qwen3 reported, Qwen3-1.7B, scores Dravidian 52.8 (thinking) / 43.3 (non-thinking); Gemma-3-1B-IT scores Indo-European 36.5 and Dravidian 28.8. Belebele is multiple-choice reading comprehension, not generation.
  - Evidence of conversational or generative quality in the six languages: **NOT STATED**.
- **Instruction-tuned / chat**: post-trained, conversational, with "seamless switching between thinking mode" and non-thinking mode; `enable_thinking=False` disables thinking.
- **Tokenizer**: vocab 151,936 (config); Indic fertility NOT STATED.

### 1.3 Llama-3.2-1B-Instruct (Meta)

- Card: https://huggingface.co/meta-llama/Llama-3.2-1B-Instruct (gated: "manual"; revision `9213176726f574b556790deb65791e0c5aa438b6`)
- Config: **not retrievable without accepting the licence** (HTTP 401: "Access to model meta-llama/Llama-3.2-1B-Instruct is restricted"). Architecture taken from Meta's reference code: https://github.com/meta-llama/llama-models/blob/main/models/sku_list.py (repo HEAD `0e0b8c519242d5833d8c11bffc1232b77ad7f301` at retrieval). `arch_args_1b()`: `"dim": 2048, "n_layers": 16, "n_heads": 32, "n_kv_heads": 8, "vocab_size": LLAMA3_VOCAB_SIZE` (= 128256), `"ffn_dim_multiplier": 1.5, "multiple_of": 256`. `llama3_2_instruct_models()` maps `meta-llama/Llama-3.2-1B-Instruct` to `arch_args=arch_args_1b()`.
- **Parameters**: card table "1B (1.23B)". Hub metadata: 1,235,814,400 (BF16). Recomputed from the arch args (FFN hidden = 8192; tied embeddings): 1,235,814,400, an exact match. **≤1B: NO, strictly** (1.236B, 23.6% over the limit). Included only because the brief names it.
- **Architecture**: decoder-only; 16 layers; 32 query heads; 8 KV heads; head_dim = 2048/32 = 64; context: card "128k" (and "8k" for the quantized variants); "All model versions use Grouped-Query Attention (GQA)".
- **License**: "Llama 3.2 Community License" (Hub tag `llama3.2`), a custom licence, not OSI.
- **Languages**: "English, German, French, Italian, Portuguese, Hindi, Spanish, and Thai are officially supported." and "Llama 3.2 has been trained on a broader collection of languages than these 8 supported languages." Status: **hin officially supported**; kan/tam/tel/ben/mar **NOT STATED** (possibly in the "broader collection", but unnamed).
- **Indic evaluation**: multilingual MMLU (5-shot, macro_avg/acc), Hindi: Llama 3.2 1B **33.5** (3B: 43.3; Llama 3.1 8B: 50.9). This is a knowledge multiple-choice score, not a generation score. No Kannada, Tamil, Telugu, Bengali or Marathi numbers.
- **Instruction-tuned / chat**: yes: "The Llama 3.2 instruction-tuned text only models are optimized for multilingual dialogue use cases."
- **Tokenizer**: vocab 128,256 (reference code); Indic coverage NOT STATED.

### 1.4 Gemma-3-1b-it (Google)

- Card: https://huggingface.co/google/gemma-3-1b-it (gated: "manual"; revision `dcc83ea841ab6100d6b47a070329e1ba4cf78752`)
- Config: **not retrievable** (HTTP 401). Architecture from Google DeepMind reference code: https://github.com/google-deepmind/gemma/blob/main/gemma/gm/nn/_gemma.py (repo HEAD `19e2a13999ba10b818ee128dfe33a8d50afa1684`): `class Gemma3_1B`: `num_embed=262144, embed_dim=1152, hidden_dim=6 * 1152, num_heads=4, head_dim=256, num_kv_heads=1, … sliding_window_size=512`; `_NUM_LAYERS_GEMMA3_1B = 26`; attention pattern of 5 `LOCAL_SLIDING` layers then 1 `GLOBAL`.
- Tech report: Gemma 3 Technical Report, arXiv:2503.19786, https://arxiv.org/html/2503.19786
- **Parameters**: card "1.0B params". Hub metadata: 999,885,952 (BF16). Report Table 1: embedding 302M, non-embedding 698M. Recomputed: 999,885,952 (embedding 301,989,888 + non-embedding 697,896,064), an exact match. **≤1B: yes** (just under).
- **Architecture**: decoder-only; 26 layers; 4 query heads; 1 KV head (multi-query); head_dim 256; context "32K tokens for the 1B size". Local window: the reference code says `sliding_window_size=512`, while the report says "assign a smaller span of only 1024 tokens to the local layers" (a general statement; I did not find a 1B-specific value). **Unresolved discrepancy (512 vs 1024)**. It does not affect short rewriting inputs.
- **License**: "License: gemma" (Gemma Terms of Use; custom, not OSI).
- **Languages**: "multilingual support in over 140 languages"; the 270M card says "The training dataset includes content in over 140 languages." I found no per-language list on the card. Status: all six **NOT STATED individually** (present only by implication of the "140 languages" claim and the Indic benchmark below).
- **Indic evaluation** (card table, **pre-trained (PT) 1B, not the IT model**): MGSM 2.04; Global-MMLU-Lite 24.9; WMT24++ (ChrF) 36.7; FloRes 29.5; XQuAD (all) 43.9; ECLeKTic 4.69; **IndicGenBench 41.4**. The report adds the PT Indic aggregates XQuAD Indic 43.1, XORQA in-en 56.3, XORQA in-xx 27.1 and Flores Indic 39.0. IT 1B (report Table 18): Global MMLU-Lite 34.2, WMT24++ 35.9, ECLeKTic 1.4 (all-language aggregates). IndicGenBench is a generative benchmark (the sarvam-1 card lists its subsets as Flores translation, CrossSum summarisation, XORQA and XQUAD), so this is the only ≤1B **generative** Indic number from a model vendor. It is an aggregate over many Indic languages, for the PT model, and it covers translation, summarisation and QA, not conversation or register. Per-language numbers for kan/tam/tel: **NOT STATED**.
- **Instruction-tuned / chat**: yes (`-it`).
- **Tokenizer**: report: "The resulting vocabulary has 262k entries" (the Table 1 caption says "256k entries"); "This tokenizer is more balanced for non-English languages." Reference code `num_embed=262144`.

### 1.5 Gemma-3-270m / Gemma-3-270m-it (Google)

- Card: https://huggingface.co/google/gemma-3-270m-it (gated; revision `ac82b4e820549b854eebf28ce6dedaf9fdfa17b3`). Blog: https://developers.googleblog.com/en/introducing-gemma-3-270m/
- Architecture from the same DeepMind file: `class Gemma3_270M`: `num_embed=262144, embed_dim=640, hidden_dim=2048, num_heads=4, head_dim=256, num_kv_heads=1, … sliding_window_size=512`; `_NUM_LAYERS_GEMMA3_270M = 18`.
- **Parameters**: card "0.3B params"; blog: "170 million embedding parameters due to a large vocabulary size and 100 million for our transformer blocks." Hub metadata: 268,098,176. Recomputed: 268,098,176 (embedding 167,772,160 + blocks 100,326,016), an exact match. **≤1B: yes.**
- **Architecture**: decoder-only; 18 layers; 4 Q heads; 1 KV head; head_dim 256; context "32K tokens for the 1B and 270M sizes".
- **License**: "License: gemma".
- **Languages**: "The training dataset includes content in over 140 languages." The blog makes no multilingual claim beyond calling it "a strong base model to be further fine-tuned in specific domains and languages." Status: all six **NOT STATED**.
- **Indic evaluation**: none. The card's multilingual tables cover only 1B and larger. 270M IT benchmarks are English only (HellaSwag 37.7, PIQA 66.2, ARC-c 28.2, WinoGrande 52.3, BBH 26.7, IFEval 51.2). 6T training tokens.
- **Instruction-tuned / chat**: an `-it` variant exists, but the blog says: "While this model is not designed for complex conversational use cases", and it is "designed from the ground up for task-specific fine-tuning."
- **Tokenizer**: "a large vocabulary of 256k tokens" (blog); `num_embed=262144` (code).

### 1.6 BLOOMZ-560m / BLOOM-560m (BigScience)

- Cards: https://huggingface.co/bigscience/bloomz-560m (rev `a2845d7e…`), https://huggingface.co/bigscience/bloom-560m (rev `ac2ae5fa…`). Config sha256 (bloomz-560m): `ee4ce2e30325d9b0e2969748bc9945081be52e68a10f2aa66ce9bb33759c70bb`. Paper: Crosslingual Generalization through Multitask Finetuning, arXiv:2211.01786.
- **Parameters**: bloom-560m card: "559,214,592 parameters". Hub metadata: 559,214,592 for both. Recomputed: 559,214,592. **≤1B: yes.**
- **Architecture** (config): `BloomForCausalLM`, decoder-only; `n_layer` 24; `num_attention_heads` 16 (full multi-head, so KV heads = 16); `n_embed` 1024, so head_dim 64; `seq_length` 2048 (card: "Sequence length of 2048 tokens"); ALiBi positions.
- **License**: "bigscience-bloom-rail-1.0" (RAIL v1.0, with use restrictions).
- **Languages**: BLOOM pretraining shares (card, "Percentage"): Hindi 0.70, Bengali 0.50, Tamil 0.20, Telugu 0.09, Kannada 0.06, Marathi 0.05. BLOOMZ fine-tuning set xP3 (https://huggingface.co/datasets/bigscience/xP3, Apache 2.0), rows given as (kB, %, samples, %): hi 4393696 / 4.63 / 1543441 / 1.96; bn 832720 / 0.88 / 428843 / 0.54; mr 666240 / 0.7 / 417269 / 0.53; ta 924496 / 0.97 / 410633 / 0.52; te 1332912 / 1.4 / 573364 / 0.73; kn 165456 / 0.17 / 265063 / 0.34. Status: all six **present in pretraining and fine-tuning data**. Kannada and Marathi are at about 0.05–0.06% of pretraining.
- **Indic evaluation**: none on the card. Card evaluations: Winogrande XL 52.410, XWinograd (en) 51.010, ANLI r1 33.400 (near chance). Paper §4.5: "Inspecting generations reveals that the multitask finetuned models are biased towards short generations"; fix: "force a minimum generation length at inference." I found no Indic generative evaluation in the portion of the paper I read (the HTML was read to character 100,000 of 175,629).
- **Instruction-tuned / chat**: BLOOMZ is multitask prompt-finetuned ("We recommend using the model to perform tasks expressed in natural language"), not a chat model. BLOOM-560m is a base model.
- **Tokenizer**: card "A vocabulary size of 250,680"; config `vocab_size` 250880 (padded).

### 1.7 mT5-small / mT5-base and mT0-small / mT0-base (Google / BigScience)

- Cards: https://huggingface.co/google/mt5-small, https://huggingface.co/google/mt5-base, https://huggingface.co/bigscience/mt0-small, https://huggingface.co/bigscience/mt0-base. Paper: mT5, arXiv:2010.11934.
- **Parameters**: recomputed from config (untied input and output embeddings): mT5-small = mT0-small = 300,176,768 (Hub metadata for mt0-small: 300,176,768, F32); mT5-base = mT0-base = 582,401,280 (Hub metadata for mt0-base: 582,401,280). The IndicNLG paper says "the mT5-small model containing 300M parameters". About 43% (small) and 66% (base) of the parameters are the 250,112-entry embedding and LM head. **≤1B: yes.**
- **Architecture** (config): encoder-decoder (`MT5ForConditionalGeneration`). small: `num_layers` 8 + `num_decoder_layers` 8, `num_heads` 6, `d_kv` 64, `d_model` 512. base: 12 + 12, `num_heads` 12, `d_kv` 64, `d_model` 768. Relative position buckets, no fixed `max_position_embeddings`, so the max context is **NOT STATED** in config.
- **License**: apache-2.0 (all four).
- **Languages**: mT5 card lists 101 languages including Hindi, Bengali, Kannada, Marathi, Tamil and Telugu (pretraining on mC4). mT0 card: "Refer to [mc4] for pretraining & [xP3] for finetuning language proportions" (xP3 rows as in §1.6). Status: all six **present in pretraining**; for mT0 also in xP3 fine-tuning.
- **Indic evaluation**: mT5 card: "mT5 was only pre-trained on mC4 excluding any supervised training … this model has to be fine-tuned before it is useable on a downstream task." mT0: "Recommended for prompting in English". mT0-base self-reported evaluations are XWinograd/ANLI only (no Indic). Fine-tuned mT5-small on Indic paraphrase: see §1.9 (IndicNLG).
- **Instruction-tuned / chat**: mT5 no; mT0 multitask prompt-finetuned (not chat).
- **Tokenizer**: `vocab_size` 250112 (SentencePiece, `T5Tokenizer`).

### 1.8 mBART-large-50 (Meta)

- Card: https://huggingface.co/facebook/mbart-large-50 (rev `4ef55a20…`); config sha256 `bd8c441ecfc81392c58f660b4a78d6087a057c410fc9801c03ab55d77dba69a0`. Paper: arXiv:2008.00401.
- **Parameters**: card: NOT STATED. Recomputed from config (`d_model` 1024, 12+12 layers, FFN 4096, vocab 250054, tied embeddings, learned positions 1026×1024 per stack): **610,879,488 (≈0.61B), CALCULATED**. **≤1B: yes**, but it is the largest of the encoder-decoder candidates.
- **Architecture**: encoder-decoder (`MBartForConditionalGeneration`), `encoder_layers` 12, `decoder_layers` 12, 16 heads each, head_dim 64; `max_position_embeddings` 1024.
- **License**: MIT.
- **Languages**: 53 language codes listed; hi_IN, bn_IN, mr_IN, ta_IN and te_IN are present. **kn_IN is absent.** Status: hin/ben/mar/tam/tel in pretraining; **kan absent**.
- **Indic evaluation**: none on the card. The IndicNLG authors "used mT5 instead of mBART … since it covers all languages in our dataset."
- **Instruction-tuned / chat**: no; "pre-trained using the 'Multilingual Denoising Pretraining' objective", "primarily aimed at being fine-tuned on translation tasks."
- **Tokenizer**: vocab 250054 (`MBart50Tokenizer`).

### 1.9 IndicBART / IndicBART-SS (AI4Bharat)

- Card: https://huggingface.co/ai4bharat/IndicBART (rev `78466a0c…`); config sha256 `236799f619eb61d9ab7aac9db9c659a4cc482e698a97351cc651627d2d1a763c`. Separate-script variant: `ai4bharat/IndicBARTSS` (rev `4b2669d2…`; card not read in detail). Paper: arXiv:2109.02903. Benchmark paper: IndicNLG Benchmark, arXiv:2203.05437 (PDF read via `pdftotext`; PDF sha256 `3ef895e2cb1886ae85565276487a700e50f935e5e0c3b94e547c9100927d3d01`).
- **Parameters**: card NOT STATED. IndicNLG paper: "the IndicBART model containing 244M parameters". Recomputed from config: 244,017,152. **≤1B: yes.**
- **Architecture** (config): encoder-decoder (`MBartForConditionalGeneration`), 6 encoder + 6 decoder layers, 16 heads, `d_model` 1024 (head_dim 64), `max_position_embeddings` 1024, `vocab_size` 64014 (`AlbertTokenizer`).
- **License**: "The model is available under the MIT License."
- **Languages**: "Assamese, Bengali, Gujarati, Hindi, Marathi, Odiya, Punjabi, Kannada, Malayalam, Tamil, Telugu and English." Status: all six **supported**. Script: "All languages, except English, have been represented in Devanagari script", so Kannada, Tamil, Telugu and Bengali text must be transliterated to Devanagari and back with the Indic NLP Library. IndicBART-SS keeps the original scripts. Training data: IndicCorp, "452 million sentences (9 billion tokens)".
- **Instruction-tuned / chat**: no. It is used "to build natural language generation applications for Indian languages by finetuning the model with supervised training data."
- **Indic evaluation (generative, fine-tuned)**: IndicNLG paraphrase generation (§3.2.4: "transforming a sentence into a different sentence in the same language while preserving meaning"; data built by "the pivoting approach … Using English as the pivot language" over the Samanantar parallel corpus). Test BLEU (Table 25), multilingual fine-tuning, columns No-PT / IB / SSIB / mT5(-small):
  - bn 8.85 / **11.57** / 10.04 / 4.45
  - hi 22.94 / **27.29** / 25.05 / 13.77
  - kn 12.93 / **15.40** / 13.14 / 7.52
  - mr 17.48 / **20.38** / 18.50 / 8.64
  - ta 15.52 / **18.52** / 16.25 / 12.39
  - te 13.54 / **16.70** / 14.16 / 8.16
  - iBLEU (Table 4, multilingual IB): hi 18.24, ta 12.10, te 10.69; the all-language PG average (Table 6) is 10.64 for multilingual IB. The authors: "paraphrasing is a challenging task … the iBLEU scores are less than 20."
  - Annotation note (§4): "relatively larger amount of noise for kn and ml languages".
  - This is the strongest published evidence of **fine-tuned same-language rewriting** in kan/tam/tel at ≤1B. It is meaning-preserving paraphrase of mostly formal parallel-corpus text. It does **not** target a casual or conversational register, and it has no human fluency evaluation for register.

### 1.10 IndicTrans2 distilled (AI4Bharat)

- Cards: https://huggingface.co/ai4bharat/indictrans2-en-indic-dist-200M (gated "auto"; rev `2cfd0a20…`), `ai4bharat/indictrans2-indic-indic-dist-320M` (rev `ffb7582b…`). Repo: https://github.com/AI4Bharat/IndicTrans2. Paper: TMLR, https://openreview.net/forum?id=vfT4YuzAYA.
- **Parameters**: the name says "200M"; the card header says "0.3B params"; Hub metadata says **274,584,576** (F32) for en-indic-dist-200M and **320,861,184** for indic-indic-dist-320M. The naming and the stored count disagree; the stored count is the checked figure. **≤1B: yes.**
- **Architecture**: encoder-decoder translation model; config **not retrieved** (gated), so layers, heads and context are **NOT STATED here**.
- **License**: MIT (Hub tag and GitHub licensing table).
- **Languages**: GitHub list includes "Assamese (asm_Beng)", "Bengali (ben_Beng)", "Hindi (hin_Deva)", "Kannada (kan_Knda)", "Marathi (mar_Deva)", "Tamil (tam_Taml)", "Telugu (tel_Telu)". Directions: "En-Indic | Indic-En | Indic-Indic". Status: all six **supported** (for translation).
- **Use as rewriter**: it is a translation model only. A same-language register change would need a round trip through English, which gives no control over register and risks drift in names and numbers. No evidence of conversational generation: **NOT STATED**.

### 1.11 sarvam-1 (Sarvam AI): **exceeds 1B**

- Card: https://huggingface.co/sarvamai/sarvam-1 (rev `e9607337…`); config sha256 `fe0b996cc08d3ad861e601048658b6437ec60370c154a7578bb4e6d23b37da08`.
- **Parameters**: card: "Sarvam-1 is a 2-billion parameter language model"; the Hub header says "3B params"; Hub metadata 2,525,087,744. Recomputed from config (untied embeddings, `intermediate_size` 11008): 2,525,087,744, an exact match. **≤1B: NO (2.53B).**
- **Architecture**: `LlamaForCausalLM`, 28 layers, 16 Q heads, 8 KV heads, head_dim 128, `max_position_embeddings` 8192, vocab 68096.
- **License**: "Sarvam non-commercial license".
- **Languages**: "10 Indic languages (bn, gu, hi, kn, ml, mr, or, pa, ta, te)" + English; "Achieves fertility rates of 1.4-2.1 across all supported languages".
- **Evaluation**: IndicGenBench one-shot: Flores en→Indic 39.83 chrF++; CrossSum 20.48 chrF++; XORQA 25.27 F1; XQUAD 41.58 F1.
- **Chat**: "This is a text-completion model … cannot be used directly as a chat or an instruction-following model."
- Excluded on size, licence and lack of instruction tuning. Recorded for completeness.

### 1.12 SmolLM2 (Hugging Face TB)

- Card: https://huggingface.co/HuggingFaceTB/SmolLM2-360M-Instruct (rev `a10cc151…`); config sha256 `224f72354f10d617a359cc82ad15a3c96e866b9b2ffadb81997eeea9e88e22ee` (360M), `8eb740e8bbe4cff95ea7b4588d17a2432deb16e8075bc5828ff7ba9be94d982a` (135M).
- **Parameters**: family "135M, 360M, and 1.7B". 360M: Hub metadata 361,821,120 = recomputed. 135M: recomputed 134,515,008. 1.7B: Hub 1,711,376,384 (**>1B**).
- **Architecture** (config, 360M): `LlamaForCausalLM`, 32 layers, 15 Q heads, 5 KV heads, head_dim 960/15 = 64, `max_position_embeddings` 8192, vocab 49152. 135M: 30 layers, 9 Q / 3 KV heads, head_dim 64.
- **License**: apache-2.0.
- **Languages**: "SmolLM2 models primarily understand and generate content in English." All six: **NOT STATED / effectively absent**. The 49,152-entry vocab is English-centric (Indic fertility NOT STATED).
- **Chat**: SFT + DPO instruct variants exist.
- Excluded on language coverage.

### 1.13 Other small Indic models found (lower provenance; recorded, not recommended)

- **Nandi-Mini-150M-Instruct** (FrontiersMind), https://huggingface.co/FrontiersMind/Nandi-Mini-150M-Instruct: "English and 10 Indic languages" (Hindi, Bengali, Tamil, Telugu, Marathi, Gujarati, Kannada, Malayalam, Punjabi, Odia); "pre-trained from scratch on 525 billion tokens"; "instruction tuning and Direct Preference Optimization (DPO)"; Apache-2.0; Hub "0.2B params". Indic benchmarks: **none published** (the card defers them to a future blog). Architecture details (layers, KV heads) NOT STATED; config not inspected.
- **Paramanu** (arXiv:2401.18034): "the five most spoken Indian languages: Bengali, Hindi, Marathi, Tamil, and Telugu"; "108M-367M parameters"; instruction-tuning data "in Bangla that are translated to the other four languages". **No Kannada.** The model card was not inspected, so the licence, configs and per-language results are not recorded here.
- **Astral-0.6B-Base**: appeared only in a search snippet; card not read. Unverified, so it is listed but not assessed.

---

## 2. Weight and KV-cache arithmetic (decoder-only candidates), CALCULATED

Convention: fp16/bf16 = 2 bytes per parameter. KV bytes per token = 2 (K and V) × layers × kv_heads ×
head_dim × 2 bytes. 1 GB = 10^9 bytes, 1 GiB = 2^30 bytes. Parameter counts are those in §1, from the
script in Appendix A.

| model | params (unique) | weights fp16 = params × 2 | KV/token = 2 × L × kv × hd × 2 |
|---|---|---|---|
| Qwen2.5-0.5B-Instruct | 494,032,768 | 988,065,536 B = 0.988 GB (0.920 GiB) | 2×24×2×64×2 = **12,288 B** (12 KiB) |
| Qwen3-0.6B | 596,049,920 (751,632,384 as stored) | 1,192,099,840 B = 1.19 GB (1.50 GB as stored, 1,503,264,768 B) | 2×28×8×128×2 = **114,688 B** (112 KiB) |
| Llama-3.2-1B-Instruct (>1B) | 1,235,814,400 | 2,471,628,800 B = 2.47 GB (2.30 GiB) | 2×16×8×64×2 = **32,768 B** (32 KiB) |
| gemma-3-1b-it | 999,885,952 | 1,999,771,904 B = 2.00 GB (1.86 GiB) | 2×26×1×256×2 = **26,624 B** (26 KiB) † |
| gemma-3-270m-it | 268,098,176 | 536,196,352 B = 0.536 GB | 2×18×1×256×2 = **18,432 B** (18 KiB) † |
| bloomz-560m | 559,214,592 | 1,118,429,184 B = 1.12 GB | 2×24×16×64×2 = **98,304 B** (96 KiB) (MHA, no GQA) |
| SmolLM2-360M-Instruct | 361,821,120 | 723,642,240 B = 0.724 GB | 2×32×5×64×2 = **40,960 B** (40 KiB) |
| SmolLM2-135M-Instruct | 134,515,008 | 269,030,016 B = 0.269 GB | 2×30×3×64×2 = **23,040 B** (22.5 KiB) |
| sarvam-1 (>1B) | 2,525,087,744 | 5,050,175,488 B = 5.05 GB | 2×28×8×128×2 = **114,688 B** (112 KiB) |

† Gemma 3: 5 of every 6 layers are sliding-window (local) layers. For sequences longer than the window
(512 per DeepMind code, 1024 per the report, unresolved), those layers keep at most `window` tokens, so
the per-token figure is an upper bound that holds exactly below the window length. A formal reply plus a
rewrite prompt is likely under 512 tokens, in which case the full figure applies.

Example at 1,024 cached tokens: Qwen2.5-0.5B 12.6 MB; Gemma-3-1B 27.3 MB; Qwen3-0.6B 117.4 MB;
BLOOMZ-560m 100.7 MB (= per-token × 1024). KV is small next to the weights for every candidate at
rewrite-length contexts. Qwen3-0.6B's KV per token is 9.3× Qwen2.5-0.5B's, because it has 8 KV heads of
dim 128 against 2 of dim 64.

Encoder-decoder weights (for comparison, fp16): mT5/mT0-small 600,353,536 B (0.60 GB); mT5/mT0-base
1,164,802,560 B (1.16 GB); mBART-large-50 1,221,758,976 B (1.22 GB); IndicBART 488,034,304 B (0.49 GB);
IndicTrans2-en-indic-dist 549,169,152 B (0.55 GB, from 274,584,576 stored params). Their decoder
self-attention cache grows with output length, and the cross-attention cache with input length. For
IndicBART: per output token 2×6×16×64×2 = 24,576 B self-attention, plus a one-time cross-attention cache
of 24,576 B per input token.

---

## 3. Summary table

Language status codes: **S** = officially supported or listed; **P** = present in pretraining or
fine-tuning data (documented); **–** = not stated; **X** = documented absent.

| model | params | ≤1B | arch | licence | hin | kan | tam | tel | ben | mar | chat/instr | published Indic eval |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Qwen2.5-0.5B-Instruct | 0.494B | yes | dec, GQA 14/2 | Apache-2.0 | – | – | – | – | – | – | yes | none |
| Qwen3-0.6B | 0.596B (0.752B stored) | yes | dec, GQA 16/8 | Apache-2.0 | S | S | S | S | S | S | yes (thinking toggle) | aggregate only (INCLUDE, MT-AIME, MMMLU); no per-language |
| Llama-3.2-1B-Instruct | 1.236B | **no** | dec, GQA 32/8 | Llama 3.2 Community | S | – | – | – | – | – | yes | Hindi MMLU 33.5 |
| gemma-3-1b-it | 0.99989B | yes | dec, MQA 4/1, 5:1 local:global | Gemma | – | – | – | – | – | – | yes | PT: IndicGenBench 41.4, Flores Indic 39.0 (aggregates) |
| gemma-3-270m(-it) | 0.268B | yes | dec, MQA 4/1 | Gemma | – | – | – | – | – | – | "not designed for complex conversational use" | none |
| bloomz-560m | 0.559B | yes | dec, MHA 16 | BigScience RAIL 1.0 | P | P | P | P | P | P | prompt-tuned, short outputs | none for Indic |
| mT5-small / base | 0.300 / 0.582B | yes | enc-dec | Apache-2.0 | P | P | P | P | P | P | no (must fine-tune) | fine-tuned mT5-small paraphrase BLEU kn 7.52, ta 12.39, te 8.16 |
| mT0-small / base | 0.300 / 0.582B | yes | enc-dec | Apache-2.0 | P | P | P | P | P | P | prompt-tuned ("prompting in English") | none for Indic |
| mBART-large-50 | 0.611B (calc.) | yes | enc-dec | MIT | P | **X** | P | P | P | P | no | none |
| IndicBART | 0.244B | yes | enc-dec | MIT | S | S | S | S | S | S | no (must fine-tune) | fine-tuned paraphrase BLEU kn 15.40, ta 18.52, te 16.70, hi 27.29, bn 11.57, mr 20.38 |
| IndicTrans2 dist | 0.275B / 0.321B | yes | enc-dec (translation) | MIT | S | S | S | S | S | S | no (translation only) | translation (not read in detail) |
| sarvam-1 | 2.525B | **no** | dec, GQA 16/8 | Sarvam non-commercial | S | S | S | S | S | S | no (base) | IndicGenBench subsets |
| SmolLM2-135M/360M | 0.135 / 0.362B | yes | dec, GQA | Apache-2.0 | – | – | – | – | – | – | yes | none ("primarily … English") |
| Nandi-Mini-150M-Instruct | "0.2B" (Hub) | yes | dec (details NOT STATED) | Apache-2.0 | S | S | S | S | S | S | yes (SFT+DPO) | none published |

---

## 4. Assessment: is there documented evidence of natural conversational generation in kan, tam, tel at ≤1B?

**No such evidence was found.** No ≤1B model has a published, per-language evaluation of open-ended,
natural or conversational generation in Kannada, Tamil or Telugu, whether by human rating or by any
fluency or register metric.

What does exist, from strongest to weakest relevance:

1. **Fine-tuned seq2seq paraphrase (IndicBART 244M, mT5-small 300M)**: IndicNLG reports
   same-language, meaning-preserving rewriting in all six languages, with test BLEU for multilingual
   IndicBART of kn 15.40 / ta 18.52 / te 16.70 against multi-reference paraphrases. The task is closest to a
   rewriter, but the data came from pivoting formal parallel text through English, so it carries no casual
   register signal. The metric is n-gram overlap, not human naturalness, and the authors note
   annotation noise for kn. To use this, we would have to fine-tune on formal-to-casual pairs we create
   ourselves.
2. **Gemma-3-1B (PT)**: an IndicGenBench aggregate of 41.4 and Flores Indic 39.0. These are generative but
   cover translation, summarisation and QA, are averaged over many Indic languages, and are reported for
   the pre-trained model, not the IT model. There is no per-language breakdown and no conversational
   measure.
3. **Qwen3-0.6B**: lists all six languages as supported. Its multilingual numbers are aggregates over
   benchmarks that include some of these languages (INCLUDE: hi/ta/te; MT-AIME2024: bn/kn/mr/ta/te), and
   those benchmarks are reasoning and knowledge tasks, not generation quality.
4. **Llama-3.2-1B**: Hindi only, an MMLU knowledge score of 33.5. It is also over the 1B limit (1.236B).
5. Everything else gives either no Indic evaluation (Qwen2.5-0.5B, Gemma-3-270m, BLOOMZ, mT0, SmolLM2,
   Nandi-Mini) or exceeds the size limit (sarvam-1).

Practical reading (an inference from the above, not a measured result): any ≤1B rewriter for
kan/tam/tel would be **unvalidated** until we measure it ourselves. That means human or native-speaker
judgment of register and naturalness, plus automatic checks that names and numbers survive the rewrite.
On paper, the candidates with the most direct Indic evidence are IndicBART (fine-tuned paraphrase in all
six languages, MIT, 244M) and Gemma-3-1B-IT / Qwen3-0.6B (instruction-tuned, permissive or custom
licences, documented Indic coverage but no generation evidence). Gemma-3-270m's vendor says it is not
built for complex conversation, and BLOOMZ/mT0 are documented to be biased toward short outputs.

---

## 5. What could not be verified

1. `config.json` for Llama-3.2-1B-Instruct, Gemma-3-1b-it and Gemma-3-270m(-it) (gated, HTTP 401).
   Their hyperparameters come from vendor reference code on GitHub, checked by an exact match against
   the Hub parameter counts. That check confirms the counts, not, for example, `max_position_embeddings`.
2. The Gemma 3 local attention window for the 1B and 270M sizes: 512 in DeepMind code against 1024 in
   the tech report text. Unresolved.
3. IndicTrans2 distilled configs (gated): layers, heads, context NOT STATED. The parameter count rests
   on Hub metadata only (274.6M against the "200M" name).
4. A per-language list of the "over 140 languages" for Gemma 3, and of the "over 29 languages" for
   Qwen2.5: neither card names Kannada, Tamil, Telugu, Bengali or Marathi.
5. Per-language results for Qwen3-0.6B on INCLUDE, MT-AIME and Belebele (only aggregates or larger
   sizes are published).
6. Per-language IndicGenBench results for Gemma-3-1B, and any IT-model Indic results for it.
7. Whether BLOOMZ paper sections after character 100,000 contain Indic generation results (not read).
8. The mBART-large-50 parameter count from a primary source (card silent; 610,879,488 is CALCULATED).
9. Tokenizer fertility for kan/tam/tel on any candidate except sarvam-1 (vendor claim 1.4–2.1, >1B model).
   It could be measured locally with the tokenizers alone, without weights.
10. Nandi-Mini-150M architecture and any evaluation; Paramanu licence and per-language numbers;
    Astral-0.6B-Base (search snippet only).
11. Any human evaluation of casual-register or conversational output in kan/tam/tel for any ≤1B model:
    none found.

---

## Appendix A: parameter recount script (CALCULATED; run with `python3 -I params.py`)

The script below reproduces every parameter count in §2 and §3 from config hyperparameters. Its output
matched the Hub safetensors metadata exactly for Qwen2.5-0.5B, Llama-3.2-1B, Gemma-3-1B, Gemma-3-270M,
SmolLM2-360M, sarvam-1, BLOOM(Z)-560m, mT0-small and mT0-base. For Qwen3-0.6B it matches after adding the
separately stored `lm_head`.

```python
def dec(V,H,L,nh,kv,hd,I,tied,qkv_bias=False,qk_norm=False,extra_norms=2,gated=True):
    q=H*nh*hd+(nh*hd if qkv_bias else 0); k=H*kv*hd+(kv*hd if qkv_bias else 0); v=k; o=nh*hd*H
    mlp=(3 if gated else 2)*H*I; norms=extra_norms*H+(2*hd if qk_norm else 0)
    layer=q+k+v+o+mlp+norms; emb=V*H
    return emb*(1 if tied else 2)+L*layer+H, emb, L*layer
def bloom(V,H,L):
    layer=2*H+(3*H*H+3*H)+(H*H+H)+2*H+(H*4*H+4*H)+(4*H*H+H)
    return V*H+2*H+L*layer+2*H
def t5(V,d,L,nh,dkv,dff):
    a=4*d*nh*dkv; ff=3*d*dff
    enc=L*(a+ff+2*d)+32*nh+d; decd=L*(2*a+ff+3*d)+32*nh+d
    return 2*V*d+enc+decd
def mbart(V,d,Le,Ld,ffn,maxpos=1024):
    a=4*(d*d+d); ff=d*ffn+ffn+ffn*d+d
    return V*d+2*(maxpos+2)*d+Le*(a+ff+4*d)+Ld*(2*a+ff+6*d)+4*2*d
# Qwen2.5-0.5B : dec(151936,896,24,14,2,64,4864,True,qkv_bias=True)            -> 494,032,768
# Qwen3-0.6B   : dec(151936,1024,28,16,8,128,3072,True,qk_norm=True)           -> 596,049,920 (+155,582,464 lm_head = 751,632,384)
# Llama-3.2-1B : dec(128256,2048,16,32,8,64,8192,True)                         -> 1,235,814,400
# Gemma-3-1B   : dec(262144,1152,26,4,1,256,6912,True,qk_norm=True,extra_norms=4) -> 999,885,952
# Gemma-3-270M : dec(262144,640,18,4,1,256,2048,True,qk_norm=True,extra_norms=4)  -> 268,098,176
# SmolLM2-360M : dec(49152,960,32,15,5,64,2560,True)                           -> 361,821,120
# SmolLM2-135M : dec(49152,576,30,9,3,64,1536,True)                            -> 134,515,008
# sarvam-1     : dec(68096,2048,28,16,8,128,11008,False)                       -> 2,525,087,744
# BLOOM-560m   : bloom(250880,1024,24)                                         -> 559,214,592
# mT5/mT0-small: t5(250112,512,8,6,64,1024)                                    -> 300,176,768
# mT5/mT0-base : t5(250112,768,12,12,64,2048)                                  -> 582,401,280
# mBART-50     : mbart(250054,1024,12,12,4096)                                 -> 610,879,488
# IndicBART    : mbart(64014,1024,6,6,4096)                                    -> 244,017,152
```

Llama 3.2 1B FFN width: int(2×4×2048/3) = 5461; ×1.5 = 8191; rounded up to a multiple of 256 = 8192.
