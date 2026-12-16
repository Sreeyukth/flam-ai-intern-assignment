import sys; sys.path.insert(0,'[SCRATCH]/scratchpad/ver013')
from prob import *
from fractions import Fraction as F
def pmf_list(n,p):
    p=F(p).limit_denominator(1000); q=1-p; t=q**n; out=[]
    for i in range(n+1):
        out.append(t); t = t*(n-i)*p/((i+1)*q) if i<n else 0
    return out
def screen(p,q,meaning=True):
    W=pmf_list(81,p); Fl=pmf_list(81,q) if meaning else None
    # stage1 flag ok prob, stage1 flag distribution
    go=F(0)
    for w1 in range(82):
        if w1<=40: continue
        for f1 in (range(82) if meaning else [0]):
            pf1 = Fl[f1] if meaning else 1
            if meaning and f1>=5: continue
            pw = W[w1]*pf1
            if w1>=50: go+=pw; continue
            # stage 2
            pw2 = sum(W[w2] for w2 in range(82) if w1+w2>=94)
            pf2 = sum(Fl[f2] for f2 in range(82) if f1+f2<=6) if meaning else 1
            go += pw*pw2*pf2
    return go
res={}
for p in (.5,.55,.6,.65,.7):
    a=screen(p,.02,False); b=screen(p,.02,True); res[p]=(a,b)
    print('screen go p=%.2f wins-only %.4f with meaning kill %.4f'%(p,float(a),float(b)))
# selection effect: both languages p=.5; choose one with more stage-1 wins (tie -> fair coin / either, symmetric)
def sel(meaning):
    W=pmf_list(81,.5); Fl=pmf_list(81,.02)
    # distribution of max of two
    cdf=[sum(W[:k+1]) for k in range(82)]
    M=[cdf[k]**2-(cdf[k-1]**2 if k else 0) for k in range(82)]
    go=F(0)
    for w1 in range(41,82):
        for f1 in (range(5) if meaning else [0]):
            pf1=Fl[f1] if meaning else 1
            pw=M[w1]*pf1
            if w1>=50: go+=pw; continue
            pw2=sum(W[w2] for w2 in range(82) if w1+w2>=94)
            pf2=sum(Fl[f2] for f2 in range(82) if f1+f2<=6) if meaning else 1
            go+=pw*pw2*pf2
    return go
print('selection go wins-only %.4f, with meaning %.4f'%(float(sel(False)),float(sel(True))))
s50=res[.5]; print('independent at least one: %.4f / %.4f'%(1-(1-float(s50[0]))**2,1-(1-float(s50[1]))**2))
def final(p,q=.02,a=.85,s=.995,n=324):
    g=gates(n,p,q,a,s,'floor'); return g
fH=final(.7); fK=final(.5)
H=float(res[.7][1])*fH['prod']; K=float(res[.5][1])*fK['prod']
print('scen5 product: Hindi launch %.4f, Kannada launch %.4f, H and not K %.4f'%(H,K,H*(1-K)))
Hb=float(res[.7][1])*fH['bon']; print('scen5 with Bonferroni final for Hindi: %.4f'%(Hb*(1-K)))
H2=float(res[.7][1])*fH['P'][0]*fH['P'][1]; K2=float(res[.5][1])*fK['P'][0]*fK['P'][1]; print('scen5 wins&flags only %.4f'%(H2*(1-K2)))
print('cand1 killed %.4f launched %.4f'%(1-float(res[.5][1]), float(res[.5][1])*fK['prod']))
print('cand2 meaning kill stage1 q=.1: %.4f; q=.05 %.4f; q=.02 %.4f'%(sf_f(5,81,.1),sf_f(5,81,.05),sf_f(5,81,.02)))
print('cand2 screen go p=.7 q=.1 %.4f'%float(screen(.7,.1,True)))
ad=lambda p,q,k: sf_f(k,100,p)*cdf_f(5,100,q)
print('adapter eq cost %.4f; no cost benefit %.4f; worse p=.35 %.4f; q=.10 %.4f'%(ad(.5,.02,45),ad(.5,.02,60),ad(.35,.02,45),ad(.5,.10,45)))
print('adapter wins only: %.4f / %.4f'%(sf_f(45,100,.5),sf_f(60,100,.5)))
print('spot p=.65 %.4f p=.5 %.4f'%(sf_f(38,60,.65),sf_f(38,60,.5)))
print('rev1 memo 120/200 <=3 flags %.4f'%(sf_f(120,200,.65)*cdf_f(3,200,.02)))
for k in range(120,140): 
    v=sf_f(k,216,.65)*cdf_f(4,216,.02)
    if abs(v-0.563)<0.01: print('rev1 216 variant k',k,'%.4f'%v)
k=cdf_f(35,81,.5); print('rev1 day3 kill one %.4f, >=one %.4f, both %.4f'%(k,1-(1-k)**2,k*k))
print('flag stage1 ok q=.02 %.4f'%cdf_f(4,81,.02))
