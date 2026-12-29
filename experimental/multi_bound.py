"""任意多枚一次高标的严格可逆嵌入。固定层上的控制式与原生支逐字相等。

独立于收费候选。详见 multi_bound.md。只在像上有逆。
"""

from full import weak_y as wy
from low.native_bt import parse_bt

from .last_root import key

TOP = (1, 4)
BOUND = parse_bt("(0)(1^(2,2)(2))")


def _max_high(rows):
    return max((sum(wy.degree(h) for h, _ in row) for row in rows), default=0)


def _column(row, x, budget):
    col = []
    count = 0
    root = None
    for h, p in row:
        if wy.degree(h) == 1:
            count += 1
            root = wy.root(h)
            fee = key(x, x)
        else:
            fee = key(x, wy.root(h))
        while col and col[-1][0] == p and col[-1][1] < fee:
            col.pop()
        col.append((p, fee))
    if count and budget > count:
        col.extend(((root, key(x, x)),) * (budget - count))
    return tuple(col)


def _encode(rows, m):
    return tuple(_column(c, x, m) for x, c in enumerate(rows))


def embed(y, m=None):
    y = tuple(y)
    if y >= TOP:
        raise ValueError("输入须严格低于 (1,4)")
    if m is not None and (type(m) is not int or m < 1 or y > wy.step(TOP, m)):
        raise ValueError("固定层 m 要求 1≤m 且 y≤(1,4)[m]")
    rows = wy.rows(y)
    if m is None:
        m = _max_high(rows) + 1
    return _encode(rows, m)


def control(y, m=None):
    """末位大于 1 时返回与 y 同支的控制式，空根时返回前驱的像。"""
    y = tuple(y)
    t = embed(y, m)
    if not y or y[-1] == 1:
        return t[:-1]
    # 降低末位一单位就是第一接缝。
    a = wy.bad_root(wy.encode(y, check=False)[-1])
    z = y[:-1] + (y[-1] - 1,)
    row = wy.rows(z, check=False)[-1]
    Q = tuple((p, h) for p, h in _column(row, len(y) - 1, 0) if p >= a)
    return t[:-1] + (Q + ((a, ()),),)


def inverse(t):
    """自动选层的像判定与逆，非法形状抛出 ValueError。"""
    m = next(
        (k for x, c in enumerate(t) if (k := sum(h == key(x, x) for _, h in c))), 1
    )
    top = wy.step(TOP, m)
    y = ()
    for x, _ in enumerate(t):
        target = t[: x + 1]

        def fits(d):
            v = y + (d,)
            return (
                v <= top
                and wy.standard(v)
                and _encode(wy.rows(v, check=False), m) <= target
            )

        lo, hi = 0, 1
        while fits(hi):
            lo, hi = hi, 2 * hi
        while lo + 1 < hi:
            d = (lo + hi) // 2
            if fits(d):
                lo = d
            else:
                hi = d
        if not lo:
            raise ValueError("不在多高标嵌入的像内")
        y += (lo,)
    if embed(y) != t:
        raise ValueError("不在多高标嵌入的像内")
    return y
