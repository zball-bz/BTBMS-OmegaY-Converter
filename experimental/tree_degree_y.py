"""把弱 Y 的 ε 数拆成带可数支撑的有限 Ω 幂树。见 tree_degree_y.md。"""

from __future__ import annotations

from functools import lru_cache

from full import blocks
from full import ordinal_y as oy
from full import weak_y as wy
from full.normal_y import normalize
from full.veblen_decode import _strong

from .fan_tree import support, value_y


@lru_cache(maxsize=16384)
def is_epsilon(y):
    return bool(y) and 1 not in y[1:] and oy.log_omega(oy.thin(y)) == y


def _parse(u, i):
    m = u[i]
    i += 1
    parts = []
    largest = ()
    while i < len(u) and u[i] >= m + 2:
        if u[i] > m + 2:
            return None
        sub = _parse(u, i)
        if sub is None:
            return None
        deg, t, k, i = sub
        parts.append((deg, t))
        largest = _max_tail(largest, k, t)
    j = i
    while i < len(u) and u[i] > m:
        i += 1
    v = (1,) + tuple(d + 1 - m for d in u[j:i])
    if len(v) > 1 and v[1] != 2:
        raise ArithmeticError("切出的薄尾需要以 2 起首")
    terms = []
    for g, t in parts:
        r = oy.log_omega(t)
        while terms and terms[-1] < (g, r):
            terms.pop()
        terms.append((g, r))
    return tuple(terms), v, largest, i


def _max_tail(*terms):
    return max(terms, key=lambda v: normalize(v))


def frame_y(y):
    """返回（标准前缀、正规等级、末尾的幂、实际最大支撑）。对角余项为 None。"""
    term = oy.thin(y)
    while True:
        u = _strong(term)
        if 4 not in u:
            return None
        i = len(u) - 1 - u[::-1].index(4)
        data = _parse(u, i)
        if data is None:
            return None
        g, t, k, r = data
        if r != len(u):
            raise ArithmeticError("末根树未读尽")
        large = _max_tail(t, k)
        v = normalize(large)
        if v > y:
            raise ArithmeticError("系数越过整树")
        if v == y:
            if len(large) >= len(u):
                raise ArithmeticError("重读尾段未缩短")
            term = large
            continue
        A = normalize(u[:i])
        k = oy.log_omega(k) if k else ()
        if not (k < y and A < y):
            raise ArithmeticError("支撑没有下降")
        return A, g, normalize(t), k


def _floor(y, g):
    threshold = support(g)
    while y:
        p = blocks.split_y(y, check=False)[0]
        if p <= threshold:
            return None
        z = oy.log_omega(oy.thin(p))
        if z != p:
            y = z
            continue
        choice = _degree(p)
        if choice is None or choice[0] > g:
            return p
        h, k = choice
        if h == g:
            return k
        y = max(k, support(h))
    return None


@lru_cache(maxsize=16384)
def _degree(y):
    parsed = frame_y(y)
    if parsed is None:
        return None
    a, g, v, k = parsed
    d = _floor(max(a, k), g)
    if d is None:
        return g, () if v == (1,) else v
    return g, blocks.add_y(d, v, check=False)


def degree_y(y, *, check=True):
    """标准 ε 数的有限树等级和下标。余项 D 返回 None。"""
    y = tuple(y)
    if check and not wy.standard(y):
        raise ValueError("需要标准 Y 词")
    if not is_epsilon(y):
        raise ValueError("需输入 ε 数")
    item = _degree(y)
    if item is not None:
        g, b = item
        if b >= y or support(g) >= y:
            raise ArithmeticError("树下标或支撑过大")
        if check and value_y(g, b) != y:
            raise ArithmeticError("等级重建未通过")
    return item
