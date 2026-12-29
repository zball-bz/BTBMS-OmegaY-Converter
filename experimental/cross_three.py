"""三裸转父，候选配对及其原始 Y 上界。"""

from dataclasses import dataclass

from experimental import m_open as o
from experimental import pure_siblings as ps
from experimental import pure_siblings_cover as base
from full import grades as gr
from full import weak_y as w
from full.embedding import bt_standard
from full.normal_y import normalize
from low.native_bt import reachable

Table = base.Table


def unit(D):
    return ps.unit(D)


def raw(D):
    return (1, 2, 4) + unit(D) + (D + 12,)


def bt(D):
    return ((), ((0, (D, ())),), ((1, gr.BARE), (0, gr.BARE), (0, gr.BARE)))


def expand(A, x, d, s):
    q = len(A) - 1
    p = x
    H = w.extend((), p, d + 1)
    L = w.extend((), max(i for i, a in enumerate(A) if not any(a)), 0)
    S = w.extend((), s, 0)
    a = A[p]
    gap = ((),) * (q - 1 - p)
    assert A[q] == a + (H,) + gap
    A.append(A[q] + (H,))
    F = w.extend((), p, d) if d else H
    A.append(a + (F,) + gap + (w.extend(H, q, 1) if d else H, L))
    A.append(tuple(min(h, S) for h in a) + (S,) + gap + (S, L, L))


