"""用所有实价中首双宿主列数的最大值加一，给每个相对块直接造出标准见证。"""
from __future__ import annotations
from collections import Counter

from low.native_bt import _copy,show_bt
from full import template_weak as tw
from full import template_self as ts
from full.embedding import bt_standard
from experimental import graded_preledger as pl, graded_static as g
from experimental import graded_support as sup, graded_letters as main

if __package__:
    from .physical_reverse_checks import cells,b_test,returns
else:
    from physical_reverse_checks import cells,b_test,returns


def level(t,base):
    n=0
    for z,C in enumerate(t,base):
        for _,h in C:
            if not h:continue
            d=0
            while d<len(h) and h[d]==((z,()),(z,())):d+=1
            n=max(n,d,level(h,z+1))
    return n


def place(d):
    assert d and d[0]==((0,()),(0,()))
    n=level(d,1)+1
    return ((),((0,(((1,()),(1,())),)*n),))+_copy(d,1,1)


def verify(d,st):
    root=((),)+d
    for v,stack in cells(root):
        b_test(v,stack,st)
        for x,Q,j,_,_ in returns(v,stack):
            if not x.x:continue
            u=v.c[j][0]
            while u>x.x:u=stack[u].send(Q)
            if u!=x.x:continue
            assert v.key()<x.key(),('positive exit',x.x,v.x,j)
            st['positive']+=1
    B=place(d)
    assert bt_standard(B),('witness',show_bt(B))
    st['blocks']+=1
    if not bt_standard(root):st['needs_prefix']+=1
    st['max_n']=max(st['max_n'],level(d,1)+1)


def visit(t,m,st):
    encoded=main.bread(main._encode(t))
    for p in sup.doubles(True,encoded):
        W=main.old._ordered(tuple(tw.names(p.core)),lambda a,b:main.old.packets(True,a,b))
        tags={v:((),)*(i+1) for i,v in enumerate(W)}
        t=tw.build(p.core,tags)
        assert tw.code(t)==tw.relabel(p.core,tags)
        verify(t[1:],st)
        if W:
            st['nonempty']+=1
            real,_=main.old.pack(True,p,m)
            verify(real,st)
            if any(k.kids for k in W):st['high_names']+=1


def audit(d=2,n=190,seed=146,mode=0):
    st=Counter()
    for b in pl.cases(d,n,seed,mode):
        if not b or not all(b[1:])or not bt_standard(b):continue
        if any(C in (main.bare(0),main.bare(0,0))for C in b[1:]):continue
        h=sup.canonical(True,main._encode(b))
        if not ts.stable(True,h):continue
        m=len(ts.leaves(True,h))
        v=main._decode(h)
        T=g.wave(v,None,False)
        U=g.post(T)
        L=((),)+g.low(U[1:])
        try:
            for t in (v,T,U,L):visit(t,m,st)
        except Exception:
            print('failure',show_bt(v),show_bt(t),flush=True)
            raise
        st['words']+=1
    return dict(st)


if __name__=='__main__':
    import sys
    print(audit(*map(int,sys.argv[1:])))
