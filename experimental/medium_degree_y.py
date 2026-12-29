"""二行树允许一次中间父后的弱 Y 分解。见 high_degree_y.md。"""

from __future__ import annotations

from functools import lru_cache

from full import blocks
from full import ordinal_y as oy
from full import weak_y as wy
from full.normal_y import normalize
from full.veblen_decode import _strong

from . import fan_medium as f
from .tree_degree_y import _max_tail, is_epsilon


def _parse(u, i, mode=0):
    m = u[i]
    i += 1
    g = h = f.ZERO
    largest = ()
    while i < len(u) and u[i] >= m + 2:
        child = 0 if u[i] == m + 2 else mode + 1
        if u[i] > m + 3 or child > 2:
            return None
        sub = _parse(u, i, child)
        if sub is None:
            return None
        degree, level, t, k, i = sub
        largest = _max_tail(largest, k, t)
        w = f.power(degree, oy.log_omega(t))
        if child == 0:
            g = f.add(g, w)
        elif child == 1:
            g = f.jump(g, f.add(f.ONE, level), w)
        else:
            h = f.add(h, w)
    j = i
    while i < len(u) and u[i] > m:
        i += 1
    return g, h, (1,) + tuple(d + 1 - m for d in u[j:i]), largest, i


def frame_y(y):
    term = oy.thin(y)
    while True:
        u = _strong(term)
        if 4 not in u:
            return None
        i = len(u) - 1 - u[::-1].index(4)
        data = _parse(u, i)
        if data is None:
            return None
        g, _, t, k, end = data
        if end != len(u):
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
        a = normalize(u[:i])
        k = oy.log_omega(k) if k else ()
        if not (k < y and a < y):
            raise ArithmeticError("支撑没有下降")
        return a, g, normalize(t), k


def _floor(y, g):
    threshold = f.support(g)
    while y:
        p = blocks.split_y(y, check=False)[0]
        if p <= threshold:
            return None
        z = oy.log_omega(oy.thin(p))
        if z != p:
            y = z
            continue
        item = _degree(p)
        if item is None:
            return p
        h, k = item
        r = f.compare(h, g)
        if r > 0:
            return p
        if not r:
            return k
        y = max(k, f.support(h))
    return None


@lru_cache(maxsize=16384)
def _degree(y):
    z = frame_y(y)
    if z is None:
        return None
    a, g, v, k = z
    d = _floor(max(a, k), g)
    if d is None:
        return g, () if v == (1,) else v
    return g, blocks.add_y(d, v, check=False)


def degree_y(y, *, check=True):
    """标准 ε 数的交错树等级与下标，超出等级的共同不动点记 None。"""
    y = tuple(y)
    if check and not wy.standard(y):
        raise ValueError("需要标准 Y 词")
    if not is_epsilon(y):
        raise ValueError("需输入 ε 数")
    item = _degree(y)
    if item is not None:
        g, b = item
        if b >= y or f.support(g) >= y:
            raise ArithmeticError("树下标或支撑过大")
        if check and f.value_y(g, b) != y:
            raise ArithmeticError("等级重建未通过")
    return item
