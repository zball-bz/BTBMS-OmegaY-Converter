"""核查所有非公用根的严格返回，特别是一裸、两裸以及它们之间是否有公用祖先。"""
from __future__ import annotations
from collections import Counter
from low.native_bt import _key, _word, show_bt
from experimental import graded_static as g, pulse_caps as p
from experimental.graded_preledger import cases
from full.embedding import bt_standard
if __package__:
    from .physical_reverse_checks import cells,b_test
else:
    from physical_reverse_checks import cells,b_test


def check(t,st):
    for v,stack in cells(t):
        z=v.x
        for j,((p0,_),W)in enumerate(zip(v.c,v.cum)):
            r=v.c[j+1][0] if j+1<len(v.c) else -1
            if r==p0:continue
            u=p0
            while True:
                x=stack[u]
                w=x.send(W)
                assert w>=r
                if w==r:break
                u=w
            if x.path[u]:continue
            if x.tail(W)!=_key((v.c[j+1:],),z):continue
            assert not v.path[z],('different',z,u,j)
            a=v
            while a.x>u:
                assert not a.path[a.x],('active between',a.x,u,z,j)
                a=stack[a.c[0][0]]
            assert a==x
            assert v.key()<x.key(),('comparison',u,z,j,show_bt(x.body),show_bt(v.body))
            kind='one' if W==p.SINGLE else 'two' if W==p.BASE else 'high'
            st[kind]+=1
            if v.body:st[kind+'_nonempty']+=1
            if p0!=u:st['strict_indirect']+=1
            if v.c[0][0]!=u:st[kind+'_indirect']+=1
            st['matches']+=1


def audit(d=2,n=210,seed=458,mode=0,limit=100):
    st=Counter()
    for b in cases(d,n,seed,mode):
        if not b or not all(b[1:]) or not bt_standard(b) or len(tuple(_word(b)))>limit:continue
        T=g.wave(b,None,False)
        U=g.post(T)
        Y=((),)+g.low(U[1:])
        for i,V in enumerate((b,T,U,Y)):
            try:check(V,st)
            except Exception:
                print('failed',i,show_bt(b),show_bt(V),flush=True)
                raise
        st['words']+=1
    return dict(st)


if __name__=='__main__':
    import sys
    print(audit(*map(int,sys.argv[1:])))
