"""把主分叉的整行、直接真支和正对角前缀加入公共等级区间。"""
from __future__ import annotations
from functools import lru_cache
from full import weak_y as wy
from . import three, fork_prefix as fp
from . import enrich_bands as eb
from .direct_closure import Pair
from .fork_series import Series,Block
from .fork_rows import Row
from .relay_rows import Relay
from .zero_layers import LayerZero
from .alias_branches import AliasBranch


def emit(t):
    return Pair(t.y(),t.bt())


def step(v,n):
    if n<1:raise ValueError("必须是正支号")
    tag,i,j,k=v.spec()
    d=v.d
    if tag=='alias':return emit(AliasBranch(d,j-1,n))
    if tag=='rep':return emit(Row.rep_branch(v,n))
    if tag in ('single','paired'):return emit(Series.from_three(v).branch(n))
    if tag!='crest':raise ValueError("此处只使用中间分叉与最高档")
    if k==j or i<j:
        t=k-1
        if not d:return emit(LayerZero((1,),0,n))
        return emit(Relay((d+1,),0,(t,)*n))
    return emit(Series(d,(Block(d,(k,),d),)*n))


@lru_cache(maxsize=8192)
def point(v,k,n=None):
    t=three.Three(v[-1]+2,k)
    if n is None:return emit(fp.Lift(v[:-1],t)if v[:-1]else t)
    if v[:-1]:
        name=t.spec()[0]
        if name=='rep':r=Row.rep_branch(t,n)
        elif name in ('single','paired'):r=Series.from_three(t).branch(n)
        else:raise ValueError("此前缀不使用留父型正支")
        z=emit(fp.Lift(v[:-1],r))
    else:z=step(t,n)
    if z.y!=wy.step(point(v,k).y,n,check=False):
        raise ArithmeticError("真支未对齐")
    return z


@lru_cache(maxsize=8192)
def rows(bt,x,v):
    if not v or not v[-1]:return ()
    a=v[-1]+2
    d=a-3
    lo=a+2
    hi=three.total(a)-a+1-(2*d+2 if v[:-1]else 0)
    # 寻找严格大于 x 的第一枚母项
    l=lo-1
    r=hi+1
    while l+1<r:
        j=(l+r)//2
        if point(v,j).at(bt)<=x:l=j
        else:r=j
    out=[]
    if l>=lo:
        m=point(v,l)
        if m.at(bt)==x:return (m,)
        out.append(m)
    if r>hi:return tuple(out)
    m=point(v,r)
    out.append(m)
    tag=three.Three(a,r).spec()[0]
    if v[:-1]and tag=='alias':return tuple(out)
    # 正支严格递增、共尾于当前母项
    i=0
    j=1
    while point(v,r,j).at(bt)<=x:i,j=j,j*2
    while i+1<j:
        k=(i+j)//2
        if point(v,r,k).at(bt)<=x:i=k
        else:j=k
    if i:
        t=point(v,r,i)
        if t.at(bt)==x:return (t,)
        out.append(t)
    out.append(point(v,r,j))
    return tuple(out)


@lru_cache(maxsize=8192)
def around(bt,x):
    from full import calibrated
    from .diagonal import Point
    from .active_points import locate_active,Active
    p,hit=calibrated.locate(bt,x,check=False)
    v,r=p.levels,p.copies
    if not v or not v[0]:return ()
    out=[]
    if r:out.append(emit(p))
    out.append(emit(Point(v,r+1)))
    k,_=locate_active(bt,x,p)
    if k:out.append(emit(Active(v,r,k)))
    if k<v[-1]-1:out.append(emit(Active(v,r,k+1)))
    out.extend(rows(bt,x,v))
    for z in out:
        if z.at(bt)==x:return (z,)
    return tuple(out)


class Rows(tuple):
    around=staticmethod(around)


def vicinity(t,bt=False,*,check=True,anchors=(),layer=eb):
    return layer.vicinity(t,bt,check=check,anchors=Rows(anchors))


def translate(t,bt=False,*,check=True,anchors=(),layer=eb):
    return layer.translate(t,bt,check=check,anchors=Rows(anchors))
