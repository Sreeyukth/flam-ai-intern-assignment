from math import comb, sqrt
from statistics import NormalDist
z=NormalDist().inv_cdf(.975)
def pmf(n,p): return [comb(n,k)*p**k*(1-p)**(n-k) for k in range(n+1)]
def two_stage(p):
    a=pmf(81,p); b=pmf(81,p)
    go=sum(a[50:]); s2=sum(a[41:50])
    for k1 in range(41,50):
        for k2 in range(82):
            if k1+k2>=94: go+=a[k1]*b[k2]
    return go,s2
for p in (.5,.55,.6,.65,.7):
    g,s=two_stage(p); print(f"p={p}: P(go)={g:.4f} P(stage2)={s:.4f}")
# Monte Carlo sanity (different route)
import random
random.seed(1)
def sim(p,N=200000):
    go=0
    for _ in range(N):
        k1=sum(random.random()<p for _ in range(81))
        if k1>=50: go+=1
        elif k1>=41:
            k2=sum(random.random()<p for _ in range(81))
            if k1+k2>=94: go+=1
    return go/N
for p in (.5,.65): print("MC",p,sim(p,40000))
# final (e)
def ge(n,p,k): return sum(pmf(n,p)[k:])
def le(n,p,c): return sum(pmf(n,p)[:c+1])
for p in (.5,.55,.6,.65): print("nat pass",p,round(ge(324,p,180),4))
for q in (.01,.02,.03,.05,.10): print("mean pass",q,le(324,q,9))
print("joint .65/.02",ge(324,.65,180)*le(324,.02,9)," .60/.02",ge(324,.60,180)*le(324,.02,9))
# rev1 n=216 wins>=123 flags<=4
def wl(k,n):
    ph=k/n;return (ph+z*z/(2*n)-z*sqrt(ph*(1-ph)/n+z*z/(4*n*n)))/(1+z*z/n)
print("rev1 smallest Wilson k at 216:",min(k for k in range(217) if wl(k,216)>.5))
print("rev1 joint",ge(216,.65,123)*le(216,.02,4), ge(216,.65,123), le(216,.02,4))
# (f)
for p in (.35,.40,.50,.55): print("NI pass",p,round(ge(100,p,45),4))
for p in (.5,.6,.65): print("sup pass",p,round(ge(100,p,60),4))
for q in (.02,.05,.10): print("adapter kill",q,round(ge(100,q,6),4))
for p in (.5,.65,.7): print("spot",p,round(ge(60,p,38),4))
