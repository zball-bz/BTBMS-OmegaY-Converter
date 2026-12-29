"""三槽测试。"""

from collections import Counter
from random import Random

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
from experimental.triplet import D, raw, rep


class Cover(Base):
    stride = 3

    def D(self, p, x):
        return key(
            self.f[x], D(self.f[x], self.f[p], self.d, self.stride * self.levels[x] + 2)
        )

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
            if i <= s.src[g]:
                return (bare, bare)
        if self.levels[p] < 0:
            assert not k
            return (bare, bare)
        if not k:
            return (self.K(p),)
        if k <= self.d:
            return (self.K(p),) + self.vector(h)
        return super().price(x, i, h, s)

    def check(self, cert=False):
        f, s = self.f, self.S
        if self.levels:
            assert len(self.levels) == len(self.y)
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
                col[0] == (a, D(x, p, self.d, self.stride * self.levels[g] + 2))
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
            assert col == ((f[g], bare),) + ((p, bare),), (t, g, col)
        for q, gs in s.owners.items():
            fees = [self.J(g) for g in gs]
            assert fees == sorted(fees, reverse=True)
        for x, C in enumerate(s.a):
            paths = self.trace(x)
            if any(C) and x not in s.t:
                assert any(h != bare for p, h in self.col(x)), (x, self.y, self.col(x))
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
            and len(Q[t][1][0]) > 1
            and Q[t][1][0][1][1] != bare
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
            if len(prev) == 1:
                prev += (((z, bare),),)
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
                if (
                    s.a[x][c] != w.extend((), s.roots[x], 0)
                    and self.levels[s.a[x][c][0][1]] >= 0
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
            new = bt.step(cap, n + 1)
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
        z = type(self)(y, d, new, f2, lvl, self.lev)
        if c >= 0 and n:
            z = type(self)(y, d, z.cut(len(y) - 1), f2, lvl, self.lev)
        if y and len(y) - 1 in z.S.t:
            g = z.S.t[len(y) - 1]
            if z.J(g) == z.K(z.S.src[g]):
                c = z.col(g)[:2]
                a, (l, v) = c[1]
                z = type(self)(
                    y,
                    d,
                    z.cut(g, c[:1] + ((a, (l, v + (((z.f[g], bare),),))),)),
                    f2,
                    lvl,
                    self.lev,
                )
        assert z.B < self.B
        if audit:
            z.check(check)
        return z, typ


def make(d, n):
    y = w.step(raw(d), n, check=False)
    levels = (-2, -1) + tuple(j for j in reversed(range(n + 1)) for _ in range(5))
    return Cover(y, d, rep(d, n), tuple(range(len(y))), levels, 0).check(True)


def sample(d, N=100, nmax=3, seed=741, factory=make):
    rng = Random(seed + d)
    stats = Counter()
    cache = {}
    for repn in range(N):
        j = rng.randrange(nmax + 1)
        if j not in cache:
            cache[j] = factory(d, j)
        s = cache[j]
        hist = []
        for step in range(50):
            if not s.y:
                break
            n = rng.choice([0, 0, 0, 0, 1, 1, 2])
            if len(s.y) > 22 or s.y[-1] > 10**6:
                n = 0
            hist.append(n)
            try:
                s, kind = s.move(n, check=repn % 30 == 0)
            except:
                print("bad", d, j, hist, s.y, s.f, op.disp(s.B)[:420], flush=True)
                raise
            stats[kind] += 1
    return stats


if __name__ == "__main__":
    import sys

    print(sample(*map(int, sys.argv[1:])))
