"""全额深度最大时，追踪倒数第二笔的同层链。见 copies_zero.md。"""

from __future__ import annotations
from low.native_bt import bt_step,_prefix,_word
from full.embedding import bt_standard
from full import weak_y as wy
from .chain_guard import _rows,_rel
from .diagonal import Point
from .strong_anchors import K


def point(v,r):
    if not v or not v[0] or v[-1] or type(r)is not int or r<1:
        raise ValueError("需给出正起始、末次零的对角串及正复制数")
    return Point(tuple(v),r)


def guard(b,v,r,n):
    point(v,r)
    depths={}
    trails={}
    for x in _rows(b):
        C=tuple(_rel(K(x.x,x.x)*k,x.x)for k in v)
        if x.final>C:raise ArithmeticError("超过全额")
        j=0 if x.final<C else 1+depths[x.stack[x.col[-1][0]]]
        if j>r:raise ArithmeticError("全额深度过高")
        if j==r:
            if len(x.col)<2 or x.steps[-2]!=C[:-1]:
                raise ArithmeticError(("次末笔未达界",v,r,b,x.x,x.col))
            previous=x.stack[x.col[-2][0]]
            streak=1+trails[previous] if depths[previous]==r else 0
            if streak>n:raise ArithmeticError(("同层二次链过长",v,r,n,b,x.x,x.col))
            trails[x]=streak
        depths[x]=j
    return max(trails.values(),default=-1),len(trails)


def cycle(b,r):
    """末槽已截成裸，先依次退父再作整组重复。"""
    if not b[-1] or b[-1][-1][1]:raise ValueError("末笔须为裸")
    while b[-1][-1][0]:
        n=len(tuple(_word(b)))
        h=_prefix(bt_step(b,1),n)
        if h[:-1]!=b[:-1] or h[-1][:-1]!=b[-1][:-1] or h[-1][-1]!=(b[-1][-1][0]-1,()):
            raise ArithmeticError("普通步退父失败")
        b=h
    return bt_step(b,r)


def cover(v,r,m):
    """正末次 V[m-1] 或零末次 V[m] 的 BT 覆盖。"""
    if not v or v[0]<=0 or r<1 or m<int(bool(v[-1])):
        raise ValueError("对角须有正首档，正末次给 m≥1，零末次给 m≥0")
    q=Point(tuple(v),r)
    k=len(v)-1
    if v[-1]:
        b=bt_step(q.bt(),m+3)
        b=b[:-1]+(b[-1][:-1]+((r-1,()),),)
        copies=(k+r-1)//r
        shift=copies*r-k
        y=wy.step(q.y(),m-1)
        out=cycle(b,1+(len(y)+shift)//r)[:len(y)+shift]
        for x,c in enumerate(out[1:],1):
            v1=tuple((x-1,K(x,x)*j)for j in v)
            last=v[-1]-1
            w=v1[:-1]+((x-1,K(x,x)*last+K(x,x-1)),)+((x-1,K(x,x)*last),)*(m+2)
            top=x%r!=0
            assert c==(v1 if top else w)
    else:
        b=bt_step(q.bt(),m+1)
        w=r+m+1
        prev=(k+w-1)//w
        shift=prev*w-k
        y=wy.step(q.y(),m)
        target=shift+len(y)
        out=cycle(b,1+target//w)[:target]
        for x,c in enumerate(out[1:],1):
            i=(x-1)%w+1
            z=tuple((x-1,K(x,x)*d)for d in v[:-1])
            if i<w:z+=((x-1 if i<=r else x-i+r-1,()),)
            assert c==z
    assert len(out)==len(y)+shift and bt_standard(out) and out<q.bt()
    return out,shift

