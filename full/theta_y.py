"""Θ 为 J* 与 ω 次幂公共不动点的连续枚举，Θ(0)=0。见 replace_y.md。"""

from __future__ import annotations

from . import ordinal_y as oy
from . import static_y as sy
from .normal_y import normalize

GROUP=(4,9,14,16)
INITIAL=(1,2,5,8,10)


def strong(y):
    """从已知为公共不动点的标准代表构造一个可作替换的单根薄词。"""
    t=tuple(y)
    if not sy.fixed(t):
        raise ValueError("需要一个非零的公共不动点")
    if len(t)>2 and t[:2]==(1,2) and min(t[2:])>=4:
        return t
    return sy.principal(t,raw=True)


def at(base,t,*,raw=False,check=True):
    """若 ρ(base)=Θν，返回 Θ(ν+ρ(t)) 的代表。"""
    result=list(strong(base) if check else base)
    for i in oy.thin(tuple(t)):
        if i==1:result.extend(GROUP)
        else:result.append(i+3)
    out=tuple(result)
    return out if raw else normalize(out)


def theta(t,*,raw=False):
    """Θ(ρ(t))，在正整数 n 上从 1 开始计数。"""
    y=normalize(t)
    if not y:return ()
    if all(v==1 for v in y):y=y[1:]
    return at(INITIAL,y,raw=raw,check=False)


def lift(base,t,*,raw=False,check=True):
    """若 ρ(base)=Θν，返回 Θ(ν+ω^ρ(t)) 的代表。"""
    start=strong(base) if check else tuple(base)
    result=start+GROUP+tuple(4+i for i in oy.thin(tuple(t)))
    return result if raw else normalize(result)


def next_fixed(base,*,raw=False,check=True):
    """已知 base 取公共不动点，找严格更大的第一枚 Θ 固定点。"""
    start=strong(base) if check else tuple(base)
    result=start+GROUP+(6,)
    return result if raw else normalize(result)

