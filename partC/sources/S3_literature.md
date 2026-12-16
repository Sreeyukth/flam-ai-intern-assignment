# S3: Literature for the "casual Indic replies" decision (Part C)

Purpose: primary-source evidence for choosing between (a) LoRA SFT of the ~4B main model on locally
generated "casualized" pairs, (b) a ≤1B rewriter after the main model, (c) prompt engineering only,
for Hindi, Kannada, Tamil, Telugu, Bengali and Marathi, with one Hindi+Kannada reviewer at
10 h/week for 3 weeks.

## How this file was produced

- Retrieved 2026-12-14. Every paper below was downloaded as a PDF (arXiv, ACL Anthology) or HTML
  (Nature), converted with `pdftotext -layout`, and searched and read in the relevant sections.
  Nothing is cited from memory. Venues were checked against the arXiv "Comments" field, the PDF
  header, or the venue's own page (ACL Anthology, PMLR, NeurIPS proceedings).
- Quotes are verbatim. The only change is joining words that the PDF hyphenated across a line
  break ("multilin- gual" becomes "multilingual"). `[...]` marks an omission.
- Status labels in this file are about the *source*, not about our system:
  **SOURCE-BACKED** means the claim is stated in the cited location; **NOT VERIFIED** means the
  claim circulates but I could not confirm it in the primary source, or the paper says otherwise.
  None of this is MEASURED or VERIFIED in the sense of the repo's evidence protocol; it is input to
  hypotheses.
- arXiv versions read: LIMA 2305.11206v1, AlpaGasus 2307.08701v5, QLoRA 2305.14314v1,
  Chen et al. 2309.08958v2, Aya Dataset 2402.06619v1, Aya Model 2402.07827v1, Bactrian-X
  2305.15011v2, Shaham et al. 2401.01854v4, LoRA Learns Less 2405.09673v2, Self-Instruct
  2212.10560v2, Krishna et al. 2110.07385v2, XFORMAL 2104.04108v1, CoCoA-MT 2205.04022v1,
  Ersoy et al. 2302.12299v1, Hada et al. 2309.07462v2, METAL 2404.01667v1, Chatbot Arena
  2403.04132v1, GLUECoS 2004.12376v2, LinCE 2005.04322v1, DravidianCodeMix 2106.09460v1, MEGA
  2303.12528v4, IndicLLMSuite 2403.06350v2, IndicCorp v2 2212.05409v3, Sharma et al. 2611.09085v1,
  Kialy et al. 2603.26236v2.

---

## Q1. How much SFT data does a style/format change need?

### LIMA: Less Is More for Alignment

- Authors: Chunting Zhou, Pengfei Liu, Puxin Xu, Srini Iyer, Jiao Sun, Yuning Mao, Xuezhe Ma,
  Avia Efrat, Ping Yu, Lili Yu, Susan Zhang, Gargi Ghosh, Mike Lewis, Luke Zettlemoyer, Omer Levy.
- Venue: NeurIPS 2023 (proceedings page checked); arXiv v1, 18 May 2023.
- URL: https://arxiv.org/abs/2305.11206 ;
  https://proceedings.neurips.cc/paper_files/paper/2023/hash/ac662d74829e4407ce1d126477f4a03a-Abstract-Conference.html
- Quotes:
  - §2 (Alignment Data): "We define the Superficial Alignment Hypothesis: A model's knowledge and
    capabilities are learnt almost entirely during pretraining, while alignment teaches it which
    subdistribution of formats should be used when interacting with users. If this hypothesis is
    correct, and alignment is largely about learning style, then a corollary of the Superficial
    Alignment Hypothesis is that one could sufficiently tune a pretrained language model with a
    rather small set of examples"
  - §1: "We select 750 top questions and answers from community forums, such as Stack Exchange and
    wikiHow, sampling for quality and diversity. In addition, we manually write 250 examples of
    prompts and responses, while optimizing for task diversity and emphasizing a uniform response
    style in the spirit of an AI assistant. Finally, we train LIMA, a pretrained 65B-parameter
    LLaMa model [...] fine-tuned on this set of 1,000 demonstrations."
  - §3: "we fine-tune for 15 epochs [...] we set the initial learning rate to 1e−5 and linearly
    decaying to 1e−6" (full fine-tuning, not LoRA).
  - §5, Quality: "Figure 5 shows that there is a significant 0.5 point difference between models
    trained on the filtered and unfiltered data sources."
  - §5, Quantity: "Figure 6 shows that, surprisingly, doubling the training set does not improve
    response quality." Figure 6 caption: "Despite an up to 16-fold increase in data size,
    performance as measured by ChatGPT plateaus."
  - §5, footnote 5: "While preliminary experiments show that it is possible to tune the 7B model
    with only 1,000 examples, we also found that using at least 2,000 examples improved stability
    in this setting."
  - §6: "we gather 30 multi-turn dialogue chains [...] Adding conversations substantially improves
    generation quality, raising the proportion of excellent responses from 45.2% to 76.1%."
  - §7: "the mental effort in constructing such examples is significant and difficult to scale up.
    Secondly, LIMA is not as robust as product-grade models".
- What it establishes: for an English 65B model, ~1,000 curated, stylistically uniform examples
  were enough to set response format and style; quality and diversity mattered more than doubling
  quantity; 30 targeted examples shifted a specific behaviour (multi-turn).
- How it applies: supports the premise of option (a) that a register change is a "style" change
  learnable from O(10^3) clean pairs, and that pair *quality and uniformity* dominate count.
- Limitations vs our setup: English only; 65B full fine-tune; the ablations ran on 7B with
  ChatGPT as grader; the authors' own footnote says 7B needed ≥2,000 examples for stability, so
  "1,000 is enough" does not transfer to a 4B model without a measurement. 250 of the 1,000 were
  hand-written by the authors, which our reviewer budget cannot match across six languages.

### AlpaGasus: Training A Better Alpaca with Fewer Data

- Authors: Lichang Chen, Shiyang Li, Jun Yan, Hai Wang, Kalpa Gunaratna, Vikas Yadav, Zheng Tang,
  Vijay Srinivasan, Tianyi Zhou, Heng Huang, Hongxia Jin.
- Venue: ICLR 2024 (stated in the PDF header, v5, 13 Feb 2024).
- URL: https://arxiv.org/abs/2307.08701
- Quotes:
  - Abstract: "widely used IFT datasets (e.g., ALPACA's 52k data) surprisingly contain many
    low-quality instances with incorrect or irrelevant responses, which are misleading and
    detrimental to IFT. [...] we introduce ALPAGASUS, which is finetuned on only 9k high-quality
    data filtered from the 52k ALPACA data. ALPAGASUS significantly outperforms the original
    ALPACA as evaluated by GPT-4 on multiple test sets and the controlled human evaluation."
  - §2.3: "we choose the threshold τ = 4.5 according to the score histogram. For the ALPACA
    dataset V with 52,002 samples, this filtering criterion leads to a subset S of 9,229 samples".
  - §4.1 heading: "QUALITY MATTERS MORE THAN QUANTITY"; §4.1: "ALPAGASUS-9k significantly
    outperforms ALPACA-9k-random" (same size, random subset).
- What it establishes: filtering model-generated instruction data with an LLM grader and keeping
  ~18% of it beat training on all of it, and beat a same-size random subset.
- How it applies: an LLM-as-filter stage over our locally generated casual pairs is supported in
  principle; a size-matched random-subset control is the right ablation.
