import sys, math; sys.path.insert(0,'[SCRATCH]/scratchpad/ver013')
from prob import gates
g=gates(324,.65,.02,.85,.995,'floor')
fail=[1-x for x in g['P']]
print('failures',[round(f,6) for f in fail],'sum %.6f'%sum(fail))
# Construct a coupling: one U~Unif(0,1); gate i fails iff U in disjoint interval of length fail_i (marginals exact).
edges=[0]; [edges.append(edges[-1]+f) for f in fail]
print('disjoint coupling joint pass = 1-sum = %.6f (attains Bonferroni bound)'%(1-edges[-1]))
print('comonotone coupling (all fail iff U<fail_i): joint pass = 1-max = %.6f (Frechet upper)'%(1-max(fail)))
# Monte Carlo sanity of the disjoint coupling
import random; random.seed(13); N=200000; ok=0
for _ in range(N):
    u=random.random(); ok += not any(edges[i]<=u<edges[i+1] for i in range(4))
print('MC disjoint coupling %.4f'%(ok/N))
# Within-gate overdispersion: beta-binomial with mean m, ICC rho
def lbeta(a,b): return math.lgamma(a)+math.lgamma(b)-math.lgamma(a+b)
def bb_pmf(k,n,m,rho):
    if rho==0: return math.exp(math.lgamma(n+1)-math.lgamma(k+1)-math.lgamma(n-k+1)+k*math.log(m)+(n-k)*math.log1p(-m))
    t=(1-rho)/rho; a=m*t; b=(1-m)*t
    return math.exp(math.lgamma(n+1)-math.lgamma(k+1)-math.lgamma(n-k+1)+lbeta(k+a,n-k+b)-lbeta(a,b))
for rho in (0,0.005,0.01,0.02,0.05):
    pw=sum(bb_pmf(k,324,.65,rho) for k in range(180,325)); pf=sum(bb_pmf(k,324,.02,rho) for k in range(0,10))
    pr=sum(bb_pmf(k,36,.85,rho) for k in range(27,37))
    b=1-(1-pw)-(1-pf)-(1-pr)-(1-g['P'][3])
    print('ICC %.3f: wins %.4f flags %.4f repeats %.4f -> Bonferroni %.4f'%(rho,pw,pf,pr,b))
