from math import comb, sqrt
from statistics import NormalDist
z=NormalDist().inv_cdf(.975)
def pmf(n,p): return [comb(n,k)*p**k*(1-p)**(n-k) for k in range(n+1)]
ge=lambda n,p,k: sum(pmf(n,p)[k:]); le=lambda n,p,c: sum(pmf(n,p)[:c+1])
def screen(p,q):
    a=pmf(81,p); f=pmf(81,q)
    F1ok=sum(f[:5])
    # pooled flags ok: F1<=4 and F1+F2<=6
    Fpool=sum(f[i]*f[j] for i in range(5) for j in range(82) if i+j<=6)
    go1=sum(a[50:])*F1ok
    s2win=sum(a[k1]*a[k2] for k1 in range(41,50) for k2 in range(82) if k1+k2>=94)
    return go1+s2win*Fpool, sum(a[41:50])*F1ok, 1-F1ok
def final(p,q): return ge(324,p,180)*le(324,q,9)
# 1
g,_,_=screen(.5,.02); print("S1 go",g,"killed",1-g,"launch",g*final(.5,.02))
k=le(81,.5,35); print("old day3 kill one-lang",k,"both",k*k,"at least one",1-(1-k)**2)
# 2
g,_,mk=screen(.7,.1); print("S2 meaning kill st1",mk,"go",g,"final meaning",le(324,.1,9),"launch",g*final(.7,.1))
# 3
fl=le(100,.02,5)
print("S3 gate",ge(100,.5,45)*fl, "p.35",ge(100,.35,45)*fl, "q.10",ge(100,.5,45)*le(100,.1,5),"nocost",ge(100,.5,60)*fl)
# 4
g,_,_=screen(.7,.02); print("S4 go(q=.02)",g, "screen win-only go p=.7", ge(81,.7,50)+sum(pmf(81,.7)[k1]*pmf(81,.7)[k2] for k1 in range(41,50) for k2 in range(82) if k1+k2>=94))
pool=12.08e9/114688
print("pool tokens",pool)
for req,extra in ((1000,100),(1500,577),(1500,672),(1500,674),(2500,1658),(2500,1974),(2500,1981)):
    b=int(pool//req); a=int(pool//(req+extra)); print(req,extra,b,a,1-a/b)
# 5
gH,_,_=screen(.7,.02); gK,_,_=screen(.5,.02)
print("S5 Hindi go",gH,"Kannada killed",1-gK,"Hindi launch",gH*final(.7,.02))
print("old both-lang kill (H p=.7,K p=.5)", le(81,.7,35)*le(81,.5,35))
# 45/h tier: final n=303
def wl(k,n):
    ph=k/n;return (ph+z*z/(2*n)-z*sqrt(ph*(1-ph)/n+z*z/(4*n*n)))/(1+z*z/n)
for n in (303,324,234):
    w=min(k for k in range(n+1) if wl(k,n)>.5)
    c=max(c for c in range(n) if le(n,.05,c)<=.05)
    print("n",n,"wins>=",w,"flags<=",c,"P pass .65/.02",ge(n,.65,w)*le(n,.02,c),"meaning pass",le(n,.02,c))
