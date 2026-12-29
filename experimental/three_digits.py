"""无次数上限的三位弱 ω-Y 词与一族 BTBMS 标准项。见 three_digits.md。

两边的标准性和子序的严格同构有独立推导，跨系统完整秩的标定是猜想。
"""

from __future__ import annotations

from math import comb

from .graded_trees import Outside, _need


def maximum(n):
    """(1,n) 后容许的最大数字。"""
    _need(type(n) is int and n >= 1, "第二位必须是正整数")
    return comb(n + 2, 3)


def _l(x, k):
    t = (x, ())
    return ((t, t),) * k


def _j(x, k):
    return _l(x, k - 1) + (((x, ()),),) if k else ()


def _k(x, k):
    return _l(x, k - 1) + (((x, ()), (0, ())),)


def _row(x, p, fees):
    return tuple((p, h(x, i)) for h, i in fees)


def _root(*fees):
    return (), _row(1, 0, fees)


def _side(d, front, back=()):
    b = _root((_k, d), (_j, 0))
    return b + (_row(2, 1, front) + _row(2, 0, back),)


def _lead(d, i):
    return tuple((_k, r) for r in range(d - 1, i - 1, -1))


def _prior(d, i):
    if i == d:
        return ((_k, d),)
    return _lead(d, i) + (((_l, i - 1),) if i > 1 else ())


def _suffix(d, i, r):
    if r < i:
        return ()
    if r == i:
        return ((_j, 0),)
    return ((_k, d) if r == d else (_l, r - 1), (_j, 0))


def _through(d, i):
    """第三位写到 H_i 为止的总选择数。H_i 的所有付款父均已计算。"""
    return d + 2 + (d + 2) * comb(i + 2, 2) - 2 * comb(i + 2, 3) - i - 1


def _third(d, u):
    n = d + 2
    base = _root((_j, d))
    if u == 1:
        return base + ((),)
    if u <= n:
        return base + (((0, _j(2, u - 2)),),)
    if u == n + 1:
        return base + (((1, ()),),)
    if u > _through(d, d):
        return _root((_l, d), (_j, u - _through(d, d) - 1))
    _need(d > 0, "零次没有中间块")
    if u <= _through(d, 0):
        r = u - (n + 1)
        return _side(d, _prior(d, 1), _suffix(d, 1, r))
    lo, hi = 0, d
    while lo + 1 < hi:
        mid = (lo + hi) // 2
        if _through(d, mid) < u:
            lo = mid
        else:
            hi = mid
    i = hi
    # 每个 E_{i,j} 有 d+2-i 个取值，最后 H_i 少一个。
    j, off = divmod(u - _through(d, i - 1) - 1, d + 2 - i)
    r = i - 1 + off + int(j == i)
    if i == d:
        if j == d:
            return _root((_k, d), (_j, d))
        if r == d:
            return _root((_k, d), (_l, j), (_j, 0))
        if j:
            return _root((_k, d), (_j, j))
        return _side(d, ((_k, d), (_j, 0)))
    if j == i:
        if r == i:
            return _side(d, _lead(d, i) + ((_j, i),))
        return _side(d, _prior(d, i + 1), _suffix(d, i + 1, r))
    add = (_j, j) if r < i else (_l, j)
    return _side(d, _prior(d, i) + (add,), _suffix(d, i, r))


def predict(y):
    """三位以内的所有标准词。运行时不调用高次定价器。"""
    y = tuple(y)
    _need(
        len(y) <= 3
        and all(type(v) is int and v >= 1 for v in y)
        and (not y or y[0] == 1),
        "需要至多三位的正整数弱 ω-Y 词",
    )
    if len(y) < 2 or y[1] == 1:
        _need(all(v == 1 for v in y), "第二位为 1 时第三位也只能为 1")
        return ((),) * len(y)
    n = y[1]
    if len(y) == 2:
        return _root((_j, n - 2))
    _need(y[2] <= maximum(n), "第三位超过原生返回上界")
    return _third(n - 2, y[2])


def invert(b):
    """从像内项读回原词。所查询的中间词数至多为 O(log n)。"""
    b = tuple(b)
    _need(len(b) <= 3 and (not b or b[0] == ()), "外列可能超过三列或没有空根")
    if len(b) < 2 or not b[1]:
        _need(not any(b), "多个根的形状不合")
        return (1,) * len(b)
    d = len(b[1][0][1])
    n = d + 2
    if b == _root((_j, d)):
        return (1, n)
    lo, hi = 1, maximum(n)
    while lo <= hi:
        j = (lo + hi) // 2
        a = _third(d, j)
        if a == b:
            return (1, n, j)
        if a < b:
            lo = j + 1
        else:
            hi = j - 1
    raise Outside("不在三位词的指定子序中")
