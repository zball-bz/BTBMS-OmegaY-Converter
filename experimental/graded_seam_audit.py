"""逐次核对 render 的临时表、跨层后继、保留价和插到哪一个真实根。"""

from __future__ import annotations

import sys
from collections import Counter
from dataclasses import dataclass, field
from types import FunctionType

from full import double_code as dc
from full import template_self as sf
from full import weak_y as w

from . import graded_gate as gate
from . import graded_letters as g
from . import graded_pending as pending
from .graded_support import canonical


@dataclass
class Frame:
    a: object
    start: int
    handed: object
    children: dict = field(default_factory=dict)
    returned: tuple = ()
    y: tuple = ()
    loc: tuple = ()
    parent: object = None


def shadow(func, where):
    return FunctionType(
        func.__code__,
        func.__globals__ | where,
        func.__name__,
        func.__defaults__,
        func.__closure__,
    )


def frames(roots):
    active = []
    result = []

    def hook(a, start=0, nextitem=None):
        v = Frame(a, start, nextitem)
        if active:
            parent = active[-1]
            assert start - 1 in parent.a.signal
            assert start - 1 not in parent.children
            parent.children[start - 1] = v
            v.parent = parent
            assert tuple(a[:start]) == tuple(parent.a[:start])
        else:
            result.append(v)
        active.append(v)
        v.returned = run(a, start, nextitem)
        active.pop()
        return v.returned

    run = shadow(g.render, {"render": hook})
    write = shadow(g.ywrite, {"render": hook})
    h = write(roots)
    assert len(result) == 1
    return (1, 2) + h, result[0]


def place(t, prefix, st):
    t.y = w.decode(tuple(t.a))
    assert w.encode(t.y, check=False) == tuple(t.a)
    assert len(prefix) == t.start
    indexes = list(prefix)
    pos = prefix[-1] + 1
    built = []
    for j in range(t.start, len(t.a)):
        indexes.append(pos)
        built.append(t.y[j])
        pos += 1
        if j in t.children:
            child = t.children[j]
            pos = place(child, tuple(indexes), st)
            built.extend(child.returned)
    t.loc = tuple(indexes)
    assert tuple(built) == t.returned
    st["temporary"] += 1
    return pos


def lift(h, ids):
    return tuple((a, ids[q], d) for a, q, d in h)


def extend_column(c, ids, z):
    out = [()] * z
    for p, h in enumerate(c):
        if h:
            out[ids[p]] = lift(h, ids)
    return tuple(out)


@dataclass(frozen=True, slots=True)
class Future:
    index: int
    value: int
    row: tuple


def later(t, j):
    a = t.a
    data = (t.y[j], None, None, False)
    if j in a.shared:
        q, H, k = a.shared[j]
        data = (t.y[j], q, (H,), k < len(t.y) and t.y[k] > t.y[j])
    elif j in a.primary:
        r, d, k = a.primary[j]
        data = (t.y[j], r, d[:1], len(d) > 1 or (k < len(t.y) and bool(a[k][j])))
    return Future(t.loc[j], t.y[j], data)


def minimum(a, P, j):
    q, amount, path = a.signal[j]
    assert len(amount) == 1
    low = a.axes[j][-1]
    d, body = g.split(amount[0])
    assert body != g.EMPTY and q == w.root(low)
    H = g.high_event(low, d + 1)
    c = tuple(min(v, P[k].floor(H)) for k, v in enumerate(a[q])) + (H,)
    return q, low, amount[0], path, H, c, w._save(P[: q + 1], c)


