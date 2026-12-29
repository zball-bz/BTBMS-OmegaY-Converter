"""只在自返实头上运行独立公式。见 kernel.md。"""

from __future__ import annotations
from dataclasses import dataclass
from functools import lru_cache

from full import calibrated as ca, double_code as dc, template_self as sx
from full import template_column as phase, template_pair_rows as rr, weak_y as wy
from full.embedding import bt_standard
from full.fan import Inconsistent, BudgetExceeded
from low import bridge
from low.native_bt import show_bt

from . import diagonal_lift as dl, multi_jump as low, root_tower, root_reentry, root_release, root_ancestry, three_fans
from .graded_trees import Outside

MISS=(ValueError, ArithmeticError, IndexError, KeyError, StopIteration, sx.Missing, BudgetExceeded)


@dataclass(frozen=True)
class Witness:
    source:tuple
    target:tuple
    levels:tuple
    rule:str


def _standard(bt,h):
    return ca.to_standard(bt,dc.decode(bt,(h,)))


def _head(bt,x):
    w=dc.encode(bt,ca.to_relative(bt,x))
    if len(w)!=1 or not sx.stable(bt,w[0]):
        raise Outside("公式没有对应到单字母自返实头")
    return w[0]


def _fits(bt,h,u):
    if not sx.stable(not bt,u):return False
    if tuple(sx.index(bt,e) for e in sx.leaves(bt,h))!=tuple(sx.index(not bt,e)for e in sx.leaves(not bt,u)):
        return False
    t=_standard(bt,h)
    z=_standard(not bt,u)
    return ca.compatible(z,t) if bt else ca.compatible(t,z)


def _small(bt,x):
    if x<=(bridge.BT_MAX if bt else bridge.Y_MAX):
        return (bridge.from_BT if bt else bridge.to_BT)(x)
    if x<=(low.B_TOP if bt else low.Y_TOP):
        return (low.invert if bt else low.predict)(x)
    raise Outside("已超出处在一次高付款以内的初段")


def _choices(bt,h):
    if h<rr.bound(sx.side(bt),False,three=True):
        try:
            yield "three_rows",rr.translate_letter(h,sx.side(bt),lambda e:sx.epsilon(not bt,sx.index(bt,e)),three=True)
        except MISS:pass
    t=_standard(bt,h)
    try:
        yield "calibrated",_head(not bt,(ca.invert if bt else ca.predict)(t))
    except MISS:pass
    try:
        u=phase.atom(bt,h)
        if phase.atom(not bt,u)==h:
            yield "phase",u
    except MISS:pass
    for key,f,g in [
        ("tower",lambda y:root_tower.to_bt((),y),lambda b:root_tower.to_y((),b)),
        ("levels",root_reentry.to_bt,root_reentry.to_y),
        ("release",root_release.to_bt,root_release.to_y),
        ("ancestry",root_ancestry.to_bt,root_ancestry.to_y),
        ("three_fans",three_fans.predict,three_fans.invert),
        ("initial",lambda y:_small(False,y),lambda b:_small(True,b)),
    ]:
        try:
            target=(g if bt else f)(t)
            if (f if bt else g)(target)!=t:continue
            yield key,_head(not bt,target)
        except MISS:pass


@lru_cache(maxsize=8192)
def resolve(bt,h):
    if not sx.stable(bt,h):raise Outside("需要自返实头")
    levels,t=dl.lower_block(bt,h)
    if not sx.stable(bt,t):raise Outside("删档后不在自返子序")
    for tag,k in _choices(bt,t):
        try:
            if not _fits(bt,t,k):continue
            v=dl.raise_block(not bt,levels,k)
            if dl.lower_block(not bt,v)!=(levels,k):continue
            if not _fits(bt,h,v):continue
        except MISS:continue
        return Witness(h,v,levels,tag)
    raise sx.Missing(bt,h)


def _compute(bt,t):
    trace=[]
    def solve(side,h):
        rec=resolve(side,h)
        if resolve(not side,rec.target).target!=h:raise Outside("自返实头双向选路不一致")
        trace.append(rec)
        return rec.target
    trans=sx.Translator(bt,solve,check=True)
    try:res=trans.value(t)
    except sx.Missing as e:
        f=dl.lower_block(e.bt,e.head)
        show=show_bt if e.bt else bridge.show_y
        value=show(_standard(e.bt,f[1]))
        raise Outside(f"删去前档 {f[0]} 以后还缺 {sx.side(e.bt)} 自返实头，其单字母代表为 {value}")from None
    if not (wy.standard if bt else bt_standard)(res):
        raise Inconsistent("输出不是原生标准项")
    return res,tuple(trace)


def translate(bt,t):
    t=tuple(t)
    if not (bt_standard if bt else wy.standard)(t):
        raise Outside("输入不是原生标准项")
    ans,trace=_compute(bt,t)
    if not (ca.compatible(ans,t) if bt else ca.compatible(t,ans)):
        raise Inconsistent("结果违反已得秩界")
    if _compute(not bt,ans)[0]!=t:raise Inconsistent("整词复核不符")
    return ans,trace


def predict(t):
    return translate(False,t)[0]


def invert(t):
    return translate(True,t)[0]


def describe(bt,t):
    ans,trace=translate(bt,t)
    def display(side,h):
        return show_bt(((),)+h) if side else bridge.show_y(h)
    return ans,[{
        "y_head":display(False,rec.target if bt else rec.source),
        "bt_with_root":display(True,rec.source if bt else rec.target),
        "degrees":rec.levels,
        "rule":rec.rule,
        }for rec in trace]