- Limitations: the filter was ChatGPT (an external API, ruled out for us); English; 7B/13B
  LLaMA; graded by GPT-4. Whether a local model can filter Kannada/Tamil register reliably is not
  shown anywhere in this paper.

### QLoRA: Efficient Finetuning of Quantized LLMs (data-quality finding only)

- Authors: Tim Dettmers, Artidoro Pagnoni, Ari Holtzman, Luke Zettlemoyer.
- Venue: arXiv 2305.14314v1, 23 May 2023; arXiv comment "Extended NeurIPS submission".
- URL: https://arxiv.org/abs/2305.14314
- Quotes:
  - §1: "we find that data quality is far more important than dataset size, e.g., a 9k sample
    dataset (OASST1) outperformed a 450k sample dataset (FLAN v2, subsampled) on chatbot
    performance [...] dataset suitability matters more than size for a given task."
  - Appendix B.4: "increasing the dataset size and increasing the number of epochs improves MMLU
    only marginally (0.0 - 0.5 MMLU), while the difference between datasets is up to 40x larger
    (1.5 - 8.0 MMLU)."
- Establishes / applies: a second, independent group finding that fit-to-task beats volume under
  LoRA-style tuning. Limitation: English-centric benchmarks; not a style task.

---

## Q2. Multilingual instruction tuning and cross-lingual transfer

### Monolingual or Multilingual Instruction Tuning: Which Makes a Better Alpaca

- Authors: Pinzhen Chen, Shaoxiong Ji, Nikolay Bogoychev, Andrey Kutuzov, Barry Haddow,
  Kenneth Heafield.
- Venue: Findings of EACL 2024 (arXiv comment); v2, 31 Jan 2024.
- URL: https://arxiv.org/abs/2309.08958
- Quotes:
  - Abstract: "Under a controlled computation budget, comparisons show that multilingual tuning is
    on par or better than tuning a model for each language. Furthermore, multilingual tuning with
    downsampled data can be as powerful and more robust."
  - §1: "multilingual tuning is preferred to monolingual tuning for each language under LoRA, but
    the results are mixed under FFT. English-tuned LLMs are not well-versed in responding in other
    languages".
  - §3.2: "to support several languages with limited resources, the best practice is to train on
    small multilingual data even created with machine translation instead of full English data.
    Nonetheless, if the budget permits, training with the full multilingual data is still slightly
    better."
  - §2.3: "Our manual inspection suggests that GPT-3.5 does not always obey the language
    requirement imposed. [...] Hence, we run language identification and force-set a score to 0 if
    the response language is different from the query."
- Languages: trained on English plus machine-translated Bulgarian, Czech, Chinese, German, Finnish,
  French, Russian, Spanish; **Bengali** appears only as an unseen test language. Human-vs-judge
  agreement was checked only for English, Spanish, Bulgarian and Chinese.
- Applies: one LoRA adapter trained on a mixture of all six languages is supported over six
  per-language adapters; their language-ID gate on the judge is a directly reusable evaluation
  guard.
- Limitations: task is general helpfulness, not register; only Bengali among our six; 50 test
  prompts; GPT-3.5 judge.

### Aya Dataset: An Open-Access Collection for Multilingual Instruction Tuning

- Authors: Shivalika Singh, Freddie Vargus, Daniel D'souza, Börje F. Karlsson, Abinaya Mahendiran,
  Wei-Yin Ko, Herumb Shandilya, Jay Patel, Deividas Mataciunas, Laura O'Mahony, Mike Zhang,
  Ramith Hettiarachchi, Joseph Wilson, Marina Machado, Luisa Souza Moura, Dominik Krzemiński,
  Hakimeh Fadaei, Irem Ergün, Ifeoma Okoh, Aisha Alaagib, Oshan Mudannayake, Zaid Alyafeai,
  Vu Minh Chien, Sebastian Ruder, Surya Guthikonda, Emad A. Alghamdi, Sebastian Gehrmann,
  Niklas Muennighoff, Max Bartolo, Julia Kreutzer, Ahmet Üstün, Marzieh Fadaee, Sara Hooker.
- Venue: ACL 2024 (Long), https://aclanthology.org/2024.acl-long.620/ ; arXiv 9 Feb 2024.
- URL: https://arxiv.org/abs/2402.06619 ; data https://huggingface.co/datasets/CohereForAI/aya_dataset
- Quotes:
  - §3.1: "The Aya Dataset contains a total of 204,114 instances collected via the Aya Annotation
    Platform. [...] The dataset covers 65 languages: 22 high-resource, 12 mid-resource, and 31
    low-resource languages".
  - §1: "By fully open sourcing the Aya Dataset, Aya Collection and Aya Evaluation Suite with a
    permissive Apache 2.0 License as well as the code for our annotation platform". The dataset
    card states: "This dataset can be used for any purpose, whether academic or commercial, under
    the terms of the Apache 2.0 License."
  - §4: "Translated data: We translated a hand-selected subset of 19 datasets into 101 languages
    (114 dialects) using the NLLB 3.3B parameter machine translation model [...] Aya Dataset [...]
    This is the only dataset in the collection that is human-annotated in its entirety."
  - §3 (annotator skew): "The most extreme cases are Zulu and Sindhi, where one annotator in each
    language volunteered for all contributions [...] The languages with the least skewed
    distributions are Malagasy, Tamil, Nepali, Hindi, English and Portuguese."
- Coverage of our six (Table 5, Appendix): Bengali (Mid), Hindi (High), Kannada (Low), Marathi
  (Low), Tamil (Mid), Telugu (Low) are all marked as present in the Aya Dataset and Aya Collection.
- Per-language counts for our six: **NOT VERIFIED**. Neither the paper text nor the dataset card
  lists them; obtaining them needs the dataset download (requires the user's approval under the
  project rules).
- Register: the dataset card's Known Limitations says "The dataset encompasses languages with
  diverse formality distinctions, involving honorifics and situational choices"; neither source
  labels the data conversational or casual. Whether it is informal: **NOT VERIFIED** (no register
  annotation exists).
- Applies: the only human-written, permissively licensed instruction data covering all six
  languages; useful as seed prompts, not as a casual-register target.

### Aya Model: An Instruction Finetuned Open-Access Multilingual Language Model

- Authors: Ahmet Üstün, Viraat Aryabumi, Zheng-Xin Yong, Wei-Yin Ko, Daniel D'souza, Gbemileke
  Onilude, Neel Bhandari, Shivalika Singh, Hui-Lee Ooi, Amr Kayid, Freddie Vargus, Phil Blunsom,
  Shayne Longpre, Niklas Muennighoff, Marzieh Fadaee, Julia Kreutzer, Sara Hooker (checked
  against the arXiv citation metadata and the PDF first page).
- Venue: ACL 2024 (Long), https://aclanthology.org/2024.acl-long.845/ ; arXiv 12 Feb 2024.
- URL: https://arxiv.org/abs/2402.07827
- Quotes:
  - Abstract: "Aya, a massively multilingual generative language model that follows instructions
    in 101 languages of which over 50% are considered as lower-resourced."
  - Fig. 1 caption: "Aya is built by fine-tuning 13B parameter mT5 model".
  - §2: "While we gain language coverage through translation, we anecdotally also observe the
    systematic introduction of translation artefacts known as translationese".
  - §3.2: "Since the Aya dataset only includes 199.5k samples (0.7% of our training budget), we only
    experimented upweighting it up to 25% in Human Annotation Heavy."
