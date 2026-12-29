"""静态末槽相邻替换、普通表与 Θ 的递归切口。"""
from __future__ import annotations
from random import Random
from collections import Counter
from itertools import product
from .direct_theta import *
from .direct_closure_checks import shapes,gap
from .direct_bound_checks import examples
from .three import Three,total
from full import palette


def replacement(src,score):
    used=set()
    for j,c in enumerate(src):
        for k,(p,e)in enumerate(c):
            if e and e not in used:
                b=min((d for d in used if d>e),default=e+1)
                d=2*e-1
                a=tuple(tuple((x,2*t)for x,t in h)for h in src[:j])
                z=tuple((x,2*t)for x,t in c[:k])
                q=a+(z+((p,d),),)
                u=a+(z+((p,2*b),),)
                assert rows_ok(q)and rows_ok(u)and q<u,(src,j,k,u,q)
                score['slots']+=1
                score['equal']+=int(b in used)
            used.add(e)
    score['tables']+=1


def shape_test(d=4,m=3,k=2):
    ready=[((),)];s=Counter()
    for q in range(1,m+1):
        nxt=[]
        for t in ready:
            z=product(range(q),range(d+1))
            options=tuple(z)
            for j in range(k+1):
                for c in product(options,repeat=j):
                    if any(u<v for u,v in zip(c,c[1:])):continue
                    f=t+(c,)
                    if not rows_ok(f):continue
                    replacement(f,s)
                    nxt.append(f)
        ready=nxt
    print(dict(s),flush=True)


def both(z,s,marker=()):
    l=vicinity(z.y,anchors=marker)
    r=vicinity(z.b,True,anchors=marker)
    assert gap(l)==gap(r),(z,l,r)
    if l.exact:assert l.lower==z
    s['both']+=1
    s['solved']+=int(l.exact)
    return l


def verify(d=5,n=400,seed=354,m=3):
    rng=Random(seed);s=Counter()
    for k in range(3,d+1):
        for j in range(3,total(k)+1):
            p=Three(k,j)
            both(Pair(p.y(),p.bt()),s)
            s['three']+=1
    for t,bt in examples(d,n,rng):
        if len(t)>16 or not t:continue
        q=vicinity(t,bt)
        for a in {q.lower,q.upper}:
            if len(a.y)>38:continue
            r=both(a,s)
            assert r.lower==a
        s['terms']+=1
    for g in shapes(2,m):
        end=endpoint(g)
        assert both(end,s).exact
        for a in (START,advance(ZERO),Pair((1,3,5),Three(3,5).bt())):
            if a.y>=g.y():continue
            z=lift(g,a)
            both(z,s)
            s['powers']+=1
    print(dict(s),flush=True)


def extra():
    score=Counter()
    A=Pair((1,3,5),Three(3,5).bt())
    B=Pair((1,3,9),Three(3,9).bt())
    small=(ZERO,ONE)
    for k in small+(A,B,advance(ZERO)):
        z=phi_theta(k.add(ONE))
        both(z,score)
    for t in (((),((0,A),)),((),((0,B),(0,A))),((),((0,B),),((0,A),)),
              ((),((0,B),),((0,ZERO),(0,ZERO)),((2,A),))):
        z=fill(t)
        print('pair',z.y,flush=True)
        r=both(z,score)
        assert both(z,score,(A,)).exact
    print(dict(score))


if __name__=='__main__':
    import sys
    globals()[sys.argv[1]](*map(int,sys.argv[2:]))
