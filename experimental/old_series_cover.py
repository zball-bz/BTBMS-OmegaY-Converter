"""逐个旧源扫描带材料的直子，核对每一步实付。见 old_root_series.md。"""

from dataclasses import dataclass

from experimental import cnf_upper as cn
from experimental.old_root_series import Series
from experimental.stack_fee_cover import Cover as Base
from experimental.stack_fee_cover import (
    Y,
    bare,
    bt,
    bt_standard,
    channel,
    disp,
    key,
    op,
    reachable,
    token,
    unkey,
    w,
)


@dataclass
class Cover(Base):
    top: Series | None = None
    mats: tuple = ()
    grades: tuple = ()

    def __post_init__(self):
        super().__post_init__()
        assert len(self.mats) == len(self.y)
        self.blocks = {}

    def head(self, s, r):
        if self.mats[r] is None:
            return None
        return w.bad_root(s.a[r])

    def inserted(self, s, r, p):
        # 暂露出一枚独立根
        return (
            s.a[p]
            + (w.extend((), p, 1),)
            + ((),) * (r - p - 1)
            + (w.extend((), s.roots[r], 0),)
        )

    def Bvalue(self, s, r, p):
        a = s.a[: r + 1] + (self.inserted(s, r, p),)
        return w.decode(a, check=True)[-1]

    def real(self):
        wout = []
        for r, k in enumerate(self.mats):
            wout.append(self.y[r])
            if k is not None and k.real():
                p = self.head(self.S, r)
                assert p is not None
                val = self.Bvalue(self.S, r, p)
                wout.extend(a + val - 1 for a in k.real())
        return tuple(wout)

    def word(self, k):
        return k.key

    def D(self, p, x):
        return key(
            self.f[x],
            self.top.D(self.f[x], self.f[p], 2),
        )

    def cold(self, s, p):
        return (
            p + 4 < len(s.a)
            and s.t.get(p + 3) == p + 2
            and s.src[p + 2] == p
            and s.a[p + 4][p + 3]
            and s.a[p + 4][p] == w.extend((), p, 0)
        )

    def shade(self, s, p, r, k=1):
        h = self.word(self.mats[r])
        return op.add(self.base(s, p), h) + (h,) * (k - 1)

    def active(self, s, p, x):
        return next(
            (r for r in range(p + 5, x) if s.a[x][r] and self.head(s, r) == p), None
        )

    def base(self, s, p):
        if p in self.blocks:
            return self.blocks[p]
        u = ()
        for i, h in enumerate(s.a[p]):
            if not h or i == s.roots[p] or h < w.extend((), i, 0):
                continue
            assert self.cold(s, i)
            r = self.active(s, i, p)
            if r is not None:
                u = op.add(u, self.word(self.mats[r]))
            elif h == w.extend((), i, self.grades[i]):
                u = op.add(u, (self.grades[i], ()))
        self.blocks[p] = u
        return u

    def past(self, s, p):
        return self.base(s, p) + (bare,) * int(self.grades[p] == 0)

    def price(self, x, i, h, s=None):
        if s is None:
            s = self.S
        if not h:
            return ()
        p, k = h[0][1:]
        if p == s.roots[x]:
            assert h == w.extend((), p, 0)
            return (bare,)
        if x in s.t:
            g = s.t[x]
            if i > s.src[g]:
                return (bare,)
            return (bare, bare)
        if s is self.S and self.head(s, x) == p:
            assert h == w.extend((), p, self.mats[x].j + 1) and i == p
            return self.shade(s, p, x, 2)
        if k <= self.d:
            if self.cold(s, p):
                r = self.active(s, p, x)
                if r is not None:
                    assert h == w.extend((), p, 0), (self.y, p, x, i, h, r)
                    return self.shade(s, p, r, 1)
                costs = cn.price(h, ((),) * (p + 1), (self.grades[p],))
                u = self.past(s, p)
                for a, b in costs:
                    u = op.add(
                        u, (a // 2, ()) if not a % 2 else op.named(self.f[b], a // 2)
                    )
                return u
            if not k:
                return (self.K(p),)
            return (self.K(p),) + self.vector(h)
        return super().price(x, i, h, s)

    def check(self, cert=False):
        f, s = self.f, self.S
        if self.levels:
            assert len(self.levels) == len(self.y)
            for b in range(1, len(s.a)):
                if not self.cold(s, b):
                    continue
                row = s.a[b]
                assert self.base(s, b) < (self.top.lead(),), ("lead all", self.y, b)
                # 从完整源允许的任意较低查询，必须仍能到达本分量的根。
                j = f[b]
                paths = self.trace(b)
                while j > f[s.roots[b]]:
                    j = next((a for v, a in paths[j] if v >= (self.top.lead(),)), -1)
                assert j == f[s.roots[b]], ("root", self.y, b)

                assert (
                    s.marks.get(b + 2) == b + 1
                    and s.t.get(b + 3) == b + 2
                    and s.a[b + 4][b] == w.extend((), b, 0)
                )
                for i, h in enumerate(row):
                    if not h or h == w.extend((), s.roots[b], 0):
                        continue
                    a, k = h[0][1:]
                    assert k <= self.d and self.cold(s, a), (b, i, a, k, self.y)
                for i in range(b + 5, len(s.a)):
                    assert all(not h for h in s.a[i][b + 1 : b + 5]), (
                        b,
                        i,
                        self.y,
                        s.a[i][b + 1 : b + 5],
                    )
                    if self.head(s, i) == b:
                        assert self.mats[i].j >= self.grades[b] and not any(
                            s.a[i][b + 1 :]
                        ), (self.y, i, b, self.grades)
                    elif s.a[i][b] >= w.extend((), b, 0):
                        assert w.degree(s.a[i][b]) <= self.grades[b], (
                            self.y,
                            i,
                            b,
                            self.grades,
                        )
            for p in range(1, len(s.a)):
                if not self.cold(s, p):
                    continue
                low = w.extend((), p, 0)
                for x in range(p + 5, len(s.a)):
                    r = self.active(s, p, x)
                    if r is not None:
                        assert s.a[x][p] <= low and s.a[x][r] == w.extend(
                            (), s.roots[p], 0
                        ), ("arm", self.y, p, x, r)
                    if self.cold(s, x) and s.a[x][p] >= low:
                        if r is None:
                            assert self.grades[p] <= self.grades[x], (
                                "grade",
                                self.y,
                                p,
                                x,
                                self.grades,
                            )
                        else:
                            assert self.word(self.mats[r]) < self.top.lead(), (
                                "lead",
                                self.y,
                                p,
                                x,
                                r,
                            )
                    if self.head(s, x) == p:
                        for z in range(p + 5, x):
                            if s.a[z][p] >= low:
                                assert (
                                    self.head(s, z) == p
                                    or self.active(s, p, z) is not None
                                )
            for x, p in s.src.items():
                for q, r in s.src.items():
                    if p == r and q < x and s.a[x][q] >= channel(self.d, p, q, 0):
                        assert self.levels[q] == self.levels[x], (
                            self.y,
                            q,
                            x,
                            p,
                            self.levels,
                        )
        for x in range(len(s.a)):
            p = self.head(s, x)
            if p is None:
                assert self.mats[x] is None, (x, self.y, self.mats)
                continue
            assert self.mats[x] is not None and s.path[x] == s.path[p]
            for r in range(p + 5, x):
                if self.head(s, r) == p:
                    assert self.mats[r].key >= self.mats[x].key
            target = self.shade(s, p, x, 2)
            col = self.col(x)
            assert col[0][0] == f[p]
            i = next(i for i, (v, a) in enumerate(self.trace(x)[f[x]]) if v >= target)
            assert all(
                a == f[p] and key(f[x], h) >= self.word(self.mats[x])
                for a, h in col[: i + 1]
            )
            assert all(h >= k for (_, h), (_, k) in zip(col[:i], col[1 : i + 1]))
        for g, q in self.S.marks.items():
            col = self.col(g)
            p = f[s.src[g]]
            x = f[g]
            a = f[q]
            assert col[0] == (a, self.top.D(x, p, 2)) and col[1][0] == a
            if g not in s.groups:
                assert self.J(g) == self.K(s.src[g]), (g, q, self.y, disp(self.B))
            else:
                Z = self.J(g)
                assert self.K(s.src[g]) < Z <= self.D(s.src[g], g), (
                    g,
                    self.levels[g],
                    Z,
                    self.D(s.src[g], g),
                )
        for t, g in s.t.items():
            col = self.col(t)
            p = f[s.src[g]]
            x = f[t]
            assert col[0] == (f[g], bare) and all(b == p for b, h in col[1:])
            for j in range(t + 1, len(s.a)):
                if not s.a[j][t]:
                    break
                own = s.src[g]
                z = s.a[j][own]
                if not z or z == w.extend((), s.roots[j], 0):
                    continue
                r, k = z[0][1:]
                assert self.cold(s, r) and k <= self.d, (
                    r,
                    k,
                    t,
                    own,
                    j,
                    self.y,
                    s.a[j],
                )
                assert self.price(j, own, z) <= (bt.strength(col, x))
        for q, gs in s.owners.items():
            fees = [self.J(g) for g in gs]
            assert fees == sorted(fees, reverse=True)
        for x, C in enumerate(s.a):
            if self.top.short and x >= 5 and self.cold(s, x - 4):
                continue
            paths = self.trace(x)
            if any(C) and x not in s.t:
                assert any(h != bare for p, h in self.col(x)), (x, self.y, self.col(x))
            if x not in s.t:
                line = sorted(
                    {h: self.price(x, i, h) for i, h in enumerate(C) if h}.items()
                )
                assert all(a[1] < b[1] for a, b in zip(line, line[1:])), (
                    x,
                    self.y,
                    line,
                )
            for i, h in enumerate(C):
                if not h:
                    continue
                P = self.price(x, i, h)
                assert s.path[x][: len(s.path[i])] == s.path[i]
                j = f[x]
                while j > f[i]:
                    j = next((u for v, u in paths[j] if v >= P), -1)
                if j != f[i]:
                    print("bad", x, i, h, P, self.y, self.f, disp(self.B)[:450])
                    raise ArithmeticError("missing BT path")
        if cert:
            assert bt_standard(bt.decode(self.B)), disp(self.B)[:450]
        return self

    def cut(self, x, col=None):
        """截至位置 x，必要时重写到给出的列。"""

        def go(forest, start, path):
            if not path:
                i = self.f[x] - start
                c = forest[i] if col is None else col
                return forest[:i] + (c,)
            i = self.f[path[0]] - start
            a, b = forest[i][:2]
            p, (d, v) = b
            seg = go(v, start + i + 1, path[1:])
            return forest[:i] + ((a, (p, (d, seg))),)

        if self.top.short and x >= 5 and self.cold(self.S, x - 4) and col is None:
            return self.cut(x - 2)
        return go(self.B, 0, self.S.path[x])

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
            and Q[t][0] == self.d
            and Q[t][1]
            and (
                len(Q[t][1][0]) > 2 or len(Q[t][1][0]) > 1 and Q[t][1][0][1][1] != bare
            )
        ):
            h = Q[t]
            assert h in {self.J(g) for g in self.S.groups}, (h, Q, x, bare)
            # 首个需补的非空材料字。先写成末尾有一裸宿主的可重复版本。
            d, segment = unkey(X, h)
            anchor = self.cut(x, out + ((p, (d, segment + (((X, bare),),))),))
            assert anchor <= self.B and bt_standard(bt.decode(anchor)), (
                "bad transfer",
                disp(anchor)[:600],
                self.y,
            )
        out += tuple((p, unkey(X, h)) for h in Q[t:]) + ((P, bare),)
        assert bt.strength(out[:-1], X) == Q
        return self.cut(x, out)

    def wake(self):
        s = self.S
        x = len(s.a) - 1
        p = x - 4
        g = x - 2
        assert self.cold(s, p)
        y = self.f[g]
        v = y + 1
        k = self.grades[p]
        z = op.add(self.base(s, p), (k, ())) + ((k, ()),) * 4
        row = ((y, bare),) + tuple((self.f[p], unkey(v, h)) for h in z)
        nxt = ((v, (self.d, (((v + 1, bare), (v, bare)),))),)
        J = (self.d, (row, nxt))
        full = self.D(p, g)
        assert key(y, J) < full
        A = self.cut(g, (self.col(g)[0], (self.f[g - 1], J)))
        assert A < self.B
        return Cover(
            self.y,
            self.d,
            A,
            self.f,
            self.levels,
            self.lev,
            self.top,
            self.mats,
            self.grades,
        )

    def move(self, n, *, check=False, audit=True):
        x = len(self.y) - 1
        if self.top.short and x >= 5 and self.cold(self.S, x - 4):
            z = self.wake()
            if check:
                assert bt_standard(bt.decode(z.B)), ("invalid fresh", z.y)
                assert reachable(bt.decode(self.B), bt.decode(z.B))
            return z._move(n, check=check, audit=audit)
        return self._move(n, check=check, audit=audit)

    def _move(self, n, *, check=False, audit=True):
        f, s, d = self.f, self.S, self.d
        x = len(f) - 1
        assert x >= 0
        if self.mats[x] is not None and self.mats[x].real():
            p = self.head(s, x)
            hidden, kind = self.mats[x].move(n, check=check, audit=audit)
            assert hidden.B < self.mats[x].B
            V = self.word(hidden)
            if self.mats[x].real()[-1] != 1:
                q = op.add(self.base(s, p), V) + (V,)
                new = self.cut(x, tuple((f[p], unkey(f[x], h)) for h in q))
                z = Cover(
                    self.y,
                    d,
                    new,
                    f,
                    self.levels,
                    self.lev,
                    self.top,
                    self.mats[:-1] + (hidden,),
                    self.grades,
                )
                assert z.B < self.B
                assert z.real() == w.step(self.real(), n, check=False), (
                    self.y,
                    n,
                    z.y,
                    z.real(),
                    w.step(self.real(), n, check=False),
                )
                if audit:
                    z.check(check)
                if check:
                    assert reachable(bt.decode(self.B), bt.decode(z.B))
                return z, "inside/" + kind
            exposed = self.y + (self.Bvalue(s, x, p),)
            y = w.step(exposed, n, check=False)
            q = op.add(self.base(s, p), V) + (V,) * (n + 2)
            cap = self.cut(
                x, tuple((f[p], unkey(f[x], h)) for h in q) + ((f[p], bare),)
            )
            if check:
                assert bt_standard(bt.decode(cap))
                assert reachable(bt.decode(self.B), bt.decode(cap))
            B = bt.step(cap, n * 2 + 1)
            L = f[x] - f[p]
            f2 = f + tuple(
                f[i] + 2 * j * L for j in range(1, n + 1) for i in range(p, x + 1)
            )
            lvl = self.levels + self.levels[p:] * n
            M = self.mats[:-1] + (hidden,)
            M = M + M[p:] * n
            K = self.grades + self.grades[p:] * n
            z = Cover(y, d, B, f2, lvl, self.lev, self.top, M, K)
            z = Cover(y, d, z.cut(len(y) - 1), f2, lvl, self.lev, self.top, M, K)
            assert z.B < self.B
            assert z.real() == w.step(self.real(), n, check=False), (
                self.y,
                self.mats,
                n,
                z.y,
                z.real(),
                w.step(self.real(), n, check=False),
            )
            if audit:
                z.check(check)
            return z, "material" if n else "material0"
        y = w.step(self.y, n, check=False)
        c = w.bad_root(s.a[x])
        cap = None
        if x in s.t:
            g = s.t[x]
            assert c == s.marks[g]
            q = f[c]
            z = f[g]
            p = s.src[g]
            prev = self.col(g)[1][1][1][: f[x] - z - 1]
            J = (d, prev) if prev else unkey(z, self.K(p))
            cut = self.col(g)[:1] + ((q, J),)
            if n:
                cap = self.cut(g, cut + ((q, bare),))
                new = bt.step(cap, n * 2 + 1)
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
            s2 = Y(y, d)
            X = f[x]
            a = f[c]
            gap = X - a
            f2 = f[:x] + tuple(
                f[i] + j * gap for j in range(1, n + 1) for i in range(c, x)
            )
            if x in s.marks:
                cap = self.cut(x, self.col(x)[:1] + ((a, bare),))
                typ = "mark"
            else:
                z = s.a[x][c]
                if self.head(s, x) == c:
                    W = self.shade(s, c, x, 1)
                else:
                    W = max(
                        (self.price(x, i, s2.a[x][i], s2) for i in range(c, x)),
                        default=(),
                    )
                if (
                    self.head(s, x) != c
                    and z != w.extend((), s.roots[x], 0)
                    and self.price(x, c, z) > (token,)
                ):
                    W = max(W, (token,))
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
            new = bt.step(cap, n)
        assert new < self.B
        if check and cap:
            assert bt_standard(bt.decode(cap)), (
                "bad cap",
                typ,
                disp(cap)[:650],
                self.y,
                n,
            )
            assert reachable(bt.decode(self.B), bt.decode(cap)), (
                "unreachable",
                disp(cap)[:650],
            )
        lvl = self.levels[:x] + (self.levels[c:x] * n if c >= 0 else ())
        M = self.mats[:x] + (self.mats[c:x] * n if c >= 0 else ())
        K = self.grades
        if n and self.head(s, x) == c:
            K = K[:c] + (self.mats[x].j,) + K[c + 1 :]
        K = K[:x] + (K[c:x] * n if c >= 0 else ())
        z = Cover(y, d, new, f2, lvl, self.lev, self.top, M, K)
        if c >= 0 and n:
            z = Cover(y, d, z.cut(len(y) - 1), f2, lvl, self.lev, self.top, M, K)
        assert z.B < self.B
        assert z.real() == w.step(self.real(), n, check=False), (
            self.y,
            self.mats,
            n,
            z.y,
            z.real(),
            w.step(self.real(), n, check=False),
        )
        if audit:
            if n and c >= 0:
                for i in range(c, x):
                    if self.cold(s, i):
                        for j in range(n):
                            p = i + (j + 1) * (x - c)
                            if z.cold(z.S, p) and z.past(z.S, p) != self.past(s, i):
                                assert self.head(s, x) == c
            z.check(check)
        return z, typ

    def start_two(self, n, *, check=False):
        x = len(self.y) - 1
        p = 1
        L = self.f[x] - self.f[p]
        y = w.step(self.y + (self.mats[x].j + 7,), n, check=False)
        h = self.mats[x].at(self.f[x])
        cap = self.cut(x, ((self.f[p], h),) * 3 + ((self.f[p], bare),))
        if check:
            assert bt_standard(bt.decode(cap)) and reachable(
                bt.decode(self.B), bt.decode(cap)
            )
        b = bt.step(cap, 2 * n + 1)
        f2 = self.f + tuple(
            self.f[i] + 2 * j * L for j in range(1, n + 1) for i in range(p, x + 1)
        )
        lvl = self.levels + self.levels[p:] * n
        M = self.mats + self.mats[p:] * n
        K = self.grades + self.grades[p:] * n
        z = Cover(y, self.d, b, f2, lvl, self.lev, self.top, M, K)
        v = Cover(y, self.d, z.cut(len(y) - 1), f2, lvl, self.lev, self.top, M, K)
        return v.check(check)


def build(t: Series, *, check=False):
    shape = t.seq
    r = len(shape)
    g = t.seq[-1].j
    ys = tuple(c.j + 5 for c in shape)
    y = tuple(t.raw()[:6]) + ys
    f = (0, 1, 2, 3, 4, 5) + tuple(range(4, 4 + r))
    levels = (-2,) + (2,) * (5 + r)
    M = (None,) * 6 + shape
    K = (g,) * len(y)
    B = t.initial()
    z = Cover(y, t.d, B, f, levels, g, t, M, K)
    z.check(check)
    if check:
        assert reachable(bt.decode(t.bound()), bt.decode(B))
    return z
