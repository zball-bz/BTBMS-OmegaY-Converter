"""弱 ω-Y 在 (1,3,10) 以下到一段 BT 的可计算共尾嵌入。见 post_bound.md。"""

from __future__ import annotations

from full import weak_y as wy
from low.native_bt import parse_bt

from .last_root import key

TOP = (1, 3, 10)
BOUND = parse_bt("(0)(1^(2,2),1^(2))")


def _budget(rows):
    return max(
        (
            len(row) - i - 1
            for row in rows
            for i, (h, _) in enumerate(row)
            if wy.degree(h)
        ),
        default=0,
    )


def _low(column, first=0, high=None):
    x = len(column)
    prior = ()
    for i in range(x - 1, first - 1, -1):
        h = column[i]
        if h > prior:
            if high and h >= high:
                break
            if wy.degree(h):
                raise ValueError("要求的前行中已出现高标")
            yield i, key(x, wy.root(h))
            prior = h


def _encode(y, m):
    table = wy.encode(y, check=False)
    rows = wy.rows(y, check=False)
    out = []
    for x, (c, row) in enumerate(zip(table, rows)):
        i = next((r for r, (h, _) in enumerate(row) if wy.degree(h)), None)
        if i is None:
            out.append(tuple(_low(c)))
            continue
        high, p = row[i]
        post = row[i + 1 :]
        if wy.degree(high) != 1 or len(post) > m or any(wy.degree(h) for h, _ in post):
            raise ValueError("单高标段或预留行数不足")
        b = wy.root(row[-1][0])
        out.append(
            tuple(_low(c, high=high))
            + ((p, key(x, x)),)
            + tuple((a, ()) for _, a in post)
            + ((b, ()),) * (m - len(post))
        )
    return tuple(out)


def embed(y, m=None):
    """m 省略时采用各词开头可计算的层号。固定 m 时须不超过相应的三倍链。"""
    y = tuple(y)
    if y >= TOP or not wy.standard(y):
        raise ValueError("需要严格小于 (1,3,10) 的标准 ω-Y 词")
    if m is None:
        m = 1 + _budget(wy.rows(y, check=False))
    elif type(m) is not int or m < 1 or y > wy.step(TOP, m):
        raise ValueError("固定层要求 m≥1 且不超过相应的三倍链")
    return _encode(y, m)


def control(y, m=None):
    """若在末位可下降，给出所有对应同号支的 BT 控制词。"""
    y = tuple(y)
    t = embed(y, m)
    if not y or y[-1] == 1:
        return t[:-1]
    row = wy.rows(y, check=False)[-1]
    i = next((k for k, (h, _) in enumerate(row) if wy.degree(h)), None)
    if i is not None and i + 1 < len(row):
        r = len(row) - i - 1
        p = next(
            j for j, (_, g) in enumerate(t[-1]) if g == key(len(y) - 1, len(y) - 1)
        )
        return t[:-1] + (t[-1][: p + 1 + r],)
    _, low, a = wy.cut(y, check=False)
    return t[:-1] + (tuple(_low(low, a)) + ((a, ()),),)


def inverse(t):
    """只在自动选层的像上取逆。按整列逐位进行严格保序的有限搜索。"""
    # 先读统一的后行预算，再解各个前缀。只给前缀自动选层会低估尚未出现的后行数。
    m = next(
        (
            len(c) - j - 1
            for x, c in enumerate(t)
            for j, (_, h) in enumerate(c)
            if h == key(x, x)
        ),
        1,
    )
    if m < 1:
        raise ValueError("不在像内")
    ceiling = wy.step(TOP, m)
    y = ()
    for x, _ in enumerate(t):
        target = t[: x + 1]
        lo = 0
        hi = 1

        def fits(k):
            v = y + (k,)
            return v <= ceiling and wy.standard(v) and _encode(v, m) <= target

        while fits(hi):
            lo = hi
            hi *= 2
        while lo + 1 < hi:
            mid = (lo + hi) // 2
            if fits(mid):
                lo = mid
            else:
                hi = mid
        if not lo:
            raise ValueError("不在像内")
        y += (lo,)
    if embed(y) != t:
        raise ValueError("不在像内")
    return y
