"""正祖先接触的例子检查，末标记、同一位多层共用及低段对照。"""
from __future__ import annotations
from .direct_back import *
from .direct_back_cover import State
from low.bridge import from_BT
from random import Random
from itertools import combinations_with_replacement
from collections import Counter


def special(m,d):
    for a in range(1,d+1):
        for wlen in range(1,m+1):
            v=(a,)*wlen
            for extra in range(1,m+1):
                for u in range(a+1):
                    w=v+(u,)*extra
                    z=Direct((((a+1,),()),(v,((w,()),))))
                    b=z.bt()
                    x=3
                    pivot=lower(b+(((x,()),(0,())),),True)
                    if pivot:yield Back(pivot,2)
    for i in range(2,m+3):
        for j in range(i+1,i+m+1):
            T=Direct((((1,),()),((0,)*i,(((0,)*j,()),))))
            b=T.bt()
            pivot=lower(b+(((3,()),(0,())),),True)
            if pivot:yield Back(pivot,2)


def test(m=2,d=2,trials=8,steps=20,seed=2497):
    rng=Random(seed)
    st=Counter()
    for z in special(m,d):
        for rep in range(trials):
            n=rng.randint(1,3)
            plan=[n]
            state=None
            try:
                state=State.begin(z,n)
                for _ in range(steps):
                    if len(state.y)>60 or len(state.b)>80 or max(state.y)>1000000:break
                    k=rng.randrange(2)if rep else 1
                    plan.append(k)
                    t=state.step(k)
                    if t is None:break
                    st["revise"]+=int(state.units[-1].mark)
                    st["shared"]+=int(bool(state.alias()))
                    st["steps"]+=1
                    state=t
                st["cases"]+=1
            except Exception:
                print('fault',z,z.core.tree,plan,flush=True)
                if state:print(state.y,show_bt(state.b),state.units,flush=True)
                raise
    print(dict(st))


def low(m=4):
    k=0
    for z in special(m,1):
        if z.core.tree.rows[0][0]!=(1,):continue
        assert z.y()==from_BT(z.bt()),z
        k+=1
    print(dict(low=k))



def syntax(size=1200,d=3,m=5,seed=192):
    from .direct_interior_checks import nodes,inputs
    rng=Random(seed);stats=Counter()
    for a in inputs(rng,size,d,m):
        b=a.bt()
        for x in list(nodes(a.rows))[1:]:
            base=lower(b+(((x,()),(0,())),),True)
            if not base:continue
            for p,r in base.path[:-1]:
                q=Back(base,p).check()
                assert q.y()==normalize(q.y(raw=True))
                assert bracket(q.bt(),True)==q==bracket(q.y())
                w,f=base.path[-1][1][-1]
                stats["markers"]+=int(bool(w[-1]and not f))
                stats["depth"]=max(stats["depth"],len(base.path))
                stats["live"]+=int(bool(f))
                stats["skips"]+=int(p!=base.path[-2][0])
                stats["cases"]+=1
    print(dict(stats))


if __name__=='__main__':
    import sys
    globals()[sys.argv[1]](*map(int,sys.argv[2:]))