- Applies: even the largest open multilingual IFT effort had human-written data as <1% of tokens and
  reports translationese from machine-translated data. Translating English casual examples is a
  known source of unnatural register.
- Limitations: encoder-decoder mT5 13B, not a 4B decoder; no register evaluation.

### Bactrian-X: Multilingual Replicable Instruction-Following Models with Low-Rank Adaptation

- Authors: Haonan Li, Fajri Koto, Minghao Wu, Alham Fikri Aji, Timothy Baldwin.
- Venue: arXiv preprint, v2 10 Oct 2023 (no venue on the arXiv page).
- URL: https://arxiv.org/abs/2305.15011 ; https://huggingface.co/datasets/MBZUAI/Bactrian-X
- Quotes:
  - Abstract: "a comprehensive multilingual parallel dataset of 3.4 million instruction–response
    pairs across 52 languages."
  - §3.1: "we use the Google Translate API to translate them into 51 different languages, based on
    the languages used for mBART-50 [...] we use ChatGPT (gpt-3.5-turbo) to obtain a response."
  - §3.1: "potential issues such as "translationese" and non-native answer styles may arise from
    relying solely on translated responses."
- Coverage (dataset card table): Bengali (bn_IN), Hindi (hi_IN), Marathi (mr_IN), Tamil (ta_IN),
  Telugu (te_IN), 67,017 pairs each. **Kannada is not included.** Licence on the card:
  "cc-by-nc-4.0" (non-commercial).
- Applies: machine-translated instructions with ChatGPT answers; non-commercial licence; no Kannada.
  Not usable as product training data, and not casual by construction.

### Multilingual Instruction Tuning With Just a Pinch of Multilinguality

- Authors: Uri Shaham, Jonathan Herzig, Roee Aharoni, Idan Szpektor, Reut Tsarfaty, Matan Eyal.
- Venue: Findings of ACL 2024 (arXiv comment); v4, 21 May 2024.
- URL: https://arxiv.org/abs/2401.01854
- Quotes:
  - Abstract: "only 40 multilingual examples integrated in an English tuning set substantially
    improve multilingual instruction-following, both in seen and unseen languages during tuning.
    [...] diversifying the instruction tuning set with even just 2-4 languages significantly
    improves cross-lingual generalization."
  - §3.2: "the significant multilingual improvement comes from replacing only 1% of the English
    examples by multilingual ones, which translates to 40 examples evenly distributed across the
    training languages."
  - §2: "We use the Google Translate API to translate the instruction-response pairs [...] to 11
    languages, creating parallel training and evaluation sets in Arabic, Chinese, Czech, English,
    Estonian, Finnish, Hebrew, Hindi, Italian, Russian, Spanish, and Swahili."
  - §2: judge-human agreement "79.5% for English, 77% for Spanish, and 76.5%, and 75% for Russian
    and Hebrew".
  - Limitations: "we experiment with PaLM 2, and results may vary with different LLMs."
- Applies: suggests casual-register examples in Hindi and Kannada (the languages we can check) may
  transfer some of the behaviour to Tamil, Telugu, Bengali, Marathi. This is a hypothesis for us,
  not a result: the paper measures general instruction-following, not register.
- Limitations: PaLM 2-S (size undisclosed in the paper) and PaLM 2-L judge; only Hindi among our
  six; translated data; the authors note LLaMA-based models in other work did not reliably answer
  in the prompt language.

---

## Q3. Forgetting from fine-tuning

### LoRA Learns Less and Forgets Less

- Authors: Dan Biderman, Jacob Portes, Jose Javier Gonzalez Ortiz, Mansheej Paul, Philip
  Greengard, Connor Jennings, Daniel King, Sam Havens, Vitaliy Chiley, Jonathan Frankle,
  Cody Blakeney, John P. Cunningham.
- Venue: Transactions on Machine Learning Research, 08/2024 (Featured Certification); v2.
- URL: https://arxiv.org/abs/2405.09673 ; https://openreview.net/forum?id=aloEru2qCG
- Quotes:
  - Abstract: "in the standard low-rank settings, LoRA substantially underperforms full
    finetuning. Nevertheless, LoRA better maintains the base model's performance on tasks outside
    the target domain. We show that LoRA mitigates forgetting more than common regularization
    techniques such as weight decay and dropout; it also helps maintain more diverse generations."
  - §4.2: "(1) IFT induces more forgetting than than CPT, (2) programming induces more forgetting
    than math, and (3) forgetting tends to worsen with training duration. Most importantly, LoRA
    forgets less than full finetuning, and the extent of forgetting is controlled by rank. [...] In
    code IFT (Table S6), full finetuning scores 0.414 versus 0.509 by LoRA r = 64."
  - §1: "LoRA is very sensitive to hyperparameters, including learning rates, choice of target
    modules, ranks, and scaling factors".
- Establishes: on Llama-2-7B, LoRA preserves source-domain ability (HellaSwag, WinoGrande,
  ARC-Challenge average) better than full fine-tuning; forgetting grows with training length.
- Applies: supports LoRA (low rank, short training) for option (a) to limit damage to factual and
  reasoning ability, and supports measuring a "before/after" capability check.
- Limitations: target domains were code and math with ~100K IFT pairs or ~20B CPT tokens, far
  larger than a style set; English benchmarks for forgetting; nothing about multilingual or
  register. Forgetting magnitude for a few-thousand-pair style LoRA on a 4B model is not
  reported.

---

## Q4. Synthetic data: errors, filtering, and "model collapse"

### Self-Instruct: Aligning Language Models with Self-Generated Instructions

- Authors: Yizhong Wang, Yeganeh Kordi, Swaroop Mishra, Alisa Liu, Noah A. Smith, Daniel
  Khashabi, Hannaneh Hajishirzi.
- Venue: ACL 2023 (arXiv comment and PDF header).
- URL: https://arxiv.org/abs/2212.10560
- Quotes:
  - §3.3: "we randomly sample 200 instructions and randomly select 1 instance per instruction. We
    asked an expert annotator (author of this work) to label whether each instance is correct or
    not".
  - Table 2: "Does the instruction describe a valid task? 92%"; "Is the input appropriate for the
    instruction? 79%"; "Is the output a correct and acceptable response to the instruction and
    input? 58%"; "All fields are valid 54%".
  - §3.3: "even though the generations may contain errors, most of them are still in the correct
    format or partially correct".
- Applies: model-generated pairs from a single GPT-3 pass were fully valid only 54% of the time in
  a 200-sample audit by one annotator. A filter plus human spot-check sample is needed before
  training; the share we keep after filtering is something we must measure, not assume.
- Limitations: GPT-3 davinci in 2022, English, task generation not style rewriting; a single
  annotator; 200 items.

### AI models collapse when trained on recursively generated data (Nature)

- Authors: Ilia Shumailov, Zakhar Shumaylov, Yiren Zhao, Nicolas Papernot, Ross Anderson,
  Yarin Gal.
- Venue: Nature 631, 755–759 (2024), published 24 July 2024, open access.
  DOI 10.1038/s41586-024-07566-y. (Preprint: arXiv 2305.17493, "The Curse of Recursion".)
  An Author Correction has been published (linked from the article page; not read).
