"""核验 Ω 等级树上的切口，含指数从缺口两侧进入和支撑碰界。"""
from __future__ import annotations
from collections import Counter
from random import Random
from .enrich_tree import *
from .direct_closure_checks import gap
from .three import Three,total
from .direct_bound_checks import examples
from low.native_bt import show_bt


def ground(k):
    p=Three(3,k)
    return Pair(p.y(),p.bt())


def check(z,q):
    a=vicinity(z.b,True)
    b=vicinity(z.y)
    assert gap(a)==gap(b),(z,a,b)
    for e in {a.lower,a.upper}:
        assert wy_ok(e),(z,a)
    q["pairs"]+=1
    q["exact"]+=int(a.exact)
    q["at_lower"]+=int(z==a.lower)
    return a


def wy_ok(e):
    from full import weak_y as w
    return bt_standard(e.b)and w.standard(e.y)


def trial(n=40,seed=327,d=2):
    rng=Random(seed)
    s=Counter();raws=[]
    items=[ZERO,ONE,ONE.add(ONE),dt.START,advance(ZERO),
           dt.advance(ZERO),ground(5),ground(6),ground(9),ground(9).add(ONE)]
    known=items+[advance(items[-2])]
    def generate(j):
        if not j:return ()
        z=[]
        for _ in range(rng.choice([1,1,1,2])):
            h=generate(j-1)if rng.random()<.43 else ()
            z.append((h,rng.choice(items)))
        return tuple(sorted(z,key=lambda t:(render(t[0],True),t[1].b),reverse=True))
    for _ in range(n):
        g=generate(d)
        t=rng.choice(items)
        try:
            z=value(g,t)
            assert wy_ok(z)
            b=check(z,s)
            if b.exact:known.append(z)
            raws.append((z,b))
            if not b.exact and z==b.lower:s['lower']+=1
        except Exception:
            print('fail',g,t,flush=True)
            raise
    known=[k for k in set(known) if vicinity(k.b,True).exact]
    for z,b in raws:
        for k in known:
            for bt in (True,False):
                if k.at(bt)<=z.at(bt):assert k.at(bt)<=b.lower.at(bt)
                else:assert b.upper.at(bt)<=k.at(bt)
    print(dict(s),flush=True)


def broad(n=250,d=4,seed=9353):
    s=Counter()
    for a in range(3,d+1):
        for j in range(3,total(a)+1):
            r=Three(a,j)
            check(Pair(r.y(),r.bt()),s)
    for t,bt in examples(d,n,Random(seed)):
        if len(t)>16 or not t:continue
        try:
            obj=vicinity(t,bt)
            for a in {obj.lower,obj.upper}:
                if len(a.y)<35:check(a,s)
            s['open']+=int(not obj.exact)
            s['inputs']+=1
        except Exception:
            print("fail",t,bt)
            raise
    print(dict(s))


if __name__=='__main__':
    import sys
    globals()[sys.argv[1]](*map(int,sys.argv[2:]))
