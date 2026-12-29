"""纯双列未开私段，开出后进入 m_scale 的内部用户。"""

from dataclasses import dataclass

from experimental import m_open as o
from experimental.pure_siblings import Group
from full import grades as gr
from full import weak_y as w
from low.native_bt import reachable


def build(p, g, d, n):
    def fee(g, k):
        a = 2 * k + 2
        t = g + 1
        part = (((g, o.bare), (p, o.seal(t, p, d, a))),)
        if k:
            q = t + 1
            b = q + 1
            part += (
                ((t, o.seal(q, p, d, a)),) * 2,
                ((q, o.seal(b, p, d, a)), (q, (d, fee(b, k - 1)))),
            )
        return part

    h = 2 * n + 4
    q = g - 1
    return (((p, o.seal(q, p, d, h)),), ((q, o.seal(g, p, d, h)), (q, (d, fee(g, n)))))


def shift(h, f):
    return tuple((0, f[u], j) for _, u, j in h[:-1]) + (w.END,) if h else ()


def append(C, p, d, s):
    a = C[p]
    q = len(C)
    H = w.extend((), p, d + 1)
    Q = w.extend((), s, 0)
    L = w.extend((), max(i for i in range(s) if not any(C[i])), 0)
    gap = ((),) * (q - 1 - p)
    C.append(a + (H,) + gap)
    C.append(a + (H,) + gap + (H,))
    F = w.extend((), p, d) if d else H
    C.append(a + (F,) + gap + (w.extend(H, q, 1) if d else H, L))
    C.append(tuple(min(h, Q) for h in a) + (Q,) + gap + (Q, L, L))


def bind(X, d, P, n):
    H = w.extend((), P, d + 1)
    F = w.extend((), P, d) if d else H
    a = X[P]
    L = w.extend((), max(i for i in range(P) if not any(X[i])), 0)
    assert P == len(X) - 1
    for k in range(n + 1):
        j = len(X)
        left = (L,) * (j - 1 - P)
        X.append(a + (H,) + left)
        X.append(a + (H,) + left + (H,))
        X.append(a + (F,) + left + (w.extend(H, j, 1) if d else H, L))


class Table:
    def __init__(self, y, bands):
        self.y = y
        self.bands = bands
        a = self.a = w.encode(y, check=False)
        self.src = {}
        self.marks = {}
        self.owners = {}
        self.t = {}
        self.groups = {}
        self.roots = []
        self.path = []
        self.duties = []
        for x, c in enumerate(a):
            if not any(c):
                r = x
            self.roots.append(r)
            for i, h in enumerate(c):
                if h:
                    d = bands[h[0][1]]
                    assert h[0][2] <= d + 1
                    if h[0][1] == i:
                        assert d <= bands[x], (y, x, i, h, d, bands)
                if h and len(h) == 2 and h[0][2] > d:
                    p = h[0][1]
                    assert h == o.signature(d, p)
                    if i == p:
                        self.src[x] = p
                    elif not d and any(g < x and c[g] for g in self.owners.get(i, ())):
                        del self.src[x]
                        continue
                    else:
                        assert self.src[x] == self.src[i] == p
                        assert x not in self.marks and i not in self.marks
                        self.marks[x] = i
                        self.owners.setdefault(i, []).append(x)
            levels = []
            for q, p in self.src.items():
                d = bands[p]
                if q >= x or q in self.marks:
                    continue
                if c[q] < o.channel(d, p, q, 0):
                    continue
                if self.marks.get(x) == q:
                    continue
                g = next((g for g in self.owners.get(q, ()) if g < x and c[g]), None)
                if g is not None:
                    if c[q] == o.channel(d, p, q, 1):
                        assert x not in self.t and not any(
                            h for i, h in enumerate(c) if q < i and i != g
                        )
                        self.t[x] = g
                        self.groups.setdefault(g, []).append(x)
                    else:
                        assert c[q] == o.channel(d, p, q, 0), (x, q, g, y, c)
                levels.append((q, p, g))
            self.duties.append(levels)
            path = []
            for t, g in self.t.items():
                if t == x or c[t]:
                    path.append(g)
                    if t < x:
                        p = self.src[g]
                        assert all(
                            not h or h == w.extend((), r, 0) for h in c[p + 1 : t + 1]
                        ), (y, x, t, p, c)
            self.path.append(tuple(path))


