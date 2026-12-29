"""第二层同一早名后接对角列。取出相邻的两张表，参见 second_intervals.md。"""

from __future__ import annotations

from functools import lru_cache

from experimental.second_diagonal import SecondDiagonal, ol

from . import grades as gr


def match(bt, d, t):
    if bt:
        if len(t) != 2 or t[0] or len(t[1]) != 1:
            return None
    elif len(t) < 10 or t[:8] != ol.standard(d)[:8]:
        return None
    from experimental.lifted_tree import LiftedTree

    for kind in (SecondDiagonal, LiftedTree):
        try:
            p = kind.read(bt, t)
            if p.d == d:
                return p
        except (ArithmeticError, IndexError, ValueError):
            pass
    return None


def before(a, b, ok):
    """[a,b) 中的末个通过项。a−1 隐含通过，b 隐含不通过。"""
    lo = a - 1
    hi = b
    while hi > lo + 1:
        k = (hi + lo) // 2
        if ok(k):
            lo = k
        else:
            hi = k
    return lo


def clip(x, top, make, value):
    """在非空弱降串的字典序和附加上端中取整。"""
    end = make((top + 1,))
    if value(end) <= x:
        return end, None
    prefix = ()
    while True:
        e = before(0, top + 1, lambda q: value(make(prefix + (q,))) <= x)
        if e < 0:
            return (make(prefix) if prefix else None), make(prefix + (0,))
        if e < top:
            end = make(prefix + (e + 1,))
        prefix += (e,)
        lo = make(prefix)
        if value(lo) == x:
            return lo, None
        top = e


def locate(bt, d, t):
    """取相邻点。命中或超过本族时只给左点。"""
    x = gr.encode(t, check=False) if bt else t

    @lru_cache(maxsize=32)
    def value(p):
        return p.compact() if bt else p.y()

    def minimum(a):
        return SecondDiagonal(d, (0,), a)

    i = before(0, d + 1, lambda j: value(minimum(j)) <= x)
    if i < 0:
        return None, minimum(0)
    left, right = clip(x, i or d, lambda row: SecondDiagonal(d, row, i), value)
    if right is None and value(left) < x and i < d:
        right = minimum(i + 1)
    return left, right


def neighbors(bt, d, t):
    for q in locate(bt, d, t):
        if q is not None:
            yield q


@lru_cache(maxsize=256)
def into_tree(bt, d, t):
    from experimental import lifted_bounds as lb

    if bt:
        if len(t) < 2 or t[0] or not t[1]:
            return None
        if gr.encode(t[:2], check=False)[1][0][1][0] != d:
            return None
    elif t[:8] != ol.standard(d)[:8]:
        return None
    return lb.locate(t, bt, d, check=False)
