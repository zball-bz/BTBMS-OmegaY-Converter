"""用随机完整双裸内表合成三裸组，检查所有许可条件。"""
from __future__ import annotations
from collections import Counter
from random import Random
from .elevated import *
from .open_front_checks import samples
from .closed_front_checks import words


def rebase(d):
    return s.rename(False,d,{x:s.epsilon(False,i)for i,x in enumerate(s.leaves(False,d))})


def cases(n,seed=3941):
    rng=Random(seed)
    rows=sorted({tuple(z)for z in samples(210,seed)if z<op.FY})
    base=sorted({tuple(z)for z in words(220,seed+1)})
    pool=rows+base
    eps=[(),(1,),(1,1),s.epsilon(False,0),s.epsilon(False,1)]
    def zone(depth):
        gs=(group(depth-1),)if depth and rng.randrange(3)==0 else ()
        e=tuple(sorted((rng.choice(pool) for i in range(rng.randrange(3))),reverse=True))
        return Zone(gs,e,()if gs or e else rng.choice(eps[1:]))
    def group(depth):
        head=rng.choice(pool)
        h=yy.code((1,2)+head,check=False)
        old=sorted(set(yy.names(h)))
        z=yy.relabel(h,{w:zone(depth)for w in old})
        return Group(z,zone(0)if rng.randrange(4)==0 else Zone())
    for _ in range(n):
        g=group(1)
        y=build(False,(g,))
        if s.py.internal((1,2)+y) and y<Y1 and s.stable(False,y):yield y


def trial(n=500):
    cnt=Counter()
    for y in cases(n):
        t=rebase(y)
        z=translate(t)
        assert translate(z,True)==t
        for bt,h in ((False,t),(True,z)):
            gs=unpack(bt,h)
            m=max((s.index(bt,u)+1 for u in s.leaves(bt,h)),default=0)
            for g in gs:
                blocks,a,b=lift(bt,g.head,m)
                assert all(d<h for d in blocks)
                cnt['heads']+=len(a)+len(b)
                if b:cnt['group']+=1
        cnt['n']+=1
    return cnt


if __name__=='__main__':print(trial())
