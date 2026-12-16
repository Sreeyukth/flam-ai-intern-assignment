"""VER-013 own schedule model. Weeks: w1 = cal + stage1 (+ stage2 if it fits); w2 = (stage2) + spot + adapter + final part;
w3 = final rest + 1 h launch. Final may not use week-1 slack. Blocks other than the final must fit whole in their week."""
import sys, math
sys.path.insert(0,'[SCRATCH]/scratchpad/ver013')
from prob import gates
CAL, LAUNCH, CAP = 3.0, 1.0, 10.0
EPS=1e-9
def jud(n, conv):  # judgments per language for n unique items
    if conv=='cont': return n/0.9
    return n + {'floor':n//9, 'round':round(n/9), 'ceil':-(-n//9)}[conv]
def gate_mode(conv): return 'floor' if conv=='cont' else conv
_bcache={}
def bound(n, mode):
    k=(n,mode)
    if k not in _bcache: _bcache[k]=gates(n,.65,.02,.85,.995,mode)['bon']
    return _bcache[k]
TIERS={ # (screen-1 languages, continuing languages, spot, adapter)
 'full':(2,2,True,True), 'two_no_adapter':(2,2,False,False), 'one_both_screened':(2,1,False,False), 'one_fixed':(1,1,False,False)}
def plan(rate, tier, conv='cont'):
    L1,L,spot,adapt=TIERS[tier]
    h=lambda n,langs: langs*jud(n,conv)/rate
    w1=CAL+h(81,L1)
    if w1>CAP+EPS: return None
    s2=h(81,L)
    if w1+s2<=CAP+EPS: w1+=s2; w2=0.0; s2day=3
    else: w2=s2; s2day=8
    if spot: w2+=h(60,L)
    if adapt: w2+=h(100,L)
    if w2>CAP+EPS: return None
    room=(CAP-w2)+(CAP-LAUNCH)
    # largest affordable n (cap 324)
    naff=max([n for n in range(1,325) if h(n,L)<=room+EPS] or [0])
    ok=[n for n in range(1,naff+1) if bound(n,gate_mode(conv))>=0.8]
    if not ok: return dict(feasible=False,naff=naff)
    n=max(ok); fh=h(n,L)
    w2f=min(fh,CAP-w2); w3=fh-w2f+LAUNCH
    return dict(feasible=True,naff=naff,n=n,w=(round(w1,2),round(w2+w2f,2),round(w3,2)),total=round(w1+w2+fh+LAUNCH,2),s2day=s2day,bound=round(bound(n,gate_mode(conv)),4))
def mins(conv):
    out={}
    for t in TIERS:
        feas=[r for r in range(15,96) if (lambda p: p and p['feasible'])(plan(r,t,conv))]
        out[t]=(min(feas) if feas else None, [r for r in range(min(feas),96) if r not in feas] if feas else None)
    return out
if __name__=='__main__':
    for conv in ('cont','floor','round','ceil'):
        print(conv, mins(conv))
    print('--- rows (cont)')
    for r,t in [(90,'full'),(60,'full'),(54,'full'),(53,'full'),(52,'full'),(52,'two_no_adapter'),(45,'two_no_adapter'),(44,'two_no_adapter'),(43,'two_no_adapter'),(37,'two_no_adapter'),(30,'one_both_screened'),(26,'one_both_screened'),(25,'one_both_screened'),(25,'one_fixed'),(22,'one_fixed'),(21,'one_fixed'),(20,'one_fixed')]:
        print(r,t,plan(r,t))
    print('--- 53/52 under other conventions')
    for conv in ('floor','round','ceil'):
        for r in (52,53): print(conv,r,'full',plan(r,'full',conv))
        for r in (43,44): print(conv,r,'two',plan(r,'two_no_adapter',conv))
        for r in (21,22): print(conv,r,'fixed',plan(r,'one_fixed',conv))
    # stage-2 week-1 thresholds and spot-check by day 5
    print('s2 week1 two-lang min', min(r for r in range(15,96) if CAL+4*90/r<=CAP+EPS), 'one-lang', min(r for r in range(15,96) if CAL+3*90/r<=CAP+EPS))
    print('spot in week1 at 60/h', CAL+360/60+2*(60/0.9)/60, CAL+360/60+132/60, 'min rate', min(r for r in range(15,200) if CAL+(360+2*60/0.9)/r<=CAP+EPS), min(r for r in range(15,200) if CAL+(360+132)/r<=CAP+EPS))
