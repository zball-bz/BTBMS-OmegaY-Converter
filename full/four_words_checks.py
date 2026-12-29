"""核对每个应属下段的四位输入，包括非法 c=a+1=b+1。"""
from __future__ import annotations
from random import Random
from collections import Counter
from .four_words import Row,total
from . import weak_y as w,grades as gr
from .embedding import bt_standard

def test(a,route=True):
    from convert import _derive
    f=()
    st=Counter()
    for b in range(1,total(a)+1):
        for c in range(1,b+2):
            y=1,a,b,c
            t=Row.from_y(y)
            assert (t is not None)==w.standard(y)
            if t is None:
                st["excluded"]+=1
                continue
            q=t.form()
            assert q>f
            f=q
            assert Row.from_form(q)==t
            b0=gr.decode(q)
            assert bt_standard(b0)
            if route:
                assert _derive(False,y)[0]==b0 and _derive(True,b0)[0]==y,(y,b0)
            st['pairs']+=1
    print(a,st,flush=True)
    return st

def large(N=11):
    rng=Random(298)
    st=Counter()
    for a in (139,10**5+2,10**16+2,10**33+1,10**72):
        H=total(a)-a+1
        S=[1,a-1,a,a+1,a+2,H-2,H-1,H,H+1,total(a)]
        S+=sorted(rng.randint(a+2,H-1)for _ in range(N))
        last=()
        for b in sorted(set(S)):
            top=b+int(a!=b)
            pts={j for j in [1,2,a,a+1,a+2,b-1,b,b+1,H,H+1,rng.randint(1,top)]if 1<=j<=top}
            for c in sorted(pts):
                t=Row(a,b,c)
                f=t.form()
                assert last<f and Row.from_form(f)==t
                last=f
                st['compressed']+=1
    print(st,flush=True)
    return st

if __name__=='__main__':
    import sys
    if sys.argv[1:]:
        if sys.argv[1]=='large':large()
        else:test(*map(int,sys.argv[1:]))
    else:
        cnt=large()
        for a in range(1,9):cnt.update(test(a))
        print(cnt)

