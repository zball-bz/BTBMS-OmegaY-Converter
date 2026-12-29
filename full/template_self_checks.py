"""逐词检验自返判定、严格下降、名字自然性与有限例的双向转换。"""
from __future__ import annotations
from collections import Counter
from itertools import product
from random import Random
from full.detached_checks import samples
from low.native_bt import show_bt
if __package__:
    from .template_self import *
else:
    from template_self import *


def inspect(bt,h,c):
    a=lift(bt,h)
    assert unpack(bt,a)==h,(h,a)
    i={e:epsilon(bt,j) for j,e in enumerate(leaves(bt,h))}
    u=rename(bt,h,i)
    self_loop=not a.high and a.word==(u,)
    assert self_loop==stable(bt,h),(bt,h,a,u,self_loop)
    c["stable" if self_loop else "reduce"]+=1
    potential=(count(bt,h),int(last_bare(bt,h)))
    if not self_loop:
        for f in a.high+pieces(bt,a):
            q=(count(bt,f),int(last_bare(bt,f)))
            assert q<potential,(bt,h,a,f,potential,q)
            c["drop"]+=1
            if q[0]==potential[0]:c["terminal"]+=1
    c["high"]+=bool(a.high)
    c["mixed"]+=bool(a.high and a.old)


def check_bt(reps=90):
    hs=set()
    for t in samples(reps):
        if t and ep.fe.is_epsilon(t):
            for d in dc.encode(True,t,check=False):
                hs.update(walk(dc.tree(True,d)))
    c=Counter()
    for h in sorted(hs):inspect(True,h,c)
    return c


def check_y(m=17,n=4):
    c=Counter()
    for j in range(n+1):
        for rest in product(range(7,m+1),repeat=j):
            h=(4,)+rest
            if py.internal(st.BASE+h):inspect(False,h,c)
    return c


def check_witness(m=10,n=3):
    c=Counter()
    for bt in [False,True]:
        ts=[(1,)+s for j in range(1,n+1) for s in product(range(2,m+1),repeat=j)
                  if wy.standard((1,)+s)]
        prev=()
        for y in sorted(ts):
            h=witness(bt,y)
            assert h>prev and stable(bt,h) and not leaves(bt,h),(bt,y,h)
            dc.least(bt,h)
            prev=h
            c[side(bt)]+=1
    return c


@lru_cache(maxsize=32768)
def from_low(bt,h):
    from low import bridge
    t=dc.decode(bt,(h,))
    if bt:
        if t>bridge.BT_MAX:raise Missing(bt,h)
        z=open_crown(bridge.from_BT(t))
    else:
        y=crown(t)
        if y>bridge.Y_MAX:raise Missing(bt,h)
        z=bridge.to_BT(y)
    r=dc.encode(not bt,z)
    assert len(r)==1 and stable(not bt,r[0]),(bt,h,r)
    return r[0]


def cross(m=14,n=4):
    from low import bridge
    c=Counter()
    a=Translator(False,from_low)
    b=Translator(True,from_low)
    for i in range(n+1):
        for tail in product(range(7,m+1),repeat=i):
            h=(4,)+tail
            if not py.internal(st.BASE+h) or stable(False,h):continue
            h=rename(False,h,{v:epsilon(False,i) for i,v in enumerate(leaves(False,h))})
            t=dc.decode(False,(h,))
            y=crown(t)
            if y>bridge.Y_MAX:continue
            z=bridge.to_BT(y)
            try:
                q=a.value(y)
                p=b.value(z)
            except Missing:
                c["outside"]+=1
                continue
            assert q==z and p==y,(h,y,show_bt(z),p,show_bt(q))
            c["ok"]+=1
            if lift(False,h).high:c["high"]+=1
            if last_bare(False,h):c["terminal"]+=1
    return c


if __name__=="__main__":
    print("witness",check_witness())
    print("BT",check_bt())
    print("Y",check_y())
    print("cross",cross())
