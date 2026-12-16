from math import comb, sqrt
from fractions import Fraction
from statistics import NormalDist
z = NormalDist().inv_cdf(0.975)
def wilson_lo(k,n):
    ph=k/n; d=1+z*z/n
    return (ph+z*z/(2*n)-z*sqrt(ph*(1-ph)/n+z*z/(4*n*n)))/d
def pmf(n,p):
    P=Fraction(p).limit_denominator(10**6)
    return [comb(n,k)*P**k*(1-P)**(n-k) for k in range(n+1)]
def ge(n,p,k): return float(sum(pmf(n,p)[k:]))
def le(n,p,c): return float(sum(pmf(n,p)[:c+1]))
print("z",z)
for n,thr in [(81,.5),(162,.5),(324,.5),(60,.5),(100,.35),(100,.5)]:
    k=min(k for k in range(n+1) if wilson_lo(k,n)>thr)
    print(f"Wilson n={n} thr={thr}: smallest k={k}, lo(k)={wilson_lo(k,n):.5f}, lo(k-1)={wilson_lo(k-1,n):.5f}")
# monotonic check
for n in (81,162,324,60,100):
    assert all(wilson_lo(k+1,n)>wilson_lo(k,n) for k in range(n))
# (b)
for n in (81,162,100):
    k=min(k for k in range(n+1) if ge(n,.02,k)<=.05)
    print(f"meaning kill n={n}: k={k} P(X>=k)={ge(n,.02,k):.4f} P(X>=k-1)={ge(n,.02,k-1):.4f}")
# (c)
c=max(c for c in range(325) if le(324,.05,c)<=.05)
print("final c",c,le(324,.05,c),le(324,.05,c+1))
# min n for P(meaning pass|q=.02)>=.8 using rule c(n)=max c with P(X<=c|n,.05)<=.05
def cmax(n):
    pm=pmf(n,.05); s=0; best=-1
    for c in range(n+1):
        s+=pm[c]
        if s<=.05: best=c
        else: break
    return best
res=[]
for n in range(150,340):
    c=cmax(n)
    pp = le(n,.02,c) if c>=0 else 0
    res.append((n,c,pp))
first=[r for r in res if r[2]>=.8]
print("first n with pass>=.8:",first[0], " and all n>=that pass? ", all(r[2]>=.8 for r in res if r[0]>=first[0][0]))
for r in res:
    if 225<=r[0]<=245: print(r)
