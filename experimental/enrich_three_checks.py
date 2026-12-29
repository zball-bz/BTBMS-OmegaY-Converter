"""整行与分支作为内外层共同点的复核。"""
from __future__ import annotations
from collections import Counter
from random import Random
from full.embedding import bt_standard
from .enrich_three import *
from .direct_closure_checks import gap
from .direct_bound_checks import examples


def visit(z,st):
    assert wy.standard(z.y)and bt_standard(z.b),z
    for bt in (False,True):
        x=z.at(bt)
        assert around(bt,x)==(z,),(z,bt,around(bt,x))
        if bt or len(x)<=12 and max(x)<=500:assert eb.degree(bt,x)is None,(z,bt)
        q=vicinity(x,bt)
        assert q.exact and q.lower==z,(z,bt,q)
        st["scans"]+=1


def sweep(maximum=5,n=3):
    st=Counter()
    for a in range(3,maximum+1):
        d=a-3
        v=a-2
        for head in ((),(v,),(v+1,v)):
            levels=head+(v,)
            prev=None
            hi=three.total(a)-a+1-(2*d+2 if head else 0)
            for k in range(a+2,hi+1):
                tag=three.Three(a,k).spec()[0]
                m=point(levels,k)
                visit(m,st)
                st["parents"]+=1
                if not head or tag!='alias':
                    for j in range(1,n+1):
                        x=point(levels,k,j)
                        visit(x,st)
                        if prev:assert prev.y<=x.y and prev.b<=x.b
                        assert x.y<m.y and x.b<m.b
                        prev=x
                        st["branches"]+=1
                prev=m
            print(a,head,dict(st),flush=True)
    return st


def recursive(n=250,d=4,seed=8195):
    r=Random(seed);q=Counter()
    for t,bt in examples(d,n,r):
        if len(t)>16 or not t:continue
        z=vicinity(t,bt)
        for p in {z.lower,z.upper}:
            if len(p.y)>35:continue
            u=vicinity(p.y)
            b=vicinity(p.b,True)
            assert gap(u)==gap(b),(p,u,b)
            q["corners"]+=1
        q["inputs"]+=1;q["solved"]+=int(z.exact)
    print(dict(q),flush=True)


def diagonals(d=4,n=4):
    from .diagonal import Point
    from .active_points import Active
    from itertools import combinations_with_replacement
    stats=Counter()
    for j in range(1,d+1):
        for vals in combinations_with_replacement(range(d+1),j):
            if not vals[-1]:continue
            v=vals[::-1]
            for r in range(n+1):
                if r:
                    p=Point(v,r)
                    visit(emit(p),stats)
                    stats['copies']+=1
                for h in range(1,v[-1]):
                    visit(emit(Active(v,r,h)),stats)
                    stats['active']+=1
    print(dict(stats),flush=True)


if __name__=='__main__':
    import sys
    globals()[sys.argv[1]](*map(int,sys.argv[2:]))