- URL: https://www.nature.com/articles/s41586-024-07566-y
- Quotes:
  - "What is model collapse?": "Model collapse is a degenerative process affecting generations of
    learned generative models, in which the data they generate end up polluting the training set
    of the next generation. Being trained on polluted data, they then mis-perceive reality."
  - Same section: "In early model collapse, the model begins losing information about the tails of
    the distribution; in late model collapse, the model converges to a distribution that carries
    little resemblance to the original one, often with substantially reduced variance."
  - Abstract: "indiscriminate use of model-generated content in training causes irreversible
    defects in the resulting models, in which tails of the original content distribution
    disappear."
  - "Model collapse in language models": "We fine-tune the OPT-125m causal language model [...] We
    fine-tune it on the wikitext2 dataset"; the two settings were "Five epochs, no original
    training data" and "Ten epochs, 10% of original training data preserved", with the finding
    "We find that preservation of the original data allows for better model fine-tuning and leads
    to only minor degradation of performance."
  - Figure caption: "We find that models trained on generated data are able to learn some of the
    original task, but with errors, as seen from the increase in perplexity."
- What "collapse" means there: a *multi-generation* loop in which model n+1 is trained only (or
  mostly) on samples of model n, and the learned distribution loses its tails and narrows.
- Does it apply to one round of style SFT? Not as defined. Our plan trains once on one batch of
  generated pairs, and the base model keeps its pretrained weights (LoRA). The paper's own
  generation-1 result shows that training on generated data already costs some fidelity (higher
  perplexity), and that mixing in original data limits the loss. The transferable warning is
  narrower: if casual targets come from one local generator, the adapter can learn that
  generator's narrow set of casual phrasings ("tail loss" within the casual register). That is my
  inference from the paper's mechanism, a HYPOTHESIS, not a claim the paper makes about style SFT.
- Limitations: OPT-125m, wikitext2, perplexity metric; no instruction tuning or style transfer.

---

## Q5. Style and formality transfer for Indian languages

### Few-shot Controllable Style Transfer for Low-Resource Multilingual Settings

- Authors: Kalpesh Krishna, Deepak Nathani, Xavier Garcia, Bidisha Samanta, Partha Talukdar.
- Venue: ACL 2022 (arXiv comment "ACL 2022 camera ready"); v2, 11 Mar 2022.
- URL: https://arxiv.org/abs/2110.07385
- Quotes:
  - Abstract: "we study a relevant low-resource setting: style transfer for languages where no
    style-labelled corpora are available. We notice that existing few-shot methods perform this
    task poorly, often copying inputs verbatim. [...] our model achieves 2-3x better performance in
    formality transfer and code-mixing addition across seven languages. [...] we crowdsource
    formality annotations for 4000 sentence pairs in four Indic languages".
  - §5.1: "we build a dataset of 1000 sentence pairs in each of four Indic languages (Hindi,
    Bengali, Kannada, Telugu) with formality and semantic similarity annotations. [...] To ensure
    crowdworkers understood "formality", we provided instructions following advice from
    professional Indian linguists, and asked two qualification questions in their native
    language."
  - §5.3: "we use LaBSE [...] LaBSE supports 109 languages, and is the only similarity model we
    found supporting all the Indic languages in this work. [...] we found that sentence pairs with
    LaBSE scores lower than 0.6 were almost never paraphrases. [...] we use a hard threshold
    (L = 0.75)".
  - §5.4: "we measure whether the input and output sentences are in the same language (LANG), the
    fraction of outputs copied verbatim from the input (COPY), and the 1-gram overlap".
  - §5.5: "AGG(x, y′) = ACC(x, y′) · SIM(x, y′) · LANG(y′)" (style accuracy × meaning kept × right
    language, per sentence).
  - Fig. 3 caption (Kannada): "In the right plot, we see the tradeoff between average style change
    and content similarity as λ is varied."
  - §6 (Main Experiments, discussion of Table 2): "In the baseline Hindi UR model, we notice high
    COPY rates (45.4%)".
  - §3.1 (training data): "Kreutzer et al. (2022), who audit 100 sentences in each language, and
    report 50% sentences in Marathi and 20% sentences in Hindi have the wrong language."
  - Appendix E.4, Table 11 (formality labels, three crowdworkers): Fleiss κ hi 0.21, bn 0.33,
    kn 0.22, te 0.21; caption: "All κ scores are well above a random annotation baseline,
    indicating fair agreement."
- Languages: formality transfer evaluated in Hindi, Bengali, Kannada, Telugu, Gujarati (Table 1)
  plus Swahili and Spanish (Table 3). **Tamil and Marathi are not evaluated.**
- Establishes: (1) a working metric recipe for Indic register change: style classifier
  (relative accuracy), LaBSE meaning threshold, language-ID, copy rate, combined per sentence;
  (2) style strength and meaning preservation trade off; (3) native crowdworkers agree on which
  of two Hindi or Kannada sentences is more formal only at "fair" level (κ ≈ 0.2).
- Applies: our evaluation should report style shift and meaning preservation jointly per item and
  count copies and wrong-language outputs; a single reviewer's formality judgments will be noisy,
  so pairwise judgments plus repeated items are needed (see Q6).
- Limitations: sentence-level rewriting of Samanantar/mC4 text with an mT5-XL-based model, not
  assistant replies from an instruction-tuned LLM; "informal" was defined by English exemplars
  such as "reading this rly makes u think" and transferred.

### XFORMAL: A Benchmark for Multilingual Formality Style Transfer

- Authors: Eleftheria Briakou, Di Lu, Ke Zhang, Joel Tetreault.
- Venue: NAACL 2021 (arXiv comment); v1, 8 Apr 2021.
- URL: https://arxiv.org/abs/2104.04108
- Quotes:
  - Abstract: "XFORMAL, a benchmark of multiple formal reformulations of informal text in
    Brazilian Portuguese, French, and Italian. Results on XFORMAL suggest that state-of-the-art
    style transfer approaches perform close to simple baselines".
  - §5.4: "We sample a subset of 100 sentences from XFORMAL per language, evaluate outputs of 5
    systems, and collect 5 judgments per instance."
  - §5.4 Formality: "on a 7-point discrete scale of −3 to 3"; Fluency: "on a discrete scale of 1 to
    5"; Meaning Preservation: "Turkers rate the two sentences' similarity on a 1 to 6 scale";
    Overall: "workers are asked to rank system outputs in the order of their overall formality,
    taking into account both fluency and meaning preservation."
  - §6: "The trade-off between meaning preservation and formality among models was also observed
    in EN".
- Applies: the standard human protocol rates formality, fluency and meaning as three separate
  axes, with several judges per item. Our budget allows one judge, so the reliability that comes
  from five judgments per instance is not available to us.
- Limitations: informal → formal direction (ours is the reverse); no Indic languages.

### CoCoA-MT: A Dataset and Benchmark for Contrastive Controlled MT with Application to Formality

- Authors: Maria Nădejde, Anna Currey, Benjamin Hsu, Xing Niu, Marcello Federico, Georgiana Dinu.
- Venue: NAACL 2022 (arXiv comment).
- URL: https://arxiv.org/abs/2205.04022
- Quotes:
  - Abstract: "We introduce an annotated dataset (CoCoA-MT) and an associated evaluation metric
    for training and evaluating formality-controlled MT models for six diverse target languages.
    We show that we can train formality-controlled models by fine-tuning on labeled contrastive
    data, achieving high accuracy (82% in-domain and 73% out-of-domain) while maintaining overall
    quality."
  - §3, Table 4 (two commercial MT systems, 300 samples, labels by professional translators):
    EN-HI system A "81.7" formal, "3.2" informal; system B "87.7" formal, "5.2" informal. Caption:
    "Percentage of system outputs labeled by professional translators according to the formality
    level: formal (F), informal (I), neutral (N), other (O)."
  - Translator guideline (Appendix): "Hindi: There are Formality markers for 2nd person in Hindi
    (meaning, I can address someone respectfully or in a casual way by changing the pronoun)."
  - Licence: released "under a CDLA-Sharing-1.0 license".
