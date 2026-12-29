"""逐个旧源扫描带材料的直子，核对每一步实付。见 old_root_tree.md。"""

from collections import Counter
from dataclasses import dataclass
from random import Random

from experimental import cnf_upper as cn
from experimental.old_root_tree import D, Leaf, grade, letter, lift_y, rep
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
    top: tuple = ()
    mats: tuple = ()

    def __post_init__(self):
        super().__post_init__()
        assert len(self.mats) == len(self.y)
        self.blocks = {}

    def head(self, s, r):
        if r < 6:
            return None
        return next(
            (
                p
                for p in range(1, r - 4)
                if s.a[r][p] == w.extend((), p, self.lev + 1)
                and self.cold(s, p)
                and not any(s.a[r][p + 1 :])
            ),
            None,
        )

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
        return key(0, letter(0, self.lev, k))

    def D(self, p, x):
        return key(
            self.f[x],
            D(self.f[x], self.f[p], self.d, self.levels[x], self.lev, self.top),
        )

    def cold(self, s, p):
        return (
            p + 4 < len(s.a)
            and s.t.get(p + 3) == p + 2
            and s.src[p + 2] == p
            and s.a[p + 4][p + 3]
            and s.a[p + 4][p] == w.extend((), p, 0)
        )

    def idx(self, p):
        return (self.levels[1] - self.levels[p]) // 2

    def shade(self, s, p, r, k=1):
        h = self.word(self.mats[r].B)
        return op.add(self.base(s, p), h) + (h,) * (k - 1)

    def active(self, s, p, x):
        z = w.extend((), p, self.lev + 1)
        return next((r for r in range(p + 5, x) if s.a[x][r] and s.a[r][p] == z), None)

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
                u = op.add(u, self.word(self.mats[r].B))
            elif h == w.extend((), i, self.lev):
                u = op.add(u, (self.lev, ()))
        self.blocks[p] = u
        return u

    def past(self, s, p):
        return self.base(s, p) + ((self.lev, ()),) * int(self.lev == 0)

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
        if x > p + 4 and self.cold(s, p) and k == self.lev + 1:
            assert h == w.extend((), p, self.lev + 1) and i == p
            return self.shade(s, p, x, 2)
        if k <= self.d:
            if self.cold(s, p):
                r = self.active(s, p, x)
                if r is not None:
                    assert h == w.extend((), p, 0), (self.y, p, x, i, h, r)
                    return self.shade(s, p, r, 1)
                costs = cn.price(h, ((),) * (p + 1), (self.lev,))
                return self.past(s, p) + tuple(
                    (a // 2, ()) if not a % 2 else op.named(self.f[b], a // 2)
                    for a, b in costs
                )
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
                assert self.base(s, b) < (self.word(self.top),) * (self.idx(b) + 1)

                assert (
                    s.marks.get(b + 2) == b + 1
                    and s.t.get(b + 3) == b + 2
                    and s.a[b + 4][b] == w.extend((), b, 0)
                )
                for i, h in enumerate(row):
                    if not h or h == w.extend((), s.roots[b], 0):
                        continue
                    a, k = h[0][1:]
                    assert k <= self.lev and self.cold(s, a), (b, i, a, k, self.y)
                for i in range(b + 5, len(s.a)):
                    assert all(not h for h in s.a[i][b + 1 : b + 5]), (
                        b,
                        i,
                        self.y,
                        s.a[i][b + 1 : b + 5],
                    )
                    if s.a[i][b] > w.extend((), b, self.lev):
                        assert s.a[i][b] == w.extend((), b, self.lev + 1) and not any(
                            s.a[i][b + 1 :]
                        ), (self.y, b, i, s.a[i])

            for p in range(1, len(s.a)):
                if not self.cold(s, p):
                    continue
                unit = w.extend((), p, self.lev + 1)
                low = w.extend((), p, 0)
                for x in range(p + 5, len(s.a)):
                    r = self.active(s, p, x)
                    if r is not None:
                        assert s.a[x][p] <= low and s.a[x][r] == w.extend(
                            (), s.roots[p], 0
                        ), ("arm", self.y, p, x, r)
                    if self.cold(s, x) and s.a[x][p] >= low:
                        assert self.idx(p) <= self.idx(x), ("index", self.y, p, x)
                    if s.a[x][p] == unit:
                        for z in range(p + 5, x):
                            if s.a[z][p] >= low:
                                assert (
                                    s.a[z][p] == unit
                                    or self.active(s, p, z) is not None
                                ), ("root children", self.y, p, z, x)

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
                    assert self.mats[r].B >= self.mats[x].B
            target = self.shade(s, p, x, 2)
            col = self.col(x)
            assert col[0][0] == f[p]
            i = next(i for i, (v, a) in enumerate(self.trace(x)[f[x]]) if v >= target)
            assert all(
                a == f[p] and key(f[x], h) >= self.word(self.mats[x].B)
                for a, h in col[: i + 1]
            )
            assert all(h >= k for (_, h), (_, k) in zip(col[:i], col[1 : i + 1]))
        for g, q in self.S.marks.items():
            col = self.col(g)
            p = f[s.src[g]]
            x = f[g]
            a = f[q]
            assert (
                col[0] == (a, D(x, p, self.d, self.levels[g], self.lev, self.top))
                and col[1][0] == a
            )
            if g not in s.groups:
                assert self.J(g) == self.K(s.src[g]), (g, q, self.y, disp(self.B))
            else:
                Z = self.J(g)
                assert self.K(s.src[g]) < Z < self.D(s.src[g], g), (
                    g,
                    self.levels[g],
                    Z,
                    self.D(s.src[g], g),
                )
        for t, g in s.t.items():
            col = self.col(t)
            p = f[s.src[g]]
            x = f[t]
            assert col == ((f[g], bare),) + ((p, letter(x, self.lev, self.top)),) * (
                self.levels[g] - 1
            ), (t, g, col)
            for j in range(t + 1, len(s.a)):
                if not s.a[j][t]:
                    break
                own = s.src[g]
                z = s.a[j][own]
                if not z or z == w.extend((), s.roots[j], 0):
                    continue
                r, k = z[0][1:]
                assert self.cold(s, r) and k <= self.lev, (
                    r,
                    k,
                    t,
                    own,
                    j,
                    self.y,
                    s.a[j],
                )
                assert self.price(j, own, z) < (self.word(self.top),) * (
                    self.levels[g] - 1
                )
        for q, gs in s.owners.items():
            fees = [self.J(g) for g in gs]
            assert fees == sorted(fees, reverse=True)
        for x, C in enumerate(s.a):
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

    def move(self, n, *, check=False, audit=True):
        f, s, d = self.f, self.S, self.d
        x = len(f) - 1
        assert x >= 0
        if self.mats[x] is not None and self.mats[x].real():
            p = self.head(s, x)
            hidden, kind = self.mats[x].move(n, check=check, audit=audit)
            assert hidden.B < self.mats[x].B
            V = self.word(hidden.B)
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
            z = Cover(y, d, B, f2, lvl, self.lev, self.top, M)
            z = Cover(y, d, z.cut(len(y) - 1), f2, lvl, self.lev, self.top, M)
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
                W = max(
                    (self.price(x, i, s2.a[x][i], s2) for i in range(c, x)), default=()
                )
                z = s.a[x][c]
                if self.cold(s, c) and z == w.extend((), c, self.lev + 1) and x > c + 4:
                    W = max(W, self.shade(s, c, x, 1))
                elif z != w.extend((), s.roots[x], 0) and self.price(x, c, z) > (
                    token,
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
        z = Cover(y, d, new, f2, lvl, self.lev, self.top, M)
        if c >= 0 and n:
            z = Cover(y, d, z.cut(len(y) - 1), f2, lvl, self.lev, self.top, M)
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
                                assert s.a[x][c] == w.extend(
                                    (), c, self.lev + 1
                                ) and self.cold(s, c)
            z.check(check)
        return z, typ


def make(d, n, k=None, label=None, *, check=False):
    k = grade(d, k)
    if label is None:
        label = Leaf(())
    y = w.step(lift_y(d, k, (1,)), n, check=False)
    f = (0,) + tuple(1 + 4 * j + i for j in range(n + 1) for i in (0, 1, 2, 3, 4, 3))
    levels = (-2,) + tuple(3 * n - 2 * i + 5 for i in range(n + 1) for _ in range(6))
    M = (None,) + ((None,) * 5 + (label,)) * (n + 1)
    v = Cover(y, d, rep(d, n, k, label.B), f, levels, k, label.B, M).check(check)
    assert v.real() == w.step(lift_y(d, k, label.real() + (1,)), n, check=False)
    return v


def examples(r):
    if r >= 0:
        return Leaf((1,) * r)
    u = [(1, 2), (1, 2, 2, 1), (1, 2, 4), (1, 2, 5, 8), (1, 2, 5, 8, 10)]
    return Leaf(u[-1 - r])


def sample(d, N=100, nmax=3, seed=741, k=None, r=3):
    rng = Random(seed + d)
    stats = Counter()
    cache = {}
    for repn in range(N):
        j = rng.randrange(nmax + 1)
        if j not in cache:
            cache[j] = make(d, j, k, examples(r), check=True)
        s = cache[j]
        hist = []
        for step in range(50):
            if not s.y:
                break
            n = rng.choice([0, 0, 0, 0, 1, 1, 2])
            if len(s.y) > 32 or s.y[-1] > 10**6 or (r < 0 and len(s.real()) > 24):
                n = 0
            hist.append(n)
            try:
                s, kind = s.move(n, check=repn % 25 == 0)
            except Exception:
                print("bad", d, j, hist, s.y, s.f, op.disp(s.B)[:420], flush=True)
                raise
            stats[kind] += 1
    return stats


if __name__ == "__main__":
    import sys

    print(sample(*map(int, sys.argv[1:])))
