import sys; sys.path.insert(0,'[SCRATCH]/scratchpad/ver013')
from prob import *
B=dict(p=.65,q=.02,a=.85,s=.995)
def G(n=324,mode='round',**kw):
    d=dict(B); d.update(kw); return gates(n,d['p'],d['q'],d['a'],d['s'],mode)
for lab,kw in [('a=.80',dict(a=.80)),('a=.75',dict(a=.75)),('s=.99',dict(s=.99)),('p=.60',dict(p=.60))]:
    g=G(**kw); print(lab,'P',[round(x,4) for x in g['P']],'prod %.4f bon %.4f'%(g['prod'],g['bon']))
# wins and flags only
g=G(); print('wins&flags product %.4f'%(g['P'][0]*g['P'][1]), 'bonf %.4f'%(g['P'][0]+g['P'][1]-1))
g=G(p=.60); print('p=.60 wins&flags product %.4f'%(g['P'][0]*g['P'][1]))
# break-even a by bisection
def be(key):
    lo,hi=0.70,0.95
    for _ in range(60):
        m=(lo+hi)/2
        if G(a=m)[key]>=0.8: hi=m
        else: lo=m
    return hi
print('break-even a bound %.4f product %.4f'%(be('bon'),be('prod')))
# script gate on 324 judged replies: <= floor(0.01*324)=3 wrong
print('script on 324: <=3 wrong P=%.4f'%cdf_f(3,324,0.005))
# final meaning pass at q=.05, naturalness at p=.5
print('meaning pass q=.05 %.4f; nat pass p=.5 %.4f'%(cdf_f(9,324,.05), sf_f(180,324,.5)))
for q in (.01,.02,.03,.05,.10): print('q',q,'%.4f'%cdf_f(9,324,q))
for p in (.5,.55,.6,.65,.7): print('p',p,'%.4f'%sf_f(180,324,p))
# n scan
for mode in ('round','floor','ceil'):
    ok=[n for n in range(150,401) if G(n,mode)['bon']>=0.8]
    first=ok[0]; below=[n for n in range(first,401) if n not in ok]
    def runs(xs):
        out=[];
        for x in xs:
            if out and x==out[-1][1]+1: out[-1][1]=x
            else: out.append([x,x])
        return out
    wf=[n for n in range(150,401) if (lambda g:g['P'][0]*g['P'][1])(G(n,mode))>=0.8]
    print(mode,'bound first>=.8',first,'below after first',runs(below),'all below in 200..first',runs([n for n in range(200,first)]) if True else '')
    print(mode,' wins&flags first',wf[0],'below after',runs([n for n in range(wf[0],401) if n not in wf]))
for n in (284,288,293,295,296,298,299,303,310,311):
    for mode in ('round','floor'):
        g=G(n,mode); print(n,mode,g['kw'],g['kf'],g['r'],g['kr'],'bon %.4f prod %.4f'%(g['bon'],g['prod']))
# lowest wins&flags in 237-259
print('min wf 237-259', min((G(n)['P'][0]*G(n)['P'][1],n) for n in range(237,260)))
