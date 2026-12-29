"""相邻增长时，检查在每个严格正支上还原真实间隔列的逐字分解。"""

from __future__ import annotations

import itertools
from collections import Counter
from random import Random

from full import raw_steps as rs
from full.embedding import bt_standard
from full.grades import format_compact as pretty

from .constant_path import Ribbon
from .constant_path_checks import random_path, stream
from .constant_path_cover import Reach
from .terminal_path import B, Cut, bill, expose, first, gr, project, w


def export(c, x):
    return tuple((d, t[0][1][0] if t else -1) for p, (d, t) in c if p == x)


def spacer(f, i, F):
    D = bill(F, i, i + 1)
    t = gr.rest(f[i], i, D, i + 1)
    c = D + gr._move((t,), lambda v: v + int(v >= i))[0]
    return f[: i + 1] + (c,) + gr._move(f[i + 1 :], lambda v: v + int(v >= i))


def firstchild(f, t, p):
    cur = t
    while cur > p:
        z = f[cur][0][0]
        if z == p:
            return cur
        cur = z
    raise ValueError("not reached")


def undo(full, short, i, n, st):
    p = full[-1][-1][0]
    c = export(full[i + 1], i)
    assert all(j < i for _, j in c)
    f = gr.step(short, n)
    z = gr.step(short, n + 1)
    w0 = len(short) - 1 - short[-1][-1][0]
    num = n + 1 if p <= i else 1
    prior = []
    for j in range(num):

        def lift(k, j=j):
            return k + j * w0 if k >= p and k >= 0 else k

        s = i + j * w0
        D = tuple((d, lift(k)) for d, k in c)
        h = firstchild(z, len(f), s)
        if not export(z[h], s) > D:
            raise ValueError(("first", p, i, n, j, c, D, h, pretty(z)))
        prior.append((s, h, D))
    F = f
    for j in range(num):

        def lift(k, j=j):
            return k + j * (w0 + 1) if k >= p and k >= 0 else k

        u = i + j * (w0 + 1)
        W = tuple((d, lift(k)) for d, k in c)
        F = spacer(F, u, W)
    goal = gr.step(full, n)
    assert goal == F, (p, i, n, pretty(full), pretty(short), pretty(goal), pretty(F))
    st["hits"] += num
    st[("side", (p > i) - (p < i))] += 1
    return prior


def legal(f):
    paths = []
    nodes = []
    from .constant_path_cover import dict_rows

    def g(x, Q):
        return next((p for p, s in nodes[x] if s > Q), -1)

    allbare = not any(u != B for c in f for _, u in c)
    table = dict_rows(f)
    for x, c in enumerate(f):
        if not x:
            assert not c
            paths.append({x})
            nodes.append([])
            continue
        assert c and (allbare or c[0][1] != B or x + 1 == len(f) and len(c) == 1)
        r = ()
        k = x - 1
        for j, (p, (l, t)) in enumerate(c):
            assert 0 <= p < x
            while k > p:
                k = g(k, r)
            assert k == p
            if t:
                assert t[0][0] == (x, B) and t[0][1][1] == B
                v = t[0][1][0]
                assert v in paths[p]
            r = table[x][j][1]
            if j and p == c[j - 1][0]:
                assert c[j - 1][1] >= (l, t)
        paths.append(paths[c[0][0]] | {x})
        nodes.append(table[x])


def inspect(f, st, cert=True):
    if cert:
        legal(f)
    out = f[-1:]
    for i in reversed(range(len(f) - 2)):
        anchor = f[i + 1 : i + 2]
        cur = first(anchor[0], i + 1)
        if cur >= first(out[0], i + 2):
            out = anchor + out
            continue
        p, hit, kind = project(out, i, cur)
        st[kind + str(int(hit))] += 1
        if hit:
            r = len(p)
            out = p + gr._move(anchor + out, lambda j, i=i, r=r: j + r if j > i else j)
        else:
            if cert:
                a = f[: i + 2] + out
                b = f[: i + 1] + p
                for n in (1, 2):
                    undo(a, b, i, n, st)
            out = p
        if cert:
            legal(f[: i + 1] + out)
    return f[:1] + out


def gates(D, N):
    for u in stream(D, N):
        if len(u.s) < N:
            continue
        y = u.y()
        p = len(u.s)
        cap = w.moved(u.s[-1], p - 1, 1)
        prof = w.packed(y + (1,))[1]
        x = prof[-1].mass(cap)
        for m in range(1, 1 + x):
            yield Cut(u, w._read(prof, y[-1] + m))


def tipraw(u):
    f = expose(u.old)
    return f + (((len(f) - 1, B),),)


def test(D=1, N=3):
    st = Counter()
    for u in gates(D, N):
        v, c = u.settings()
        if c == "tip" and not u.old.whole:
            v = tipraw(u)
        elif c != "exit":
            continue
        try:
            f = inspect(v, st)
            assert f == u.form()
        except Exception:
            print("FAIL", u.y(), u.label(), pretty(v), st, flush=True)
            raise
        st["cases"] += 1
    return st


