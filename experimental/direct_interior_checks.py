"""交叉核对 [x] 边界、[x,0] 的标准性和非根 x 的幂参数。"""
from __future__ import annotations
from collections import Counter
from random import Random
from low.native_bt import show_bt,bt_step
from full.normal_y import normalize
from .direct_interior import *
from .direct_bounds import _edges
from .direct_bound_checks import level
from .direct_checks import probes


def inputs(rng,size,d,m):
    z=set()
    for a in level(d,m):
        for u in a:
            if u.rows and u.rows[-1][0]>(0,):
                z.add(u)
                yield u
    for y in probes(rng,size,d):
        a=read(y)
        if a.rows and a.rows[-1][0]>(0,)and a not in z:
            z.add(a)
            yield a


def nodes(a):
    p=0
    while a:
        p+=width(a[:-1])+1
        yield p
        a=a[-1][1]


def check(v,steps,st):
    y,b=v.y(),v.bt()
    assert wy.standard(y),(v,y)
    assert bt_standard(b),(v,show_bt(b))
    z=v.y(raw=True)
    assert normalize(z)==y,(v,y,z,normalize(z))
    assert which(y)==which(b,True)==v
    s=v.s
    for k in range(steps):
        assert bt_step(b,k+1)==v.bp((bt_step(b,k),))
        assert wy.step(z,k+1,check=False)==v.yp(wy.step(z,k,check=False)),(v,y,k)
    st['checked']+=1
    st['branches']+=steps
    st['nonroot']+=int(len(v.path)>1)
    st['earlier']+=int(v.x<len(b)-2)
    st['folded']+=int(v.cut.offset==1)
    st['depth']=max(st['depth'],len(v.path))


def test(size=350,d=2,m=5,steps=3,seed=7214):
    rng=Random(seed);st=Counter();done=set()
    for a in inputs(rng,size,d,m):
        t=_edges(a)
        if t[-1][0]and not t[-1][1]:
            try:v=Interior(a)
            except ValueError:v=None
            if v is not None and v not in done:
                check(v,steps,st)
                done.add(v)
        if a.rows[-1][0]==(0,):continue
        b=a.bt()
        for x in nodes(a.rows):
            low=b+(((x,()),),)
            turn=b+(((x,()),(0,())),)
            if not bt_standard(low):
                assert not bt_standard(turn)
                st["blocked"]+=1
                continue
            assert bt_standard(turn),(a,x,show_bt(turn))
            v=which(turn,True,check=False)
            assert v is not None and v.tree==a and v.x==x,(a,x,show_bt(turn))
            if v is not None and v not in done:
                check(v,steps,st);done.add(v)
            st['legal']+=1
    print(dict(st),flush=True)


if __name__=='__main__':
    import sys
    test(*map(int,sys.argv[1:]))
