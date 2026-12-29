"""二参数等级、两侧支撑及新上端。"""
from __future__ import annotations
from collections import Counter
from random import Random
from .enrich_bands import *
from .direct_closure_checks import gap
from .enrich_tree_checks import ground,wy_ok
from full import weak_y as wy
from low.native_bt import bt_step


def verify(z,q):
    r=vicinity(z.y)
    t=vicinity(z.b,True)
    assert gap(r)==gap(t),(z,r,t)
    q['pairs']+=1;q['exact']+=int(r.exact)
    q['limits']+=int(not r.exact and r.lower==z)
    return r


def test(n=270,d=3,seed=567):
    rng=Random(seed);q=Counter()
    samples=[ZERO,ONE,ONE.add(ONE),dt.START,dt.advance(ZERO),
             et.advance(ZERO),advance(ZERO),ground(5),ground(9)]
    def chain(k):
        if not k:return ()
        g=[(chain(k-1)if rng.random()<.48 else (),rng.choice(samples))for _ in range(rng.choice([1,1,2]))]
        return tuple(sorted(g,key=lambda u:(et.render(u[0],True),u[1].b),reverse=True))
    for _ in range(n):
        h=rng.choice(samples)
        g=chain(d)if rng.random()<.8 else ()
        t=rng.choice(samples)
        try:
            x=value((h,g),t)
            assert wy_ok(x)
            verify(x,q)
        except Exception:
            print((h,g),t,flush=True)
            raise
    for a in (ZERO,ground(5),ground(9)):
        x=advance(a)
        d=bd.cap_bt(a.b or cm.U)
        assert x.b==d and bt_standard(d)
        s=open_crown(x.y)
        for j in range(6):
            b=bt_step(d,j+1)
            v=wy.step(s,j+1,check=False)
            assert b==append(a.b or cm.U,bt_step(d,j))
            assert v==s[:-1]+tuple(k+5 for k in wy.step(s,j,check=False)[1:])
            q["steps"]+=1
    print(dict(q))


def append(a,t):
    b=et.ct.cap_bt(a)
    return b+sb._mount(t,len(a)+2,len(b))


if __name__=='__main__':
    import sys
    test(*map(int,sys.argv[1:]))
