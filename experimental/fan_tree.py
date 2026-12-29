"""二行末树的任意深度分解。相对等级用 Ω 的正规形，见 fan_tree.md。"""

from __future__ import annotations

from functools import lru_cache

from full import blocks, cross
from full import embedding as emb
from full import normal_y as ny
from full import ordinal_y as oy
from low.native_bt import bt_step

from . import fan_epsilon as ep
from .fan_veblen import _tail, order


def _block(b, p):
    i = p + 1
    a = []
    k = ()
    while i < len(b) and b[i] and b[i][0][0] >= p:
        if b[i] == ((p, ()),):
            break
        if b[i] != ((p, ()), (0, ())):
            return None
        t = _block(b, i)
        if t is None:
            return None
        h, u, c, i = t
        term = (h, u)
        while a and a[-1] < term:
            a.pop()
        a.append(term)
        k = max(k, u, c)
    pair = _tail(b, i, p)
    if pair is None:
        return None
    return tuple(a), pair[0], k, pair[1]


def frame(b):
    p = max(i for i in range(1, len(b)) if b[i][0][0] == 0)
    if b[p] != ep.STRONG[0]:
        return None
    res = _block(b, p)
    if res is None or res[3] != len(b):
        return None
    return b[:p], *res[:3]


@lru_cache(maxsize=8192)
def support(g):
    return max((max(support(h), u) for h, u in g), default=())


def _floor(b, g):
    while b:
        p = blocks.split_bt(b, check=False)[0]
        if p <= support(g):
            return None
        if not ep.is_epsilon(p):
            b = ep.log_bt(p, check=False)
            continue
        result = degree_bt(p)
        if result is None:
            return p
        h, u = result
        if h == g:
            return u
        if h > g:
            return p
        b = max(u, support(h))
    return None


@lru_cache(maxsize=16384)
def degree_bt(b):
    if not ep.is_epsilon(b):
        raise ValueError("需要一枚 ε 数")
    parsed = frame(b)
    if parsed is None:
        return None
    a, g, v, k = parsed
    d = _floor(max(a, k), g)
    if d is None:
        return g, ep.exp_bt(v, check=False) if v else ()
    return g, blocks.add_bt(d, ep.exp_bt(v, check=False), check=False)


def compare_bt(b, g, u):
    """符号 ρ(b) - f_g(ρ(u))。"""
    if not b:
        return -1
    p = blocks.split_bt(b, check=False)[0]
    if p <= support(g):
        return -1
    if not ep.is_epsilon(p):
        c = compare_bt(ep.log_bt(p, check=False), g, u)
    else:
        res = degree_bt(p)
        if res is None or res[0] > g:
            c = order(p, u)
        elif res[0] == g:
            c = order(res[1], u)
        else:
            # 支撑可能正好等于高等级目标，此时整个低等级项严格更大。
            # 下标及支撑都严格小于 p。
            c = compare_bt(max(res[1], support(res[0])), g, u) or 1
    return c if c else int(p != b)


@lru_cache(maxsize=4096)
def value_bt(g, u):
    t = emb.LIMIT
    while True:
        j = cross._first(lambda i, t=t: compare_bt(bt_step(t, i), g, u) >= 0)
        t = bt_step(t, j)
        if compare_bt(t, g, u) == 0:
            return t


def map_degree(g, read):
    return tuple((map_degree(h, read), read(v)) for h, v in g)


def _digits(g, m):
    result = [m]
    for h, u in g:
        result.extend(_digits(h, m + 2))
        result.extend(x + m + 2 for x in oy.thin(u))
    return tuple(result)


@lru_cache(maxsize=4096)
def value_y(g, u):
    if not g:
        return oy.epsilon(u)
    # ε_{k+1} 严低于 f_g(0)，又严格高于全部支撑。
    k = support(g)
    a = (1, 2, 4) + tuple(x + 3 for x in oy.thin(k + (1,)))
    block = _digits(g, 4)
    raw = list(a + block)
    for i in oy.thin(u):
        if i == 1:
            raw.extend(block)
        else:
            raw.append(i + 3)
    return ny.normalize(tuple(raw))
