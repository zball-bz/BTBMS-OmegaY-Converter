"""共同点上的二参数等级闭包。见 ../full/bands.md。"""
from __future__ import annotations
from functools import lru_cache
from full import bands as bd, common as cm, blocks, static_bt as sb
from full.embedding import bt_standard
from . import fan_epsilon as ep
from . import direct_theta as dt, enrich_tree as et
from .direct_closure import Pair,ZERO,ONE,Between
from .strong_crown import open_crown,crown


def advance(a):
    t=a if a.y else dt.START
    raw=open_crown(t.y)+bd.DIAGONAL
    return Pair(crown(raw),bd.cap_bt(t.b))


@lru_cache(maxsize=16384)
def fixed_floor(bt,x):
    if bt:return bd.floor_diagonal(x)
    p=cm.floor_y(x)
    if not p:return ()
    d=degree(False,p)
    if d is None:return p
    g,v=d
    return fixed_floor(False,max(bd.support(g),v))


def degree(bt,x):
    return (bd.degree_bt if bt else bd.degree_y)(x)


def render(q,bt):
    a,g=q
    return a.at(bt),et.render(g,bt)


def best_bt(q,t):
    h,g=q
    if not h:return et.best_bt(g,t)
    v=bd.support(q)
    d=bd.floor_diagonal(max(v,t))
    b=d or cm.U
    if d>v:
        if t<d:raise ArithmeticError("支撑界错误")
        factors=blocks.split_bt(t,check=False)
        if factors[0]==d:factors=factors[1:]
    else:factors=blocks.split_bt(blocks.add_bt(cm.ONE,t,check=False),check=False)
    for e in factors:
        p=len(b)
        b=sb.jump(b)
        for z in blocks.split_bt(h,check=False):
            i=len(b)
            b+=(((p,()),(0,())),((i,()),(i,())))
            b+=sb._mount(ep.log_bt(z,check=False),i,len(b))
        b=et.append_bt(b,p,g,ep.log_bt(e,check=False))
    if bt_standard(b)and cm.is_fixed_bt(b)and bd.compare_bt(b,q,t)==0:return b
    return bd.value_bt(q,t)


def value(g,t):
    return Pair(bd.value_y(render(g,False),t.y),best_bt(render(g,True),t.b))


def first(g,a,strict):
    h=render(g,True)
    v=bd._floor(True,a.b,h)
    if v is None:return value(g,ZERO)
    if not strict and bd.compare_bt(a.b,h,v)==0:return a
    y=bd._floor(False,a.y,render(g,False))
    if y is None:raise ArithmeticError("等级前段不相容")
    return value(g,Pair(y,v).add(ONE))


def marginal(g,read):
    h,f=g
    b=read(h)
    if not b.exact:return et.Cut((b.lower,()),(b.upper,()),False,b.gap)
    z=et.marginal(f,read)
    return et.Cut((b.lower,z.lower),(b.lower,z.upper),z.exact,z.gap)


def period(bt,x,data,read):
    g,t=data
    u=max(bd.support(g),t)
    if not u<x:raise ArithmeticError("等级支撑未下降")
    band=marginal(g,read)
    if band.exact:
        return read(t).apply(lambda z:value(band.lower,z))
    b=read(u)
    if b.upper.at(bt)>=x:upper=b.upper
    else:upper=first(band.upper,b.upper,b.exact)
    h=render(band.lower,True)
    a=b.lower
    lower=None
    if not b.exact and bd.support(h)==a.b and cm.is_fixed_bt(a.b):
        t0=bd.degree_bt(a.b)
        if t0 is None or t0[0]>=h:lower=a
    if lower is None:lower=first(band.lower,a,b.exact)
    return Between(lower,upper,False,band.gap)


def vicinity(t,bt=False,*,check=True,anchors=()):
    import sys
    return dt.vicinity(t,bt,check=check,anchors=anchors,layer=sys.modules[__name__])


def translate(t,bt=False,*,check=True,anchors=()):
    import sys
    return dt.translate(t,bt,check=check,anchors=anchors,layer=sys.modules[__name__])
