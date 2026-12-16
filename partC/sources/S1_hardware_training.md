# S1: Hardware and training-cost sources (A100 80GB, LoRA/QLoRA, memory, FLOPs, MFU, serving)

Retrieved 2026-12-14. Every quote below was read from the source itself, not recalled. For arXiv papers
the PDF was downloaded and converted with `pdftotext` (poppler); quotes were copied from that text, and
page numbers are PDF page numbers (where the PDF prints a page number, the two agree). For web docs the
page was fetched and the quoted sentence was found in the fetched text (`grep`). PDF text extraction loses
superscripts and some math layout; where that changes a symbol, the note says so (e.g. `1015` means 10^15).

SHA-256 of the files read (scratch copies, not committed):

| file | SHA-256 |
|---|---|
| NVIDIA A100 datasheet PDF | `c03facba5bb26d663bd3b836bfaf98c73c5c7a57733d248077d783f37ee1f37d` |
| arXiv 2106.09685v2 (LoRA) | `e9a0d3128767db616085dc0f4e6e455e672e89af823e8ed1282793682787395a` |
| arXiv 2305.14314v1 (QLoRA) | `33a4e757c19d6ea8d3cca8958fce8fe405e290272e135c99ee66065c775d5bd1` |
| arXiv 1910.02054v3 (ZeRO) | `c531734c7d9ee647fda9b4f0e1a6abd6d58ad34e862bc945451b09032be3167e` |
| arXiv 2001.08361v1 (Kaplan) | `a41bd7877fd1a6bcbba096b2619618bd2f90e02488f2365644903eb2f7c6a494` |
| arXiv 2204.02311v5 (PaLM) | `1e88f1f3027cd1abecb1713c1c08a89137c7730582549ec7ca78ca329f3f975d` |
| arXiv 2104.04473v5 (Megatron-LM) | `7d78344f7fd322c901ad14046eeeaa9fd798416ad35190ffc6a6ecca0f7f79b0` |
| arXiv 1604.06174v2 (Chen, checkpointing) | `fa7c0d5b846152159e9ac1033c2f082fd74d4200bffae896dc7d00a8808f0ffe` |
| arXiv 2205.05198v1 (Korthikanti) | `5fcd24e92a086f5671cbb8c0624cd42251d2d43324245da9d93b0b2289e46abc` |
| arXiv 2205.14135v2 (FlashAttention) | `ca7f9fda10b90fc05dd291a3accc85e9c1a4a860b99b31928dab03ed3fcb14e4` |

Web docs are live pages that change; their version as seen on 2026-12-14 is given per source.

---

## 1. NVIDIA A100 Tensor Core GPU datasheet

- **Title:** NVIDIA A100 Tensor Core GPU, Data Sheet (footer: "NVIDIA A100 TENSOR CORE GPU | DATA SHEET | Jun21 | 1")
- **Publisher:** NVIDIA Corporation ("© 2021 NVIDIA Corporation")
- **Date:** June 2021 (footer "Jun21"; PDF creation date 2021-06-25)
- **URL:** https://www.nvidia.com/content/dam/en-zz/Solutions/Data-Center/a100/pdf/nvidia-a100-datasheet-us-nvidia-1758950-r4-web.pdf
- **Location:** page 1, table "NVIDIA A100 TENSOR CORE GPU SPECIFICATIONS (SXM4 AND PCIE FORM FACTORS)", columns A100 40GB PCIe / A100 80GB PCIe / A100 40GB SXM / A100 80GB SXM.

Verbatim rows (values that span all four columns appear once in the PDF):

> FP64 9.7 TFLOPS
> FP64 Tensor Core 19.5 TFLOPS
> FP32 19.5 TFLOPS
> Tensor Float 32 (TF32) 156 TFLOPS | 312 TFLOPS*
> BFLOAT16 Tensor Core 312 TFLOPS | 624 TFLOPS*
> FP16 Tensor Core 312 TFLOPS | 624 TFLOPS*
> INT8 Tensor Core 624 TOPS | 1248 TOPS*
> GPU Memory 40GB / 80GB / 40GB / 80GB — HBM2 / HBM2e / HBM2 / HBM2e
> GPU Memory Bandwidth 1,555GB/s / 1,935GB/s / 1,555GB/s / 2,039GB/s
> Max Thermal Design Power (TDP) 250W / 300W / 400W / 400W
> Multi-Instance GPU Up to 7 MIGs @ 5GB / Up to 7 MIGs @ 10GB / Up to 7 MIGs @ 5GB / Up to 7 MIGs @ 10GB
> \* With sparsity

