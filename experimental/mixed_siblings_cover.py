"""同根 J 和 L 的升档。正整数码 2D−1 写 J_D，2D 写 L_D。"""

from dataclasses import dataclass

from experimental import m_open as o
from experimental import mixed_siblings as mh
from experimental import pure_siblings_cover as base
from full import grades as gr
from full import weak_y as w
from low.native_bt import reachable

Table = base.Table
build = base.build
bind = base.bind
shift = base.shift


@dataclass
class Stage(base.Stage):
    # 非零表示 J 次组的有限纯同次计数，零表示 L 组。
    rates: tuple = ()

    def tag(self, i):
        return self.bands[i], int(not self.rates[i]), self.rates[i]

    def price(self, x, i, h, s=None):
        s = self.S if s is None else s
        if not h:
            return ()
        p = h[0][1]
        if p == s.roots[x]:
            return (o.bare,)
        if x in s.t and i > s.src[s.t[x]]:
            return (o.bare,)
        k = self.rates[p]
        d = self.bands[p]
        if k:
            return ((d, ()),) * k + self.vector(h, d)
        return super().price(x, i, h, s)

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
                col = self.col(x)
                assert col[0][1] != o.bare or (
                    len(col) >= 3 and col[:3] == (col[0],) * 3
                ), (x, self.y, col)
            for i, h in enumerate(C):
                if h and h[0][1] == i and i != s.roots[x]:
                    assert self.tag(i) <= self.tag(x), (
                        self.y,
                        self.bands,
                        self.rates,
                        i,
                        h,
                        x,
                    )
                    if self.rates[i] and h == w.extend((), i, self.bands[i]):
                        assert self.tag(i) < self.tag(x), (
                            self.y,
                            self.bands,
                            self.rates,
                            i,
                            h,
                            x,
                        )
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
            for a in m:
                D = mh.degree(a)
                if a % 2:
                    C.append(C[y] + (w.extend((), y, D),) + ((),) * (len(C) - y - 1))
                else:
                    base.append(C, y, D - 1, f[j])
        return w.decode(tuple(C), check=True)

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
            assert self.child(p)[: len(m)] == tuple(
                ((u, mh.H(j, u + k + 1)),) for k, j in enumerate(m)
            )
            D = mh.degree(m[-1])
            assert self.bands[p] < D
            if m[-1] % 2:
                assert self.bands[p] + 1 < D or self.rates[p]
                assert all(h <= (D - 1, ()) for h in gr.strength(self.col(p), u))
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
        d = mh.degree(A[-1]) - 1
        if A[-1] % 2:
            k = max(self.rates[x], len(self.col(x)), 3) + 2
            a = k + n + 2
            old = self.extend(
                x, (tuple((p, (d, ())) for _ in range(a)) + ((p, o.bare),),)
            )
            B = gr.step(old, n)
            assert B < self.B
            C = list(self.S.a)
            C.append(C[x] + (w.extend((), x, d + 1),))
            y = w.step(w.decode(tuple(C), check=True), n, check=False)
            H = self.hats[:-1] + ((A[:-1], j),) * (n + 1)
            levels = self.levels + (0,) * n
            f = self.f + tuple(p + m * i for i in range(1, n + 1))
            rates = self.rates[:-1] + tuple(k + i for i in range(n + 1))
            r = Stage(
                y, d, B, f, levels, H, self.bands[:-1] + (d,) * (n + 1), rates
            ).check(check)
            assert r.real() == w.step(self.real(), n, check=False)
            if check:
                assert reachable(gr.decode(self.B), gr.decode(B))
            return r, "release"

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
        r = Stage(
            y,
            d,
            B,
            f,
            levels,
            H,
            self.bands[:-1] + (d,) * (3 * n + 4),
            self.rates[:-1] + (0,) * (3 * n + 4),
        ).check(check)
        assert r.real() == w.step(self.real(), n, check=False)
        if check:
            assert reachable(gr.decode(self.B), gr.decode(B))
        return r, "open"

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
                    p = s.a[x][c][0][1]
                    floor = (
                        (o.bare,) * 3
                        if self.rates[p] and self.bands[p] == 0
                        else (o.token,)
                    )
                    W = max(W, floor)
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
        rates = self.rates[:x] + (self.rates[c:x] * n if c >= 0 else ())
        z = Stage(y, d, new, f2, lvl, H, bands, rates)
        if c >= 0 and n:
            z = Stage(y, d, z.cut(len(y) - 1), f2, lvl, H, bands, rates)
        if audit:
            z.check(check)
        assert z.real() == w.step(self.real(), n, check=False)
        if check:
            assert reachable(gr.decode(self.B), gr.decode(z.B))
        return z, typ


def enter(rows, n, cert=False):
    m = len(rows)
    d = mh.degree(rows[-1]) - 1
    if rows[-1] % 2:
        y0 = (1, 2, 4)
        A = w.encode(y0)
        y = w.step(w.decode(A + (A[-1] + (w.extend((), 2, d + 1),),)), n, check=False)
        f = tuple(m * i for i in range(n + 3))
        H = (((), 0), ((), 0)) + ((rows[:-1], 1),) * (n + 1)
        levels = (0,) * (n + 3)
        rates = tuple(range(3, n + 6))
        B = ((),)
        for p in f:
            B += tuple(((p, mh.H(a, p + j + 1)),) for j, a in enumerate(rows[:-1]))
            if p != f[-1]:
                B += (((p, (d, ())),) * (n + 8),)
        z = Stage(y, d, B, f, levels, H, (d,) * len(y), rates).check(cert)
        assert z.real() == w.step(mh.raw(rows), n, check=False)
        if cert:
            assert reachable(mh.bform(rows), gr.decode(B))
        return z
    p = 2 * m
    g = 3 * m + 1
    k = 2 * n + 4
    y = [(), (w.extend((), 0, 0),), (w.extend((), 0, 0), w.extend((), 1, 0))]
    bind(y, d, 2, n)
    B = ((),)
    for j in [0, m, 2 * m]:
        B += tuple(((j, mh.H(a, j + k + 1)),) for k, a in enumerate(rows[:-1]))
        if j < 2 * m:
            B += (((j, o.seal(j + m, j, d, k)),),)
    B += build(p, g, d, n)
    f = (0, m, p) + tuple(g - 1 + k for k in range(3 * n + 3))
    levels = (0, 0, 0) + tuple(k for k in reversed(range(n + 1)) for _ in range(3))
    h = (((), 0), ((), 0), (rows[:-1], 1)) + (((), 0),) * (3 * n + 3)
    z = Stage(
        w.decode(tuple(y), check=True), d, B, f, levels, h, (d,) * len(f), (0,) * len(f)
    ).check(cert)
    assert w.step(mh.raw(rows), n, check=False) == z.real()
    if cert:
        assert reachable(mh.bform(rows), gr.decode(B))
    return z
