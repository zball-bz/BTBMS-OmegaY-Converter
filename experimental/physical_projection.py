"""比较同一位置的三种投影值，先裁后升、先升后裁以及每步补足最低末路。"""
from __future__ import annotations

from collections import Counter
from low.native_bt import _copy, show_bt
from experimental.move_caps import _first
from experimental import graded_static as g, graded_letters_caps as c, pulse_caps as p
from experimental.graded_preledger import cases
from full.embedding import bt_standard

if __package__:
    from .physical_reverse_checks import cells
else:
    from physical_reverse_checks import cells


def check(t,st):
    for x,_ in cells(t):
        q=x.x
        if not x.path[q]:continue
        T=(x.c,)+x.body
        for s in g.local_list(T,0,q):
            R=g.port(x.c,q,s)
            if R is None or s==x.pure:continue
            j=p._high(T,1,q,s,q)
            if j==len(T) or T[j]!=c.target(s,q,R,q,q+j):continue
            k=p._high(T,j+1,q+j,s,q)
            V=_copy(T[j+1:k],q+j,1-j)
            if not V:continue
            A=T[1:j]
            a=x.path;b=g.append(a,c.target(s,q,R,q,q+1))

            def project(L):
                return g.close(_first(L,q)[0],a)

            raw,hit=_first(V,q)
            projected=project(V)
            left=g.cover(projected,q,s,a)
            cut=c.cutthrough(V,q+1,s)
            closed=g.cover(V,q+1,s,b)
            right=project(cut)
            assert left==right==project(closed),('commute',q,s)
            assert (left<=A)==(cut<=_copy(A,q,1)),('comparison',q,s)
            st['total']+=1
            st['old']+=bool(hit)
            st['strict']+=projected!=left
            st['project_add']+=projected!=raw
            st['cut_add']+=cut!=closed


def audit(d=2,n=450,seed=219,mode=0):
    st=Counter()
    for b in cases(d,n,seed,mode):
        if not b or not all(b[1:])or not bt_standard(b):continue
        t=g.upper(b)
        try:
            check(t,st)
        except Exception:
            print('failed',show_bt(t),flush=True)
            raise
        st['words']+=1
    return dict(st)


if __name__=='__main__':
    import sys
    print(audit(*map(int,sys.argv[1:])))