**Establishes:** A100 80GB has 80GB HBM2e; bandwidth 1,935 GB/s (80GB PCIe) and 2,039 GB/s (80GB SXM);
dense BF16 and FP16 Tensor Core peak is 312 TFLOPS (624 only "With sparsity"); TF32 dense peak 156 TFLOPS
(312 with sparsity). The same dense number is used by Megatron-LM ("The peak device throughput of an A100
GPU with 16-bit precision is 312 teraFLOP/s", §5, p.7) and PaLM App. B ("A100 GPUs with 312 peak matmul
TFLOP/s", p.66).

**Applies:** use 312e12 FLOP/s as the dense peak in any FLOPs-to-time estimate; never 624 (that assumes
2:4 structured sparsity, which a normal fine-tune does not use). Use 1,935 or 2,039 GB/s for memory-bound
decode estimates, depending on which form factor we have.

**Limitations:** the datasheet does not say whether "80GB" is 10^9 or 2^30 bytes; usable memory after the
CUDA context is lower and is not stated. Peak TFLOPS are theoretical; see §8 for achieved utilization. We
do not know whether the team's card is PCIe or SXM: the bandwidth and TDP differ, the TFLOPS do not.

---

## 2. LoRA: Low-Rank Adaptation of Large Language Models

- **Authors:** Edward J. Hu, Yelong Shen, Phillip Wallis, Zeyuan Allen-Zhu, Yuanzhi Li, Shean Wang, Lu Wang, Weizhu Chen (Microsoft)
- **Date:** v1 submitted 17 Jun 2021; read v2, 16 Oct 2021
- **URL:** https://arxiv.org/abs/2106.09685 (PDF read: https://arxiv.org/pdf/2106.09685, v2)

Quotes:

- Abstract, p.1: "Compared to GPT-3 175B fine-tuned with Adam, LoRA can reduce the number of trainable parameters by 10,000 times and the GPU memory requirement by 3 times. LoRA performs on-par or better than fine-tuning in model quality on RoBERTa, DeBERTa, GPT-2, and GPT-3, despite having fewer trainable parameters, a higher training throughput, and, unlike adapters, no additional inference latency."
- §4.1 "No Additional Inference Latency", p.4–5: "When deployed in production, we can explicitly compute and store W = W0 + BA and perform inference as usual. [...] When we need to switch to another downstream task, we can recover W0 by subtracting BA and then adding a different B′A′, a quick operation with very little memory overhead. Critically, this guarantees that we do not introduce any additional latency during inference compared to a fine-tuned model by construction."
- §4.2 "Practical Benefits and Limitations", p.5: "For a large Transformer trained with Adam, we reduce that VRAM usage by up to 2/3 if r ≪ dmodel as we do not need to store the optimizer states for the frozen parameters. On GPT-3 175B, we reduce the VRAM consumption during training from 1.2TB to 350GB. With r = 4 and only the query and value projection matrices being adapted, the checkpoint size is reduced by roughly 10,000× (from 350GB to 35MB)."
- Same paragraph, p.5: "We also observe a 25% speedup during training on GPT-3 175B compared to full fine-tuning as we do not need to calculate the gradient for the vast majority of the parameters."
- Same paragraph, p.5 (limitation): "it is not straightforward to batch inputs to different tasks with different A and B in a single forward pass, if one chooses to absorb A and B into W to eliminate additional inference latency. Though it is possible to not merge the weights and dynamically choose the LoRA modules to use for samples in a batch for scenarios where latency is not critical."
- §4.2, p.5: "We limit our study to only adapting the attention weights for downstream tasks and freeze the MLP modules".
- §5, p.6: "The number of trainable parameters is determined by the rank r and the shape of the original weights: |Θ| = 2 × L̂LoRA × dmodel × r, where L̂LoRA is the number of weight matrices we apply LoRA to."
- §7.1, p.10: "We set a parameter budget of 18M (roughly 35MB if stored in FP16) on GPT-3 175B, which corresponds to r = 8 if we adapt one type of attention weights or r = 4 if we adapt two types, for all 96 layers."
- Table 6, p.10, ranks tested: "r=1 r=2 r=4 r=8 r = 64"; caption: "To our surprise, a rank as small as one suffices for adapting both Wq and Wv on these datasets while training Wq alone needs a larger r."
- Table 18 caption (appendix): "Unlike on GPT-3 where r = 1 suffices for many tasks, here the performance peaks at r = 16 for validation loss and r = 4 for BLEU".

**Establishes:** LoRA freezes the base weights and trains low-rank A, B; memory saving comes from not
storing optimizer state (and gradients) for frozen weights ("up to 2/3" of VRAM, GPT-3: 1.2TB to 350GB);
adapters are tiny (35MB at r=4 on q,v for GPT-3); merged weights add zero inference latency; ranks studied
were 1 to 64, with r=4 or r=8 as the main GPT-3 settings.

**Applies:** a 4.2B LoRA run needs the frozen base in memory plus small adapter state; the adapter file is
small enough to ship; for serving, either merge (no latency, one model per task) or keep unmerged (multi-LoRA,
see §9).

**Limitations:** numbers are for GPT-3 175B with Adam on multi-GPU; "up to 2/3" excludes activations, which
LoRA does not reduce (see §3 and §10). The paper adapted only attention matrices; PEFT/TRL defaults may differ.
The 25% speedup is a single observation on GPT-3, not a general rule.

---

## 3. QLoRA: Efficient Finetuning of Quantized LLMs

- **Authors:** Tim Dettmers, Artidoro Pagnoni, Ari Holtzman, Luke Zettlemoyer (University of Washington)
- **Date:** v1, 23 May 2023 (read v1; header "Preprint. Under review.")
- **URL:** https://arxiv.org/abs/2305.14314 (PDF read: https://arxiv.org/pdf/2305.14314, v1)

Quotes:

- Abstract, p.1: "We present QLoRA, an efficient finetuning approach that reduces memory usage enough to finetune a 65B parameter model on a single 48GB GPU while preserving full 16-bit finetuning task performance. QLoRA backpropagates gradients through a frozen, 4-bit quantized pretrained language model into Low Rank Adapters (LoRA)."
- Abstract, p.1: "reaching 99.3% of the performance level of ChatGPT while only requiring 24 hours of finetuning on a single GPU."
- Abstract, p.1: "(a) 4-bit NormalFloat (NF4), a new data type that is information theoretically optimal for normally distributed weights (b) Double Quantization to reduce the average memory footprint by quantizing the quantization constants, and (c) Paged Optimizers to manage memory spikes."
- §1, p.1: "regular 16-bit finetuning of a LLaMA 65B parameter model [57] requires more than 780 GB of GPU memory."
- §1, p.2: "QLoRA reduces the average memory requirements of finetuning a 65B parameter model from >780GB of GPU memory to <48GB without degrading the runtime or predictive performance compared to a 16-bit fully finetuned baseline."
- §1, p.2: "the second best model reaching 97.8% of the performance level of ChatGPT on the Vicuna [10] benchmark, while being trainable in less than 12 hours on a single consumer GPU; using a single professional GPU over 24 hours we achieve 99.3% with our largest model".
- §1, p.2: "(2) Double Quantization, a method that quantizes the quantization constants, saving an average of about 0.37 bits per parameter (approximately 3 GB for a 65B model). (3) Paged Optimizers, using NVIDIA unified memory to avoid the gradient checkpointing memory spikes that occur when processing a mini-batch with a long sequence length."
- §1, p.2: "First, we find that data quality is far more important than dataset size, e.g., a 9k sample dataset (OASST1) outperformed a 450k sample dataset (FLAN v2, subsampled) on chatbot performance, even when both are meant to support instruction following generalization."
- §3 Double Quantization, p.5: "using 32-bit constants and a blocksize of 64 for W, quantization constants add 32/64 = 0.5 bits per parameter on average. [...] On average, for a blocksize of 64, this quantization reduces the memory footprint per parameter from 32/64 = 0.5 bits, to 8/64 + 32/(64 · 256) = 0.127 bits, a reduction of 0.373 bits per parameter."
- §3 Paged Optimizers, p.5: "We use this feature to allocate paged memory for the optimizer states which are then automatically evicted to CPU RAM when the GPU runs out-of-memory and paged back into GPU memory when the memory is needed in the optimizer update step."
- §2 "Memory Requirement of Parameter-Efficient Finetuning", p.3–4: "most of the memory footprint for LLM finetuning comes from activation gradients and not from the learned LoRA parameters. For a 7B LLaMA model trained on FLAN v2 with a batch size of 1, with LoRA weights equivalent to commonly used 0.2% of the original model weights[28, 37], the LoRA input gradients have a memory footprint of 567 MB while the LoRA parameters take up only 26 MB. With gradient checkpointing [9], the input gradients reduce to an average of 18 MB per sequence making them more memory intensive than all LoRA weights combined. In comparison, the 4-bit base model consumes 5,048 MB of memory. This highlights that gradient checkpointing is important".
- §6 (side box), p.6: "we do not provide hard measurements for Paged Optimizers since the paging only occurs when processing mini-batches with long sequence lengths, which is rare. We do, however, perform an analysis of the runtime of paged optimizers for 65B models on 48GB GPUs and find that with a batch size of 16, paged optimizers provide the same training speed as regular optimizers."
- Table 6 / Table 1 rows, p.2 and §5.3: "Guanaco 65B 41 GB", "Guanaco 33B 21 GB", "Guanaco 13B 10 GB", "Guanaco 7B 6 GB" (model size column).
- App. B.1, p.22: "OASST1 [...] It contains 161,443 unique messages distributed across 66,497 conversations and spanning 35 different languages. [...] we only use the top reply at each level in the conversation tree. This limits the dataset to 9,209 examples."
- Table 9, p.23, OASST1 rows (Batch size, LR, Steps, Target Length): "7B OASST1 16 2e-4 1875 - 512"; "65B OASST1 16 1e-4 1875 - 512".
- App. B.4, p.24: "We find that increasing the dataset size and increasing the number of epochs improves MMLU only marginally (0.0 - 0.5 MMLU), while the difference between datasets is up to 40x larger (1.5 - 8.0 MMLU)."
- App. G, p.26: "Depicted is also batch size 1 with a sequence length of 512 and gradient checkpointning. This means, if one uses a larger batch size, or if a long sequence is processed, the activation gradient might consume a considerable amount of memory."

**Establishes:** 4-bit NF4 base + LoRA adapters; quantization-constant overhead 0.5 bits/param without DQ,
0.127 bits/param with DQ; 65B fits under 48GB; style/chat fine-tuning on ~9.2k curated examples
(1875 steps x batch 16) produced their best chatbot; data quality beat size in their study; activations, not
adapters, dominate LoRA memory, and gradient checkpointing matters.

**Applies:** for a 4.2B model on 80GB, QLoRA is not needed to fit the weights (bf16 = 8.4 GB, see §10);
it would only trade speed/quality risk for memory we already have. The data-quality finding supports a
small, curated style dataset (thousands, not hundreds of thousands, of examples).

**Limitations:** LLaMA models, 2023, evaluation partly by GPT-4 and the Vicuna benchmark. "24 hours" is for
65B on one professional GPU, not our model. Bits-per-parameter is for the base weights only; it excludes
activations, LoRA weights and their optimizer state. Paper does not give a 4-bit vs 16-bit LoRA speed number
we can reuse (NOT VERIFIED: no such number found in the text).

---

## 4. ZeRO: Memory Optimizations Toward Training Trillion Parameter Models

- **Authors:** Samyam Rajbhandari, Jeff Rasley, Olatunji Ruwase, Yuxiong He (Microsoft)
- **Date:** v1 submitted 4 Oct 2019; read v3, 13 May 2020
- **URL:** https://arxiv.org/abs/1910.02054 (PDF read: https://arxiv.org/pdf/1910.02054, v3)

Quotes, §3.1 "Model States: Optimizer States, Gradients and Parameters", p.7–8 (exact):

> "Let's take Adam as a concrete example. Mixed precision training of a model with Ψ parameters using Adam requires enough memory to hold an fp16 copy of the parameters and the gradients, with memory requirements of 2Ψ and 2Ψ bytes respectively. In addition, it needs to hold the optimizer states: an fp32 copy of the parameters, momentum and variance, with memory requirements of 4Ψ, 4Ψ, and 4Ψ bytes, respectively. Let's use K to denote the memory multiplier of the optimizer states, i.e., the additional memory required to store them is KΨ bytes. Mixed-precision Adam has K = 12. In total, this results in 2Ψ + 2Ψ + KΨ = 16Ψ bytes of memory requirement. For a model such as GPT-2 with 1.5 Billion parameters, this leads to a memory requirement of at least 24 GB, which is significantly higher than the meager 3 GB of memory required to hold the fp16 parameters alone."

§3.2 "Residual Memory Consumption", p.8:

> "Activations can take up a significant amount of memory [7] during training. As a concrete example, the 1.5B parameter GPT-2 model trained with sequence length of 1K and batch size of 32 requires about 60 GB of memory. Activation checkpointing (or activation recomputation) is a common approach to reduce the activation memory by approximately the square root of the total activations at the expense of 33% re-computation overhead [7]. This would reduce the activation memory consumption of this model to about 8 GB."

**Establishes:** full fine-tuning with mixed-precision Adam needs 16 bytes per parameter for model states,
before activations; activations can exceed model states (60 GB for 1.5B at seq 1K, batch 32).

**Applies:** full fine-tuning of 4.2B: 16 x 4.2e9 = 67.2e9 bytes = 67.2 GB of model states before any
activation, buffer, or CUDA overhead (CALCULATED from the quoted formula; not a source number). That leaves
~12.8 GB of an 80 GB card for everything else, so full fine-tuning on one A100 80GB is tight at best;
LoRA removes the optimizer and gradient terms for the frozen weights.

**Limitations:** assumes fp16 gradients and fp32 master weights. The Hugging Face memory guide (§10b)
counts 4-byte fp32 gradients and gets 18 bytes/param; the two sources disagree by 2 bytes/param depending on
implementation. Neither covers 8-bit optimizers beyond the HF note.

---

## 5. Hugging Face PEFT documentation: LoRA conceptual guide

- **Publisher:** Hugging Face (PEFT library docs)
- **Version/date:** page shows "main" docs, latest stable listed as v0.22.0; no last-updated date shown
- **URL:** https://huggingface.co/docs/peft/main/en/conceptual_guides/lora
- **Location:** top section "LoRA" and section "Merge LoRA weights into the base model"

Quotes (found verbatim in fetched page text):

- "This conceptual guide gives a brief overview of LoRA, a technique that accelerates the fine-tuning of large models while consuming less memory."
- "The original weight matrix remains frozen and doesn't receive any further adjustments."
- "LoRA makes fine-tuning more efficient by drastically reducing the number of trainable parameters."
- "LoRA does not add any inference latency because adapter weights can be merged with the base model."
- "However, for simplicity and further parameter efficiency, in Transformer models LoRA is typically applied to attention blocks only. The resulting number of trainable parameters in a LoRA model depends on the size of the low-rank update matrices, which is determined mainly by the rank r and the shape of the original weight matrix."
- "While LoRA is significantly smaller and faster to train, you may encounter latency issues during inference due to separately loading the base model and the LoRA model. To eliminate latency, use the merge_and_unload() function to merge the adapter weights with the base model which allows you to effectively use the newly merged model as a standalone model."
- "Use merge_adapter() to merge the LoRa layers into the base model while retaining the PeftModel. This will help in later unmerging, deleting, loading different adapters and so on."

**Establishes:** PEFT's own statement of frozen base, fewer trainable params, and merge to remove latency.

**Applies:** `merge_and_unload()` is the documented path to a standalone merged 4.2B checkpoint for serving.

**Limitations:** gives no numeric memory figures; "consuming less memory" is qualitative. Live page,
may change.

---

## 6. Hugging Face TRL documentation: SFTTrainer and Reducing Memory Usage

- **Publisher:** Hugging Face (TRL library docs)
- **Version/date:** live page at "main", version selector showing v1.20.0 as latest; no date shown. Text read
  from the doc source `docs/source/sft_trainer.md` and `docs/source/reducing_memory_usage.md` in the
  huggingface/trl GitHub repo (main branch, 2026-12-14); the live page was checked to contain the same "example packing" sentence.
- **URLs:** https://huggingface.co/docs/trl/main/en/sft_trainer ; https://huggingface.co/docs/trl/main/en/reducing_memory_usage

Quotes, SFT Trainer page, section "Expected dataset type and format":

- "SFT supports both language modeling and prompt-completion datasets. The [`SFTTrainer`] is compatible with both standard and conversational dataset formats. When provided with a conversational dataset, the trainer will automatically apply the chat template to the dataset."
- Example formats shown: `{"messages": [{"role": "user", ...}, {"role": "assistant", ...}]}` (conversational language modeling) and `{"prompt": [{"role": "user", ...}], "completion": [{"role": "assistant", ...}]}` (conversational prompt-completion).

Section "Packing":

- "[`SFTTrainer`] supports _example packing_, where multiple examples are packed in the same input sequence to increase training efficiency. To enable packing, simply pass `packing=True` to the [`SFTConfig`] constructor."

Section on loss masking:

- "To train on assistant messages only, use a conversational dataset and set `assistant_only_loss=True` in the [`SFTConfig`]."
- "To train on completion only, use a prompt-completion dataset. By default, the trainer computes the loss on the completion tokens only, ignoring the prompt tokens."

Section "Train adapters with PEFT":

- "We support tight integration with 🤗 PEFT library, allowing any user to conveniently train adapters and share them on the Hub, rather than training the entire model." (example passes `peft_config=LoraConfig()` to `SFTTrainer`)

Reducing Memory Usage page:

- "If `max_length` is too small, a significant portion of your tokens will be discarded and won't contribute to training. If it's too large, memory usage can spike, potentially leading to out-of-memory (OOM) errors. Without packing or padding-free, a large `max_length` may also result in inefficient training, as many tokens will be padding."
- "Parameter-Efficient Fine-Tuning (PEFT) methods like LoRA are among the most effective techniques for reducing memory usage during training. Instead of training all model parameters, PEFT methods train only a small number of adapter parameters, significantly reducing memory requirements and enabling fine-tuning of larger models on limited hardware."
- "PEFT can be combined with other memory reduction techniques such as quantization (4-bit or 8-bit) for even greater memory savings."
- "Activation offloading is a memory efficiency technique that reduces GPU VRAM usage by temporarily moving activation tensors to CPU RAM during the forward pass and bringing them back only when needed for the backward pass. This significantly reduces peak memory usage at the cost of slightly increased training time."

**Establishes:** a casual-reply style dataset can be fed as conversational `messages` or prompt-completion
records; loss can be restricted to assistant/completion tokens; packing and PEFT are one-flag options;
`max_length` is the main activation-memory lever.

**Limitations:** no numeric memory guidance (no GB figures, no tokens/s). Live docs on the main branch;
flags may differ in the version the team installs. The default `max_length` value was not checked (NOT VERIFIED).

---

## 7. Training FLOPs ≈ 6·N per token (Kaplan et al. 2020)

- **Title:** Scaling Laws for Neural Language Models
- **Authors:** Jared Kaplan, Sam McCandlish, Tom Henighan, Tom B. Brown, Benjamin Chess, Rewon Child, Scott Gray, Alec Radford, Jeffrey Wu, Dario Amodei (OpenAI / Johns Hopkins)
- **Date:** v1, 23 Jan 2020 (read v1)
- **URL:** https://arxiv.org/abs/2001.08361 (PDF read: https://arxiv.org/pdf/2001.08361, v1)

Quotes:

- §1.3 Notation, p.6: "C ≈ 6NBS – an estimate of the total non-embedding training compute, where B is the batch size, and S is the number of training steps (ie parameter updates). We quote numerical values in PF-days, where one PF-day = 10^15 × 24 × 3600 = 8.64 × 10^19 floating point operations." (PDF text shows "1015" and "1019"; the exponents are superscripts lost in extraction.)
- §1.3, p.6: "N – the number of model parameters, excluding all vocabulary and positional embeddings"; "D – the dataset size in tokens".
- §2.1, p.6: "Evaluating a forward pass of the Transformer involves roughly Cforward ≈ 2N + 2nlayer nctx dmodel add-multiply operations, where the factor of two comes from the multiply-accumulate operation used in matrix multiplication."
- §2.1, p.7: "For contexts and models with dmodel > nctx/12, the context-dependent computational cost per token is a relatively small fraction of the total compute. [...] Accounting for the backwards pass (approximately twice the compute as the forwards pass), we then define the estimated non-embedding compute as C ≈ 6N floating point operators per training token."
- §3.3 "Performance with Dataset Size and Compute", p.9: "The total amount of non-embedding compute used during training can be estimated as C = 6NBS, where B is the batch size, S is the number of parameter updates, and the factor of 6 accounts for the forward and backward passes."

PaLM App. B (p.66) restates it with the split: "an N-parameter decoder-only model requires 6N matmul FLOPs per token seen (2N for forward and 4N for backward)".

**Establishes:** training compute ≈ 6 x N x D (B x S = tokens processed = D), with 2N forward and 4N backward.

**Applies:** for full fine-tuning, FLOPs = 6 x 4.2e9 x tokens = 2.52e16 FLOPs per million tokens
(CALCULATED). Divide by (312e12 x MFU) for seconds.

**Limitations:** excludes the attention term 2·nlayer·nctx·d, which grows with sequence length; N excludes
embeddings. For LoRA with a frozen base, the backward pass skips weight gradients of frozen matrices but
still computes activation gradients, so the factor is below 6. No source read here states the LoRA factor
(NOT VERIFIED; the "~4N" figure some people use is a derivation, not a quoted number). LoRA §4.2's
"25% speedup" on GPT-3 is the only measured hint found. Gradient checkpointing adds a recompute forward
(+2N), which MFU excludes but wall-clock includes.

---

## 8. Model FLOPs Utilization (MFU): PaLM and Megatron-LM

### 8a. PaLM

- **Title:** PaLM: Scaling Language Modeling with Pathways
- **Authors:** Aakanksha Chowdhery, Sharan Narang, Jacob Devlin, et al. (Google Research)
- **Date:** v1 submitted 5 Apr 2022; read v5, 5 Oct 2022
- **URL:** https://arxiv.org/abs/2204.02311 (PDF read: https://arxiv.org/pdf/2204.02311, v5)

Quotes:

- §4.1 "Training Efficiency", p.9: "We propose a new metric for efficiency that is implementation-independent and permits a cleaner comparison of system efficiency, called model FLOPs utilization (MFU). This is the ratio of the observed throughput (tokens-per-second) relative to the theoretical maximum throughput of a system operating at peak FLOPs. Crucially, the "theoretical maximum" throughput only accounts for the required operations to compute the forward+backward passes, and not rematerialization."
- Table 3, p.9 (Model / # of Parameters / Accelerator chips / Model FLOPS utilization): "GPT-3 175B V100 21.3%"; "Gopher 280B 4096 TPU v3 32.5%"; "Megatron-Turing NLG 530B 2240 A100 30.2%"; "PaLM 540B 6144 TPU v4 46.2%". Caption: "The corresponding hardware FLOPs utilization of PaLM is 57.8%."
- App. B, p.66: "The MFU calculation for Megatron–Turing NLG 530B is as follows: it was trained on A100 GPUs with 312 peak matmul TFLOP/s, and achieved a training throughput of 65.43K tokens/second (1920 × 2048/60.1) on 2240 GPUs (Smith et al., 2022), resulting in MFU of 29.7% without attention ((65.43 × 6 × 530)/(312 × 2240)) or 30.2% with it."
- App. B, p.66: "If a given group of accelerators have a total theoretical peak matmul throughput of P FLOPs per second, the model FLOPs utilization is the ratio of the achieved throughput in tokens per second to the theoretical peak throughput R = P / (6N + 12LHQT)."

### 8b. Megatron-LM (Narayanan et al. 2021)

- **Title:** Efficient Large-Scale Language Model Training on GPU Clusters Using Megatron-LM
- **Authors:** Deepak Narayanan, Mohammad Shoeybi, Jared Casper, Patrick LeGresley, Mostofa Patwary, Vijay Korthikanti, Dmitri Vainbrand, Prethvi Kashinkunti, Julie Bernauer, Bryan Catanzaro, Amar Phanishayee, Matei Zaharia (NVIDIA, Stanford, Microsoft Research)
- **Date:** v1 submitted 9 Apr 2021; read v5, 23 Aug 2021 (SC '21)
- **URL:** https://arxiv.org/abs/2104.04473 (PDF read: https://arxiv.org/pdf/2104.04473, v5)

Quotes:

- Abstract, p.1: "Our approach allows us to perform training iterations on a model with 1 trillion parameters at 502 petaFLOP/s on 3072 GPUs (per-GPU throughput of 52% of theoretical peak)."
- §5, p.7: "Each cluster node has 8 NVIDIA 80-GB A100 GPUs [...] The peak device throughput of an A100 GPU with 16-bit precision is 312 teraFLOP/s."
- Table 1, p.8 ("Weak-scaling throughput for GPT models ranging from 1 billion to 1 trillion parameters"), columns include "Achieved teraFlOP/s per GPU" and "Percentage of theoretical peak FLOP/s". Rows (params in billions → TFLOP/s per GPU, % of peak): 1.7 → 137, 44%; 3.6 → 138, 44%; 7.5 → 142, 46%; 18.4 → 135, 43%; 39.1 → 138, 44%; 76.1 → 140, 45%; 145.6 → 148, 47%; 310.1 → 155, 50%; 529.6 → 163, 52%; 1008.0 → 163, 52%. The 1.7B row uses 32 GPUs, the 3.6B row 64 GPUs.
- §5.1, p.8: "Note that throughput is measured for end-to-end training, i.e., includes all operations including data loading, optimizer steps, communication, and logging. We achieve 52% of peak device throughput for the largest model, and 44% of peak device throughput for the smallest model."
- §5.1, p.8: "We also note that equation (3) assumes activation recomputation and takes into account the floating-point operations associated with the extra forward pass." (so these percentages count recompute FLOPs: closer to PaLM's HFU than MFU)
- Related-work discussion, p.11: DeepSpeed trained trillion-parameter models "with lower throughput than what was shown in this paper (52% vs. 36% of peak)".

**Establishes:** on A100, well-tuned large-scale training reaches 44–52% of the 312 TFLOP/s peak (Megatron,
counting recompute FLOPs); MFU reported for MT-NLG 530B on A100 is 29.7–30.2%; GPT-3 on V100 21.3%. A
realistic planning range for A100 training is roughly 30–50% of dense peak at best for highly tuned
large-scale systems.

**Applies:** for a single-GPU LoRA fine-tune with Hugging Face Trainer, these are upper references, not
expectations. Planning with ~30% (and checking 20–50% as sensitivity) is an ASSUMED input, not a
source-backed number for our setup.

**Limitations:** none of these sources measures a single-GPU, 4B-class, LoRA, HF Trainer run. Megatron's
percentages include recompute FLOPs (HFU-like) and use heavily optimized kernels; PaLM's MFU numbers are for
540B-scale runs. No primary source found for single-A100 LoRA MFU (NOT VERIFIED).

---

## 9. vLLM documentation: LoRA adapters and GPU memory utilization

- **Publisher:** vLLM project (docs.vllm.ai)
- **Version/date:** "latest" docs, fetched 2026-12-14; no release number shown in the page text extracted.
  Text read from `docs/features/lora.md` and `vllm/config/cache.py` on the vllm-project/vllm main branch, and
  matching text confirmed on the live pages.
- **URLs:** https://docs.vllm.ai/en/latest/features/lora/ ; https://docs.vllm.ai/en/latest/configuration/engine_args/ (`--gpu-memory-utilization`)

Quotes, LoRA Adapters page:

- "This document shows you how to use LoRA adapters with vLLM on top of a base model."
- "Adapters can be efficiently served on a per-request basis with minimal overhead."
- Section "Serving LoRA Adapters": "LoRA adapted models can also be served with the Open-AI compatible vLLM server. To do so, we use `--lora-modules {name}={path} {name}={path}` to specify each LoRA module when we kick off the server". "The server entrypoint accepts all other LoRA configuration parameters (`max_loras`, `max_lora_rank`, `max_cpu_loras`, etc.), which will apply to all forthcoming requests."
- "Requests can specify the LoRA adapter as if it were any other model via the `model` request parameter. The requests will be processed according to the server-wide LoRA configuration (i.e. in parallel with base model requests, and potentially other LoRA adapter requests if they were provided and `max_loras` is set high enough)."
- Section "Configuring `max_lora_rank`": "The `--max-lora-rank` parameter controls the maximum rank allowed for LoRA adapters. This setting affects memory allocation and performance"; "**Avoid setting it too high** - using a value much larger than needed wastes memory and can cause performance issues".

Quote, engine args `--gpu-memory-utilization`:

> "The fraction of GPU memory to be used for the model executor, which can range from 0 to 1. For example, a value of 0.5 would imply 50% GPU memory utilization. This is a per-instance limit, and only applies to the current vLLM instance. It does not matter if you have another vLLM instance running on the same GPU. For example, if you have two vLLM instances running on the same GPU, you can set the GPU memory utilization to 0.5 for each instance. On non-GPU installs, this value controls the corresponding device memory utilization. If unspecified, 1.0 with the extensible KV cache (sized from measured memory) and 0.92 otherwise; see resolved_gpu_memory_utilization. With the extensible KV cache (the default on CUDA and ROCm), leave this unset unless something needs memory that vLLM does not measure: other processes sharing the GPU (including ones that allocate after vLLM has started) [...]. A lower value takes memory away from the KV cache."

**Establishes:** vLLM serves unmerged LoRA adapters per request alongside the base model (multi-LoRA) and
two vLLM instances can share one GPU by splitting `gpu_memory_utilization`; any memory given to a second
process comes out of the KV cache.

**Applies:** a casual-style adapter can be served next to the base model on one A100 without a second copy
of the 4.2B weights; a second model (e.g. <=1B) can share the card if each instance gets a fraction.

**Limitations:** the docs give no number for the LoRA overhead ("minimal overhead" is qualitative), so a
throughput/latency penalty for unmerged adapters is NOT VERIFIED and would need a benchmark. The default
(1.0 vs 0.92) depends on the vLLM version and the KV-cache mode; the version the team runs must be checked.
Live docs, main branch.

---

## 10. Memory beyond weights: activations, checkpointing, attention

Base arithmetic (CALCULATED, not a source number): 4.2e9 parameters x 2 bytes (bf16) = 8.4e9 bytes =
8.4 GB (decimal) = 7.82 GiB. This is the frozen base only. Activations come on top and are what decide
whether a LoRA run fits at a given batch size and sequence length.

### 10a. Chen et al. 2016, gradient checkpointing

- **Title:** Training Deep Nets with Sublinear Memory Cost
- **Authors:** Tianqi Chen, Bing Xu, Chiyuan Zhang, Carlos Guestrin
- **Date:** v1 21 Apr 2016; read v2, 22 Apr 2016
- **URL:** https://arxiv.org/abs/1604.06174

Quotes:

- Abstract, p.1: "we design an algorithm that costs O(√n) memory to train a n layer network, with only the computational cost of an extra forward pass per mini-batch."
- §5.4, p.10: "Because of the double forward cost in gradient calculation, the sublinear allocation strategy costs 30% additional runtime compared to the normal strategy."

### 10b. Hugging Face Transformers docs: gradient checkpointing and GPU memory usage

- **Publisher:** Hugging Face (Transformers docs, main branch, fetched 2026-12-14; no date shown)
- **URLs:** https://huggingface.co/docs/transformers/main/grad_checkpointing ; https://huggingface.co/docs/transformers/main/model_memory_anatomy
- Note: the older URL `.../perf_train_gpu_one` now serves an inference-optimization overview, so these two pages were used instead (found via the docs index `llms.txt`).

Quotes:

- Gradient checkpointing page: "The forward pass typically caches all intermediate activations for the backward pass to reuse. However, activations scale with batch size and sequence length. Gradient checkpointing only saves certain activations and discards the rest. This forces the backward pass to recompute some of the activations on-the-fly as they're needed." "Training is typically slower because the backward pass recomputes discarded activations, but checkpointing reduces activation memory." "Set `gradient_checkpointing=True` to enable."
- GPU memory usage page: "Training a 4B parameter model in mixed precision on a batch size of 16 requires roughly 85GB of GPU memory."
- Same page: "In mixed precision training, two copies of the weights are required - one in fp16 for the forward/backward pass and one in fp32 as the "main copy" for stable weight updates. This equates to 6 bytes per parameter." "Optimizer states such as Adam store two extra tensors per parameter, the momentum and variance, which are both in fp32. That's an additional 8 bytes per parameter." "Gradient tensors are computed for each parameter in the backward pass. This is kept in fp32 so that's 4 bytes per parameter." "Forward activations [...] vary in size with batch size, sequence length, model depth, and hidden size. This is why batch size or sequence length can exhaust GPU memory even if the model itself fits."

Limitation: the "4B ... 85GB" figure gives no sequence length and no derivation, so treat it as an
order-of-magnitude warning for full fine-tuning, not as an input. Its 6+8+4 = 18 bytes/param differs from
ZeRO's 16 (fp32 vs fp16 gradients).

### 10c. Korthikanti et al. 2022, activation memory per layer (added at coordinator's request)

- **Title:** Reducing Activation Recomputation in Large Transformer Models
- **Authors:** Vijay Korthikanti, Jared Casper, Sangkug Lym, Lawrence McAfee, Michael Andersch, Mohammad Shoeybi, Bryan Catanzaro (NVIDIA)
- **Date:** v1, 10 May 2022 (read v1)
- **URL:** https://arxiv.org/abs/2205.05198 (PDF read: https://arxiv.org/pdf/2205.05198, v1)

Symbols, Table 1 "Variable names", p.2–3: "a number of attention heads; b microbatch size; h hidden
dimension size; L number of transformer layers; p pipeline parallel size; s sequence length; t tensor
parallel size; v vocabulary size".

Quotes:

- §4, p.4: "We also assume that the network and the activations are stored in a 16-bit floating point format and therefore each element requires 2 bytes for storage. The only exceptions are the dropout masks which only require a single byte per element. Note that all the reported sizes in this section are in bytes and not number of elements unless explicitly mentioned."
- §4.1, p.4 (components): "the attention block requires 11sbh + 5as²b bytes of storage." "In total, MLP block requires 19sbh bytes of storage." "Each layer norm stores its input with size 2sbh and therefore in total, we will need 4sbh of storage."
- §4.1, Equation (1), p.4: "Summing the memory required for attention, MLP, and the layer-norms, the memory required to store the activations for a single layer of a transformer network is: Activations memory per layer = sbh(34 + 5as/h)." (PDF layout splits the fraction; 11 + 19 + 4 = 34 sbh, plus 5as²b = sbh·5as/h.)
- §5, p.8: "Activation recomputation [5] overcomes this memory limitation by storing (or "checkpointing") the input activations to a group of layers and recomputing other required activations using an extra forward pass during back-propagation (this is referred to in this paper as full activation recomputation). Assuming the groups contain only a single layer, and ignoring activations outside of the transformer layers, this method reduces the total required memory for activations to 2sbhL."
- Table 2, p.9 ("Activations memory, in bytes, per transformer layer for different techniques"): "no parallelism: sbh(34 + 5as/h)"; "full activation recomputation: sbh(2)".
- §5, p.9: "This reduction does come at the cost of the recomputation (an extra forward pass) which can introduce as much as 30 − 40% computational time overhead."
- §1, p.2: "In our training runs, we observe 30 − 40% execution time overhead when full activation recomputation is used."

**Establishes:** per-layer activation bytes = s·b·h·(34 + 5·a·s/h) for 16-bit activations; with full
recomputation only the layer input, 2·s·b·h bytes per layer, is kept (2sbhL total), at 30–40% extra time.
The 5as/h term is the stored s×s attention softmax, dropout mask and dropout output.

**Applies:** to estimate LoRA activation memory, plug in our model's s, b, h, a, L. With checkpointing,
2·s·b·h·L bytes (plus one layer's full activations during its recompute) is the floor.

**Limitations:** derived for a GPT-style layer with a 4h GeLU MLP, multi-head attention, and dropout. A
modern 4.2B decoder (SwiGLU MLP with different width, GQA, no dropout, FlashAttention) will have different
constants: dropout masks (1 byte each) drop out, the MLP term changes, and FlashAttention should remove most of the
5as/h term (see 10d). Excludes logits/loss memory (s·b·v), which for large vocabularies can be large; the
paper treats output-layer terms separately (§4.3 "Total Activations Memory"). The formula is in bytes, not elements; LoRA
adds small extra activations for the adapter path that the paper does not cover.

### 10d. FlashAttention (Dao et al. 2022)

- **Title:** FlashAttention: Fast and Memory-Efficient Exact Attention with IO-Awareness
- **Authors:** Tri Dao, Daniel Y. Fu, Stefano Ermon, Atri Rudra, Christopher Ré (Stanford, University at Buffalo)
- **Date:** v1 27 May 2022; read v2, 23 Jun 2022
- **URL:** https://arxiv.org/abs/2205.14135 (PDF read: https://arxiv.org/pdf/2205.14135, v2)

Quotes:

- Figure 1 caption, p.2: "FlashAttention does not read and write the large N × N attention matrix to HBM, resulting in an 7.6× speedup on the attention computation."
- §3, p.4: "We show how to compute exact attention with fewer HBM reads/writes and without storing large intermediate matrices for the backward pass."
- §3.1 "Recomputation", p.5: "One of our goals is to not store O(N²) intermediate values for the backward pass. The backward pass typically requires the matrices S, P ∈ R^{N×N} to compute the gradients with respect to Q, K, V. However, by storing the output O and the softmax normalization statistics (m, ℓ), we can recompute the attention matrix S and P easily in the backward pass from blocks of Q, K, V in SRAM."
- Theorem 1, p.5: "Algorithm 1 returns O = softmax(QKᵀ)V with O(N²d) FLOPs and requires O(N) additional memory beyond inputs and output."
- §4.3 "Benchmarking Attention", paragraph "Memory Footprint", p.10: "FlashAttention and block-sparse FlashAttention have the same memory footprint, which grows linearly with sequence length. FlashAttention is up to 20× more memory efficient than exact attention baselines".

**Establishes:** with FlashAttention the s×s attention matrix is not stored; extra attention memory is
linear in sequence length. Our inference (not stated in either paper): with FlashAttention the 5as/h term of Korthikanti's formula, which is the stored s×s softmax and dropout tensors, largely disappears.

**Limitations:** FlashAttention v1 paper (2022); the kernel actually used (FA2/FA3/SDPA) must be checked
in the training config. Still quadratic in FLOPs.

---

## Summary table

| fact | value | source | exact location | status |
|---|---|---|---|---|
| A100 80GB memory type | 80GB HBM2e | NVIDIA A100 datasheet (Jun21) | p.1 spec table, "GPU Memory" row | SOURCE-BACKED |
| A100 80GB PCIe bandwidth | 1,935 GB/s | NVIDIA A100 datasheet | p.1, "GPU Memory Bandwidth" row | SOURCE-BACKED |
| A100 80GB SXM bandwidth | 2,039 GB/s | NVIDIA A100 datasheet | p.1, "GPU Memory Bandwidth" row | SOURCE-BACKED |
| A100 BF16 Tensor Core dense peak | 312 TFLOPS (624 with sparsity) | NVIDIA A100 datasheet | p.1, "BFLOAT16 Tensor Core" row, footnote "* With sparsity" | SOURCE-BACKED |
| A100 FP16 Tensor Core dense peak | 312 TFLOPS (624 with sparsity) | NVIDIA A100 datasheet | p.1, "FP16 Tensor Core" row | SOURCE-BACKED |
| A100 TF32 dense peak | 156 TFLOPS (312 with sparsity) | NVIDIA A100 datasheet | p.1, "Tensor Float 32 (TF32)" row | SOURCE-BACKED |
| A100 TDP 80GB PCIe / SXM | 300 W / 400 W | NVIDIA A100 datasheet | p.1, "Max Thermal Design Power" row | SOURCE-BACKED |
| LoRA trainable-param reduction (GPT-3) | 10,000x | Hu et al. 2021, arXiv 2106.09685v2 | Abstract, p.1 | SOURCE-BACKED |
| LoRA GPU memory reduction (GPT-3) | 3x; 1.2TB to 350GB; "up to 2/3" | Hu et al. 2021 | Abstract p.1; §4.2 p.5 | SOURCE-BACKED |
| LoRA checkpoint size (GPT-3, r=4, q,v) | 350GB to 35MB | Hu et al. 2021 | §4.2 p.5 | SOURCE-BACKED |
| LoRA training speedup vs full FT (GPT-3) | 25% | Hu et al. 2021 | §4.2 p.5 | SOURCE-BACKED |
| LoRA ranks studied | r = 1, 2, 4, 8, 64 (main: r=4 on q,v or r=8 single) | Hu et al. 2021 | Table 6 p.10; §7.1 p.10 | SOURCE-BACKED |
| LoRA merged: no added inference latency | W = W0 + BA | Hu et al. 2021; PEFT docs | §4.1 p.4–5; PEFT conceptual guide | SOURCE-BACKED |
| QLoRA 65B on single GPU | <48GB (from >780GB) | Dettmers et al. 2023, arXiv 2305.14314v1 | Abstract p.1; §1 p.2 | SOURCE-BACKED |
| Quant-constant overhead w/o DQ | 0.5 bits/param | Dettmers et al. 2023 | §3 Double Quantization, p.5 | SOURCE-BACKED |
| Quant-constant overhead with DQ | 0.127 bits/param (saves 0.373) | Dettmers et al. 2023 | §3 Double Quantization, p.5 | SOURCE-BACKED |
| Guanaco 65B training time | 24 hours, single professional GPU | Dettmers et al. 2023 | Abstract p.1; §1 p.2 | SOURCE-BACKED |
| OASST1 training set used | 9,209 examples; 1875 steps, batch 16 | Dettmers et al. 2023 | App. B.1 p.22; Table 9 p.23 | SOURCE-BACKED |
| Data quality > size | 9k OASST1 beat 450k FLAN v2 subsample (chatbot) | Dettmers et al. 2023 | §1 p.2; App. B.4 p.24 | SOURCE-BACKED |
| LoRA memory dominated by activations (7B, bs 1) | input grads 567 MB vs LoRA params 26 MB; 18 MB/seq with checkpointing; 4-bit base 5,048 MB | Dettmers et al. 2023 | §2 p.3–4 | SOURCE-BACKED |
| Mixed-precision Adam model states | 2Ψ + 2Ψ + 12Ψ = 16Ψ bytes | Rajbhandari et al., arXiv 1910.02054v3 | §3.1 p.7–8 | SOURCE-BACKED |
| HF mixed-precision accounting | 6 + 8 + 4 = 18 bytes/param | HF Transformers "GPU memory usage" | model_memory_anatomy, "Tensors" | SOURCE-BACKED (live doc) |
| Activation checkpointing overhead | 33% (ZeRO); 30% (Chen); 30–40% (Korthikanti) | ZeRO; Chen 2016; Korthikanti 2022 | ZeRO §3.2 p.8; Chen §5.4 p.10; Korthikanti §1 p.2, §5 p.9 | SOURCE-BACKED |
| Training compute | C ≈ 6N per token (2N fwd + 4N bwd); C = 6NBS | Kaplan et al., arXiv 2001.08361v1; PaLM App. B | §2.1 p.7; §1.3 p.6; PaLM p.66 | SOURCE-BACKED |
| LoRA (frozen base) FLOPs factor | below 6N; no quoted value | none found | — | NOT VERIFIED |
| MFU definition | observed tokens/s ÷ peak-FLOPs tokens/s, excluding rematerialization | Chowdhery et al., arXiv 2204.02311v5 | §4.1 p.9; App. B p.66 | SOURCE-BACKED |
| MFU reported | GPT-3 (V100) 21.3%; MT-NLG 530B (A100) 30.2%; PaLM 46.2% (HFU 57.8%) | PaLM | Table 3 p.9 | SOURCE-BACKED |
| Megatron-LM A100 % of peak | 44% (1.7B, 137 TFLOP/s) to 52% (1T, 163 TFLOP/s), incl. recompute FLOPs | Narayanan et al., arXiv 2104.04473v5 | Table 1 p.8; §5.1 p.8 | SOURCE-BACKED |
| Single-A100 LoRA MFU | no primary source | none found | — | NOT VERIFIED |
| vLLM multi-LoRA serving | per-request adapters, "minimal overhead", parallel with base model | vLLM docs (latest) | features/lora, intro and "Serving LoRA Adapters" | SOURCE-BACKED (live doc) |
| vLLM LoRA overhead (number) | not stated | vLLM docs | — | NOT VERIFIED |
| vLLM GPU sharing | per-instance `gpu_memory_utilization`, e.g. 0.5 each for two instances; default 1.0 (extensible KV cache) or 0.92 | vLLM docs | engine_args, `--gpu-memory-utilization` | SOURCE-BACKED (live doc) |
| Activation bytes per layer (16-bit) | s·b·h·(34 + 5·a·s/h) | Korthikanti et al., arXiv 2205.05198v1 | §4.1 Eq. (1) p.4; Table 2 p.9 | SOURCE-BACKED |
| Activation bytes with full recompute | 2·s·b·h per layer (2sbhL total) | Korthikanti et al. 2022 | §5 p.8; Table 2 p.9 | SOURCE-BACKED |
| FlashAttention avoids N×N matrix | O(N) extra memory; footprint linear in seq length | Dao et al., arXiv 2205.14135v2 | Fig. 1 caption p.2; §3.1 p.5; Theorem 1 p.5; §4.3 p.10 | SOURCE-BACKED |
| 4.2B bf16 weights | 8.4 GB (7.82 GiB) | arithmetic: 4.2e9 × 2 bytes | this file §10 | CALCULATED (not a source number) |
| 4.2B full-FT model states | 67.2 GB at 16 B/param; 75.6 GB at 18 B/param | arithmetic on ZeRO / HF formulas | this file §4, §10b | CALCULATED (not a source number) |
| 4.2B full-FT FLOPs | 2.52e16 FLOPs per 1M tokens | arithmetic: 6 × 4.2e9 × 1e6 | this file §7 | CALCULATED (not a source number) |
| Planning MFU for single-GPU LoRA | ~30% (sensitivity 20–50%) | our choice, bounded by PaLM/Megatron figures | this file §8 | ASSUMED |
