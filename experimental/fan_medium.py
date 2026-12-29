"""二行树加一次中间父的分解。以 Ω 为底的 Veblen 项，见 fan_medium.md。"""

from __future__ import annotations

from functools import lru_cache

from full import blocks, cross
from full import embedding as emb
from full import normal_y as ny
from full import ordinal_y as oy
from low.native_bt import bt_step

from . import fan_epsilon as ep
from .fan_veblen import _tail, order

ZERO = (0, ())
ONE = (0, ((ZERO, ()),))


def components(x):
    return ((x, ()),) if x[0] else x[1]


def compare(a, b):
    if a == b:
        return 0
    if a[0] and b[0]:
        d = compare(a[1], b[1])
        if d < 0:
            return compare(a[2], b)
        if d > 0:
            return compare(a, b[2])
        return compare(a[2], b[2])
    if a[0]:
        if b == ZERO:
            return 1
        return compare(a, b[1][0][0]) or -1
    if b[0]:
        return -compare(b, a)
    for (g, u), (h, v) in zip(a[1], b[1], strict=False):
        c = compare(g, h) or order(u, v)
        if c:
            return c
    return order(len(a[1]), len(b[1]))


def normal(seq):
    return (
        seq[0][0]
        if len(seq) == 1 and seq[0][0][0] and not seq[0][1]
        else (0, tuple(seq))
    )


def add(a, b):
    t = list(components(a))
    for g, u in components(b):
        while t and (compare(t[-1][0], g) or order(t[-1][1], u)) < 0:
            t.pop()
        t.append((g, u))
    return normal(t)


def power(g, u):
    return normal(((g, u),))


def floor_index(a, h):
    while a != ZERO:
        if not a[0]:
            a = a[1][0][0]
            continue
        c = compare(a[1], h)
        if c == 0:
            return a[2]
        if c > 0:
            return a
        a = a[2]
    return None


def jump(a, h, w):
    z = floor_index(a, h)
    x = (ZERO if w == ONE else w) if z is None else add(z, w)
    if x[0] and compare(x[1], h) > 0:
        return x
    return (1, h, x)


@lru_cache(maxsize=32768)
def support(x):
    if x[0]:
        return max(support(x[1]), support(x[2]))
    return max((max(support(g), u) for g, u in x[1]), default=())


def _block(b, p, mode):
    i = p + 1
    a = ZERO
    level = ZERO
    k = ()
    while i < len(b) and b[i] and b[i][0][0] >= p:
        if b[i] == ((p, ()),):
            break
        if b[i] == ((p, ()), (0, ())):
            child = "low"
        elif mode == "low" and b[i] == ((p, ()), (p, ())):
            child = "high"
        elif mode == "high" and b[i] == ((p, ()), b[p][1]):
            child = "medium"
        else:
            return None
        res = _block(b, i, child)
        if res is None:
            return None
        h, j, u, c, i = res
        w = power(h, u)
        if child == "low":
            a = add(a, w)
        elif child == "high":
            a = jump(a, add(ONE, j), w)
        else:
            level = add(level, w)
        k = max(k, u, c)
    pair = _tail(b, i, p)
    if pair is None:
        return None
    return a, level, pair[0], k, pair[1]


def frame(b):
    p = max(i for i in range(1, len(b)) if b[i][0][0] == 0)
    if b[p] != ep.STRONG[0]:
        return None
    res = _block(b, p, "low")
    if res is None or res[4] != len(b):
        return None
    return b[:p], res[0], res[2], res[3]


def floor(b, g):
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
        d = compare(h, g)
        if not d:
            return u
        if d > 0:
            return p
        b = max(u, support(h))
    return None


@lru_cache(maxsize=32768)
def degree_bt(b):
    if not ep.is_epsilon(b):
        raise ValueError("需要一枚 ε 数")
    parsed = frame(b)
    if parsed is None:
        return None
    a, g, v, k = parsed
    d = floor(max(a, k), g)
    if d is None:
        return g, ep.exp_bt(v, check=False) if v else ()
    return g, blocks.add_bt(d, ep.exp_bt(v, check=False), check=False)


def compare_bt(b, g, u):
    if not b:
        return -1
    p = blocks.split_bt(b, check=False)[0]
    if p <= support(g):
        return -1
    if not ep.is_epsilon(p):
        c = compare_bt(ep.log_bt(p, check=False), g, u)
    else:
        res = degree_bt(p)
        if res is None or compare(res[0], g) > 0:
            c = order(p, u)
        elif res[0] == g:
            c = order(res[1], u)
        else:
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
    if g[0]:
        return (1, map_degree(g[1], read), map_degree(g[2], read))
    return (0, tuple((map_degree(h, read), read(v)) for h, v in g[1]))


def _cut_one(g):
    items = components(g)
    if all(h == ZERO and not u for h, u in items):
        return normal(items[1:])
    return g


def _low_children(g, m):
    out = []
    for h, u in components(g):
        out.extend(_digits(h, m + 2))
        out.extend(j + m + 2 for j in oy.thin(u))
    return tuple(out)


def _digits(g, m):
    out = [m]
    if not g[0]:
        out.extend(_low_children(g, m))
    else:
        for h, u in components(add(ONE, g[2])):
            x = m + 3
            out.append(x)
            for e, z in components(_cut_one(g[1])):
                out.append(x + 3)
                out.extend(_low_children(e, x + 3))
                out.extend(k + x + 3 for k in oy.thin(z))
            out.extend(_low_children(h, x))
            out.extend(k + x for k in oy.thin(u))
    return tuple(out)


@lru_cache(maxsize=4096)
def value_y(g, u):
    if g == ZERO:
        return oy.epsilon(u)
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


def test():
    from low import bridge

    for y in (
        (1, 2, 4, 7),
        (1, 2, 4, 7, 7),
        (1, 2, 4, 7, 6),
        (1, 2, 4, 7, 9),
        (1, 2, 4, 7, 9, 12),
        (1, 2, 4, 7, 10),
        (1, 2, 4, 7, 10, 10),
        (1, 2, 4, 7, 10, 12),
        (1, 2, 4, 7, 10, 13),
    ):
        b = bridge.to_BT(y)
        res = degree_bt(b)
        if res is None:
            assert y == (1, 2, 4, 7, 10, 13)
            print(y, "outer")
        else:
            g, t = res
            assert value_y(map_degree(g, bridge.from_BT), bridge.from_BT(t)) == y
            assert value_bt(g, t) == b
            print(y, g)


if __name__ == "__main__":
    test()
