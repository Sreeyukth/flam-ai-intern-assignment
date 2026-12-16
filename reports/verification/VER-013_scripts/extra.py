import sys; sys.path.insert(0,'[SCRATCH]/scratchpad/ver013')
from sched import plan
from prob import gates
import math
for r in range(52,60): print(r,'full',plan(r,'full'))
for r in range(44,53): p=plan(r,'two_no_adapter'); print(r,'two',p['n'],p['bound'],p['total'],p['w'])
for r in range(22,26): p=plan(r,'one_fixed'); print(r,'fixed',p['n'],p['bound'],p['total'])
for r in range(26,44): p=plan(r,'one_both_screened'); print(r,'oneboth',p['n'],p['bound'],p['total'],p['w'])
wf=[n for n in range(1,240) if (lambda g:g['P'][0]*g['P'][1])(gates(n,.65,.02,.85,.995,'floor'))>=0.8]
print('wins&flags >=.8 for n<240:',wf)
