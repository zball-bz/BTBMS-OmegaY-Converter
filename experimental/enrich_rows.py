"""从任意早前缀读出四行低孩子。见 enrich_rows.md。"""
from __future__ import annotations
from dataclasses import dataclass
from functools import lru_cache
import sys
from full import double_code as dc, template_pair_rows as rows
from full import template_weak as tw, template_y_weak as yw, common as cm
from .direct_closure import Pair,ZERO,Between,hit
from . import direct_theta as dt, self_front as front


def border(bt):
    return front.star_border(bt)


@lru_cache(maxsize=32768)
def encode(bt,x):
    return dc.encode(bt,dc.inp(bt,x))if x else ()


@lru_cache(maxsize=32768)
def decode(bt,w):
    return dc.out(bt,dc.decode(bt,w))if w else ()


def pack(w):
    return Pair(decode(False,w[0]),decode(True,w[1]))


def unpack(x):
    return encode(False,x.y),encode(True,x.b)


def append(w,y,b):
    return w[0]+(y,),w[1]+(b,)


def advance(a):
    return pack(append(unpack(a),border(False),border(True)))


@lru_cache(maxsize=8192)
def degree(bt,x):
    terms=encode(bt,x);j=border(bt)
    if terms[-1]>=j:return None
    k=next(i for i,d in enumerate(terms)if d<j)
    return terms[:k],terms[k:]


@lru_cache(maxsize=16384)
def fixed_floor(bt,x):
    z=dt.base_floor(bt,x)
    if not z:return ()
    info=degree(bt,z)
    return z if info is None else decode(bt,info[0])


def island(bt,x):
    return tw.code(dc.BASE+x)if bt else yw.code(dc.first(False)+x,check=False)


def create(bt,x,mapping):
    data=(tw if bt else yw).build(x,mapping)
    return data[(1 if bt else 2):]


def weak(bt):
    return tw.Weak if bt else yw.Weak


def unit(bt,k):
    return ((),)*k if bt else (1,)*k


def finite(x):
    raise ArithmeticError("弱名压缩后不应有 ε 叶")


def extend(bt,w,piece,pairs):
    lab=sorted(pairs)
    pub={u:unit(bt,j)for j,u in enumerate(lab,1)}
    d=create(bt,piece,pub)
    z=front.right(d,bt,finite)
    back={unit(not bt,j):pairs[u].at(not bt)for j,u in enumerate(lab,1)}
    e=create(not bt,island(not bt,z),back)
    a=create(bt,piece,{u:u for u in lab})
    return append(w,e,a)if bt else append(w,a,e)


def period(bt,x,data,read):
    high,low=data
    v=decode(bt,high)
    if not v<x:raise ArithmeticError("字母前缀未下降")
    a=read(v)
    if not a.exact:return a
    w=unpack(a.lower)
    for d in low:
        part=island(bt,d)
        labels={}
        for i,z in enumerate(part):
            if not isinstance(z,weak(bt)):continue
            t=z.name
            if not t<x:raise ArithmeticError("弱区未给出较低参数")
            r=read(t)
            if r.exact:
                labels[t]=r.lower
                continue

            def replace(p):
                u=p.at(bt)
                m=type(z)(z.parent if bt else z.owner,u)
                return pack(extend(bt,w,part[:i]+(m,),labels|{u:p}))

            lo=replace(r.lower)
            hi=r.upper if r.upper.at(bt)>=x else replace(r.upper)
            return Between(lo,hi,False,r.gap)
        w=extend(bt,w,part,labels)
    return hit(pack(w))


def vicinity(t,bt=False,*,check=True,anchors=()):
    return dt.vicinity(t,bt,check=check,anchors=anchors,layer=sys.modules[__name__])


def translate(t,bt=False,*,check=True,anchors=()):
    return dt.translate(t,bt,check=check,anchors=anchors,layer=sys.modules[__name__])