@dataclass
class Stage(o.Cover):
    hats: tuple = ()
    bands: tuple = ()

    def __post_init__(self):
        self.S = Table(self.y, self.bands)
        assert len(self.y) == len(self.bands)
        self.Jmem = {}
        self.trace_mem = {}

    def K(self, p):
        return o.named(self.f[p], self.bands[p])

    def level(self, x):
        return 2 * self.levels[x] + 2 if self.levels else 2

    def D(self, p, x):
        return o.E(self.f[p], self.bands[p], self.level(x) + 2)

    def J(self, g):
        if g not in self.Jmem:
            self.Jmem[g] = o.key(self.f[g], self.col(g)[1][1])
        return self.Jmem[g]

    def charge(self, s, x, p, i):
        U = (self.K(p),)
        n = 1
        for q, b, g in s.duties[x]:
            if b != p or q > i:
                continue
            if g is not None:
                U = o.add(U, self.J(g))
                n = 0
            if q < i and s.a[x][q] == o.channel(self.bands[p], p, q, self.bands[p]):
                n += 1
        return U, n

    def vector(self, h, d):
        costs = o.cn.price(h, ((),) * (h[0][1] + 1), (d,))
        return tuple(
            (j // 2, ()) if j % 2 == 0 else o.named(self.f[t], j // 2) for j, t in costs
        )

    def price(self, x, i, h, s=None):
        if s is None:
            s = self.S
        if not h:
            return ()
        p, k = h[0][1:]
        d = self.bands[p]
        if p == s.roots[x]:
            assert h == w.extend((), p, 0)
            return (o.bare,)
        if x in s.t:
            g = s.t[x]
            if i > s.src[g]:
                return (o.bare,)
            if not d and i == s.src[g]:
                return (self.K(p), o.bare)
        if k <= d:
            return (self.K(p),) + self.vector(h, d)
        assert k == d + 1
        if len(h) > 2:
            a = h[1][1]
            U, n = self.charge(s, x, p, a)
            return U + ((d, ()),) * n + self.vector(h[1:], d)
        assert s.src[x] == p
        if x in s.marks or x in s.owners:
            return (self.D(p, x),)
        U, n = self.charge(s, x, p, x)
        return U + ((d, ()),) * (n + 1)

    def check_base(self, cert=False):
        f, s = self.f, self.S
        if self.levels:
            assert len(self.levels) == len(self.y)
            for x, p in s.src.items():
                for q, r in s.src.items():
                    if (
                        p == r
                        and q < x
                        and s.a[x][q] >= o.channel(self.bands[p], p, q, 0)
                    ):
                        assert self.levels[q] == self.levels[x], (
                            self.y,
                            q,
                            x,
                            p,
                            self.levels,
                        )
                for g in s.path[x]:
                    if s.src[g] == p:
                        assert self.levels[x] < self.levels[g], (
                            self.y,
                            x,
                            g,
                            self.levels,
                        )
        for g, q in self.S.marks.items():
            col = self.col(g)
            p = f[s.src[g]]
            x = f[g]
            a = f[q]
            assert (
                col[0] == (a, o.seal(x, p, self.bands[g], self.level(g) + 2))
                and col[1][0] == a
            )
            if g not in s.groups:
                assert self.J(g) == self.K(s.src[g]), (g, q, self.y, o.disp(self.B))
            else:
                Z = self.J(g)
                assert (
                    o.E(p, self.bands[g], self.level(g) + 1)
                    <= Z
                    < o.E(p, self.bands[g], self.level(g) + 2)
                )
        for t, g in s.t.items():
            col = self.col(t)
            p = f[s.src[g]]
            x = f[t]
            assert col == (
                (f[g], o.bare),
                (p, o.seal(x, p, self.bands[g], self.level(g))),
            ), (t, g, col)
        for x, p in s.src.items():
            assert self.bands[x] == self.bands[p], (self.y, self.bands, x, p)
        for q, gs in s.owners.items():
            fees = [self.J(g) for g in gs]
            assert fees == sorted(fees, reverse=True)
        for x, C in enumerate(s.a):
            assert all(
                self.bands[t] <= self.bands[u]
                for t in range(x)
                for u in range(t + 1, x)
                if C[t] and C[u] and C[t][0][1] == t and C[u][0][1] == u
            )
            paths = self.trace(x)
            if any(C) and x not in s.t:
                assert self.col(x)[0][1] != o.bare, (x, self.y, self.col(x))
            for i, h in enumerate(C):
                if not h:
                    continue
                P = self.price(x, i, h)
                assert s.path[x][: len(s.path[i])] == s.path[i]
                j = f[x]
                while j > f[i]:
                    j = next((u for v, u in paths[j] if v >= P), -1)
                if j != f[i]:
                    print("bad", x, i, h, P, self.y, self.f, o.disp(self.B)[:450])
                    raise ArithmeticError("missing BT path")
        if cert:
            assert o.bt_standard(gr.decode(self.B)), o.disp(self.B)[:450]
        return self

    def real(self):
        C = []
        f = []
        for x, a in enumerate(self.S.a):
            y = len(C)
            f.append(y)
            a1 = [()] * y
            for j, h in enumerate(a):
                a1[f[j]] = shift(h, f)
            C.append(tuple(a1))
            m, j = self.hats[x]
            for D in m:
                append(C, y, D - 1, f[j])
        return w.decode(tuple(C), check=True)

    def cut(self, x, col=None):
        pos = self.f[x] + (len(self.hats[x][0]) if col is None else 0)

        def go(forest, start, path):
            if not path:
                u = () if col is None else (col,)
                return forest[: pos - start + int(col is None)] + u
            i = self.f[path[0]] - start
            a, (p, (d, v)) = forest[i][:2]
            return forest[:i] + ((a, (p, (d, go(v, start + i + 1, path[1:])))),)

        return go(self.B, 0, self.S.path[x])

    def extend(self, x, tail):
        def go(forest, start, path):
            if not path:
                return forest[: self.f[x] + len(self.hats[x][0]) - start] + tail
            i = self.f[path[0]] - start
            a, (p, (d, v)) = forest[i][:2]
            return forest[:i] + ((a, (p, (d, go(v, start + i + 1, path[1:])))),)

        return go(self.B, 0, self.S.path[x])

    def child(self, x):
        b = self.B
        z = 0
        for g in self.S.path[x]:
            at = self.f[g]
            b = b[at - z][1][1][1]
            z = at + 1
        return b[self.f[x] - z + 1 :]

    def check(self, cert=False):
        assert len(self.hats) == len(self.y)
        if self.y:
            assert self.cut(len(self.y) - 1) == self.B
        for p, (m, s) in enumerate(self.hats):
            if not m:
                continue
            r = self.S.roots[p]
            assert p > s > r
            assert self.S.a[p][s] == w.extend((), s, 0)
            assert all(not h or h == w.extend((), r, 0) for h in self.S.a[s])
            assert not p in self.S.src and not p in self.S.t, (
                self.y,
                p,
                self.hats,
                self.S.src,
                self.S.t,
            )
            u = self.f[p]
            assert self.child(p)[: len(m)] == tuple(((u, (j, ())),) for j in m)
            assert self.bands[p] < m[-1]
            assert gr.strength(self.col(p), u) < (self.K(p),), (
                self.y,
                p,
                self.f,
                self.col(p),
            )
        self.real()
        return self.check_base(cert)

    def activate(self, n, check=False):
        x = len(self.y) - 1
        p = self.f[x]
        A, j = self.hats[x]
        m = len(A)
        d = A[-1] - 1
        g = p + m + 1
        B = self.extend(x, build(p, g, d, n))
        H = self.hats[:-1] + ((A[:-1], j),) + (((), 0),) * (3 * n + 3)
        C = list(self.S.a)
        bind(C, d, x, n)
        y = w.decode(tuple(C), check=True)
        levels = self.levels + tuple(
            k for k in reversed(range(n + 1)) for _ in range(3)
        )
        f = self.f + tuple(g - 1 + k for k in range(3 * n + 3))
        r = Stage(y, d, B, f, levels, H, self.bands[:-1] + (d,) * (3 * n + 4)).check(
            check
        )
        assert r.real() == w.step(self.real(), n, check=False)
        if check:
            assert reachable(gr.decode(self.B), gr.decode(B))
        return r, "open"

    def cap(self, x, Q, P):
        col = self.col(x)
        paths = self.trace(x)
        X = self.f[x]
        j = next(i for i, (v, p) in enumerate(paths[X]) if v > Q)
        prior = paths[X][j - 1][0] if j else ()
        out = col[:j]
        t = 0
        while t < min(len(prior), len(Q)) and prior[t] == Q[t]:
            t += 1
        p = col[j][0]
        if (
            t < len(Q)
            and Q[t][1]
            and len(Q[t][1][0]) > 1
            and Q[t][1][0][1][1] != o.bare
        ):
            h = Q[t]
            assert h in {self.J(g) for g in self.S.groups}, (h, Q, x, o.bare)
            # 首个需补的非空材料字。先写成末尾有一裸宿主的可重复版本。
            d, segment = o.unkey(X, h)
            anchor = self.cut(x, out + ((p, (d, segment + (((X, o.bare),),))),))
            assert anchor <= self.B and o.bt_standard(gr.decode(anchor)), (
                "bad transfer",
                o.disp(anchor)[:600],
                self.y,
            )
        out += tuple((p, o.unkey(X, h)) for h in Q[t:]) + ((P, o.bare),)
        assert gr.strength(out[:-1], X) == Q
        return self.cut(x, out)

    def run(self, n, check=False):
        if self.hats[-1][0]:
            return self.activate(n, check)
        return self.one(n, check=check)

    def one(self, n, *, check=False, audit=True):
        f, s, d = self.f, self.S, self.d
        x = len(f) - 1
        assert x >= 0
        y = w.step(self.y, n, check=False)
        c = w.bad_root(s.a[x])
        cap = None
        bands = self.bands[:x] + (self.bands[c:x] * n if c >= 0 else ())
        if x in s.t:
            d = self.bands[x]
            g = s.t[x]
            assert c == s.marks[g]
            q = f[c]
            z = f[g]
            p = s.src[g]
            prev = self.col(g)[1][1][1][: f[x] - z - 1]
            J = (d, prev) if prev else o.unkey(z, self.K(p))
            cut = self.col(g)[:1] + ((q, J),)
            if n:
                cap = self.cut(g, cut + ((q, o.bare),))
                new = gr.step(cap, n * 2 + 1)
                L = z - q
                f2 = f[:x] + tuple(
                    f[i] + 2 * j * L for j in range(1, n + 1) for i in range(c, x)
                )
                typ = "user"
            else:
                new = self.cut(g, cut)
                f2 = f[:x]
                typ = "user0"
        elif c < 0 or not n:
            f2 = f[:x]
            new = self.cut(x - 1) if x else ()
            typ = "drop"
        else:
            s2 = Table(y, bands)
            X = f[x]
            a = f[c]
            gap = X - a
            f2 = f[:x] + tuple(
                f[i] + j * gap for j in range(1, n + 1) for i in range(c, x)
            )
            if x in s.marks:
                cap = self.cut(x, self.col(x)[:1] + ((a, o.bare),))
                typ = "mark"
            else:
                W = max(
                    (self.price(x, i, s2.a[x][i], s2) for i in range(c, x)), default=()
                )
                if s.a[x][c] != w.extend((), s.roots[x], 0):
                    W = max(W, (o.token,))
                assert W < self.price(x, c, s.a[x][c]), (
                    x,
                    c,
                    s.a[x][c],
                    W,
                    self.price(x, c, s.a[x][c]),
                    self.y,
                )
                cap = self.cap(x, W, a)
                typ = "pay"
                if s.path[x] != s.path[c]:
                    typ = "cross"
                elif c in s.marks:
                    typ = "clone"
                elif c in s.t:
                    typ = "fork"
                if any(
                    h[0] == d and h[1] and h not in {self.K(u) for u in range(x)}
                    for h in W
                ):
                    typ += "J"
            new = gr.step(cap, n)
        assert new < self.B
        if check and cap:
            assert o.bt_standard(gr.decode(cap)), (
                "bad cap",
                typ,
                o.disp(cap)[:650],
                self.y,
                n,
            )
            assert reachable(gr.decode(self.B), gr.decode(cap)), (
                "unreachable",
                o.disp(cap)[:650],
            )
        lvl = self.levels[:x] + (self.levels[c:x] * n if c >= 0 else ())
        H = self.hats[:x]
        if n and c >= 0:
            H += tuple(
                (k, r + (v + 1) * (x - c) if r >= c and k else r)
                for v in range(n)
                for k, r in self.hats[c:x]
            )
        z = Stage(y, d, new, f2, lvl, H, bands)
        if c >= 0 and n:
            z = Stage(y, d, z.cut(len(y) - 1), f2, lvl, H, bands)
        if audit:
            z.check(check)
        assert z.real() == w.step(self.real(), n, check=False)
        if check:
            assert reachable(gr.decode(self.B), gr.decode(z.B))
        return z, typ


def enter(rows, n, cert=False):
    term = Group(rows)
    m = term.m
    d = term.d
    p = 2 * m
    g = 3 * m + 1
    k = 2 * n + 4
    y = [(), (w.extend((), 0, 0),), (w.extend((), 0, 0), w.extend((), 1, 0))]
    bind(y, d, 2, n)
    B = ((),)
    for j in [0, m, 2 * m]:
        B += tuple(((j, (h, ())),) for h in rows[:-1])
        if j < 2 * m:
            B += (((j, o.seal(j + m, j, d, k)),),)
    B += build(p, g, d, n)
    f = (0, m, p) + tuple(g - 1 + k for k in range(3 * n + 3))
    levels = (0, 0, 0) + tuple(k for k in reversed(range(n + 1)) for _ in range(3))
    h = (((), 0), ((), 0), (rows[:-1], 1)) + (((), 0),) * (3 * n + 3)
    z = Stage(w.decode(tuple(y), check=True), d, B, f, levels, h, (d,) * len(f)).check(
        cert
    )
    assert w.step(term.raw(), n, check=False) == z.real()
    if cert:
        assert reachable(term.bt(), gr.decode(B))
    return z
