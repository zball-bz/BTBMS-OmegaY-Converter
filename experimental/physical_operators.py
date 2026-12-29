"""不假定已固定或有标准原像，核对首次截取、最低补全、移冠和投影的次序。"""
from __future__ import annotations
from collections import Counter

from low.native_bt import _copy,parse_bt,show_bt
from experimental import graded_static as g, graded_letters_caps as c,pulse_caps as p
from experimental.move_caps import _first
from experimental.domain_checks import extend
if __package__:
    from .physical_reverse_checks import cells,b_test,check_root
    from .physical_inverse_steps import contacts
    from .physical_projection import check as projection
else:
    from physical_reverse_checks import cells,b_test,check_root
    from physical_inverse_steps import contacts
    from physical_projection import check as projection


def inspect(t,rows,st,dictionary):
    projection(t,st)
    for v,S in rows:
        if not v.path[v.x] or not v.body:continue
        x=v.x;U=(v.c,)+v.body;a=v.path
        mask=tuple(w.c for w in S)+(v.c,)
        for s in g.local_list(U,0,x):
            R=g.port(v.c,x,s)
            if s==v.pure or R is None:continue
            j=p._high(U,1,x,s,x)
            A=U[1:j]
            if not A:continue
            J=c.cutthrough(A,x,s)
            assert J<=A and c.cutthrough(J,x,s)==J,('raw beta',x,s)
            D=g.cover(A,x,s,a)
            assert D==g.close(J,a) and J<=D<=A
            assert g.cover(D,x,s,a)==D,('complete beta',x,s)
            assert c.cutthrough(D,x,s)==J,('same stop',x,s)
            contacts(D,x,s,a,st)
            assert g.close(g.bare(A,a),a)==A
            U1=_copy(A,x,1)
            assert c.cutthrough(U1,x+1,s)==_copy(J,x,1)
            T=g.intro(A,x,s,R,x+1,a)[1:]
            assert T<=U1 and g.close(_first(T,x)[0],a)==A
            cut=c.cutthrough(T,x+1,s)
            assert g.close(_first(cut,x)[0],a)==D,('left inverse',x,s)
            st['nominal']+=bool(R)
            st['cuts']+=D<A
            st['repairs']+=D>J
            st['beta']+=1
            group=dictionary.setdefault((mask,s),{})
            if A in group:assert group[A]==(J,D,T)
            group[A]=J,D,T


def audit(n=7,base='(0)'):
    atlas={};st=Counter()
    def grow(t,n):
        st['visited']+=1
        try:rows=tuple(cells(t))
        except (IndexError,ValueError):return
        try:
            for v,S in rows:
                b_test(v,S,Counter())
                check_root(v,Counter(),True)
        except (IndexError,ValueError):pass
        else:
            st['valid']+=1
            try:inspect(t,rows,st,atlas)
            except Exception:
                print('failed',show_bt(t),flush=True)
                raise
        if n:
            for u in extend(t):grow(u,n-1)
    grow(parse_bt(base),n)
    for (context,s),items in atlas.items():
        x=len(context)-1
        B=()
        for A,(J,D,T) in sorted(items.items()):
            if B:
                assert j<=J and d<=D,('order',s,show_bt(B),show_bt(A))
                assert _copy(B,x,1)<T,('order lower',s,show_bt(B),show_bt(A))
                st['order']+=1
            B,j,d=A,J,D
    return dict(st)


def states(d=2,n=125,seed=341,mode=0):
    from low.native_bt import _word
    from full.embedding import bt_standard
    from experimental.graded_preledger import cases
    if __package__:from .physical_old_nominal import terms
    else:from physical_old_nominal import terms
    st=Counter()
    def check(t):
        try:inspect(t,tuple(cells(t)),st,{})
        except Exception:
            print('failed',show_bt(t),flush=True);raise
    for b in cases(d,n,seed,mode):
        if not b or not all(b[1:]) or len(tuple(_word(b)))>=82 or not bt_standard(b):continue
        T=g.wave(b,None,False)
        if len(tuple(_word(T)))>230:continue
        check(T);check(g.post(T));st['starts']+=1
    if mode==0:
        for a in range(1,d+1):
            for k in range(5):
                for r in (1,3):
                    for l in (1,2):
                        _,T,U=terms(a,k,r,l);check(T);check(U)
                        st['constructed']+=1
    return dict(st)


if __name__=='__main__':
    import sys
    if sys.argv[1]=='states':print(states(*map(int,sys.argv[2:])))
    else:print(audit(int(sys.argv[1]),*sys.argv[2:]))
