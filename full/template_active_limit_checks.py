from __future__ import annotations
from collections import Counter
from functools import cmp_to_key
from random import Random
from full import double_code as dc, weak_y as wy
from low.native_bt import bt_step
if __package__:
    from .template_active_limit import *
else:
    from template_active_limit import *


def draw(rng,j,depth):
    if not depth or rng.randrange(3)==0:
        z=rng.randrange(8)
        if z<2:return old(rng.randrange(4))
        if z<=3:return ()
        return high(Key(0,rng.randint(2,j)))
    return op.num(tuple(sorted([draw(rng,j,depth-1)for i in range(rng.randint(1,4))],
                            key=cmp_to_key(ep.compare_cnf),reverse=True)))


def cases(n=1300,maxj=8,maxd=7):
    r=Random(1742);data=set()
    for i in range(n):
        d=r.randint(1,maxd)
        j=r.randint(2,maxj)
        u=draw(r,j,r.randint(1,4))
        if u:data.add((d,u))
    for d in range(1,maxd+1):
        data.add((d,OMEGA))
        for j in range(2,maxj+1):
            q=high(Key(0,j))
            data.update((d,v) for v in (q,(q,()),(q,q),(q,A),((q,A),),(q,old(0))))
    def cmp(x,y):
        return x[0]-y[0] if x[0]!=y[0] else ep.compare_cnf(x[1],y[1])
    return sorted(data,key=cmp_to_key(cmp))


def trial(n=1300):
    ts=[translator(bt) for bt in (False,True)]
    oldh=[(),()]
    c=Counter()
    for d,g in cases(n):
        hs=[install(bt,d,g) for bt in (False,True)]
        for bt,h in enumerate(hs):
            bt=bool(bt)
            z=project(bt,h)
            assert z==(d,g),(bt,h,d,g,z)
            assert oldh[bt]<h,(bt,oldh[bt],h,d,g)
            oldh[bt]=h
            if bt:assert op.pb.admits(h)
            else:assert op.py.admits(h)
            assert sx.stable(bt,h)==(op.rightmost(g)!=(1,Key(0,2)))
            if len(h)<100:
                assert ts[bt].head(h)==hs[not bt],(bt,d,g,hs)
                c["head"]+=1
        if c["all"]%11==0:
            b=dc.decode(True,(hs[1],))
            y=sx.crown(dc.decode(False,(hs[0],)))
            assert ts[0].value(y)==b and ts[1].value(b)==y
            c["whole"]+=1
        c["all"]+=1
        if not sx.stable(False,hs[0]):c["reduced"]+=1
    return c


def branch(nd=7,nj=10):
    c=Counter()
    for d in range(1,nd+1):
        b=op.zz.single(d-1,(Key(1).head(True),))
        u=op.py.st.BASE+limit(d)
        for r in range(nj):
            assert wy.step(u,r,check=False)[2:]==unit(d,r+3)
            assert bt_step(b,r+2)==op.zz.single(d-1,(Key(0,r+3).head(True),))
            c["branch"]+=1
    return c


def large():
    c=Counter()
    for d,j in [(10,12),(25,17),(58,24),(81,29),(106,36)]:
        z=high(Key(0,j))
        a=high(Key(0,j-1))
        t=(z,((a,A),),old(2))
        for bt in [False,True]:
            h=install(bt,d,t)
            assert project(bt,h)==(d,t)
            assert (op.pb.admits if bt else op.py.admits)(h)
            assert translator(bt).head(h)==install(not bt,d,t)
        c[d,j]+=1
    return c


if __name__=='__main__':
    print(branch())
    print(trial())
    print(large())
