L,d,qh,kvh,hd,V,P=28,3072,24,8,128,128000,4.2e9
attn=d*qh*hd*2 + d*kvh*hd*2          # Wq,Wo + Wk,Wv
emb=V*d
for tied in (0,1):
    mlp_total=P-L*attn-emb*(2-tied)
    f_swiglu=mlp_total/L/(3*d); f_2mat=mlp_total/L/(2*d)
    print(f"tied={tied}: attn/layer={attn:,} MLP total={mlp_total:,.0f} -> SwiGLU f={f_swiglu:.1f}, 2-matrix f={f_2mat:.1f}")
def lora(r,mlp,f,arch="swiglu"):
    a=r*((d+qh*hd)*2+(d+kvh*hd)*2)
    m=0
    if mlp: m = r*3*(d+f) if arch=="swiglu" else r*2*(d+f)
    return L*(a+m)
fu=(P-L*attn-2*emb)/L/(3*d); ft=(P-L*attn-emb)/L/(3*d)
for lbl,r,mlp,f in (("r8 attn",8,0,fu),("r16 all untied",16,1,fu),("r16 all tied",16,1,ft),("r64 all tied",64,1,ft),("r64 all untied",64,1,fu)):
    n=lora(r,mlp,f); print(f"{lbl}: {n:,.0f} params, {n*2/1e6:.1f} MB bf16")
f2=(P-L*attn-2*emb)/L/(2*d)
n=lora(16,1,f2,"2mat"); print(f"r16 all, 2-matrix MLP untied: {n:,.0f} params {n*2/1e6:.1f} MB")
# KV pool
pool=24e9*0.92-8.4e9-1.6e9; seq=4096*114688
print("pool",pool,"seqs",pool/seq)
for lbl,extra in (("2nd full model",8.4e9),("r16 adapter",54.8e6),("r64 adapter",235.7e6)):
    print(lbl,(pool-extra)/seq, int((pool-extra)//seq), "blocks16:",int((pool-extra)//(16*114688))//256)
print("slack before dropping to 24 seqs: %.3f GB"%((pool-25*seq)/1e9))
# GiB variant
poolG=(24*0.92-8.4-1.6)*2**30
print("GiB pool seqs, 2nd model:", (poolG-8.4*2**30)/seq, "(if weights also GiB) ; base", poolG/seq)