- Applies: independent evidence (MT systems, 2022) that Hindi output defaults to the formal
  register, and that formality can be controlled by fine-tuning on a small labelled contrastive
  set. Hindi is the only one of our six languages covered.
- Limitations: translation, not assistant generation; commercial MT in 2022; formality defined by
  grammatical markers (pronoun/verb), which is narrower than "casual vs textbook" vocabulary.

### In What Languages are Generative Language Models the Most Formal?

- Authors: Asım Ersoy, Gerson Vizcarra, Tasmiah Tahsin Mayeesha, Benjamin Muller.
- Venue: Findings of EMNLP 2023 (ACL Anthology 2023.findings-emnlp.175, per search result; arXiv
  v1 23 Feb 2023 read).
- URL: https://arxiv.org/abs/2302.12299
- Quotes:
  - Abstract: "We analyze the formality distributions of XGLM and BLOOM's predictions [...] in 5
    languages. We classify 1,200 generations per language as formal, informal, or incohesive [...]
    XGLM generates informal text in Arabic and Bengali when conditioned with informal prompts, much
    more than BLOOM. In addition, even though both models are highly biased toward the formal style
    when prompted neutrally, we find that the models generate a significant amount of informal
    predictions even when prompted with formal text."
  - §5.2: "In the case of Bengali, we see that XGLM(2.9B), BLOOM(3B) and BLOOM(7.1B) are almost
    neutral with small differences of -3% -6% and -3%, respectively, showing bias toward informal
    generations. On the other hand, we see XGLM(7.5B), surprisingly, showing significantly more
    bias toward formal generations than BLOOM(7.1B) with a difference of 33%."
  - Table 5 (Bengali, informal prompt → informal output): XGLM 2.9B "100.0%", BLOOM 3B "87.1%",
    XGLM 7.5B "98.8%", BLOOM 7.1B "91.9%".
- Applies: in base LMs of 3–7B, the register of the *prompt text itself* carried over to Bengali
  output in 87–100% of samples. This supports trying few-shot casual exemplars in option (c).
- Limitations: base (non-instruction-tuned) continuation models, not chat assistants; only
  Bengali among our six; the abstract's "biased toward formal" does not hold for Bengali in their
  own Table 4.

### Recent, weaker evidence (preprints; flagged)

- **Sharma, Maheshwari, Meesala, Beesetty, "The Invisible Gap: Romanized Indic Generation Fails
  Where Automatic Metrics Succeed"**, arXiv 2611.09085v1, 6 Nov 2026 (preprint, no venue).
  https://arxiv.org/abs/2611.09085
  - §5.3: "Gemini 2.5-flash Hindi exhibits this most starkly, consistently using hyper-formal
    Sanskrit-register vocabulary [...] that no casual speaker would use in digital communication."
  - §4.3: "Register appropriateness is the most commonly flagged failure dimension in evaluator
    notes".
  - §8.1: "This study uses one native speaker per language (Hindi, Telugu, Kannada). [...] it
    prevents formal inter-rater agreement measurement."
  - Applies: current frontier LLMs still produce over-formal Hindi, and embedding metrics
    (BGE-M3, BERTScore) did not detect register failures. Weak: 72-response human subset, one
    rater per language, romanized output only. The paper's "83% of Hindi messages" romanization
    figure is a secondary citation of Khullar et al. 2025 (arXiv 2512.10780), which I did not
    read: **NOT VERIFIED**.
- **Kialy, Shtarkberg, Klein, "A Universal Vibe? Finding and Controlling Language-Agnostic
  Informal Register with SAEs"**, arXiv 2603.26236v2, accepted at EMNLP 2026 (arXiv comment).
  https://arxiv.org/abs/2603.26236
  - Abstract: "activation steering with these features causally shifts output formality across all
    source languages and transfers zero-shot to six held-out languages".
  - §6.1: "GPT-4o-mini scores correlated with the human ratings at r = 0.62"; Appendix D.1:
    "0.768 (English), 0.803 (German), 0.474 (Hebrew), and 0.368 (Russian), with n=30 per
    language".
  - Applies: Gemma-2-9B-IT has a shared informal-register representation that also moved Hindi
    output (Table 2, r = −0.425 between steering strength and judged formality). But the Hindi
    formality scores came from an LLM judge that was never checked against a Hindi speaker, and
    judge-human agreement fell to r = 0.37–0.47 for non-Latin-script Russian and Hebrew.

### Formality control by prompting instruction-tuned LLMs in Indic languages

- **NOT FOUND.** I found no primary study that measures how well instructions or few-shot
  examples move instruction-tuned LLM replies from formal to casual in Hindi, Kannada, Tamil,
  Telugu, Bengali or Marathi. The closest evidence is Ersoy et al. (base models, Bengali) and the
  two preprints above.

---

## Q6. Evaluation: LLM judges for Indic languages, pairwise human preference, rater reliability

### Are Large Language Model-based Evaluators the Solution to Scaling Up Multilingual Evaluation?

- Authors: Rishav Hada, Varun Gumma, Adrian de Wynter, Harshita Diddee, Mohamed Ahmed,
  Monojit Choudhury, Kalika Bali, Sunayana Sitaram.
- Venue: Findings of EACL 2024 (arXiv comment); v2, 13 Feb 2024.
- URL: https://arxiv.org/abs/2309.07462
- Quotes:
  - Abstract: "calibrating them against 20K human judgments across three text-generation tasks,
    five metrics, and eight languages. Our analysis reveals a bias in GPT4-based evaluators towards
    higher scores, underscoring the necessity of calibration with native speaker judgments,
    especially in low-resource and non-Latin script languages".
  - §3: "We cover the following languages: English (En), French (Fr), German (De), Spanish (Es),
    Chinese (Zh), Japanese (Ja), Italian (It), Brazilian Portuguese (Pt-Br), and Czech (Cs). [...]
    We plan to extend our study to lower-resource languages in the future."
  - §6: "there is a noticeable bias towards positive scores, particularly when human opinions
    differ. [...] We find that PA and bias towards higher scores are particularly evident in
    non-Latin script languages such as Chinese and Japanese, and lower-resource languages such as
    Czech".
- **Important correction:** this paper contains **no Indian language**. Citing it as evidence that
  LLM judges are unreliable *for Indic languages* is NOT VERIFIED; it supports only the general
  pattern (over-scoring, worse in non-Latin and lower-resource languages).
- Limitations: GPT-4 judge (external API); summarization/open prompt/continue writing tasks.

### METAL: Towards Multilingual Meta-Evaluation

