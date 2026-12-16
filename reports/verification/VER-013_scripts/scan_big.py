import sys; sys.path.insert(0,'[SCRATCH]/scratchpad/ver013')
from prob import *
bad=[]; mn=(9,0)
for n in range(311,1201):
    g=gates(n,.65,.02,.85,.995,'floor'); 
    if g['bon']<0.8: bad.append(n)
    mn=min(mn,(g['bon'],n))
print('n>=311..1200 below .8:',bad,'min',mn)
g=gates(299,.65,.02,.85,.995,'floor'); print('299 bound %.6f'%g['bon'])
# exact Fraction check at the knife-edge n=299 and 298
g=gates(299,.65,.02,.85,.995,'floor',exact=True); print('299 exact bound %.8f'%g['bon'])
g=gates(298,.65,.02,.85,.995,'floor',exact=True); print('298 exact bound %.8f'%g['bon'])
g=gates(293,.65,.02,.85,.995,'floor',exact=True); print('293 exact bound %.8f'%g['bon'])
g=gates(288,.65,.02,.85,.995,'floor',exact=True); print('288 exact bound %.8f'%g['bon'])
g=gates(287,.65,.02,.85,.995,'floor',exact=True); print('287 exact bound %.8f'%g['bon'])
