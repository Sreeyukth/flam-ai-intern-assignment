import sys; sys.path.insert(0,'[SCRATCH]/scratchpad')
from math import comb
def pmf(n,p): return [comb(n,k)*p**k*(1-p)**(n-k) for k in range(n+1)]
def cmax(n):
    s=0;b=-1
    for c,v in enumerate(pmf(n,.05)):
        s+=v
        if s<=.05: b=c
        else: break
    return b
bad=[n for n in range(234,325) if sum(pmf(n,.02)[:cmax(n)+1])<.8]
print("n in [234,324] with power<0.8:",bad)
good=[n for n in range(234,400) if sum(pmf(n,.02)[:cmax(n)+1])>=.8]
print("n>=234 with power>=0.8 up to 400:",good)
# smallest n s.t. all n'>=n up to 1000 have power>=.8
pw={n:sum(pmf(n,.02)[:cmax(n)+1]) for n in range(150,800)}
N=max(n for n in pw if pw[n]<.8)+1
print("power>=0.8 for every n from",N,"to 799; power(324)=",pw[324], "c(324)=",cmax(324))
# whole-count sample sizes 142/257/539 at observed 1/2/3%: smallest n whose exact one-sided upper bound <5% given k=round(obs*n)? try interpretations
def le(n,p,c): return sum(pmf(n,p)[:c+1])
import math
for obs in (.01,.02,.03):
    for name,f in (("floor",math.floor),("round",round),("ceil",math.ceil)):
        n=next(n for n in range(10,2000) if le(n,.05,f(obs*n))<=.05)
        print(obs,name,n,f(obs*n))
