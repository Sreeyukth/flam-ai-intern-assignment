from math import comb
def pmf(n,p): return [comb(n,k)*p**k*(1-p)**(n-k) for k in range(n+1)]
def screen(p,q):
    a=pmf(81,p); f=pmf(81,q)
    F1=sum(f[:5]); Fp=sum(f[i]*f[j] for i in range(5) for j in range(82) if i+j<=6)
    s2=sum(a[k1]*a[k2] for k1 in range(41,50) for k2 in range(82) if k1+k2>=94)
    return sum(a[50:])*F1+s2*Fp
for p in (.5,.55,.6,.65,.7): print(p, round(screen(p,.02),4))
