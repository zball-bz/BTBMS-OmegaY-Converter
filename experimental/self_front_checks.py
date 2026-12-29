"""自返新区间的字母、树、物理标准性及重标核验。"""
from __future__ import annotations
from collections import Counter
from random import Random
from full import strong as st, weak_y as wy, template_natural_checks as tests
from full import template_y_weak as yy
from low import bridge
from .self_front import *


def fragments(d=Y0,n=7,cap=22):
    yield d
    if len(d)>=n:return
    for j in range(5,min(cap,3*d[-1])+1):
        h=d+(j,)
        if h>=Y1:break
        if d[-1]==next(v for v in reversed(d[:-1]) if v<d[-1])+1 and j>d[-1]:
            continue
        if st._internal(st.BASE+h,*wy._unpack(st.BASE+h,False)):
            yield from fragments(h,n,cap)


def check(n=7,cap=22,random_reps=600,*,low=True):
    c=Counter()
    prev=()
    mixed=[]
    for d in fragments(n=n,cap=cap):
        b=translate(d)
        assert prev<b and translate(b,True)==d,(d,b,prev)
        assert dc.least(True,b)
        prev=b
        c['all']+=1
        if low:
            z=st.normalize(dc.decode(False,(d,)))
            assert bridge.to_BT(z)==dc.decode(True,(b,)),(d,b,z)
            c['low']+=1
        h=dc.tree(False,d).head
        if s.stable(False,h):
            g=unpack(False,h)
            assert build(False,g)==h
            c['stable']+=1
            if any(k for u,k,v in g):c['rich']+=1
        else:c['lift']+=1
        if tuple(yy.names(yy.code(st.BASE+d,check=False))):mixed.append(d)
    if not mixed or not random_reps:return c

    rng=Random(53017)
    names=tests.anchors()
    rev={v:k for k,v in names.items()}
    for i in range(random_reps):
        d=rng.choice(mixed)
        g=yy.code(st.BASE+d,check=False)
        xs=sorted(set(yy.names(g)))
        h=yy.build(g,dict(zip(xs,sorted(rng.sample(sorted(names),len(xs))))))[2:]
        if i%2:
            h=gy.star(rows.Y_THETA,h)
            trans=right
        else:trans=translate
        v=trans(h,False,names.__getitem__)
        assert trans(v,True,rev.__getitem__)==h
        a,b=(h,),(v,)
        if i%3==0:
            q=star_border if i%2 else border
            a=(q(False),)+a
            b=(q(True),)+b
        ok=dc.admissible(False,a)
        assert ok==dc.admissible(True,b),(a,b)
        c['yes' if ok else 'no']+=1
    return c


if __name__=='__main__':print(check())
