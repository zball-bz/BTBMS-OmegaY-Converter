"""以最高次实标数作统一宽度。全域严格保序共尾，逆只在像上定义。"""

from __future__ import annotations

from bisect import bisect_right

from full import embedding as emb
from full import weak_y as wy


def _layer(x, D):
    return (((x, ()), (x, ())),) * D


def top(D):
    if type(D) is not int or D < 1:
        raise ValueError("需要正的最高次数")
    return (1, D + 3)


def bound(D):
    top(D)
    return ((), ((0, _layer(1, D) + (((1, ()),),)),))


def _word(x, D, high, h):
    count = bisect_right(high, h)
    prefix = (_layer(x, D),) * count
    if wy.degree(h) == D:
        return prefix
    # 删除最高一维。首对次数为 D 时，剩余向量也随之失去这一对。
    values = emb._vector(h, x, D - 1)
    return prefix + tuple(emb._letter(x, D - i - 1, p) for i, p in enumerate(values))


def _column(c, D, m):
    x = len(c)
    high = [
        wy.extend((), i, D)
        for i, h in enumerate(c)
        if h and h[0][1] == i and h[0][2] == D
    ]
    slots = []
    prev = ()
    peak = ()
    for a in reversed(range(x)):
        if c[a] > peak:
            peak = c[a]
            s = _word(x, D, high, peak)
            j = 0
            while j < len(prev) and prev[j] == s[j]:
                j += 1
            slots.extend((a, g) for g in s[j:])
            prev = s
    if high and m > len(high):
        slots.extend(((wy.root(high[-1]), _layer(x, D)),) * (m - len(high)))
    return tuple(slots)


def _width(t, D):
    return max(
        (
            sum(bool(h) and h[0][1] == i and h[0][2] == D for i, h in enumerate(c))
            for c in t
        ),
        default=0,
    )


def _encode(t, D, m):
    return tuple(_column(c, D, m) for c in t)


def fixed(y, D, m):
    """固定最高次数 D 和宽度 m 的映射。"""
    y = tuple(y)
    if type(m) is not int or m < 1 or y > wy.step(top(D), m):
        raise ValueError("要求宽度为正且输入不超过该宽度的参考链")
    return _encode(wy.encode(y), D, m)


def layer(y):
    t = wy.encode(y)
    D = max(1, emb.dimension(y))
    return D, _width(t, D) + 1


def embed(y):
    """全体标准 Y 词上的可计算共尾嵌入。"""
    y = tuple(y)
    t = wy.encode(y)
    D = max(1, emb.dimension(y))
    return _encode(t, D, _width(t, D) + 1)


def control(y, D=None, m=None):
    """与末位大于 1 的词在所选层上同号下降。末位为 1 时返回其前驱的像。"""
    y = tuple(y)
    if D is None and m is None:
        D, m = layer(y)
    g = fixed(y, D, m)
    if not y or y[-1] == 1:
        return g[:-1]
    _, c, a = wy.cut(y, check=False)
    q = tuple((p, h) for p, h in _column(c, D, 0) if p >= a)
    return g[:-1] + (q + ((a, ()),),)


def inverse(t):
    """自动分层映射的像上逆。余项抛出 ValueError。"""
    D = m = 1
    if len(t) > 1 and t[1]:
        h = t[1][0][1]
        if h and h == _layer(1, len(h)):
            D, m = len(h), len(t[1])
    v = wy.step(top(D), m)
    y = ()
    for x, _ in enumerate(t):

        def fits(i):
            z = y + (i,)
            return (
                z <= v
                and wy.standard(z)
                and _encode(wy.encode(z, check=False), D, m) <= t[: x + 1]
            )

        lo = 0
        hi = 1
        while fits(hi):
            lo, hi = hi, hi * 2
        while lo + 1 < hi:
            i = (lo + hi) // 2
            if fits(i):
                lo = i
            else:
                hi = i
        if not lo:
            raise ValueError("不在宽度嵌入的像内")
        y += (lo,)
    if embed(y) != t:
        raise ValueError("不在宽度嵌入的像内")
    return y
