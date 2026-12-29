"""任意有限层二行树的运算与分解候选。见 fan_binary.md。"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache

from full import blocks, cross
from full import embedding as emb
from full import normal_y as ny
from full import ordinal_y as oy
from low.native_bt import bt_step

from . import fan_epsilon as ep
from .fan_veblen import _tail, order

ZERO = (0, ())


def one(i):
    return (0, ((ZERO,) * i + ((),),))


def terms(i, x):
    return ((x,) + (ZERO,) * (i - 1) + ((),),) if x[0] else x[1]


def normal(seq):
    if (
        len(seq) == 1
        and seq[0][0][0]
        and not seq[0][-1]
        and all(x == ZERO for x in seq[0][1:-1])
    ):
        return seq[0][0]
    return 0, tuple(seq)


def compare_term(i, a, b):
    for r, (p, q) in enumerate(zip(a, b, strict=True)):
        c = compare(i - r, p, q)
        if c:
            return c
    return 0


@lru_cache(maxsize=65536)
def compare(i, a, b):
    if a == b:
        return 0
    if not i:
        return order(a, b)
    if a[0] and b[0]:
        d = compare(i + 1, a[1], b[1])
        if d < 0:
            return compare(i, maximum(i, support(i + 1, i, a[1]), a[2]), b) or 1
        if d > 0:
            return compare(i, a, maximum(i, support(i + 1, i, b[1]), b[2])) or -1
        return compare(i, a[2], b[2])
    if a[0]:
        if b == ZERO:
            return 1
        return compare(i, a, b[1][0][0]) or -1
    if b[0]:
        return -compare(i, b, a)
    for u, v in zip(a[1], b[1], strict=False):
        d = compare_term(i, u, v)
        if d:
            return d
    return order(len(a[1]), len(b[1]))


def maximum(i, a, b):
    return b if compare(i, a, b) < 0 else a


@lru_cache(maxsize=65536)
def support(i, j, g):
    if i == j:
        return g
    if g[0]:
        return maximum(j, support(i + 1, j, g[1]), support(i, j, g[2]))
    a = ZERO if j else ()
    for u in g[1]:
        for n in range(i, j - 1, -1):
            a = maximum(j, a, support(n, j, u[i - n]))
    return a


def add(i, a, b):
    seq = list(terms(i, a))
    for x in terms(i, b):
        while seq and compare_term(i, seq[-1], x) < 0:
            seq.pop()
        seq.append(x)
    return normal(seq)


def floor_index(i, a, g):
    while a != ZERO:
        if compare(i, a, support(i + 1, i, g)) <= 0:
            return None
        if not a[0]:
            a = a[1][0][0]
            continue
        c = compare(i + 1, a[1], g)
        if c == 0:
            return a[2]
        if c > 0:
            return a
        a = maximum(i, a[2], support(i + 1, i, a[1]))
    return None


def jump(i, a, h, w, bound=ZERO):
    z = floor_index(i, maximum(i, a, bound), h)
    x = (ZERO if w == one(i) else w) if z is None else add(i, z, w)
    if x[0] and compare(i + 1, x[1], h) > 0 and compare(i, x, support(i + 1, i, h)) > 0:
        return x
    return 1, h, x


@dataclass(frozen=True)
class Node:
    g: tuple
    k: tuple
    end: int


def _block(b, p, anc, records=None):
    m = len(anc)
    i = p + 1
    g = [()] + [ZERO] * m
    k = [()] + [ZERO] * (m - 1)
    prev = m + 1
    while i < len(b) and b[i] and b[i][0][0] >= p:
        if b[i] == ((p, ()),):
            break
        if len(b[i]) != 2 or b[i][0] != (p, ()) or b[i][1][1]:
            return None
        q = b[i][1][0]
        if q == p:
            sub = anc + (p,)
        elif q in anc:
            sub = anc[: anc.index(q) + 1]
        else:
            return None
        j = len(sub)
        if j > prev:
            raise ArithmeticError("同父孩子的第二父变大")
        prev = j
        cell = _block(b, i, sub, records)
        if cell is None:
            return None
        i = cell.end
        width = normal([tuple(reversed(cell.g[: min(j, m) + 1]))])
        if j > m:
            g[m] = jump(m, g[m], cell.g[j], width, cell.k[m])
        else:
            g[j] = add(j, g[j], width)
        for r in range(min(j, m)):
            k[r] = maximum(r, k[r], maximum(r, cell.k[r], cell.g[r]))
    pair = _tail(b, i, p)
    if pair is None:
        return None
    g[0] = pair[0]
    result = Node(tuple(g), tuple(k), pair[1])
    if records is not None:
        records[p] = (anc, result)
    return result


def frame(b):
    p = max(i for i in range(1, len(b)) if b[i][0][0] == 0)
    if b[p] != ep.STRONG[0]:
        return None
    res = _block(b, p, (0,))
    if res is None or res.end != len(b):
        return None
    return b[:p], res.g[1], res.g[0], res.k[0]


def floor(b, g):
    while b:
        p = blocks.split_bt(b, check=False)[0]
        if p <= support(1, 0, g):
            return None
        if not ep.is_epsilon(p):
            b = ep.log_bt(p, check=False)
            continue
        result = degree_bt(p)
        if result is None:
            return p
        h, u = result
        d = compare(1, h, g)
        if not d:
            return u
        if d > 0:
            return p
        b = max(u, support(1, 0, h))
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
    if p <= support(1, 0, g):
        return -1
    if not ep.is_epsilon(p):
        c = compare_bt(ep.log_bt(p, check=False), g, u)
    else:
        res = degree_bt(p)
        if res is None or compare(1, res[0], g) > 0:
            c = order(p, u)
        elif res[0] == g:
            c = order(res[1], u)
        else:
            c = compare_bt(max(res[1], support(1, 0, res[0])), g, u) or 1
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
        return 1, map_degree(g[1], read), map_degree(g[2], read)
    return 0, tuple(
        tuple(map_degree(h, read) for h in e[:-1]) + (read(e[-1]),) for e in g[1]
    )


def _digits(levels, m):
    i = len(levels) - 1
    out = [m]
    g = levels[i]
    if g[0]:
        k = support(i + 1, i, g[1])
        if k != ZERO:
            warm = (1, ZERO, add(i, k, one(i)))
            out.extend(_digits(((),) + (ZERO,) * (i - 1) + (warm,), m)[1:])
        for term in terms(i, add(i, one(i), g[2])):
            out.extend(_digits(tuple(reversed(term)) + (g[1],), m + i + 2))
    for j in range(i - int(bool(g[0])), 0, -1):
        for term in terms(j, levels[j]):
            out.extend(_digits(tuple(reversed(term)), m + j + 1))
    if levels[0]:
        out.extend(m + v for v in oy.thin(levels[0]))
    return tuple(out)


@lru_cache(maxsize=4096)
def value_y(g, u):
    if g == ZERO:
        return oy.epsilon(u)
    k = support(1, 0, g)
    a = (1, 2, 4) + tuple(x + 3 for x in oy.thin(k + (1,)))
    block = _digits(((), g), 4)
    raw = list(a + block)
    for i in oy.thin(u):
        if i == 1:
            raw.extend(block)
        else:
            raw.append(i + 3)
    return ny.normalize(tuple(raw))


def test():
    from low import bridge
    from low.native_bt import show_bt

    for y in (
        (1, 2, 4, 7, 10, 13),
        (1, 2, 4, 7, 11),
        (1, 2, 4, 7, 11, 16),
        (1, 2, 4, 7, 11, 16, 22),
        (1, 2, 4, 7, 11, 15),
        (1, 2, 4, 7, 11, 14),
        (1, 2, 4, 8),
    ):
        b = bridge.to_BT(y)
        r = degree_bt(b)
        if r is None:
            assert y == (1, 2, 4, 8)
        else:
            g, u = r
            assert value_bt(g, u) == b
            assert value_y(map_degree(g, bridge.from_BT), bridge.from_BT(u)) == y
        print(y, show_bt(b))


if __name__ == "__main__":
    test()
