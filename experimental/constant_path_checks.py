"""枚举常前段星式，交叉检查已有公式和移动选位。"""

from __future__ import annotations

from collections import Counter
from random import Random

from full import grades as gr
from full import weak_y as w
from full.embedding import bt_standard

from .constant_path import Ribbon
from .constant_path_cover import start
from .fan import Fan, plus


def children(s):
    """枚举最后位置上真正存在的地址，不为每个字面数试一次。"""
    a = len(s)
    cap = w.moved(s[-1], a - 1, 1)
    old = ()
    for i, u in enumerate(s):
        if w.root(u) == i and len(u) == 2:
            old += tuple(plus((), i, j) for j in range(w.degree(u) + 1))
        else:
            old = tuple(x for x in old if w.root(x) < i or x <= u)
        old = tuple(
            h
            for t in old
            for h in tuple(plus(t, i + 1, j) for j in range(w.degree(t))) + (t,)
        )
    old = tuple(h for h in old if h <= cap)
    fresh = (
        tuple(plus((), a, j) for j in range(w.degree(s[-1]) + 1))
        if cap[0][1] == a
        else ()
    )
    return old + fresh


def stream(D=2, N=4):
    stack = [(plus((), 0, t),) for t in range(D, -1, -1)]
    while stack:
        s = stack.pop()
        yield Ribbon(s)
        if len(s) < N:
            stack.extend(s + (h,) for h in reversed(children(s)))


def compare(D=2, N=4, back=1, prior=1):
    st = Counter()
    last = None
    for v in stream(D, N):
        y, b = v.terms()
        assert w.encode(y) == v.table()
        tr = []
        f = v.form(tr)
        assert f == gr.encode(b)
        if last:
            a, c = last
            assert a < y and c < b, (a, y)
        last = y, b
        st["input"] += 1
        st["fold"] += len(tr)
        st["marks"] += sum(mark for _, _, mark in tr)
        st["with_mark"] += int(any(mark for _, _, mark in tr))
        if back:
            assert (
                v
                == Ribbon.read(False, y)
                == Ribbon.read(True, b)
                == Ribbon.parse(v.label())
            ), v.label()
            st["dual"] += 1
        old = (
            Fan.read_table(v.table())
            if len(y) >= 3 and v.levels[0] > 0 and v.r == v.q == 0
            else None
        )
        if old:
            assert old.form() == f
            st["fan"] += 1
        if prior:
            from full import calibrated as ca
            from full.fan import Inconsistent

            try:
                a = ca.predict(y)
            except (ValueError, Inconsistent):
                st["unread"] += 1
            else:
                assert a == b, (v.label(), y, a, b)
                st["prior"] += 1
    return dict(st)


def check(v, n, st, rng, steps, cert, limit):
    try:
        x = start(v, n, st, cert, limit)
    except OverflowError:
        st["wide"] += 1
        return
    i = 0
    while x.a:
        x.check(st)
        st["ticks"] += 1
        if i >= steps:
            break
        j = (
            rng.choice((0, 0, 0, 0, 1, 1, 2, 3))
            if len(x.f) < 200 and len(x.a) < 22
            else 0
        )
        x = x.move(j, st, cert and i < 1)
        i += 1


def cover(D=2, N=4, steps=9, cert=1, limit=10000):
    st = Counter()
    rng = Random(773)
    for v in stream(D, N):
        if v.whole:
            continue
        for n in range(3):
            check(v, n, st, rng, steps, cert, limit)
        st["cases"] += 1
    return dict(st)


def random_path(d, n, rng):
    head = [rng.randrange(1, d + 1)]
    while len(head) + 1 < n and rng.random() < 0.52:
        head.append(rng.randrange(1, head[-1] + 1))
    s = tuple(plus((), i, k) for i, k in enumerate(head))
    plateau = min(n - len(s) - 1, rng.choice((0, 0, 1, 2, 3)))
    s += s[-1:] * plateau
    if rng.random() < 0.42:
        s += (plus(s[-1], len(s), rng.randrange(head[-1])),)
    while len(s) < n:
        if len(s[-1]) > 2 and w.root(s[-1]) == len(s) - 1 and rng.random() < 0.58:
            h = plus(s[-1][:-2] + (w.END,), len(s), rng.randint(0, w.degree(s[-1])))
        else:
            u = children(s)
            if rng.random() < 0.43 and len(u) > 10:
                u = u[-max(len(u) // 3, 8) :]
            h = rng.choice(u)
        s += (h,)
    return Ribbon(s)


def stress(D=4, N=10, M=60, steps=14, limit=6000, seed=912):
    st = Counter()
    rng = Random(seed)
    sample = {}
    for _ in range(M):
        v = random_path(rng.randint(1, D), rng.randint(4, N), rng)
        if v.whole:
            continue
        tr = []
        f = v.form(tr)
        assert bt_standard(gr.decode(f))
        st["marked_starts"] += int(any(hit for _, _, hit in tr))
        st["pauses"] += int(v.r < v.q)
        st["head"] += int(v.r > 0)
        st["cases"] += 1
        if len(f) < 48:
            b = v.bt()
            assert Ribbon.read(True, b) == v
            sample[v.y()] = b
            st["dual"] += 1
        for n in range(3):
            check(v, n, st, rng, steps, False, limit)
    ordered = sorted(sample.values())
    assert ordered == [sample[y] for y in sorted(sample)]
    return dict(st)


if __name__ == "__main__":
    import sys

    print(
        {"compare": compare, "cover": cover, "stress": stress}[sys.argv[1]](
            *map(int, sys.argv[2:])
        )
    )
