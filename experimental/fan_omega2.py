"""任意连续中间父的分解候选。Ω、Ω₂ 两层正规记号，见 fan_omega2.md。"""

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


@lru_cache(maxsize=65536)
def compare(a, b):
    if a == b:
        return 0
    if a[0] and b[0]:
        d = compare2(a[1], b[1])
        if d < 0:
            return compare(maximum(support2(a[1]), a[2]), b) or 1
        if d > 0:
            return compare(a, maximum(support2(b[1]), b[2])) or -1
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


def term2(a, b):
    return compare2(a[0], b[0]) or compare(a[1], b[1]) or order(a[2], b[2])


@lru_cache(maxsize=65536)
def compare2(a, b):
    if a == b:
        return 0
    for x, y in zip(a, b, strict=False):
        c = term2(x, y)
        if c:
            return c
    return order(len(a), len(b))


def maximum(a, b):
    return b if compare(a, b) < 0 else a


@lru_cache(maxsize=32768)
def support2(g):
    r = ZERO
    for h, a, _u in g:
        r = maximum(r, maximum(a, support2(h)))
    return r


@lru_cache(maxsize=32768)
def low_support(g):
    return max((max(low_support(h), support(a), v) for h, a, v in g), default=())


@lru_cache(maxsize=32768)
def support(x):
    if x[0]:
        return max(low_support(x[1]), support(x[2]))
    return max((max(support(g), u) for g, u in x[1]), default=())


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
        if compare(a, support2(h)) <= 0:
            return None
        if not a[0]:
            a = a[1][0][0]
            continue
        c = compare2(a[1], h)
        if c == 0:
            return a[2]
        if c > 0:
            return a
        a = maximum(a[2], support2(a[1]))
    return None


def jump(a, h, w, bound=ZERO):
    z = floor_index(maximum(a, bound), h)
    x = (ZERO if w == ONE else w) if z is None else add(z, w)
    if x[0] and compare2(x[1], h) > 0 and compare(x, support2(h)) > 0:
        return x
    return (1, h, x)


def _block(b, p, low):
    i = p + 1
    a = ZERO
    level = []
    shield = ZERO
    k = ()
    while i < len(b) and b[i] and b[i][0][0] >= p:
        if b[i] == ((p, ()),):
            break
        if b[i] == ((p, ()), (0, ())):
            child = "low"
        elif low and b[i] == ((p, ()), (p, ())):
            child = "high"
        elif not low and b[i] == ((p, ()), b[p][1]):
            child = "medium"
        else:
            return None
        res = _block(b, i, child == "low")
        if res is None:
            return None
        h, j, r, u, c, i = res
        if child == "low":
            a = add(a, power(h, u))
        elif child == "high":
            a = jump(a, j, power(h, u), r)
        else:
            term = (j, h, u)
            while level and term2(level[-1], term) < 0:
                level.pop()
            level.append(term)
            shield = maximum(shield, maximum(r, h))
        k = max(k, u, c)
    pair = _tail(b, i, p)
    if pair is None:
        return None
    return a, tuple(level), shield, pair[0], k, pair[1]


def frame(b):
    p = max(i for i in range(1, len(b)) if b[i][0][0] == 0)
    if b[p] != ep.STRONG[0]:
        return None
    res = _block(b, p, True)
    if res is None or res[5] != len(b):
        return None
    return b[:p], res[0], res[3], res[4]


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


def _map2(g, read):
    return tuple((_map2(h, read), map_degree(a, read), read(v)) for h, a, v in g)


def map_degree(g, read):
    if g[0]:
        return (1, _map2(g[1], read), map_degree(g[2], read))
    return (0, tuple((map_degree(h, read), read(v)) for h, v in g[1]))


def _low_children(g, m):
    out = []
    for h, u in components(g):
        out.extend(_digits(h, m + 2))
        out.extend(j + m + 2 for j in oy.thin(u))
    return tuple(out)


def _medium(g, m):
    out = []
    for h, a, u in g:
        out.append(m + 3)
        out.extend(_medium(h, m + 3))
        out.extend(_low_children(a, m + 3))
        out.extend(j + m + 3 for j in oy.thin(u))
    return tuple(out)


def _digits(g, m):
    out = [m]
    if not g[0]:
        out.extend(_low_children(g, m))
    else:
        k = support2(g[1])
        if k != ZERO:
            out.extend(_digits((1, (), add(k, ONE)), m)[1:])
        for h, u in components(add(ONE, g[2])):
            x = m + 3
            out.append(x)
            out.extend(_medium(g[1], x))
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
    from low import static_norm as st
    from low.native_bt import parse_bt, show_bt

    bad = parse_bt("(0)(1,1)(2,2)(3,2)(4,1)(5,5)(6,5)(7,5)")
    cap = parse_bt("(0)(1,1)(2,2)(3,2)(4,2)")
    assert not emb.bt_standard(bad) and emb.bt_standard(cap)
    assert st.normalize(bad) == cap
    k = degree_bt(cap)[0]
    g = (1, (((), k, ()),), ZERO)
    y = value_y(g, ())
    assert y != (1, 2, 4, 7, 10, 13)
    assert degree_bt(bridge.to_BT(y)) == (g, ())
    assert value_bt(g, ()) == bridge.to_BT(y)
    for y in (
        (1, 2, 4, 7, 10, 13),
        (1, 2, 4, 7, 10, 13, 16),
        (1, 2, 4, 7, 10, 13, 15),
        (1, 2, 4, 7, 10, 13, 10),
        (1, 2, 4, 7, 11),
    ):
        b = bridge.to_BT(y)
        r = degree_bt(b)
        if r is None:
            assert y == (1, 2, 4, 7, 11)
        else:
            g, u = r
            assert value_bt(g, u) == b
            assert value_y(map_degree(g, bridge.from_BT), bridge.from_BT(u)) == y
        print(y, show_bt(b))


if __name__ == "__main__":
    test()