class Active(Ribbon):
    @property
    def tight(self):
        return False


def mark(v, cut, n, tip=False):
    r = Active(v.old.s) if tip else Ribbon(v.old.s + v.last[-1:])
    a = rs.step(v.table(), n)
    t = r.data[2]
    start = r.data[1]
    m = v.m
    marks = {}
    for i, J in enumerate(t):
        if not J:
            continue
        u = start[i] - 1
        T = tuple(w.degree(r.s[k]) for k in range(u + 1, len(r.s)) if start[k] == u + 1)
        for j in range(n + 1 if i >= cut else 1):

            def move(x, j=j):
                return x + j * (m + 1 - cut) if x >= cut else x

            marks[move(i)] = (w.moved(J, cut, j * (m + 1 - cut)), move(u), T)
    f = gr.step(tipraw(v) if tip else v.settings()[0], n)
    return Reach(r, a, f, tuple(range(len(a))), marks)


def trial(D, N, rounds=6):
    st = Counter()
    rng = Random(884)
    for v in gates(D, N):
        f, c = v.settings()
        if c != "exit" and not (c == "tip" and not v.old.whole):
            continue
        for n in range(3):
            path = [n]
            try:
                u = mark(v, v.root, n, c == "tip")
                for j in range(rounds + 1):
                    if not u.a:
                        break
                    u.check(st)
                    st["steps"] += 1
                    if j == rounds:
                        break
                    k = rng.choice((0, 0, 0, 0, 0, 1, 1, 2, 2)) if len(u.a) < 22 else 0
                    path.append(k)
                    u = u.move(k, st)
            except Exception:
                print(v.y(), v.label(), v.root, path, pretty(f), st, flush=True)
                raise
        st["cases"] += 1
    return st


def limit_check(D, N, S=4):
    st = Counter()
    for u in gates(D, N):
        f, c = u.settings()
        if c not in ("repeat", "price", "highest"):
            continue
        b = u.form()
        offsets = set()
        try:
            for n in range(1, S + 1):
                a = rs.step(u.table(), n)
                y = Ribbon(a[-1])
                assert y.table() == a
                g = y.form()
                k = 0
                while gr.step(b, k) < g and k < n + 4:
                    k += 1
                exact = gr.step(b, k) == g
                st[(c, k - n, exact)] += 1
                offsets.add((k - n, exact))
                assert n <= k <= n + 3
            if len(offsets) > 1:
                st["var"] += 1
        except Exception:
            print(
                "FAIL",
                u.label(),
                u.y(),
                n,
                c,
                pretty(f),
                pretty(b),
                len(a),
                pretty(g),
                st,
            )
            raise
    return st


def compare(D=1, N=3):
    st = Counter()
    prev = None
    for u in gates(D, N):
        y, b = u.terms()
        assert u == Cut.from_y(y) == Cut.read(True, b) == Cut.parse(u.label()), (
            y,
            u.label(),
        )
        if prev:
            z, q = prev
            assert z < y and q < b, (z, y)
        prev = y, b
        st[u.settings()[1]] += 1
        st["terms"] += 1
    return st


def stress(D=4, N=12, M=250, seed=877):
    rng = Random(seed)
    st = Counter()
    values = {}
    for _ in range(M):
        old = random_path(rng.randint(1, D), rng.randint(3, N), rng)
        y = old.y()
        p = len(old.s)
        cap = w.moved(old.s[-1], p - 1, 1)
        prof = w.packed(y + (1,), False)[1]
        k = prof[-1].mass(cap)
        cost = rng.choice((rng.randint(1, k), rng.randint(1, k), k, 1))
        u = Cut(old, w._read(prof, y[-1] + cost))
        g = u.form()
        assert bt_standard(gr.decode(g)), (u.label(), pretty(g))
        values[u.y()] = g
        v, c = u.settings()
        if c == "exit":
            assert inspect(v, st, True) == g
            a = mark(u, u.root, 2)
            for i in range(8):
                if not a.a:
                    break
                a.check(st)
                n = rng.choice((0, 0, 1, 2)) if len(a.a) < 32 else 0
                a = a.move(n, st)
        if len(g) < 28:
            assert u == Cut.read(True, gr.decode(g)), u.label()
            st["dual"] += 1
        st[c] += 1
    keys = sorted(values)
    for a, b in itertools.pairwise(keys):
        assert values[a] < values[b], (a, b)
    return st


if __name__ == "__main__":
    import sys

    func = {
        "step": test,
        "move": trial,
        "limit": limit_check,
        "compare": compare,
        "stress": stress,
    }[sys.argv[1]]
    print(dict(func(*map(int, sys.argv[2:]))))