def check(t, y, A, st, outer=None, depth=0):
    a = t.a
    if outer is not None:
        assert t.handed == outer.row
    else:
        assert t.handed is None
    P = w.packed(t.y + (1,), False)[1]
    st["depth"] = max(st["depth"], depth)
    for j in range(t.start, len(a)):
        z = t.loc[j]
        assert y[z] == t.y[j]
        assert A[z] == extend_column(a[j], t.loc, z), (z, j, A[z], a[j], t.loc)
        st["positions"] += 1
        if z > j:
            st["retained_later"] += 1
        if j not in a.signal:
            continue
        q, low, c, path, H, col, m = minimum(a, P, j)
        Q = t.loc[q]
        L = lift(low, t.loc)
        HH = lift(H, t.loc)
        use = tuple(t.loc[k] for k in path)
        assert use[-1] == Q and m > t.y[q]
        assert min(t.y[q + 1 : j + 1]) >= m
        assert A[z][Q] >= L and w.peak(A[z]) == L
        # 实际载体的最早直接发出者及其原价。
        owner = A.cover[z].get(L)
        assert owner is not None, (y, z, Q, L, A.cover[z])
        F = owner[2] if type(owner) is tuple else owner
        initial = g.price(y, A, owner, use)
        assert g.packets(False, c, initial) <= 0, (y, z, c, initial)
        assert y[F] >= m
        assert all(a >= m for a in y[Q + 1 : z + 1])
        flag = A.levels[z][-1][1]
        assert flag is not None and g.price(y, A, flag, use) == c, (z, y, c, flag)
        if initial != c:
            st["discount"] += 1
        if depth:
            st["nested_request"] += 1
        if q < t.start:
            st["inherited"] += 1
            if depth:
                p = t.parent.a.signal[t.start - 1][0]
                assert q < p and m <= t.y[p] < t.y[t.start], (p, q, t.y, t.start, m)
        elif depth:
            assert m > t.y[t.start]
            st["inside"] += 1
        following = later(t, j + 1) if j + 1 < len(t.y) else outer
        if following is not None:
            v, r, amount, full = following.row
            assert v == y[following.index]
            if depth and j + 1 == len(t.y):
                st["inherited_next"] += 1
            if v == m:
                st["equal"] += 1
                assert q == r and r is not None, ("tie", r, q, t.y, m, following)
                if depth and j + 1 == len(t.y):
                    assert q < t.start
            repeat = v > m or (v == m and q == r and amount == (c,) and full)
        else:
            repeat = False
        assert repeat == (j not in t.children)
        if z + 1 < A.end[F]:
            assert c == initial and repeat and y[z + 1] > m
            st["continues"] += 1
        else:
            assert z + 1 == A.end[F]
            assert z + 1 < len(y) and (z + 1, L) in A.main
            assert g.price(y, A, A.cover[z + 1][L], use) == c
            assert (z + 1 in A.omit) == (not repeat), (z, y, A.omit, repeat, F)
            st["reuse" if repeat else "added"] += 1
            if repeat and y[z + 1] > m:
                st["over"] += 1
        if repeat:
            assert following.index == z + 1
            continue
        child = t.children[j]
        assert y[z + 1] == m and child.y[j + 1] == m
        assert child.a[j + 1] == col + ((),) * (j - q)
        assert A.owner[z + 1] == Q and A.orig[z + 1] == HH
        assert A.end[z + 1] == A.stop[z + 1] and z + 1 not in A.plus
        end = z + 1 + len(child.returned)
        assert end <= len(y) and end >= A.end[z + 1]
        if end > A.end[z + 1]:
            st["leaves_parent"] += 1
        if end < len(y):
            assert following.index == end and y[end] <= m
            assert all(not any(c[z + 1 : end]) for c in A[end:])
        check(child, y, A, st, following, depth + 1)


def inspect(h, st=None):
    st = Counter() if st is None else st
    roots = g.yread(h)
    y, t = frames(roots)
    assert y == (1, 2) + h
    assert place(t, (0, 1), st) == len(y)
    A = g.prepare(y)
    check(t, y, A, st)
    st["checked"] += 1
    return st


