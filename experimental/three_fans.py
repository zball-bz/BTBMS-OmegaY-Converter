"""全部至多三位标准弱 ω-Y 词及它们的一步原生展开。见 three_fans.md。

计算只使用整数、原生取支和 three_digits 的显式表，不依赖实验性高标定价。
"""

from __future__ import annotations

from full import mass_y
from full import weak_y as wy
from low.native_bt import bt_step

from . import three_digits as td
from .graded_trees import Outside, _need


def _named(x, d, q):
    return td._l(x, d - 1) + (((x, ()), (q, ())),)


def _end(b, x, p, d, q):
    """最后一列改为 p 的一笔 J_d，前面按需保留一笔相同父的 K_d(q)。"""
    head = ((p, _named(x, d, q)),) if q is not None else ()
    return b[:-1] + (head + ((p, td._j(x, d)),),)


def _replace(b, new):
    return b[:-1] + (b[-1][:-1] + tuple(new),)


def _twodigit(n, m):
    if n == 2:
        return ((),) * (m + 1)
    d = n - 2
    return td._root(*((td._l, d - 1),) * (m - 1), (td._j, d - 1))


def branch(y, m):
    """从至多三位的母项直接写出第 m 个 Y 支的 BT 候选。"""
    y = tuple(y)
    b = td.predict(y)
    _need(type(m) is int and m >= 0, "支号为非负整数")
    if not y or not m or y[-1] == 1:
        return td.predict(y[:-1])
    if len(y) == 2:
        return _twodigit(y[1], m)

    n, u = y[1:]
    d = n - 2
    if u == 2 or u == n + 1:
        return bt_step(b, m)
    if u <= n:
        # 一次特殊步，再在最后的根上接一枚 J_d。
        reduced = _replace(b, ((0, td._l(2, u - 3)),) * m)
        return reduced + (((2, td._j(3, d)),),)
    if not d:
        return bt_step(b, m + 1)

    if len(b) == 3:
        p, h = b[2][-1]
        if not h:
            if p == 1:
                return bt_step(b, m)
            exact = bt_step(b, m)
            x = len(exact) - 1
            old = any(a == td._k(2, d) for _, a in b[2])
            return _end(exact, x, x - 1, d, x - 3 if old else None)
        # 前段 H_i 和 E_{ij} 的最后一笔为 J_j。
        j = len(h)
        _need(p == 1 and h == td._j(2, j), "侧列末笔不合")
        extra = int(j > 1 and b[2][-2][1] == td._k(2, j))
        return _replace(
            b, ((1, td._l(2, j - 1)),) * (m + extra) + ((0, td._k(2, d)), (0, ()))
        )

    top = b[1][0][1] == td._l(1, d)
    h = b[1][-1][1]
    if not h:
        exact = bt_step(b, m if top else m + 1)
        x = len(exact) - 1
        return _end(exact, x, x - 1, d, x - 1 if top else x - 2)
    j = len(h)
    _need(h == td._j(1, j), "根层续笔不合")
    if j == 1:
        return bt_step(b, m if top else m + 1)
    if top:
        return _replace(b, ((0, td._l(1, j - 1)),) * (m - 1) + ((0, td._j(1, j - 1)),))
    return _replace(b, ((0, td._l(1, j - 1)),) * m + ((0, ()),))


def locate(y):
    """返回 (母词, 支号)。支号 None 表示它本身已在三位词表内。"""
    y = tuple(y)
    if len(y) <= 3:
        td.predict(y)
        return y, None
    _need(y[0] == 1 and type(y[1]) is int and type(y[2]) is int, "首三位不合")
    n, u = y[1:3]
    _need(1 <= u <= td.maximum(n), "超过第三位上界")
    if u == td.maximum(n):
        source = 1, n + 1
        index = len(y) - 1
    else:
        source = 1, n, u + 1
        _, _, a = wy.cut(source)
        index, rem = divmod(len(y) - 2, 2 - a)
        _need(rem == 0, "长度不是整份复制")
    _need(mass_y.step(source, index) == y, "不是任何三位或二位母项的整支")
    return source, index


def predict(y):
    source, index = locate(y)
    return td.predict(source) if index is None else branch(source, index)


def invert(b):
    """识别所选 BT 子序。先定位三位间隙，后在间隙内查支号。"""
    b = tuple(b)
    _need(not b or not b[0], "需要空首根")
    if len(b) < 2 or not b[1]:
        _need(not any(b), "不合单根段的分界")
        return (1,) * len(b)
    n = len(b[1][0][1]) + 2
    head = td.predict((1, n))
    if b == head:
        return (1, n)
    _need(head < b < td.predict((1, n + 1)), "首位高度超出三位段")
    lo = 1
    hi = td.maximum(n)
    while lo <= hi:
        u = (lo + hi) // 2
        t = td.predict((1, n, u))
        if t == b:
            return 1, n, u
        if t < b:
            lo = u + 1
        else:
            hi = u - 1
    if lo > td.maximum(n):
        source = 1, n + 1
        start = 3
    else:
        source = 1, n, lo
        _need(lo > 1, "后继间没有中间项")
        _, _, a = wy.cut(source)
        start = 1 if a == 0 else 2
    # 每增加一份至少多一枚外层槽或一枚根。
    l = start
    r = sum(max(len(c), 1) for c in b) + 2
    while l <= r:
        j = (l + r) // 2
        t = branch(source, j)
        if t == b:
            return mass_y.step(source, j)
        if t < b:
            l = j + 1
        else:
            r = j - 1
    raise Outside("未命中三位词及其一步后裔")
