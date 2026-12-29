"""任意高前缀与闭高度低字母。见 enrich_closed.md。"""
from __future__ import annotations
from functools import lru_cache
import sys
from full import double_code as dc, template_y_weak as yy, template_self as s
from full import template_y_weak_epsilon as ep
from .direct_closure import Pair,ZERO,Between,hit
from .enrich_rows import encode,decode,pack,unpack,append
from . import direct_theta as dt, alias138 as front


def border(bt):return front.border(bt)


def advance(a):
    return pack(append(unpack(a),border(False),border(True)))


@lru_cache(maxsize=8192)
def degree(bt,x):
    terms=encode(bt,x)
    j=border(bt)
    if terms[-1]>=j:return None
    k=next(i for i,d in enumerate(terms)if d<j)
    return terms[:k],terms[k:]


@lru_cache(maxsize=8192)
def fixed_floor(bt,x):
    z=dt.base_floor(bt,x)
    if not z:return ()
    info=degree(bt,z)
    return z if info is None else decode(bt,info[0])


@lru_cache(maxsize=8192)
def shape(bt,d):
    """只用有限 ε 下标构造 Y 骨架，各普通名仍以输入侧表示。"""
    if not bt:return yy.code((1,2)+d,check=False)
    leaves=s.leaves(True,d)
    table={v:s.epsilon(False,i)for i,v in enumerate(leaves)}
    inverse={y:b for b,y in table.items()}
    y=front.translate(d,True,table.__getitem__)
    g=yy.code((1,2)+y,check=False)
    return yy.relabel(g,{v:s.map_cnf(v,False,inverse.__getitem__)
                         for v in set(yy.names(g))})


def add_names(pair,tab):
    a=ep.cnf(pair.y,'y')
    z=ep.cnf(pair.b,'bt')
    for v,b in zip(ep.leaves(a),ep.leaves(z),strict=True):
        if v in tab and tab[v]!=b:raise ValueError("普通 ε 叶对应不一致")
        tab[v]=b
    if ep.rename_cnf(a,tab)!=z:raise ValueError("两侧康托尔式不一致")


def extend(w,piece,pairs):
    d=yy.build(piece,{v:u.y for v,u in pairs.items()})[2:]
    tab={}
    for u in pairs.values():add_names(u,tab)
    b=front.translate(d,False,tab.__getitem__)
    return append(w,d,b)


def period(bt,x,data,read):
    high,low=data
    v=decode(bt,high)
    if not v<x:raise ArithmeticError("字母前缀未下降")
    a=read(v)
    if not a.exact:return a
    w=unpack(a.lower)
    for d in low:
        part=shape(bt,d)
        labels={}
        for i,z in enumerate(part):
            if not isinstance(z,yy.Weak):continue
            t=z.name
            if not t<x:raise ArithmeticError("普通弱名没有严格下降")
            r=read(t)
            if r.exact:
                labels[t]=r.lower
                continue
            def replace(p):
                u=p.at(bt)
                m=yy.Weak(z.owner,u)
                return pack(extend(w,part[:i]+(m,),labels|{u:p}))
            lo=replace(r.lower)
            hi=r.upper if r.upper.at(bt)>=x else replace(r.upper)
            return Between(lo,hi,False,r.gap)
        w=extend(w,part,labels)
    return hit(pack(w))


def vicinity(t,bt=False,*,check=True,anchors=()):
    return dt.vicinity(t,bt,check=check,anchors=anchors,layer=sys.modules[__name__])


def translate(t,bt=False,*,check=True,anchors=()):
    return dt.translate(t,bt,check=check,anchors=anchors,layer=sys.modules[__name__])
