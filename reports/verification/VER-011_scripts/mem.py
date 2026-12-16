L,d,V,P=28,3072,128000,4.2e9
def act(s,b): return L*2*s*b*d + 34*s*b*d   # checkpoint inputs (bf16) + one live layer (Korthikanti 34sbh)
def logits(s,b,B): return s*b*V*B
cases={"low":(1024,4,2,16,12),"medium":(1024,8,10,16,12),"high":(2048,16,14,18,12)}
lora_p={"low":4587520,"medium":27412792,"high":117843168}
for k,(s,b,B,ft,ft8) in cases.items():
    a=act(s,b); lg=logits(s,b,B)
    print(f"{k}: tokens/microbatch={s*b} act={a/1e9:.3f} logits={lg/1e9:.3f} | fullFT AdamW={(ft*P+a+lg)/1e9:.2f} 8bit={(ft8*P+a+lg)/1e9:.2f}")
# LoRA high: bf16 base + adapter states 16 B/param
s,b,B=2048,16,14
tot=2*P+16*lora_p["high"]+act(s,b)+logits(s,b,B)
print("LoRA high total %.2f GB (logits %.2f)"%(tot/1e9,logits(s,b,B)/1e9))
print("  if seq were 1024 (batch 16): %.2f GB"%((2*P+16*lora_p['high']+act(1024,16)+logits(1024,16,14))/1e9))
print("  with chunked loss 2 B/elem: %.2f GB"%((tot-logits(s,b,14)+logits(s,b,2))/1e9))
# device capacity
for lbl,cap in (("80e9 B",80e9),("80 GiB",80*2**30),("nvidia-smi 81920 MiB",81920*2**20)):
    print(f"{lbl}={cap/1e9:.2f}e9 B: LoRA-high headroom {(cap-78.3e9)/1e9:.2f} GB ({(cap-78.3e9)/cap*100:.1f}%), fullFT-medium-AdamW headroom {(cap-79.95e9)/1e9:.2f} GB")
# medium full FT AdamW with chunked loss
s,b=1024,8
print("medium full FT AdamW with 2 B/elem logits: %.2f GB"%((16*P+act(s,b)+logits(s,b,2))/1e9))
