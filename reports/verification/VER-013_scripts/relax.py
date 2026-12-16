import sys, math; sys.path.insert(0,'[SCRATCH]/scratchpad/ver013')
from prob import win_thr, flag_thr, sf_f, cdf_f
PS=cdf_f(20,2000,0.005)
_c={}
def bound_nr(n,r):
    k=(n,r)
    if k not in _c:
        pw=sf_f(win_thr(n),n,.65); pf=cdf_f(flag_thr(n),n,.02); pr=sf_f(math.ceil(0.75*r-1e-9),r,.85)
        _c[k]=1-(1-pw)-(1-pf)-(1-pr)-(1-PS)
    return _c[k]
def room(rate,tier):
    # judgments per language available for final (integer repeats in earlier blocks: 66 spot, 111 adapter)
    L1,L,spot,ad={'full':(2,2,1,1),'two':(2,2,0,0),'fixed':(1,1,0,0)}[tier]
    w1=3+L1*90/rate
    if w1>10+1e-9: return None
    s2=L*90/rate; w2=0
    if w1+s2>10+1e-9: w2=s2
    w2+= L*(66*spot+111*ad)/rate
    if w2>10+1e-9: return None
    return ((10-w2)+9)*rate/L
for tier,rates in (('full',(52,53)),('two',(42,43,44)),('fixed',(20,21,22))):
    for rate in rates:
        J=room(rate,tier); best=None
        for n in range(200,325):
            for r in range(n//9, n//9+4):
                if n+r<=J+1e-9 and bound_nr(n,r)>=0.8:
                    if best is None or n>best[0]: best=(n,r,round(bound_nr(n,r),4),round(r/(n+r),4))
        print(tier,rate,'judgments/lang %.1f'%J,'best (n,r,bound,repeat share)',best)
print('bound(286,31)=%.4f bound(286,32)=%.4f bound(278,30)=%.4f bound(278,31)=%.4f'%(bound_nr(286,31),bound_nr(286,32),bound_nr(278,30),bound_nr(278,31)))
