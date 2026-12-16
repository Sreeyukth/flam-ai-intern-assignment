from math import comb
def pmf(n,p): return [comb(n,k)*p**k*(1-p)**(n-k) for k in range(n+1)]
ge=lambda n,p,k: sum(pmf(n,p)[k:]); le=lambda n,p,c: sum(pmf(n,p)[:c+1])
print("200/120/<=3:", ge(200,.65,120)*le(200,.02,3), ge(200,.65,120), le(200,.02,3))
print("216/123/<=4:", ge(216,.65,123)*le(216,.02,4))
print("216/123/<=3:", ge(216,.65,123)*le(216,.02,3))
