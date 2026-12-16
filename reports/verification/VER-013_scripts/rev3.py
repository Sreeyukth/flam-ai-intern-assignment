import sys; sys.path.insert(0,'[SCRATCH]/scratchpad/ver013')
import sched
from prob import gates
# revision-3 rule: feasible iff wins&flags probability at the affordable n >= 0.8
def wf(n): g=gates(n,.65,.02,.85,.995,'floor'); return g['P'][0]*g['P'][1]
def rev3(rate,tier):
    p=sched.plan(rate,tier)
    if p is None: return False
    return wf(p['naff'])>=0.8
for t in sched.TIERS:
    feas=[r for r in range(15,96) if rev3(r,t)]
    print(t,'min',feas[0],'gaps',[r for r in range(feas[0],96) if r not in feas])