- Authors: Rishav Hada, Varun Gumma, Mohamed Ahmed, Kalika Bali, Sunayana Sitaram.
- Venue: Findings of NAACL 2024 (arXiv comment).
- URL: https://arxiv.org/abs/2404.01667
- Quotes:
  - §1: "for the task of summarization we create a dataset of 1000 summaries covering 10
    languages, with human ratings across 5 metrics. [...] Our findings show that the
    GPT-3.5-Turbo-based evaluator does not perform well across languages and metrics, while
    evaluators based on GPT-4 and PaLM2 perform better. [...] while GPT-4 and PaLM2 can achieve
    accuracy close to humans, the reasoning behind their evaluations is often flawed."
  - Appendix (languages): "En, Fr, Hi, Zh, Ar, Bn, Tr, Ja, Ru, and Sw".
  - §5.1: "For OCQ [...] GPT-4 and PaLM2 perform very closely to humans for Russian, however, there
    is a gap between the human and LLM scores on the rest of the languages."
  - §5.1: "for Bn and metrics LA and OCQ, both prompting strategies for GPT-3.5-Turbo do better
    than GPT-4 and PaLM2."
  - §1: "We find that the evaluation ability of LLMs significantly across languages [sic: verb
    missing in the original], motivating the creation of a meticulously crafted meta evaluation
    dataset covering all target languages before using LLM-based evaluators."
- Applies: covers Hindi and Bengali only. The authors' recommendation is to build a native-speaker
  meta-evaluation set per target language before trusting a judge. We can do this for Hindi and
  Kannada only.
- Limitations: judges are large API models (not usable here); summarization, not register.

### Chatbot Arena: An Open Platform for Evaluating LLMs by Human Preference

- Authors: Wei-Lin Chiang, Lianmin Zheng, Ying Sheng, Anastasios N. Angelopoulos, Tianle Li,
  Dacheng Li, Banghua Zhu, Hao Zhang, Michael I. Jordan, Joseph E. Gonzalez, Ion Stoica.
- Venue: ICML 2024, PMLR v235 (https://proceedings.mlr.press/v235/chiang24b.html).
- URL: https://arxiv.org/abs/2403.04132
- Quotes:
  - §4–5: "A standard score function in this setting is the vector of Bradley-Terry (BT)
    coefficients (Bradley & Terry, 1952)."
  - §5: "To compute confidence intervals on the BT coefficients, we employ two strategies: (1) the
    pivot bootstrap [...] and (2) the "sandwich" robust standard errors".
  - §6.3 (Validating Vote Quality), Table 3: "we observe high agreement rates (72% to 83%) between Arena crowd-user
    and experts in both setup. Note that agreement rates between two experts are around similar
    levels (79.4% and 89.8%). As for the 10%-20% disagreement between experts, it is mostly due to
    some user prompts don't have a ground truth answer."
- Applies: pairwise A/B with ties and a Bradley-Terry or simple win-rate analysis is the
  established human-preference method; even two expert raters disagree on 10–20% of pairs, which
  bounds how clean a single-reviewer verdict can be.
- Limitations: English-dominated crowd; thousands of raters; with two systems and one reviewer,
  a binomial win rate with a Wilson interval is the simpler equivalent of BT.

### Interval Estimation for a Binomial Proportion (Wilson interval)

- Authors: Lawrence D. Brown, T. Tony Cai, Anirban DasGupta. Statistical Science 16(2), 101–133,
  2001. DOI 10.1214/ss/1009213286. Abstract read via the Crossref record (full text not
  retrieved: Project Euclid did not serve the PDF to the script).
- Quote (abstract): "Based on this analysis, we recommend the Wilson interval or the equal-tailed
  Jeffreys prior interval for small n and the interval suggested in Agresti and Coull for larger
  n."
- Applies: per-language win rates from a few dozen to a few hundred pairwise judgments should be
  reported with Wilson intervals, not ±1.96·SE (Wald).

### (Meta-) Evaluation of Machine Translation (intra-rater reliability)

- Authors: Chris Callison-Burch, Cameron Fordyce, Philipp Koehn, Christof Monz, Josh Schroeder.
- Venue: Proceedings of the Second Workshop on Statistical Machine Translation (WMT 2007),
  ACL Anthology W07-0718.
- URL: https://aclanthology.org/W07-0718.pdf
- Quotes:
  - §3: "In order to measure intra-annotator agreement 10% of the items were repeated and evaluated
    twice by each judge."
  - §6.1, Tables 5–6: inter-annotator κ for absolute fluency .250 and adequacy .226 versus
    sentence ranking .373; intra-annotator κ for absolute fluency .537, adequacy .468, sentence
    ranking .623.
  - §6.1: "the inter-annotator agreement was barely considered fair, and the intra-annotator
    agreement was only moderate."
  - §6.2: "This suggests that fluency and adequacy should be replaced with ranking tasks in future
    evaluation exercises."
- Applies: the concrete, citable recipe for a single reviewer: re-show ~10% of items blind and
  report self-agreement (κ); prefer relative judgments (A vs B) over absolute scales, because
  both inter- and intra-rater agreement were higher for ranking.
- Limitations: MT evaluation, 2007, European languages.

---

## Q7. Does casual Indic conversation imply code-mixing or romanization?

### "I am borrowing ya mixing?" An Analysis of English-Hindi Code Mixing in Facebook

- Authors: Kalika Bali, Jatin Sharma, Monojit Choudhury, Yogarshi Vyas.
- Venue: First Workshop on Computational Approaches to Code Switching (EMNLP 2014), ACL Anthology
  W14-3914.
- URL: https://aclanthology.org/W14-3914.pdf
- Quotes:
  - §2: "While a number of posts were in the Devanagari script, the largest representation was
    that of Roman script."
  - §3: "Looking at the 398 Hindi matrices, we find that 23.7% of them show at least one En
    embedding as compared to only 7.2% of the En matrices with Hin embedding. In total 17.2% of
    all posts which consist of nearly a quarter of all words in the data show some amount of CM."
  - §3: "If we consider Code-Switching at a global level to include switching from one language to
    another within a conversation thread then all the threads in the data show code-switching".
- Data: comments on four public Facebook pages (Amitabh Bachchan, BBC Hindi, Narendra Modi,
  Shahrukh Khan), October 2013; Table 2(a) shows Roman script dominates (e.g. Amitabh Bachchan page:
  73 Devanagari vs 3,168 Roman posts).
- Applies: in informal Hindi online text, Roman script was the majority and English insertion into
  Hindi sentences was common (about one in four Hindi clauses). That supports asking the product
  owner whether "casual" should include English words and Roman script.
- Limitations: 2013, four celebrity/news pages, ~1,000 annotated posts, Hindi only, social media
  rather than one-to-one assistant chat.

### GLUECoS and LinCE (benchmarks; no prevalence figures)

- GLUECoS: Simran Khanuja, Sandipan Dandapat, Anirudh Srinivasan, Sunayana Sitaram, Monojit
  Choudhury. ACL 2020. https://arxiv.org/abs/2004.12376 . §1: "Code-switching, or code-mixing, is
  the use of more than one language in the same utterance or conversation and is prevalent in
  multilingual societies all over the world. It is a spoken phenomenon and is found most often in
  informal chat and social media on the Internet." Covers English-Hindi (Roman and Devanagari) and
  English-Spanish only.
- LinCE: Gustavo Aguilar, Sudipta Kar, Thamar Solorio. LREC 2020. https://arxiv.org/abs/2005.04322 .
  Abstract: "ten corpora covering four different code-switched language pairs (i.e.,
  Spanish-English, Nepali-English, Hindi-English, and Modern Standard Arabic-Egyptian Arabic)".
- Neither paper measures how often casual speech in our six languages is code-mixed. Their
  statement that code-mixing is "found most often in informal chat and social media" is asserted
  in the introduction, not measured.

### DravidianCodeMix

