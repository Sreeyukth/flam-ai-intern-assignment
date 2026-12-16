from math import comb
def pmf(n,p): return [comb(n,k)*p**k*(1-p)**(n-k) for k in range(n+1)]
def cmax(n):
    s=0;b=-1
    for c,v in enumerate(pmf(n,.05)):
        s+=v
        if s<=.05: b=c
        else: break
    return b
r=[(n,cmax(n),sum(pmf(n,.02)[:cmax(n)+1])) for n in range(234,325)]
print("min power n in [234,324]:",min(r,key=lambda t:t[2]))
print([ (n,c,round(p,3)) for n,c,p in r if n in (237,238,259,260,279,280,284,285,286,303)])
