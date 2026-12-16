from math import lgamma, log, exp, sqrt, floor, ceil
from statistics import NormalDist
def lpmf(n,k,p): return lgamma(n+1)-lgamma(k+1)-lgamma(n-k+1)+k*log(p)+(n-k)*log(1-p)
def le(n,p,c): return sum(exp(lpmf(n,k,p)) for k in range(c+1))
def wil_up(k,n,z):
    ph=k/n; return (ph+z*z/(2*n)+z*sqrt(ph*(1-ph)/n+z*z/(4*n*n)))/(1+z*z/n)
z2=NormalDist().inv_cdf(.975); z1=NormalDist().inv_cdf(.95)
for obs in (.01,.02,.03):
  out=[]
  for nm,f in (("floor",floor),("round",round),("ceil",ceil)):
    a=next(n for n in range(10,3000) if le(n,.05,f(obs*n))<=.025)
    b=next(n for n in range(10,3000) if wil_up(f(obs*n),n,z2)<.05)
    d=next(n for n in range(10,1200) if all(le(m,.05,f(obs*m))<=.05 for m in range(n,1200)))
    e=next(n for n in range(10,1200) if all(le(m,.05,f(obs*m))<=.025 for m in range(n,1200)))
    out.append(f"{nm}: CP2s={a} Wil95={b} CP1s-monotone={d} CP2s-monotone={e}")
  print(obs,out)
from math import comb
a=[comb(81,k)/2**81 for k in range(82)]; P=0
for k1 in range(82):
  for k2 in range(82):
    m=max(k1,k2); pr=a[k1]*a[k2]
    if m>=50: P+=pr
    elif m>=41: P+=pr*sum(a[j] for j in range(82) if m+j>=94)
print("30/h selected-language screen go under null:",P)