def heads(d=11, n=1000, seed=141):
    st = Counter()
    for h in gate.samples(d, n, seed):
        h = canonical(False, h)
        try:
            inspect(h, st)
        except Exception:
            print("bad", h, flush=True)
            raise
    return st


def template(ctx, v=(1,)):
    y = ctx.y(v)
    high = sf.open_crown(y)
    return tuple(
        sf.atoms(False, t) for t in sf.walk(dc.tree(False, dc.encode(False, high)[0]))
    )


def events(c):
    mx = ()
    for j in reversed(range(len(c))):
        if c[j] > mx:
            mx = c[j]
            yield j, mx


def attach(block, h, root=2, grade=0):
    # block 的末位是外层的第一副列，在它下方用新根 v 代另一个实头的 4。
    a = g.WriteTable(w.encode((1, 2) + block, check=False))
    z = len(a)
    c = list(g._yprefix(a, z - 1))
    g.grant(a, c, root, w.extend((), root, grade))
    a.append(tuple(c))
    for row in w.encode((1, 2) + h, check=False)[3:]:
        c = [()] * len(a)
        for p, e in events(row):
            u = p + z - 2 if p >= 2 else p
            g.grant(a, c, u, w.moved(e, 2, z - 2))
        a.append(tuple(c))
    return w.decode(tuple(a))[2:]


def close(ctx, v=(1,)):
    return next(next(iter(template(ctx, v))))


def stem(ctx):
    return close(ctx, "*")[:-2]


def families(depth=4):
    seed = close(pending.Context((1,)))
    for k in range(depth):
        root = stem(pending.Context((2, 2), r=1))
        seed = attach(root, seed)
        yield seed
        for n in (8, 9, 10, 11, 36, 61):
            yield seed + (n,)
            yield seed + (n, n + 1)
            yield seed + (n, n)
    for a in ((2, 2), (2, 2, 1), (3, 2, 1), (3, 3, 3), (2, 2, 2, 2)):
        for period in (1, 2):
            ctx = pending.Context(a, (period,) * len(a), len(a) - 1)
            u = stem(ctx)
            for j in range(2, len(a) + 1):
                for g0 in range(a[j - 2]):
                    for m in range(1, min(depth, 3) + 1):
                        for q in (1, 2):
                            v = close(pending.Context((q,) * m))
                            try:
                                h = attach(u, v, j, g0)
                            except ValueError:
                                continue
                            yield h
                            for t in (8, u[1], u[-2], u[-1], u[-2] - 1, u[-2] + 1):
                                for ext in ((t,), (t, t), (t, t + 1), (t, t + 2)):
                                    yield h + ext


def nested(depth=3, limit=5000, shift=0):
    st = Counter()
    seen = set()
    for h in families(depth):
        if h in seen:
            continue
        seen.add(h)
        if not sf.stable(False, h):
            continue
        try:
            dc.least(False, h)
        except ValueError:
            st["outside"] += 1
            continue
        try:
            if dc.tree(False, h).head != h:
                continue
            inspect(h, st)
            if shift and len(h) <= shift:
                t = g.translate(h)
                assert g.translate(t, True) == h
                st["both"] += 1
        except Exception:
            print("bad", h, flush=True)
            raise
        if st["checked"] >= limit:
            break
    return st


def example():
    h = (4, 10, 36, 63, 91, 115, 36, 61, 65, 74, 84, 95, 103, 74, 36, 37)
    dc.least(False, h)
    _, t = frames(g.yread(h))
    place(t, (0, 1), Counter())
    child = t.children[7]
    future = later(t, 8)
    assert future.value == 36 and future.row[3]
    assert g.packets(False, t.a.signal[7][1][0], future.row[2][0]) > 0
    assert child.children[14].returned == (74,)
    return t.y, child.y, inspect(h)


if __name__ == "__main__":
    cmd, *args = sys.argv[1:]
    print({"example": example, "nested": nested, "heads": heads}[cmd](*map(int, args)))
