"""不用寻找生成史，按入口条件和最终两项低额比较判定低接以前实表是否有原像。"""
from __future__ import annotations

from collections import Counter
from low.native_bt import _copy, show_bt
from experimental import graded_static as g, pulse_caps as p
if __package__:
    from .physical_reverse_checks import Outside, cells, scan
    from .physical_block import level
else:
    from physical_reverse_checks import Outside, cells, scan
    from physical_block import level


def relative(t):
    """查实表入口并撤全档。返回的单根表仍应另核根 0 的一裸和两裸。"""
    if not t or t[0]:raise Outside('missing root')
    scan(t,Counter())
    return g.upper(t,True)


def supports(b):
    """只核根 0 的裸支持，不重跑全部原生核。"""
    for v,stack in cells(b):
        if not v.x or not 1<=len(v.c)<=2 or any(h for _,h in v.c):continue
        u=v.c[-1][0]
        W=p.BASE if len(v.c)==2 else p.SINGLE
        while u>0:u=stack[u].send(W)
        if u==0 and v.key()>=stack[0].key():return False
    return True


def inverse(t):
    b=relative(t)
    if not supports(b):raise Outside('outer low support')
    return b


def place(b):
    n=level(b,0)+1
    return ((),((0,(((1,()),(1,())),)*n),))+_copy(b[1:],1,1)


def audit(extra=6,base='(0)'):
    from experimental.domain_checks import extend
    from low.native_bt import parse_bt
    from full.embedding import bt_standard
    st=Counter();prev=None
    def check(t,n):
        nonlocal prev
        st['visited']+=1
        try:tuple(cells(t))
        except (IndexError,ValueError):return
        st['shape']+=1
        try:scan(t,Counter())
        except (IndexError,ValueError):pass
        else:
            try:
                b=g.upper(t,True)
                st['accepted']+=1
                assert g.upper(b)==t
                if prev is not None:assert prev<b,('order',show_bt(prev),show_bt(b))
                prev=b
                yes=supports(b)
                assert yes==bt_standard(b)
                if yes:st['ordinary']+=1
                else:
                    assert bt_standard(place(b))
                    st['relative_only']+=1
            except Exception:
                print('failed',show_bt(t),flush=True)
                raise
        if n:
            for y in extend(t):check(y,n-1)
    check(parse_bt(base),extra)
    return dict(st)


if __name__=='__main__':
    import sys
    from low.native_bt import parse_bt
    if sys.argv[1]=='test':
        print(audit(int(sys.argv[2]),*sys.argv[3:]))
    else:
        try:print(show_bt(inverse(parse_bt(sys.argv[1]))))
        except (ValueError,IndexError) as exc:print('outside',exc)
