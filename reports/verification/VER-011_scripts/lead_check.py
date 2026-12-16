"""Lead re-check of VER-011 disputes (own code, exact binomials)."""
import json, math
from math import comb, ceil
def pmf(k,n,p): return comb(n,k)*p**k*(1-p)**(n-k)
def cdf(c,n,p): return sum(pmf(i,n,p) for i in range(0,c+1)) if c>=0 else 0.0
def sf(k,n,p): return 1-cdf(k-1,n,p)
def cmax(n,cap=.05,a=.05):
    c=-1
    while c+1<=n and cdf(c+1,n,cap)<=a: c+=1
    return c
def wil_lo(k,n,z=1.959963984540054):
    ph=k/n; d=1+z*z/n; return (ph+z*z/(2*n)-z*math.sqrt(ph*(1-ph)/n+z*z/(4*n*n)))/d
def kmin(n,b=.5): return next(k for k in range(n+1) if wil_lo(k,n)>b)
print("rev1 memo rule 200/120/<=3:", round(sf(120,200,.65)*cdf(3,200,.02),4), "| 216/123/<=4:", round(sf(123,216,.65)*cdf(4,216,.02),4))
pw={n:cdf(cmax(n),n,.02) for n in range(200,330)}
low=[n for n in range(234,325) if pw[n]<.8]; print("n in 234..324 with meaning power<0.8:",low[:3],"...",low[-3:],"count",len(low),"min",min((pw[n],n) for n in range(234,325)))
print("power at 284:",round(pw[284],3),"303:",round(pw[303],3),"324:",round(pw[324],3))
print("303 thresholds: wins",kmin(303),"flags",cmax(303), "joint .65/.02", round(sf(kmin(303),303,.65)*pw[303],3))
k1=cdf(35,81,.5); print("old day-3 kill one lang",round(k1,3),"at least one",round(1-(1-k1)**2,3),"both",round(k1*k1,4))
# screen with meaning kill at q=.02
def screen(p,q,mk=True):
    g=0
    for w1 in range(82):
        pw1=pmf(w1,81,p)
        for f1 in range(82):
            pf=pmf(f1,81,q)
            if pf<1e-15: continue
            if mk and f1>=5: continue
            if w1>=50: g+=pw1*pf; continue
            if w1<=40: continue
            for f2 in range(82):
                pf2=pmf(f2,81,q)
                if mk and f1+f2>=7: continue
                g+=pw1*pf*pf2*sf(94-w1,81,p)
    return g
print("screen go with meaning kill q=.02: p.5",round(screen(.5,.02),4),"p.65",round(screen(.65,.02),4),"| wins-only p.65",round(screen(.65,0.0,False),4))
# one-sided exact sample sizes, observed-rate convention
def nreq(obs):
    for n in range(3000,10,-1):
        c=ceil(obs*n-1e-9)
        if cdf(c,n,.05)>.05: return n+1
print("one-sided exact n for obs 1/2/3%:",[nreq(o) for o in (.01,.02,.03)])
# schedule week 1 at 60/h with spot-check
print("week1 at 60/h with spot by day5:", 3+360/60+2*60/0.9/60)
# 52/h final n
cfg=json.load(open("submission/partC/results/C-CALC-003/calc/calculations.json"))["decision_rules"]["schedule"]
print("stored 60/h blocks:",[(b["block"],round(b["hours"],2),b["week"]) for b in cfg["60"]["blocks"]])
