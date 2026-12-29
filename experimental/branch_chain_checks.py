"""正纯端、裸端、普通值和交错的真支，分别与通用算法、原生真支核对。"""

from __future__ import annotations

from collections import Counter
from itertools import product
from math import comb
from random import Random

from full import chain_mass as cm
from full import grades as gr
from full import weak_y as w
from low.native_bt import _word, bt_step

from . import branch_chain as chain
from . import branch_tail as tail
from . import chain_route as driver
from . import grade_pair as pair
from . import graded_letters as g
from .grade_gap_checks import raw
from .high_slice_checks import cases


def two(d, n):
    """(7) 或零档的直接整数式。"""
    if n == 0:
        return chain.Chain.path(d - 1).y() if d else (1, 2)
    if not d:
        if n == 1:
            return (1, 3, 4, 2, 5, 8, 10)
        return (
            (1, 3, 8, 9, 2)
            + tuple(u + 19 * i for i in range(n - 1) for u in (5, 13, 21))
            + (23 + 19 * (n - 2), 5, 8, 10)
        )
    h = 1 + (d + 2) * (d + 3) * (d + 7) // 6
    g0 = 1 + (d + 1) * (d + 2) * (d + 6) // 6
    p = sum(a * comb(d - 1, i) for i, a in enumerate((48, 99, 140, 132, 79, 27, 4)))
    q = sum(a * comb(d - 1, i) for i, a in enumerate((20, 57, 102, 113, 75, 27, 4)))
    m = d + 5
    u = m + 2 * h - 2 * d
    a = g0 + 2 * d + 6
    c = a + 2 * p - 2 * d
    v = c - (d + 4)
    f = c + (n - 1) * v + g0
    return (
        (1, d + 3, h, h + 1, 2)
        + tuple(j + (u - 2) * i for i in range(n) for j in (m, m + h, u))
        + (u + (u - 2) * (n - 1) + 2, d + 4)
        + tuple(j + v * i for i in range(n) for j in (a, a + p, c))
        + (f, f + q, f + 2 * q - 3 * (d - 1), f + 2 * q - 3 * (d - 1) + g0 + 1)
    )


def true_path(d, ns):
    b = bt_step(g.B_TOP, d)
    for n in ns:
        b = bt_step(b, n)
    return b


def check(z, b, st, native=True):
    y = z.y()
    assert z.code() == gr.encode(b)
    assert z.atoms == sum(1 for _ in _word(b))
    assert z.size == len(y)
    assert tuple(map(z.digit, range(z.size))) == y
    assert driver.from_y(y).code() == z.code()
    assert driver.from_bt(z.code()).y() == y
    assert driver.parse(driver.signature(z)) == z
    if native:
        assert g.invert(b) == y and g.predict(y) == b
    st["checked"] += 1


def positive(top=6, depth=3, maxn=2):
    st = Counter()
    for d in range(top + 1):
        for r in range(min(d, depth) + 1):
            for ns in product(range(maxn + 1), repeat=r):
                z = chain.Chain.path(d, *ns)
                check(z, true_path(d, ns), st)
                if r == 1:
                    assert z.y() == two(d, *ns)
                st["max length"] = max(st["max length"], z.size)
        for n in (1, 2, 3, 10, 25):
            z = chain.Chain.path(d, n) if d else tail.Tail.path(d, n)
            assert two(d, n) == z.y()
            st["two"] += 1
    return st


def long(m=6):
    """整词核实 M[m] 后再取 m 次 BT 第 1 支。m=9 的检查较耗时。"""
    if m < 0:
        raise ValueError("支号必须非负")
    ns = (1,) * m
    z = chain.Chain.path(m, *ns)
    b = true_path(m, ns)
    assert z.atoms == 2 + (m + 1) * (m + 2)
    assert z.size == 8 * (1 << m) + 1
    assert gr.decode(z.code(), check=True) == b
    y = z.y()
    assert w.standard(y)
    st = Counter()
    check(z, b, st)
    assert chain.Chain.from_y(y) == z
    st.update({"atoms": z.atoms, "length": z.size, "last": y[-1]})
    return dict(st)


def star(top=3, breadth=2, steps=2, limit=3):
    st = Counter()
    for d in range(top + 1):
        for ns in product(range(breadth + 1), repeat=d + 1):
            if not any(ns) or sum(v > 0 for v in ns) > limit:
                continue
            z = tail.Tail.path(d, *ns)
            b = true_path(d, ns)
            check(z, b, st)
            st["star"] += 1
            for i in range(steps + 1):
                u = z.branch("B", i)
                v = z.branch("Y", i)
                assert v.y() == w.step(z.y(), i)
                a = bt_step(b, i)
                assert a < gr.decode(v.code()) < bt_step(b, i + 1)
                check(u, a, st)
                check(v, gr.decode(v.code()), st)
                st["intervals"] += 1
    return st


def ordinary(count=90, seed=330):
    rng = Random(seed)
    st = Counter()
    for i in range(count):
        m = rng.randint(1, 3)
        levels = tuple(sorted(rng.sample(range(1, 7), m), reverse=True))
        counts = tuple(rng.randint(1, 2) for _ in levels)
        k = tail.Tail(levels, counts, rng.randint(1, levels[-1]))
        s = k.code()
        flag = i % 4
        if flag == 0:
            v = gr.encode(
                next(raw(rng.randint(1, max(1, levels[0] - 1)), 1, seed + 5 * i, 8))
            )
        if flag == 1:
            v = gr.step(s, rng.randint(0, 1))
        if flag == 2:
            v = pair.predict(next(cases(levels[0] + 2, 5, 1, seed + i * 3, False)))
        if flag == 3:
            v = gr.step(s, 0)
            for _ in range(3):
                v = gr.step(v, rng.randint(0, 2))
        if not v or v >= s or len(str(v)) > 4800:
            continue
        y = pair.invert(v)
        if len(y) > 65:
            continue
        t = tail.Ordinary(k, v, y)
        check(t, gr.decode(t.code()), st)
        st[f"source {flag}"] += 1
    return st


def panels(p=20, n=75):
    rng = Random(13)
    st = Counter()
    for _ in range(n):
        r = rng.randrange(0, p + 1)
        stack = tuple(sorted(rng.sample(range(1, 2 * p + 1), r)))
        first = 2 * p + 1
        m = rng.randint(1, r + 1)
        a, x, b = chain.panel(stack, first, m)
        assert a == cm.direct((0,) + stack)[-1]
        assert b == chain.signal(stack, r + 1 - m)
        for h, y in enumerate(x):
            assert y == chain.triple(stack, first if h == 0 else stack[-h], r - h)
        st["checked"] += 1
        st["groups"] += len(x)
    return st


if __name__ == "__main__":
    import sys

    mode, *args = sys.argv[1:]
    print(
        {
            "positive": positive,
            "star": star,
            "ordinary": ordinary,
            "panels": panels,
            "long": long,
        }[mode](*map(int, args))
    )
