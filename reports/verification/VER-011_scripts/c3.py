from math import comb, floor, ceil
def pmf(n,p): return [comb(n,k)*p**k*(1-p)**(n-k) for k in range(n+1)]
def cmax(n):
    s=0;b=-1
    for c,v in enumerate(pmf(n,.05)):
        s+=v
        if s<=.05: b=c
        else: break
    return b
def power(n): return sum(pmf(n,.02)[:cmax(n)+1])
J=lambda items: items/0.9   # judgments incl. 10% repeats
CAL,REV,CAP=3,1,10
S1=J(162); S2=J(162); SP=J(120); AD=J(200)
def fin(n,langs=2): return J(n*langs)
print("judgments: S1 %.2f S2 %.2f spot %.2f adapter %.2f final324x2 %.2f"%(S1,S2,SP,AD,fin(324)))
for r in (90,60,45,30):
    print(r,"full plan total h = %.3f"%(CAL+REV+(S1+S2+SP+AD+fin(324))/r))
# Placement A (authors' apparent): W1 cal+S1(+S2 if fits); spot+adapter in W2; final fills W2 rest + W3 (9h)
def full_tier(r, spot_in_w1=False):
    w1=CAL+(S1+S2)/r+(SP/r if spot_in_w1 else 0)
    if w1>CAP+1e-9: return None
    w2used=(0 if spot_in_w1 else SP/r)+AD/r
    if w2used>CAP: return None
    fh=(CAP-w2used)+(CAP-REV)
    n=min(324, floor(fh*r*0.9/2))
    return n
def noad_tier(r):
    w1=CAL+S1/r
    if w1>CAP: return None
    s2_w1 = CAL+(S1+S2)/r<=CAP
    w2used=0 if s2_w1 else S2/r
    fh=(CAP-w2used)+(CAP-REV)+(0 if not s2_w1 else 0)
    n=min(324,floor(fh*r*0.9/2)); return n
def onelang(r, screen_both=True):
    w1=CAL+(S1 if screen_both else S1/2)/r
    if w1>CAP: return None
    w2used=(S2/2)/r
    fh=(CAP-w2used)+(CAP-REV)
    n=min(324,floor(fh*r*0.9)); return n
print("\nrate | full n (power) | full n if spot by day5 | no-adapter n (power) | one-lang n | one-lang (screen 1 lang) n")
for r in list(range(18,75)):
    f=full_tier(r); f5=full_tier(r,True); na=noad_tier(r); o=onelang(r); o1=onelang(r,False)
    fmt=lambda n: "-" if n is None else f"{n}({power(n):.3f})"
    print(r,fmt(f),fmt(f5),fmt(na),fmt(o),fmt(o1))
