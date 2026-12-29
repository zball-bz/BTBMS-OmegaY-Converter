"""真双列以前的一族较窄界。见 ledge.md。"""
from __future__ import annotations
from full import weak_y as wy
from full.embedding import bt_standard
from low.native_bt import bt_step,show_bt
from .strong_anchors import K,I
from .chain_guard import _rel,_rows
from .ridge import pair as ridge


def pair(d):
    (_,a,r),_=ridge(d)
    return ((1,a,r,r+1,2,a+2,a+2+r,a+2+2*r),
            ((),((0,K(1,1)*d+K(1,0)),(0,K(1,1)*d+I(1)*2))))


def _guard(b,d,j):
    count=0
    for v in _rows(b):
        x=v.x
        L=K(x,x)*d
        tail=(_rel(L+I(x),x),)*j
        for (p,h),w in zip(v.col,v.steps):
            assert w<=(_rel(L+K(x,p),x),)+tail
            count+=1
    return count


def test(degrees=4,loops=25):
    from random import Random
    R=Random(37287)
    count=slots=0
    for d in range(degrees):
        y,b=pair(d)
        assert wy.standard(y) and bt_standard(b)
        print(d,y,show_bt(b),flush=True)
        for j in range(5):
            h=bt_step(b,j)
            assert h==((),(b[1][0],)+((0,K(1,1)*d+I(1)),)*j)
            for _ in range(loops):
                g=h
                for _ in range(15):
                    if not g or len(repr(g))>1750:break
                    slots+=_guard(g,d,j)
                    count+=1
                    g=bt_step(g,R.choice((0,0,1,1,1,2)))
    print('BT 样本',count,'槽',slots)


if __name__=='__main__':
    import sys
    test(*map(int,sys.argv[1:]))
