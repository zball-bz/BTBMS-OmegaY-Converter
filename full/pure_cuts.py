"""完整纯高行及其全部 Y 真支在两边的离散位置。"""

from __future__ import annotations

from functools import lru_cache

from experimental.pure_rows import Pure
from experimental.m_multi import Branch


@lru_cache(maxsize=4096)
def locate(bt,t,levels,copies):
    """base=Point(levels,copies) 严格以下无需调用。返回最大下项、最小上项和命中标志。"""
    h=Pure(levels,copies)
    end=h.at(bt)
    if t>=end:return h,None,t==end
    def branch(n):
        return Branch(levels,copies,n)
    # 第 0 支以后，Y 每多一支恰好再接三位。BT 每多一支嵌入同一父号一次。
    lo=-1
    if bt:
        hi=1
        while branch(hi).bt()<=t:lo,hi=hi,hi*2
    else:
        hi=max(1,(len(t)-len(end)+1)//3+1)
    while lo+1<hi:
        m=(lo+hi)//2
        if branch(m).at(bt)<=t:lo=m
        else:hi=m
    left=branch(lo) if lo>=0 else None
    return left,branch(hi),bool(left and left.at(bt)==t)


def compare(y,b,levels,copies):
    """两件在同一个复制区间内，比较各自离散坐标。"""
    a,_,hit=locate(False,y,levels,copies)
    c,_,found=locate(True,b,levels,copies)
    if a==c:
        return int(found)-int(hit) if hit or found else None
    if a is None or isinstance(c,Pure):return -1
    if c is None or isinstance(a,Pure):return 1
    return 1 if a.step>c.step else -1