- Authors: Bharathi Raja Chakravarthi, Ruba Priyadharshini, Vigneshwaran Muralidaran, Navya Jose,
  Shardul Suryawanshi, Elizabeth Sherly, John P. McCrae. Language Resources and Evaluation journal
  manuscript; arXiv 2106.09460v1, 17 Jun 2021.
- URL: https://arxiv.org/abs/2106.09460
- Quotes:
  - §1: "social media users often use the Latin script for typing in these languages due to its
    ease of use and accessibility in handheld devices and computers".
  - Abstract: "The dataset consists of around 44,000 comments in Tamil-English, around 7,000
    comments in Kannada-English, and around 20,000 comments in Malayalam-English."
- Applies: Tamil-English and Kannada-English code-mixed, Latin-script informal text exists at scale
  (YouTube movie-trailer comments, 2019). Licence: not stated in the paper, **NOT VERIFIED**.
- Limitations: the corpus was *selected* for code-mixing, so it says nothing about how common
  code-mixing is; YouTube comments, not assistant replies.

### Product implication (inference, not a source claim)

The sources show that informal written Hindi online is frequently romanized and English-mixed, and
that Tamil, Kannada and Malayalam social-media users often type in Latin script. No source
measures what register users of an *assistant* expect in any of our six languages, or whether they
read code-mixed replies as "casual" or as "wrong language". That is a product decision to make
explicitly before any data is generated; it changes the target distribution, the language-ID check
in evaluation, and the tokenizer cost.

---

## Q8. Prompting for style, and LLM performance gaps in Indic languages

### MEGA: Multilingual Evaluation of Generative AI

- Authors: Kabir Ahuja, Harshita Diddee, Rishav Hada, Millicent Ochieng, Krithika Ramesh,
  Prachi Jain, Akshay Nambi, Tanuja Ganu, Sameer Segal, Maxamed Axmed, Kalika Bali,
  Sunayana Sitaram.
- Venue: EMNLP 2023 (arXiv comment); v4, 22 Oct 2023.
- URL: https://arxiv.org/abs/2303.12528
- Quotes:
  - §1: "there is a significant disparity between the performance of LLMs in English vs
    non-English languages, especially low-resource languages with non-Latin scripts for which
    fine-tuned models perform significantly better. While GPT-4 bridges this gap to some extent,
    the discrepancy still exists. Further, we find that for these languages it is often difficult to
    do better than simply machine translating the input in a target language to English and then
    sending it to the LLM for prediction (translate-test)."
  - §4: "the tokenizers for the OpenAI models are substantially worse for low-resource, non-latin
    script languages: where the fertility for languages like Malayalam and Tamil is so high (∼ 10)
    that the tokenizer essentially operates as a byte-level tokenizer for these languages."
- Applies: performance on Indic, non-Latin-script languages lags English, and tokenizer cost is
  higher, which matters for both an extra rewriter pass (option b) and long few-shot prompts
  (option c).
- Limitations: classification/QA/sequence-labelling benchmarks (IndicXNLI, IndicQA, etc.), not
  register or style; DV003, GPT-3.5-Turbo, GPT-4 in 2023.

Direct evidence that instructions or few-shot examples control register in an *instruction-tuned*
multilingual LLM for our languages: **NOT FOUND** (see Q5). Ersoy et al. (Bengali, base models)
is the nearest measured result.

---

## Q9. Openly licensed Indic data: is any of it conversational and informal?

| Resource | Our languages covered | Licence (where verified) | Conversational / informal? | Source |
|---|---|---|---|---|
| Aya Dataset (human-written prompt/completion) | all six | Apache 2.0 (dataset card) | Instruction pairs; register not annotated; card notes "diverse formality distinctions"; per-language counts NOT VERIFIED | arXiv 2402.06619 §3.1, Table 5; HF card |
| Aya Collection (templated + NLLB-translated) | all six (Table 5) | Per-dataset licences, "Where possible, we report the license" (§4); not checked per dataset | Translated/templated task data; translationese noted in Aya Model §2 | arXiv 2402.06619 §4 |
| Bactrian-X | hi, bn, mr, ta, te; **no kn** | CC BY-NC 4.0 (card) | Google-translated instructions + ChatGPT answers; non-commercial | HF card; arXiv 2305.15011 §3.1 |
| IndicAlign (IndicLLMSuite) | bn, kn, ta, te confirmed in card samples; hi, mr not confirmed from the card (paper says 14 languages without listing them in text) | CC BY 4.0 on the card; component licences (Dolly, OASST1, ShareGPT prompts, Llama-2/Mixtral outputs) NOT VERIFIED | Mostly translated or LLM-generated chats (Table 7: Wiki-Conv and Wiki-Chat are model-generated; Anudesh prompts are human, responses model-generated); Dolly-T, OpenAssistant-T, WikiHow also released romanized | arXiv 2403.06350 §4, Table 7; HF card |
| IndicCorp v2 | all six (23 Indic languages) | "CC-0 License" for data, MIT for code (release statement in the paper) | No: "we choose news articles as our primary sources" (§4.1) | arXiv 2212.05409 |
| CoCoA-MT | Hindi only | CDLA-Sharing-1.0 | Contrastive formal/informal translations (customer-support style); small | arXiv 2205.04022 |
| Krishna et al. formality pairs | hi, bn, kn, te | NOT VERIFIED (not checked) | Formality-annotated sentence pairs, machine-generated then rated | arXiv 2110.07385 §5.1 |
| DravidianCodeMix | ta, kn (+ ml) | NOT VERIFIED | Informal, code-mixed YouTube comments, not dialogues | arXiv 2106.09460 |

IndicLLMSuite also states (§3.2): "Recognizing the prevalent trend of "Romanized" Indic language
usage, particularly in informal settings and in digital communication, we extend Husain et al.
(2024) and transliterate the above-translated content in 14 languages to Roman script". The
prevalence is asserted, not measured, in that paper.

Bottom line for Q9: I found no openly licensed, human-written, *casual-register assistant
dialogue* dataset for any of the six languages. The open data that covers all six is either
human-written but register-unlabelled (Aya Dataset) or translated/synthetic (Aya Collection,
IndicAlign). This supports the premise that option (a) needs locally generated targets.

---

## Claim table

