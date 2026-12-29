"""从每次真实的首遇上取追踪保护逆动作中新出现的目标列。见 physical_cut_history.md。"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass

from full.embedding import bt_standard
from low.native_bt import _copy, _key, _word, show_bt

from . import graded_letters_caps as c
from . import graded_static as g
from . import physical_horizons as hor
from . import pulse_caps as p
from .graded_preledger import cases
from .move_caps import _first
from .physical_reverse_checks import b_test, returns


def views(series, stack, address=()):
    for i, row in enumerate(series):
        loc = address + (i,)
        a = g.append(stack[-1].path, row)
        v = hor.node(series, i, a)
        yield loc, v, stack
        stack += (v,)
        for j, (_, h) in enumerate(row):
            if h:
                yield from views(h, stack, loc + (j,))


@dataclass(frozen=True)
class Source:
    raw: tuple | None
    kind: str
    copies: int = 0


def supply(col, z, chains, new):
    """上笔的实际槽如何供给强制首列。较低字被吸收时，保留其真实下标。"""
    u, s, R = g.line(col, z).mark
    assert chains[z] and R and new == c.target(s, u, R, z, z + 1, True)
    end = len(col) - len(R)
    fees = []
    for i, (_, h) in enumerate(col[:end]):
        a = p.price(h, z)
        while fees and fees[-1][1] < a:
            fees.pop()
        fees.append((i, a))
    assert tuple(h for i, h in fees) == s
    return tuple(i for i, h in fees) + tuple(range(end, len(col)))


def origins(V, J, P, chains, types, address=(), threshold=None):
    """以多层下标区别同号的不同出现。J 是尚未补最低回复的首遇结果。"""
    prefix = len(chains)
    if threshold is None:
        threshold = prefix - 1
    for i, row in enumerate(P):
        loc = address + (i,)
        z = prefix + i
        if i < len(J):
            same = _copy((row,), threshold, 1) == (V[i],)
            types[loc] = Source(loc, "kept" if same else "cut")
            for j, (_, h) in enumerate(row):
                if h:
                    origins(
                        V[i][j][1],
                        J[i][j][1],
                        h,
                        g.append(chains, row),
                        types,
                        loc + (j,),
                        threshold,
                    )
        else:
            types[loc] = Source(None, "reply")
            source = supply(P[i - 1], z - 1, chains, row)
            assert len(row) == len(source)
            for j, ((_, h), k) in enumerate(zip(row, source)):
                if not h:
                    continue
                price = P[i - 1][k][1]
                if p.price(h, z) != p.price(price, z - 1):
                    assert j == len(row) - 1
                    d, tail = c.split(p.price(price, z - 1))
                    assert not tail and d > 0 and p.price(h, z) == c.ref(z - 1, d - 1)
                    for l in range(len(h)):
                        types[loc + (j, l)] = Source(None, "K")
                    continue

                def repeat(section, before, now):
                    for f, col in enumerate(section):
                        src = types[before + (f,)]
                        types[now + (f,)] = Source(src.raw, src.kind, src.copies + 1)
                        for l, (_, inner) in enumerate(col):
                            if inner:
                                repeat(inner, before + (f, l), now + (f, l))

                repeat(h, address + (i - 1, k), loc + (j,))
        chains = g.append(chains, row)


def minimum(v):
    return g.close((v.c,), v.path[:-1])[1:]


def single(old, i, u, s, new, ancestors, history, st, event=None):
    chains = ancestors[-1].path
    j = p._high(old, i + 1, u, s, u - i)
    y = u + j - i
    k = p._high(old, j + 1, y, s, u - i)
    V = _copy(old[j + 1 : k], y, u + 1 - y)
    C = _copy((old[j],), y, u + 1 - y)[0]
    J, hit = _first(V, u)
    P = g.close(J, chains)
    assert new[i + 1 : i + 1 + len(P)] == P
    st["moves"] += 1
    st["first"] += int(hit)
    st["closed"] += int(P != J)
    origin = {}
    origins(V, J, P, chains, origin)
    old_y = hor.node((C,) + V, 0, g.append(chains, C))
    sources = {addr: (z, path) for addr, z, path in views(V, ancestors + (old_y,))}
    visited = 0
    for addr, z, path in views(P, ancestors):
        visited += 1
        b_test(z, path, st)
        src = origin[addr]
        st[src.kind] += 1
        st["via copy"] += int(src.copies > 0)
        st["deep"] += int(len(addr) >= 5)
        if src.kind != "kept":
            assert z.body == minimum(z), (
                addr,
                src,
                u,
                show_bt((z.c,)),
                show_bt(z.body),
                show_bt(minimum(z)),
            )
        for x, Q, j0, late, needed in returns(z, path):
            if not needed or x.x > u or not x.x and Q <= p.BASE:
                continue
            if x.x == u and Q > s or x.mark and x.mark[1] == Q or x.pure == Q:
                continue
            hx = history[x.x]
            T = hx.before(Q)
            assert _key(z.body, z.x) <= _key(T, x.x)
            st["target"] += 1
            st["early"] += int(x.x < u)
            st["high"] += int(Q > p.BASE)
            st["prior"] += int(T != hx.body[-1])
            st["nonempty"] += int(bool(z.body))
            st["copy target"] += int(src.copies > 0)
            st["fee target"] += int(len(addr) > 1)
            if src.kind == "kept":
                v, w = sources[src.raw]
                root = x.x + int(x.x == u and Q == s)
                match = [
                    (a, W, n, L, required)
                    for a, W, n, L, required in returns(v, w)
                    if a.x == root and n == j0
                ]
                assert len(match) == 1, (
                    addr,
                    x.x,
                    u,
                    s,
                    Q,
                    j0,
                    src,
                    show_bt((v.c, z.c)),
                )
                a, W, n, L, required = match[0]
                assert required and late == L
                if root == u + 1:
                    assert W == s and _key(v.body, v.x) <= _key(V, u + 1)
                    st["equal"] += 1
                else:
                    assert hx.before(W) == T
                    assert _key(v.body, v.x) <= _key(T, x.x)
                    st["history"] += 1
                st["changed fee"] += int(W != Q)
                st["moved body"] += int(v.key() != z.key())
                st["copy source"] += int(src.copies > 0)
            else:
                st["minimum"] += 1
            if event:
                event(addr, src, x, z, u, s, Q, T, hx)
    assert visited == len(origin)


def visit(t, st, stack=(), hist=(), event=None):
    i = 0
    while i < len(t):
        row = t[i]
        a = g.append(stack[-1].path, row) if stack else g.names.ROOT
        v = hor.node(t, i, a)
        hx = hor.History(v)
        hist += (hx,)
        stack += (v,)

        def step(old, i, q, s, new, chains, back):
            from .move_caps import _end

            hx.add(s, new[i + 1 : _end(new, i + 1, q)])
            single(old, i, q, s, new, stack, hist, st, event)

        t = g.local_pass(t, i, a, True, step)
        if any(h for _, h in row):
            new = tuple(
                (u, visit(h, st, stack, hist, event)) if h else (u, h) for u, h in row
            )
            t = t[:i] + (new,) + t[i + 1 :]
        i += 1
    return t


def inspect(t, st, event=None):
    w = visit(t, st, event=event)
    assert w == g.post(t, True)
    st["tables"] += 1
    return w


def audit(d=2, n=150, seed=865, mode=0, bound=230):
    st = Counter()
    for b in cases(d, n, seed, mode):
        if (
            not b
            or not all(b[1:])
            or not bt_standard(b)
            or bound
            and sum(1 for _ in _word(b)) > bound
        ):
            continue
        try:
            W = inspect(g.upper(b), st)
            assert g.wave(W, None, True) == b
        except Exception:
            print("input", show_bt(b), flush=True)
            raise
    return dict(sorted(st.items()))


def raw(extra=7):
    """直接延长中间表。仅按实表入口筛选，进入历史比较前不求原像。"""
    from .domain_checks import extend
    from .physical_image import supports
    from .physical_reverse_checks import cells, scan

    st = Counter()

    def test(t, left):
        st["visited"] += 1
        try:
            tuple(cells(t))
        except (IndexError, ValueError):
            return
        try:
            scan(t, Counter())
        except (IndexError, ValueError):
            pass
        else:
            try:
                W = inspect(t, st)
                b = g.wave(W, None, True)
                assert g.upper(b) == t and supports(b) == bt_standard(b)
                st["ordinary" if supports(b) else "relative only"] += 1
            except Exception:
                print("failed", show_bt(t), flush=True)
                raise
        if left:
            for T in extend(t):
                test(T, left - 1)

    test(((),), extra)
    return dict(sorted(st.items()))


if __name__ == "__main__":
    import sys

    if sys.argv[1:2] == ["raw"]:
        print(raw(*map(int, sys.argv[2:])))
    else:
        print(audit(*map(int, sys.argv[1:])))