@dataclass
class Stage(base.Stage):
    credit: tuple = ()
    low: tuple = ()
    cutoff: int = 0

    def real(self):
        out = []
        f = []
        for i, a in enumerate(self.S.a):
            c = [()] * len(out)
            f.append(len(out))
            for k, h in enumerate(a):
                c[f[k]] = base.shift(h, f)
            out.append(tuple(c))
            if self.credit[i]:
                s = self.credit[i] - 1
                p = self.S.src[i]
                expand(out, f[p], self.d, f[s])
        return w.decode(tuple(out), check=True)

    def price(self, x, i, h, s=None):
        if not h:
            return ()
        s = self.S if s is None else s
        a = h[0][1]
        if a == s.roots[x]:
            return (o.bare,)
        if self.low[a]:
            assert len(h) == 2 and h[0][2] == 0
            return (o.bare, o.bare)
        if (x not in s.t or i <= s.src[s.t[x]]) and h[0][2] <= self.cutoff:
            if self.cutoff:
                cost = o.cn.price(h, ((),) * (a + 1), (self.cutoff,))
                tail = tuple(
                    (v // 2, ()) if v % 2 == 0 else o.named(self.f[q], v // 2)
                    for v, q in cost
                )
                return (self.K(a),) + tail
            return (self.K(a),)
        return super().price(x, i, h, s)

    def check(self, cert=False):
        if self.y:
            assert self.B == self.cut(len(self.y) - 1)
        for q, v in enumerate(self.credit):
            if not v:
                continue
            s = v - 1
            p = self.S.src[q]
            assert p > s and self.low[s] and self.S.a[p][s] == w.extend((), s, 0)
            assert all(
                not t or t == w.extend((), self.S.roots[s], 0) for t in self.S.a[s]
            )
            assert all(
                not t[q] or t[q] == w.extend((), self.S.roots[q], 0)
                for t in self.S.a[q + 1 :]
            )
            assert self.col(q) == ((self.f[p], (self.d + 1, ())),)
            assert gr.strength(self.col(p), self.f[p]) < (self.K(p),), (
                q,
                p,
                self.y,
                self.f,
                self.col(p),
            )
        self.real()
        if cert:
            assert bt_standard(gr.decode(self.B))
        for q in self.S.marks:
            p = self.S.src[q]
            assert self.col(q)[0] == (
                self.f[self.S.marks[q]],
                o.seal(self.f[q], self.f[p], self.d, self.level(q) + 2),
            )
        for x, a in enumerate(self.S.a):
            for i, h in enumerate(a):
                if not h:
                    continue
                k = self.f[x]
                P = self.price(x, i, h)
                while k > self.f[i]:
                    k = next((j for v, j in self.trace(x)[k] if v >= P), -1)
                assert k == self.f[i], (
                    x,
                    i,
                    h,
                    P,
                    self.y,
                    self.f,
                    o.disp(self.B)[:300],
                )
        return self

    def run(self, n, check=False):
        if not self.credit[-1]:
            return self.one(n, check=check)
        s = self.credit[-1] - 1
        q = len(self.y) - 1
        p = self.S.src[q]
        d = self.d
        f = self.f[q]
        tail = base.build(self.f[p], f + 1, d, n)

        def bind(R, z, path):
            if not path:
                return R[: f - z] + tail
            m = self.f[path[0]]
            c, (v, (k, w)) = R[m - z][:2]
            return R[: m - z] + ((c, (v, (k, bind(w, m + 1, path[1:])))),)

        B = bind(self.B, 0, self.S.path[q])
        A = list(self.S.a)
        expand(A, p, d, s)
        y = w.step(w.decode(tuple(A)), n, check=False)
        f = self.f[:q] + tuple(f + i for i in range(3 * n + 3))
        levels = self.levels[:q] + tuple(
            j for j in reversed(range(n + 1)) for _ in range(3)
        )
        tags = self.credit[:q] + (0,) * (3 * n + 3)
        low = self.low[:q] + (False,) * (3 * n + 3)
        z = Stage(
            y,
            d,
            B,
            f,
            levels,
            (((), 0),) * len(y),
            (d,) * len(y),
            tags,
            low,
            self.cutoff,
        ).check(check)
        assert z.real() == w.step(self.real(), n, check=False)
        if check:
            assert reachable(gr.decode(self.B), gr.decode(B))
        return z, "open"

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
                    bb = s.a[x][c][0][1]
                    W = max(W, (o.bare,) if self.low[bb] else (o.token,))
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
        tags = self.credit[:x]
        low = self.low[:x]
        if n and c >= 0:
            tags += tuple(
                (t + (x - c) * v if t and t - 1 >= c else t)
                for v in range(1, n + 1)
                for t in self.credit[c:x]
            )
            low += self.low[c:x] * n
        z = Stage(y, d, new, f2, lvl, H, bands, tags, low, self.cutoff)
        if c >= 0 and n:
            z = Stage(
                y, d, z.cut(len(y) - 1), f2, lvl, H, bands, tags, low, self.cutoff
            )
        if audit:
            z.check(check)
        assert z.real() == w.step(self.real(), n, check=False)
        if check:
            assert reachable(gr.decode(self.B), gr.decode(z.B))
        return z, typ


def enter(D, n, cert=False):
    d = D - 1
    L = w.extend((), 0, 0)
    S = w.extend((), 1, 0)
    C = [(), (L,), (L, S)]
    for i in range(n + 1):
        p = len(C) - 1
        C.append(C[p] + (w.extend((), p, D),))
        if i != n:
            C.append(C[p] + (S, L))
    y = w.decode(tuple(C), check=True)
    f = (0, 2) + tuple(range(4, 4 + 2 * n + 2))
    B = gr.step(bt(D), n + 2)
    tags = (0, 0) + (0, 2) * (n + 1)
    low = (False, True) + (False,) * (len(y) - 2)
    z = Stage(
        y, d, B, f, (0,) * len(y), (((), 0),) * len(y), (d,) * len(y), tags, low
    ).check(cert)
    assert z.real() == w.step(raw(D), n, check=False)
    if cert:
        assert reachable(gr.decode(bt(D)), gr.decode(B))
    return z


def strong(D, j):
    if not 1 <= j <= D:
        raise ValueError
    d = D - 1
    K = (d, (((2, o.bare), (0, o.bare)),))
    return (
        (),
        ((0, (D, ())),),
        ((1, o.bare), (0, K)) + (((0, (j - 1, ())),) if j > 1 else ()) + ((0, o.bare),),
    )


def high(D, j):
    if j < 1 or j > D:
        raise ValueError
    return raw(D)[:-1] + (D + 12 + j,)


def arm_enter(D, j, n, cert=False):
    d = D - 1
    L = w.extend((), 0, 0)
    S = w.extend((), 1, 0)
    C = [(), (L,), (L, S)]
    for i in range(n + 1):
        p = len(C) - 1
        C.append(C[p] + (w.extend((), p, D),))
        if i != n:
            C.append(C[p] + (w.extend((), p, j - 1), L))
    y = w.decode(tuple(C), check=True)
    f = (0, 2) + tuple(range(4, 4 + 2 * n + 2))
    B = gr.step(strong(D, j), n + 2)
    tags = (0, 0) + (0, 2) * (n + 1)
    low = (False, True) + (False,) * (len(y) - 2)
    z = Stage(
        y, d, B, f, (0,) * len(y), (((), 0),) * len(y), (d,) * len(y), tags, low, j - 1
    ).check(cert)
    assert z.real() == w.step(high(D, j), n, check=False)
    if cert:
        assert reachable(gr.decode(strong(D, j)), gr.decode(B))
    return z


def standards(D, j):
    if type(D) != int or D < 1 or type(j) != int or not 0 <= j <= D:
        raise ValueError
    return normalize(high(D, j) if j else raw(D)), gr.decode(
        strong(D, j) if j else bt(D)
    )


def branch(D, j, n, cert=False):
    if type(n) != int or n < 0:
        raise ValueError
    return arm_enter(D, j, n, cert) if j else enter(D, n, cert)
