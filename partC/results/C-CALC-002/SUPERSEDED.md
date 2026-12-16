# C-CALC-002: superseded by C-CALC-004 (2026-12-14)

Kept unchanged as evidence. After the VER-010 verification and the C-QR-001 quality review, the
correction pass C-FIX-001 changed these inputs:
- reviewer hours: 30 (was 25 medium);
- logits: 10–14 B/element (was 4);
- LoRA FLOPs with recompute: 6N/6N/8N;
- QLoRA embeddings kept in bf16;
- 8-bit Adam added;
- the meaning-change rate renamed "assumed".

It also added the decision-rule statistics and the reviewer schedule. Values here are the
pre-correction model; quote only the superseding run.
