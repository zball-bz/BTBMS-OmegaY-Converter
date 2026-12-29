"""有限 Ω 幂树以后的首个共同不动点类 D。见 diagonal_index.md。"""

from __future__ import annotations

from functools import lru_cache

from full import blocks
from full import ordinal_y as oy
from full.cross import _first
from full.embedding import LIMIT, bt_standard
from full.normal_y import normalize
from full.veblen_decode import _strong
from low.native_bt import bt_step

from . import fan_epsilon as ep
from . import fan_tree as ft
from . import tree_degree_y as ty
from .fan_veblen import _tail


def _degree(bt, s):
    if bt:
        return ft.degree_bt(s)
    return ty._degree(s)


def _log(bt, s):
    if bt:
        return ep.log_bt(s, check=False)
    return ep.log_y(s)


def _head(bt, s):
    return (blocks.split_bt if bt else blocks.split_y)(s, check=False)[0]


def _arguments(g):
    for h, t in g:
        yield t
        yield from _arguments(h)


@lru_cache(maxsize=32768)
def floor_term(bt, s):
    """不超过 s 的最后一个 D 点，空表示不存在。"""
    if not s:
        return ()
    p = _head(bt, s)
    t = _log(bt, p)
    if t != p:
        return floor_term(bt, t)
    z = _degree(bt, p)
    if z is None:
        return p
    g, v = z
    return floor_term(bt, max(v, ft.support(g)))


def _core_y(y):
    u = oy.thin(y)
    while True:
        u = _strong(u)
        if 4 not in u:
            return u, None
        i = len(u) - 1 - u[::-1].index(4)
        data = ty._parse(u, i)
        if data is None:
            return u, i
        _, t, k, _ = data
        z = ty._max_tail(k, t)
        if normalize(z) != y:
            raise ValueError("不属于 D")
        u = z


def _marker_y(y):
    s, i = _core_y(y)
    if i is None:
        return None
    j = s.index(5, i) if 5 in s[i:] else len(s)
    if j < i + 2 or s[j - 1] != s[j - 2] + 3 or ty._parse(s[: j - 1], i) is None:
        return None
    return normalize(s[: j - 1]), normalize((1,) + tuple(x - 3 for x in s[j:]))


def _marker_bt(b):
    p = max(i for i in range(1, len(b)) if b[i][0][0] == 0)
    if b[p] != ep.STRONG[0]:
        return None
    j = next((i for i in range(p + 1, len(b)) if b[i] == ((p, ()),)), len(b))
    if j <= p + 1:
        return None
    h = b[j - 1][0][0]
    if b[j - 1] != ((h, ()), (h, ())) or ft.frame(b[: j - 1]) is None:
        return None
    tail = _tail(b, j, p)
    if tail is None or tail[1] != len(b):
        return None
    return b[: j - 1], ep.exp_bt(tail[0], check=False)


@lru_cache(maxsize=16384)
def index(bt, x):
    """x 必须为一枚 D 点。返回其 D 下标。"""
    if not x or floor_term(bt, x) != x:
        raise ValueError("需要 D 点")
    marker = _marker_bt(x) if bt else _marker_y(x)
    if marker is None:
        return x
    z, u = marker
    if z >= x or u > x:
        raise ArithmeticError("D 标记的参数越界")
    p = floor_term(bt, z)
    if not p:
        return () if u == (ep.ROOT if bt else (1,)) else u
    return (blocks.add_bt if bt else blocks.add_y)(index(bt, p), u, check=False)


@lru_cache(maxsize=4096)
def value_y(t):
    """D 的从 0 开始的连续枚举。"""
    block = (4, 7)
    return normalize(
        (1, 2)
        + block
        + tuple(j for v in oy.thin(t) for j in (block if v == 1 else (v + 3,)))
    )


def compare_bt(b, t):
    """实际 BT 项 b 与 D_t 的比较。"""
    p = floor_term(True, b)
    if not p:
        return -1
    v = index(True, p)
    return (v > t) - (v < t) if v != t else int(b != p)


@lru_cache(maxsize=4096)
def value_bt(t):
    top = LIMIT
    while True:
        n = _first(lambda i: compare_bt(bt_step(top, i), t) >= 0)
        top = bt_step(top, n)
        if compare_bt(top, t) == 0:
            return top


def next_y(t):
    p = floor_term(False, t)
    u = _core_y(p)[0] if p else (1, 2)
    return normalize(u + (4, 7))


def next_bt(t):
    p = floor_term(True, t)
    a = p or ep.ROOT
    i = len(a)
    u = a + ep.STRONG + (((i, ()), (i, ())),)
    if bt_standard(u):
        return u
    return value_bt(index(True, p) + ep.ROOT if p else ())
