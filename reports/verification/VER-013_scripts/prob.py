"""VER-013 independent probability derivation. Exact Fractions + float recursion."""
from fractions import Fraction as F
import math, sys

Z = 1.96
def win_thr(n, p0=0.5, z=Z):
    # Wilson LB > p0  <=>  score statistic (k/n-p0)/sqrt(p0(1-p0)/n) > z  (Wilson = inverted score test)
    # smallest integer k > n*p0 + z*sqrt(n p0 (1-p0))
    x = n*p0 + z*math.sqrt(n*p0*(1-p0))
    k = math.floor(x) + 1
    return k
def wilson_lb(k, n, z=Z):
    ph = k/n; d = 1+z*z/n
    c = ph + z*z/(2*n); r = z*math.sqrt(ph*(1-ph)/n + z*z/(4*n*n))
    return (c-r)/d
def win_thr_direct(n, p0=0.5):
    for k in range(n+1):
        if wilson_lb(k, n) > p0: return k

def cdf_exact(k, n, p):  # P(X<=k), exact Fraction
    p = F(p); q = 1-p
    s = F(0); t = q**n  # pmf(0)
    for i in range(0, k+1):
        s += t
        t = t * (n-i) * p / ((i+1) * q)
    return s
def flag_thr(n, cap=F(1,20), alpha=F(1,20)):
    # largest k with P(X<=k | n, cap) <= alpha (CP one-sided upper bound <= cap); recursion over k with exact fractions
    p=cap; q=1-p; t=q**n; s=F(0); best=-1
    for i in range(0, n+1):
        s += t
        if s <= alpha: best = i
        else: break
        t = t*(n-i)*p/((i+1)*q)
    return best
def rep_count(n, mode):
    if mode=='round': return round(n/9)  # n/9 never .5 for integer n
    if mode=='floor': return n//9
    if mode=='ceil': return -(-n//9)
def rep_thr(r): return math.ceil(F(3,4)*r)

# float log-space pmf via lgamma (second, different route)
def lpmf(i,n,p): return math.lgamma(n+1)-math.lgamma(i+1)-math.lgamma(n-i+1)+i*math.log(p)+(n-i)*math.log1p(-p)
def cdf_f(k,n,p): return sum(math.exp(lpmf(i,n,p)) for i in range(0,k+1)) if k>=0 else 0.0
def sf_f(k,n,p): return sum(math.exp(lpmf(i,n,p)) for i in range(k,n+1))

def gates(n, p, q, a, s, mode='round', exact=False):
    kw = win_thr(n); kf = flag_thr(n); r = rep_count(n, mode); kr = rep_thr(r)
    if exact:
        pw = 1-cdf_exact(kw-1, n, F(p).limit_denominator(1000))
        pf = cdf_exact(kf, n, F(q).limit_denominator(1000))
        pr = 1-cdf_exact(kr-1, r, F(a).limit_denominator(1000))
        ps = cdf_exact(20, 2000, 1-F(s).limit_denominator(1000))
        P = [float(x) for x in (pw,pf,pr,ps)]
    else:
        P = [sf_f(kw,n,p), cdf_f(kf,n,q), sf_f(kr,r,a), cdf_f(20,2000,1-s)]
    prod = math.prod(P); bon = 1-sum(1-x for x in P)
    return dict(n=n,kw=kw,kf=kf,r=r,kr=kr,P=P,prod=prod,bon=bon)

if __name__=='__main__':
    for n,p0 in [(81,.5),(162,.5),(324,.5),(60,.5),(100,.35),(100,.5),(298,.5),(293,.5),(295,.5)]:
        print('win thr', n, p0, win_thr(n,p0), win_thr_direct(n,p0))
    for n in (81,162,324,298,293,295,100):
        print('flag thr', n, flag_thr(n), float(cdf_exact(flag_thr(n),n,F(1,20))), float(cdf_exact(flag_thr(n)+1,n,F(1,20))))
    g = gates(324,.65,.02,.85,.995,exact=True)
    print('EXACT 324', g)
    print('FLOAT 324', gates(324,.65,.02,.85,.995))