| # | Claim | Source | Exact location | Status |
|---|---|---|---|---|
| 1 | Alignment "is largely about learning style" (Superficial Alignment Hypothesis) | LIMA | §2 | SOURCE-BACKED (as hypothesis stated by authors, English 65B) |
| 2 | ~1,000 curated examples sufficed for a 65B model | LIMA | Abstract, §1 | SOURCE-BACKED |
| 3 | ~1,000 examples suffice for a smaller (≤7B) model | LIMA | §5 footnote 5 says ≥2,000 improved stability at 7B | NOT VERIFIED (paper points the other way) |
| 4 | Doubling data without more diversity did not improve quality; filtering raised quality | LIMA | §5, Figs. 5–6 | SOURCE-BACKED |
| 5 | 30 targeted examples changed a specific behaviour (multi-turn) | LIMA | §6, Fig. 7 | SOURCE-BACKED |
| 6 | Filtering 52k → 9,229 pairs with an LLM grader beat training on all 52k and a random 9k | AlpaGasus | Abstract, §2.3, §4.1 | SOURCE-BACKED |
| 7 | 9k OASST1 beat 450k FLAN v2 on chatbot performance | QLoRA | §1; App. B.4 | SOURCE-BACKED |
| 8 | Multilingual LoRA tuning is on par or better than per-language tuning at equal budget | Chen et al. | Abstract, §1, §3.2 | SOURCE-BACKED (none of our languages trained; Bengali test only) |
| 9 | 40 multilingual examples in an English set improve instruction-following in seen and unseen languages | Shaham et al. | Abstract, §3.2 | SOURCE-BACKED (PaLM 2, Hindi only of ours, not register) |
| 10 | Aya Dataset has 204,114 human-written pairs in 65 languages incl. all six of ours, Apache 2.0 | Aya Dataset | §3.1, Table 5; HF card | SOURCE-BACKED |
| 11 | Per-language counts of Aya Dataset for our six | — | not in paper or card | NOT VERIFIED |
| 12 | Human-written data was 0.7% of Aya model's training budget; translation introduced translationese | Aya Model | §3.2; §2 | SOURCE-BACKED |
| 13 | Bactrian-X covers Kannada | Bactrian-X card | 52-language table | NOT VERIFIED (Kannada absent; CC BY-NC 4.0) |
| 14 | LoRA forgets less than full fine-tuning; forgetting grows with training length and rank | Biderman et al. | Abstract, §4.2 | SOURCE-BACKED (Llama-2-7B, code/math) |
| 15 | Only 54% of Self-Instruct generated items were fully valid in a 200-item audit | Self-Instruct | §3.3, Table 2 | SOURCE-BACKED |
| 16 | Model collapse = multi-generation training on own outputs, tails lost first | Shumailov et al. | "What is model collapse?" | SOURCE-BACKED |
| 17 | One round of style SFT on synthetic data causes model collapse | Shumailov et al. | not studied | NOT VERIFIED (paper studies recursive generations; keeping 10% original data gave "only minor degradation") |
| 18 | Indic formality transfer evaluated in Hindi, Bengali, Kannada, Telugu (+ Gujarati); not Tamil or Marathi | Krishna et al. | §5.1, Table 1 | SOURCE-BACKED |
| 19 | Style strength trades off against meaning preservation | Krishna et al.; XFORMAL | Fig. 3 caption; §6 | SOURCE-BACKED |
| 20 | Native crowdworkers' formality labels agree only fairly (Fleiss κ hi 0.21, kn 0.22) | Krishna et al. | App. E.4, Table 11 | SOURCE-BACKED |
| 21 | Commercial EN→HI MT output was formal 81.7% / 87.7% of the time | CoCoA-MT | §3, Table 4 | SOURCE-BACKED (2022 MT systems) |
| 22 | Informal prompt text carried over to Bengali output in 87–100% of samples (3–7.5B base LMs) | Ersoy et al. | Table 5 | SOURCE-BACKED (base models, not chat) |
| 23 | Prompting instruction-tuned LLMs reliably controls casual register in our six languages | — | no primary study found | NOT VERIFIED |
| 24 | GPT-4 judges over-score, more so in non-Latin and lower-resource languages | Hada et al. | Abstract, §6 | SOURCE-BACKED (no Indic language studied) |
| 25 | LLM judges are unreliable for Indic languages specifically, per Hada et al. | Hada et al. | §3 language list has no Indic language | NOT VERIFIED |
| 26 | LLM judge quality differs by language; build a native meta-evaluation set first (Hindi, Bengali covered) | METAL | §1, §5.1 | SOURCE-BACKED |
| 27 | Two expert raters disagree on 10–20% of pairwise LLM comparisons | Chatbot Arena | §6.3, Table 3 | SOURCE-BACKED |
| 28 | Use Wilson (or Jeffreys) intervals for small-n binomial proportions | Brown, Cai, DasGupta | Abstract | SOURCE-BACKED (abstract only) |
| 29 | Repeat ~10% of items to measure intra-rater agreement; ranking is more reliable than absolute scales | Callison-Burch et al. 2007 | §3; §6.1 Tables 5–6; §6.2 | SOURCE-BACKED |
| 30 | Informal Hindi on Facebook (2013) was mostly Roman script; 17.2% of posts code-mixed | Bali et al. 2014 | §2 Table 2(a); §3 | SOURCE-BACKED (small, dated sample) |
| 31 | Casual speech in all six languages is typically code-mixed | GLUECoS / LinCE intros | asserted, not measured | NOT VERIFIED |
| 32 | 83% of Hindi WhatsApp messages are romanized | Sharma et al. 2026 citing Khullar et al. 2025 | secondary citation | NOT VERIFIED |
| 33 | Indic non-Latin-script languages lag English in LLM performance; tokenizer fertility ~10 for Tamil in OpenAI tokenizers | MEGA | §1; §4 | SOURCE-BACKED |
| 34 | No open, human-written casual-register assistant dialogue dataset exists for the six languages | survey of Q9 sources | absence across Aya, IndicAlign, IndicCorp, Bactrian-X | NOT VERIFIED (absence of evidence from the sources checked, not an exhaustive search) |

---

## What the literature does NOT tell us about our setup

1. **Data size for a 4B model learning casual Indic register.** LIMA's ~1,000 is for English and
   65B; its own 7B footnote suggests ≥2,000. No paper measures this for register, for a 4B model,
   or for Dravidian languages. We must measure a learning curve (e.g. 250 / 500 / 1,000 / 2,000
   pairs) ourselves.
2. **Whether a local model can generate or filter casual Kannada, Tamil, Telugu, Bengali,
   Marathi.** AlpaGasus and Self-Instruct used ChatGPT/GPT-3 in English. Nothing shows a local
   model producing natural casual register in these languages; the 2026 preprint suggests even
   frontier models default to over-formal Hindi.
3. **Cross-lingual transfer of register.** Shaham et al. and Chen et al. show transfer of
   instruction-following, not of register. Whether casual Hindi/Kannada pairs make Tamil or
   Marathi replies casual is untested.
4. **A ≤1B rewriter (option b).** No source evaluated a small Indic rewriter on assistant replies.
   Krishna et al. is sentence-level and shows 45.4% verbatim copying for a baseline Hindi model,
   plus a meaning-vs-style trade-off; long multi-sentence replies, lists, numbers and code inside
   replies are not covered.
5. **Prompting an instruction-tuned ~4B model for casual register (option c).** No primary
   measurement in any of the six languages.
6. **Forgetting from a small style LoRA.** Biderman et al. used ~100K code/math pairs and English
   benchmarks; the size of capability loss from a few-thousand-pair style adapter, and its effect
   on factual accuracy *inside* Indic replies, is not reported.
7. **Evaluation of Tamil, Telugu, Bengali, Marathi without a native reviewer.** METAL covers Hindi
   and Bengali with API judges; nothing validates a local judge for Kannada, Tamil, Telugu or
   Marathi register. For four of six languages we will have no human check; results there can only
   be reported as unverified.
8. **Single-reviewer reliability for register.** Krishna et al. report κ ≈ 0.2 between native
   crowdworkers on formality; there is no published intra-rater figure for Hindi/Kannada register
   judgments. We have to measure our reviewer's self-agreement on repeated items.
9. **What "casual" means to users.** No source measures what register Indian assistant users want,
   or whether code-mixed or romanized replies count as casual or as errors. This is a product
   decision, not something the literature settles.
10. **Licences of most candidate data.** Only Aya Dataset (Apache 2.0), Bactrian-X (CC BY-NC 4.0),
    IndicAlign card (CC BY 4.0, components unverified), IndicCorp v2 (CC-0) and CoCoA-MT
    (CDLA-Sharing-1.0) were checked.
