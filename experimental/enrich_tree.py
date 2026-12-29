"""带有限 Ω 幂树支撑的共同点分解，针对右路幂点区间。"""
from __future__ import annotations
from functools import lru_cache
from dataclasses import dataclass
from full import common_tree as ct, common as cm, blocks, theta_y as ty
from full import static_bt as sb, static_y as sy, ordinal_y as oy
from full.embedding import bt_standard
from full.strong import truncate
from full.normal_y import normalize
from . import fan_tree as ft, fan_epsilon as ep
from . import direct_theta as dt
from .direct_closure import Pair,ZERO,ONE
from .strong_crown import open_crown,crown


def advance(a):
    t=a if a.y else dt.START
    raw=open_crown(t.y)+ct.DIAGONAL
    return Pair(crown(raw),ct.cap_bt(t.b))


@lru_cache(maxsize=16384)
def fixed_floor(bt,x):
    if bt:return ct.floor_diagonal(x)
    p=cm.floor_y(x)
    if not p:return ()
    # 对角幂树从相对强词的最后一个合格块开始。非合格项回到正式分解。
    d=degree(False,p)
    if d is None:return p
    g,v=d
    return fixed_floor(False,max(ft.support(g),v))


@lru_cache(maxsize=8192)
def degree(bt,x):
    return (ct.degree_bt if bt else ct.degree_y)(x)


def render(g,bt):
    return tuple((render(h,bt),a.at(bt))for h,a in g)


def append_bt(b,p,g,v):
    for h,z in g:
        j=len(b)
        b=append_bt(b+(((p,()),(0,())),),j,h,z)
    return b+sb._mount(v,p,len(b))


def best_bt(g,t):
    if not g:return dt.theta_bt(blocks.add_bt(cm.ONE,t,check=False))
    v=ft.support(g)
    d=ct.floor_diagonal(max(v,t))
    b=d or cm.U
    if d>v:
        if t<d:raise ArithmeticError("支撑界错误")
        factors=blocks.split_bt(t,check=False)
        if factors[0]==d:factors=factors[1:]
    else:
        factors=blocks.split_bt(blocks.add_bt(cm.ONE,t,check=False),check=False)
    for e in factors:
        b=append_bt(sb.jump(b),len(b),g,ep.log_bt(e,check=False))
    if bt_standard(b)and cm.is_fixed_bt(b)and ct.compare_bt(b,g,t)==0:return b
    return ct.value_bt(g,t)


def value(g,t):
    h=render(g,False)
    return Pair(ct.value_y(h,t.y),best_bt(render(g,True),t.b))


def first(g,a,strict):
    h=render(g,True)
    v=ct._floor(True,a.b,h)
    if v is None:return value(g,ZERO)
    if not strict and ct.compare_bt(a.b,h,v)==0:return a
    y=ct._floor(False,a.y,render(g,False))
    if y is None:raise ArithmeticError("等级前段不相容")
    return value(g,Pair(y,v).add(ONE))


@dataclass(frozen=True)
class Cut:
    lower:tuple
    upper:tuple
    exact:bool
    gap:tuple|None=None


def marginal(g,read):
    prefix=()
    for h,u in g:
        c=marginal(h,read)
        if not c.exact:
            return Cut(prefix+((c.lower,ZERO),),prefix+((c.upper,ZERO),),False,c.gap)
        p=read(u)
        if not p.exact:
            return Cut(prefix+((c.lower,p.lower),),prefix+((c.upper,p.upper),),False,p.gap)
        prefix+=((c.lower,p.lower),)
    return Cut(prefix,prefix,True)


def period(bt,x,data,read):
    from .direct_closure import Between
    g,t=data
    u=max(ft.support(g),t)
    if not u<x:raise ArithmeticError("等级支撑未下降")
    band=marginal(g,read)
    if band.exact:
        return read(t).apply(lambda z:value(band.lower,z))
    b=read(u)
    # 已达到最小可能的支撑上界时，它本身可能已经严格越过 x。
    if b.upper.at(bt)>=x:
        upper=b.upper
    else:upper=first(band.upper,b.upper,b.exact)
    # 左侧支撑碰到下界本身时，所有严格较低等级可能已经闭合。
    h=render(band.lower,True)
    a=b.lower
    lower=None
    if not b.exact and ft.support(h)==a.b and cm.is_fixed_bt(a.b):
        t0=ct.degree_bt(a.b)
        if t0 is None or t0[0]>=h:lower=a
    if lower is None:lower=first(band.lower,a,b.exact)
    return Between(lower,upper,False,band.gap)


def is_bound(bt,x):
    return degree(bt,x) is None


def vicinity(t,bt=False,*,check=True,anchors=()):
    import sys
    return dt.vicinity(t,bt,check=check,anchors=anchors,layer=sys.modules[__name__])


def translate(t,bt=False,*,check=True,anchors=()):
    import sys
    return dt.translate(t,bt,check=check,anchors=anchors,layer=sys.modules[__name__])
