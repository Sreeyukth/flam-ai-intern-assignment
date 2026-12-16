import sys; sys.path.insert(0,'[SCRATCH]/scratchpad/ver013')
from sched import plan
order=['full','two_no_adapter','one_both_screened','one_fixed']
rows=[]
for r in range(15,96):
    chosen=None
    for t in order:
        p=plan(r,t)
        if p and p['feasible']:
            chosen=(t,p); break
    if chosen:
        t,p=chosen; assert max(p['w'])<=10+1e-6 and p['total']<=30+1e-6 and p['bound']>=0.8
        rows.append((r,t,p['n'],p['bound'],p['w'],p['total']))
    else: rows.append((r,None))
none=[x[0] for x in rows if x[1] is None]; print('no tier at rates:',none)
from itertools import groupby
for t,g in groupby(rows,key=lambda x:x[1]):
    g=list(g); print(t, g[0][0],'-',g[-1][0], 'n range',sorted(set(x[2] for x in g)) if t else '', 'min bound', min(x[3] for x in g) if t else '', 'max week', max(max(x[4]) for x in g) if t else '', 'max total', max(x[5] for x in g) if t else '')
