"""共尾保序嵌入 Φ、像上逆及左极限。Φ 不是等秩转换器。"""

from __future__ import annotations

from low.native_bt import parse_bt
from low.stream_bt import reachable_stream

from . import weak_y as wy

LIMIT = parse_bt("(0)(1^(2,2)(3))")


def bt_standard(b):
    return b < LIMIT and reachable_stream(LIMIT, b)


def _vector(h, x, D):
    j = 0
    result = []
    for d in range(D, -1, -1):
        while j + 1 < len(h) and h[j][2] > d:
            j += 1
        result.append(h[j][1] if j + 1 < len(h) else x)
    return tuple(result)


def _letter(x, d, q):
    own = (x, ())
    return ((own, own),) * d + ((own, (q, ())),)


def _column(c, D):
    x = len(c)
    h, v = wy.BOTTOM, ()
    slots = []
    for a in range(x - 1, -1, -1):
        if c[a] > h:
            h = c[a]
            new = _vector(h, x, D)
            j = 0
            while j < len(v) and v[j] == new[j]:
                j += 1
            for k in range(j, D + 1):
                slots.append((a, _letter(x, D - k, new[k])))
            v = new
    return tuple(slots)


def dimension(y):
    return max(0, y[1] - 2) if len(y) > 1 else 0


def fixed(y, D, *, check=True):
    """用固定维数 D 对 (1,D+3) 严格以下的词编码。"""
    if type(D) is not int or D < 0 or dimension(y) > D:
        raise ValueError("维数太低或不是非负整数")
    return tuple(_column(c, D) for c in wy.encode(y, check=check))


def embed(y, *, check=True):
    return fixed(y, dimension(y), check=check)


def cap(y, D, *, check=True):
    """定维映射在 y 的左极限。后继返回直接前驱的像。"""
    if type(D) is not int or D < 0 or dimension(y) > D:
        raise ValueError("维数太低或不是非负整数")
    t, lowered, a = wy.cut(y, check=check)
    previous = tuple(_column(c, D) for c in t[:-1])
    if a < 0:
        return previous
    c = (wy.BOTTOM,) * a + lowered[a:]
    return previous + (_column(c, D) + ((a, ()),),)


def left(y, *, check=True):
    """全域 Φ 在 y 的左极限。空集上取零，后继返回其直接前驱的像。"""
    if check:
        wy.encode(y)
    D = dimension(y)
    if len(y) == 2 and y[1] >= 2:
        if D == 0:
            return parse_bt("(0)(1)")
        f = embed((1, D + 1))
        return f[:-1] + (f[-1] + ((0, ()),),)
    return cap(y, D, check=False)


def ceiling(b, *, check=True):
    """最小的标准 ω-Y 词 y 使 b ≤ Φ(y)。对标准 b < LIMIT 总有定义。"""
    if b >= LIMIT or (check and not bt_standard(b)):
        raise ValueError("需要低于 M 的标准 BTBMS 项")
    if not b:
        return ()
    # 第一个分歧永不被后续列改变。只沿完全相等的列向下读。
    # previous 是较早一个位置刚好再高一格的可行前缀。
    prefix, previous = (1,), None
    for goal in b[1:]:

        def image(x):
            word = prefix + (x,)
            if len(prefix) > 1 and not wy.standard(word):
                return None
            return embed(word, check=False)[-1]

        lo, hi = 0, 1
        while (col := image(hi)) is not None and col < goal:
            lo, hi = hi, 2 * hi
        while hi - lo > 1:
            mid = (hi + lo) // 2
            col = image(mid)
            if col is None or col >= goal:
                hi = mid
            else:
                lo = mid
        col = image(hi)
        if col is None:
            if previous is None:
                raise ValueError("找不到覆盖目标的前缀")
            return previous
        if col > goal:
            return prefix + (hi,)
        if len(prefix) == 1 or wy.standard(prefix + (hi + 1,)):
            previous = prefix + (hi + 1,)
        prefix += (hi,)
    return prefix


def inverse(b, *, check=True):
    """若 b 在像中返回唯一的原像，否则返回 None。"""
    y = ceiling(b, check=check)
    return y if embed(y, check=False) == b else None
