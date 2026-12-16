import sys, math; sys.path.insert(0,'[SCRATCH]/scratchpad/ver013')
from relax import bound_nr, room
def best(J):
    b=None
    for n in range(150,325):
        for r in range(n//9, 120):
            if n+r>J+1e-9: break
            v=bound_nr(n,r)
            if v>=0.8 and (b is None or v>b[2]): b=(n,r,round(v,4),round(r/(n+r),3))
    return b
for tier,rates in (('full',range(46,54)),('two',range(36,45)),('fixed',range(16,23))):
    for rate in rates:
        J=room(rate,tier)
        if J is None: print(tier,rate,'blocks do not fit'); continue
        print(tier,rate,'J/lang %.1f'%J,'max-bound design with r>=floor(n/9):',best(J))
