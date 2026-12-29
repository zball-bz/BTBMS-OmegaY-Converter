"""只含裸、L_k 和 J_k 的 BT 任意多槽表。见 palette.md。"""

from __future__ import annotations

from low import static_norm as st
from low.native_bt import _prefix, _word, bt_step
from .fan import Inconsistent


def letter(x, index):
    """给定宿主和字母号。偶数 2k 是 L_k，奇数 2k+1 为 J_(k+1)。"""
    if type(index) is not int or index < 0:
        raise ValueError("高度序号应为非负整数")
    bare = (x, ())
    return ((bare, bare),) * (index // 2) + (((bare,),) if index % 2 else ())


def rank_letter(x, h):
    n = 2 * len(h) - int(bool(h) and len(h[-1]) == 1)
    if letter(x, n) != h:
        raise ValueError("不是所选的单宿主或双宿主高度")
    return n


def encode(b):
    return tuple(tuple((p, rank_letter(x, h)) for p, h in c) for x, c in enumerate(b))


def decode(g):
    return tuple(tuple((p, letter(x, d)) for p, d in c) for x, c in enumerate(g))


def columns(g):
    return tuple(tuple((p, (k,) if k else ()) for p, k in c) for c in g)


def standard(g):
    """只使用静态表，判定整个 BT 原生标准性。"""
    if any(
        type(p) is not int or not 0 <= p < x or type(v) is not int or v < 0
        for x, c in enumerate(g)
        for p, v in c
    ):
        return False
    b = columns(g)
    a = st.rows(b)
    return st.parents(a) == b and st.standard(a)


def step(g, n):
    """表内基本列。偶数正末高时一般不同于 BT 的单步。"""
    if type(n) is not int or n < 0:
        raise ValueError("支号应为非负整数")
    if not g or not g[-1]:
        return g[:-1]
    c = g[-1]
    p, d = c[-1]
    if d:
        return g[:-1] + (c[:-1] + ((p, d - 1),) * (n + int(len(c) == 1)),)
    if not n:
        return g[:-1]
    width = len(g) - 1 - p
    source = g[p]
    i = j = 0
    while i < len(source) and j < len(c) - 1:
        a = source[i][1]
        z = c[j][1]
        i += int(a <= z)
        j += int(a >= z)

    def move(row, k):
        return tuple((v + k * width if v >= p else v, e) for v, e in row)

    out = list(g[:-1])
    for k in range(n):
        out.append(move(c[:-1], k) + source[i:])
        out.extend(move(row, k + 1) for row in g[p + 1 : -1])
    return tuple(out)


def _size(b):
    return sum(1 for _ in _word(b))


def _verify(ok, msg):
    if not ok:
        raise Inconsistent(msg)


def realization(g, n):
    """从真标准表出发，逐步构造静态支的 BT 下降证书。

    返回 (截至原子数或 None, 原生支号) 的元组。截短可用安全前缀引理展开。
    """
    target = decode(step(g, n))
    b = decode(g)
    if not g:
        return ()
    if not g[-1] or not g[-1][-1][1] or g[-1][-1][1] % 2:
        _verify(bt_step(b, n) == target, "原生单步与表内步不同")
        return ((None, n),)
    x = len(b) - 1
    # m 在最后一个双宿主列以前。现在按一裸查询找第一个响应。
    m = _size(b) - 2
    events = []

    def advance(cut, k):
        nonlocal b
        if cut is not None:
            _verify(cut <= _size(b), "截词越界")
            b = _prefix(b, cut)
        events.append((cut, k))
        b = bt_step(b, k)

    advance(None, 1)
    old = x
    while True:
        v = _prefix(b, m + 2)
        col = v[-1][-1][1][-1]
        _verify(len(col) == 2 and col[0] == (x, ()), "接缝不是双槽")
        q = col[1][0]
        _verify(0 <= q < old, "恢复的外名未下降")
        advance(m + 2, 1)
        v = _prefix(b, m + 2)
        slots = v[-1][-1][1]
        if slots[-2:] == (((x, ()),), ((x + g[-1][-1][1] // 2, ()),)):
            break
        old = q
    advance(m + 2, 1)
    advance(m + 2, n)
    _verify(b == target, "末次重复未恢复所求参数")
    return tuple(events)


def replay(b, events):
    for cut, k in events:
        if cut is not None:
            b = _prefix(b, cut)
        b = bt_step(b, k)
    return b
