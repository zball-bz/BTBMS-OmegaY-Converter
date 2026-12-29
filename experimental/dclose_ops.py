"""同系统构造普通 Veblen 二元函数，和最近的下一枚 Γ。"""
from __future__ import annotations
from functools import lru_cache
from full import blocks, ordinal_y as oy, veblen_y as vy
from full import veblen_decode as vdec
from full.embedding import bt_standard
from full.closed_fees import canonical
from full.strong import standard as strong
from . import fan_epsilon as ep, fan_veblen as fv, chain_lift as cl
from .strong_crown import open_crown,crown


def decode(bt,x):
    return fv.decode_bt(x)if bt else vdec.decode_y(x,check=False)


def floor(bt,x,g):
    return (fv._floor if bt else vdec._floor)(x,g)


@lru_cache(maxsize=32768)
def gamma_floor(bt,x):
    if not x:return ()
    p=(blocks.split_bt if bt else blocks.split_y)(x,check=False)[0]
    g,z=decode(bt,p)
    if g==p:return p
    return gamma_floor(bt,max(g,z))


def next_gamma(bt,x):
    if bt:
        ans=cl.gamma_b(x or ep.ROOT)
        if not bt_standard(ans):raise ArithmeticError("Γ 后继未通过标准性")
        return ans
    s=open_crown(x)if x else (1,2)
    return vy.next_gamma(s)


def template(bt,g,v):
    """实际 φ_g(v) 的候选基、等级参数和幂参数。"""
    split=blocks.split_bt if bt else blocks.split_y
    one=ep.ROOT if bt else (1,)
    add=blocks.add_bt if bt else blocks.add_y
    base=gamma_floor(bt,max(g,v))
    delta=g[1:]if g and all(z==one[0]for z in g)else g
    if not base or base<g:
        reps=add(one,v,check=False)
    elif base==g:
        reps=v
    else:
        if base>v:raise ArithmeticError("级别和下标均落在基点以前")
        parts=split(v,check=False)
        reps=(blocks.pack_bt if bt else blocks.pack_y)(parts[1:]if parts[0]==base else parts)
    return base,delta,reps


def plant(bt,g,v):
    base,delta,reps=template(bt,g,v)
    if not reps:return base
    if bt:
        levels=tuple(ep.log_bt(z,check=False)for z in blocks.split_bt(delta,check=False))
        word=base or ep.ROOT
        for term in blocks.split_bt(reps,check=False):
            word=cl.plant_b(word,levels,ep.log_bt(term,check=False))
        return word
    head=open_crown(base)if base else (1,2)
    block=(4,)+tuple(t+5 for z in blocks.split_y(delta,check=False)for t in canonical(z))
    raw=head
    for term in blocks.split_y(reps,check=False):
        raw+=block+tuple(t+3 for t in canonical(term)[1:])
    if not strong(raw):raise ValueError("未直接得到相对标准强词")
    return crown(raw)


@lru_cache(maxsize=32768)
def phi(bt,g,v):
    if not g:return ep.exp_bt(v,check=False)if bt else oy.exp_omega(v)
    if not v and gamma_floor(bt,g)==g:return g
    if v and len((blocks.split_bt if bt else blocks.split_y)(v,check=False))==1:
        if decode(bt,v)[0]>g:return v
    try:
        w=plant(bt,g,v)
        if w and (not bt or bt_standard(w)) and decode(bt,w)==(g,v):return w
    except (ValueError,IndexError,ArithmeticError):
        pass
    return (fv.phi_bt if bt else vy.phi)(g,v)
