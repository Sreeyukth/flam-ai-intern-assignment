from math import sqrt, ceil, floor
from statistics import NormalDist
z=NormalDist().inv_cdf(.975)
def wu(k,n):
    ph=k/n; return (ph+z*z/(2*n)+z*sqrt(ph*(1-ph)/n+z*z/(4*n*n)))/(1+z*z/n)
for obs in (.01,.02,.03):
    for nm,f in (("ceil",ceil),("round",round)):
        m=next(n for n in range(10,1500) if all(wu(f(obs*k),k)<.05 for k in range(n,1500)))
        print(obs,nm,"Wilson95 monotone",m)
