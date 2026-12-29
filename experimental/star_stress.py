"""用高子表中的早名反复触发同一活动行。"""
from __future__ import annotations
from random import Random
from collections import Counter
from .star import *
from . import closed_front_checks as low, open_front_checks as edge
from low.native_bt import show_bt


def zeta(j,r,body=(),low=EMPTY):return Tree(Tip(2*j+1,(r,body)),low)
def eta(j,core=(1,2,4),low=EMPTY):return Tree(Tip(2*j,core),low)


def seed(jump,value=()):
    u=zeta(1,((1,True),),jump,Packet((),value))
    h=zeta(1,((1,True),),(),Packet((u,)))
    f=zeta(0,((0,False),),(h,))
    return (f,)


def forest(n,seed_n=893):
    rng=Random(seed_n)
    pool=sorted(set(edge.samples(200,31))|set(low.words(300,18)))
    base=[]
    for h in pool:
        g=yy.code((1,2)+h,check=False)
        if not tuple(yy.names(g))or dc.tree(False,h).head!=h:continue
        if not isinstance(g[-1],yy.Weak):continue
        base.append(g)
    for _ in range(n):
        g=rng.choice(base)
        high=rng.randrange(2)
        tag=zeta(1,((1,True),)if high else ((1,False),(1,False)))
        lowz=eta(0)
        ch=[]
        for i,z in enumerate(g):
            if isinstance(z,yy.Weak):
                if i==len(g)-1:
                    p=Packet((tag,)*rng.randrange(1,3))if high else Packet((tag,))
                else:p=rng.choice((Packet((),(1,)),Packet((lowz,)),Packet((zeta(0,((0,False),)),))))
                ch.append(yy.Weak(z.owner,p))
            else:ch.append(z)
        d=eta(2,tuple(ch))
        yield seed((d,))


def trial(n=2400,seed_n=893):
    out=Counter()
    for g in forest(n,seed_n):
        try:y=build(False,g)
        except ValueError:continue
        if not s.stable(False,y)or y>=Y1:continue
        if unpack(False,y)!=g:
            print('unstable',y,g);raise ArithmeticError
        out['n']+=1
        try:
            b=translate(y)
            assert translate(b,True)==y
        except Exception as e:
            print('FAIL',y,g,flush=True);raise
    return out


if __name__=='__main__':print(trial())
