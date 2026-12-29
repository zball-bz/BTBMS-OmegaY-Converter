"""在已低接的物理表上验每个真实挂点，并在撤回最低档后调用上两阶段的入口判据。"""
from __future__ import annotations

from collections import Counter
from low.native_bt import _copy,_word,show_bt
from experimental import graded_static as g, pulse_caps as p
from experimental.graded_preledger import cases
from full.embedding import bt_standard

if __package__:
    from .physical_reverse_checks import cells, b_test, require, Outside, scan
    from .physical_image import supports,place
else:
    from physical_reverse_checks import cells, b_test, require, Outside, scan
    from physical_image import supports,place


def check_low(t,st):
    require(t and not t[0],'root')
    rows=tuple(cells(t))
    for v,stack in rows:
        b_test(v,stack,st)
    for v,stack in rows:
        z=v.x
        if not z or not v.path[z] or not v.c[0][1]:continue
        parent=v.c[0][0]
        m=g.low_gate(v.c,z,stack[parent].c)
        if m is None:continue
        st['sites']+=1
        if m:st['force']+=1
        B=((z,()),)+_copy((v.c,),z,1)[0]
        if v.body:
            require(v.body[0]<=B,'low header')
            require(v.body[0][0][0]==z and p._force(v.body[0],z,z+1)==p.SINGLE,'high')
            if v.body[0]==B:st['equal']+=1
        if m:require(v.body and v.body[0]==B,'mandatory low')


def recover(t):
    check_low(t,Counter())
    return ((),)+g.low(t[1:],True)


def inverse(t):
    if __package__:from .physical_image import inverse as upper
    else:from physical_image import inverse as upper
    return upper(recover(t))


def audit(d=2,n=250,seed=353,mode=0,limit=100):
    st=Counter()
    for b in cases(d,n,seed,mode):
        if not b or not all(b[1:])or not bt_standard(b) or len(tuple(_word(b)))>limit:continue
        try:
            T=g.inflate(b)
            check_low(T,st)
            assert inverse(T)==b
        except Exception:
            print('failed',show_bt(b),show_bt(T),flush=True)
            raise
        st['words']+=1
    return dict(st)


def direct(n=7):
    from experimental.domain_checks import extend
    prev=None
    st=Counter()
    def inspect(t,n):
        nonlocal prev
        st['visited']+=1
        try:tuple(cells(t))
        except (IndexError,ValueError):return
        try:check_low(t,Counter())
        except (IndexError,ValueError):pass
        else:
            try:
                u=((),)+g.low(t[1:],True)
                assert ((),)+g.low(u[1:])==t
                st['low']+=1
                if u!=t:st['unwrapped']+=1
                if prev is not None:assert prev<u,('before',show_bt(prev),show_bt(u))
                prev=u
                try:scan(u,Counter())
                except (IndexError,ValueError):pass
                else:
                    b=g.upper(u,True)
                    assert g.inflate(b)==t
                    st['relative']+=1
                    real=supports(b)
                    assert real==bt_standard(b)
                    if real:st['standard']+=1
                    else:assert bt_standard(place(b))
            except Exception:
                print('failure',show_bt(t),flush=True)
                raise
        if n:
            for w in extend(t):inspect(w,n-1)
    inspect(((),),n)
    return dict(st)


def from_words(first=10,n=605,seed=5351):
    from experimental import graded_gate, graded_support, graded_letters as m
    from full import template_self as ts
    st=Counter()
    for item in graded_gate.samples(first,n,seed):
        try:
            h=graded_support.canonical(False,item)
            k=len(ts.leaves(False,h))
            x=tuple(m.get(False).tree(v,k) for v in m.yread(h))
            w=m._decode(m.bwrite(x))
            check_low(w,st)
            b=inverse(w)
            assert bt_standard(b) and g.inflate(b)==w
        except Exception:
            print('failed Y',item,flush=True)
            raise
        st['words']+=1
    return dict(st)


if __name__=='__main__':
    import sys
    fn={'test':direct,'bt':audit,'y':from_words}[sys.argv[1]]
    print(fn(*map(int,sys.argv[2:])))
