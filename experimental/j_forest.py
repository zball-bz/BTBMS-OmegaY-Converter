"""每个非根列只有一笔 ΔI 的子语言。猜测同秩的两种写法，见 j_forest.md。"""

from itertools import groupby

from full import weak_y as wy

from .reverse_open import _need


def _block(d):
    j = d - 2
    n = (j + 5) << j
    a = 6 + ((3 * j + 7) << j)
    return n, a, a + n - 1


def _charge(x, p):
    return ((p, (((x, ()), (x, ())), ((x, ()),))),)


def _levels(b):
    _need(b and b[0] == (), "须以空列为根")
    spine = [0]
    levels = []
    for x, c in enumerate(b[1:], 1):
        _need(len(c) == 1, "每个非根列应只含一笔")
        p = c[0][0]
        _need(c == _charge(x, p), "每笔应为 ΔI")
        while spine and spine[-1] != p:
            spine.pop()
        _need(spine, "付款父不在当前的首父链")
        levels.append(len(spine))
        spine.append(x)
    return levels


def _tree(levels):
    stack = [0]
    b = [()]
    for x, d in enumerate(levels, 1):
        _need(1 <= d <= len(stack), "层数越过下一层")
        del stack[d:]
        b.append(_charge(x, stack[-1]))
        stack.append(x)
    return tuple(b)


def _code(levels):
    if not levels or max(levels) == 1:
        return (1,) + (4,) * len(levels)
    groups = [(v, len(list(g))) for v, g in groupby(levels)]
    y = [1, 4, 5, 2]
    for i, (d, k) in enumerate(groups):
        up = i + 1 < len(groups) and groups[i + 1][0] > d
        _need(not up or k == 1, "同父连续同费列以后不能再升层")
        if d == 1:
            y.extend((6,) * k)
            if up:
                y.append(9)
            continue
        n, a, z = _block(d)
        if up:
            y.append(z)
        else:
            q, r = divmod(k, n)
            y.extend((z,) * q)
            if r:
                y.append(a + r - 1)
    return tuple(y) + (6,)


def forward(y):
    """在纯 ΔI 树码上还原绝对父号。拒绝码外输入。"""
    y = tuple(y)
    _need(wy.standard(y) and y, "要求非空标准词")
    if all(a == 4 for a in y[1:]):
        return _tree([1] * (len(y) - 1))
    _need(y[:6] == (1, 4, 5, 2, 6, 9) and y[-1] == 6, "缺入口或末 6")
    levels = []
    i = 4
    while i < len(y) - 1:
        a = y[i]
        if a == 6:
            levels.append(1)
            i += 1 + int(y[i + 1] == 9)
            continue
        d = 2
        while _block(d)[2] < a:
            d += 1
        n, start, z = _block(d)
        _need(start <= a, "数值不在任何层的区间")
        k = 1 if a == z and y[i + 1] > a else a - start + 1
        _need(1 <= k <= n, "同父段长不合")
        levels.extend([d] * k)
        i += 1
    _need(_code(levels) == y, "同父段不是约定的最短写法")
    return _tree(levels)


def reverse(b):
    """输入真正的纯 ΔI 标准树，直接得到其候选 ω-Y 词。"""
    y = _code(_levels(b))
    _need(wy.standard(y), "输出未通过原生 Y 标准性")
    return y


def last_bare(b):
    """纯 ΔI 树以后再付最后一裸。相应的原生分支等式见 j_forest.md。"""
    _need(len(b) >= 2 and len(b[-1]) == 1 and not b[-1][0][1], "要求末列只有一裸")
    p = b[-1][0][0]
    a = b[:-1]
    levels = _levels(a)
    y = _code(levels)
    _need(0 <= p < len(a), "末父越界")
    if p == 0:
        z = y + (2,)
    elif max(levels) == 1:
        z = y + (5,)
    else:
        d = levels[p - 1]
        v = 6 if d == 1 else _block(d)[2]
        if d == 1 or p < len(levels):
            z = y[:-1] + (v + 1,)
        else:
            z = y[:-2] + (v, v + 1)
    _need(wy.standard(z), "末裸原像未通过标准性")
    return z
