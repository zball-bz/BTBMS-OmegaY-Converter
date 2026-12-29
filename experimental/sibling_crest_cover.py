"""同一组的三类末叶与移动后保留的高位置。"""

from __future__ import annotations

from dataclasses import dataclass

from experimental.fork_neighbor_checks import val
from experimental.fork_rows_cover import cn, o, word, write
from experimental.sibling_cover import compact, moved
from experimental.sibling_crest import Crest as Signed
from experimental.sibling_sign import B, one
from full import grades as gr
from full import raw_steps as raw
from full import weak_y as w
from full.embedding import bt_standard
from low.native_bt import reachable


def high(z, p):
    return gr.strength(z.main(p, p + 1), p + 1)


def open_b(z, i, p, x, f, n):
    if z.phase(i) == "-":
        count = 3 + len(f[x]) + len(f) * (n + 1)
        F = gr.step(f, count)
        f = F[:-1] + (F[-1][:-1] + ((x, B),),)
    return gr.step(f, n)


@dataclass
class State:
    z: Signed
    full: tuple
    tags: dict
    pos: tuple
    f: tuple

    def projection(self):
        z = self.z
        hidden = {
            g + i
            for g, (_, (_, c)) in self.tags.items()
            if c >= 0
            for i in range(1, c + 1)
        }
        self.a, self.raw, self.index = compact(self.full, hidden)
        self.users = {
            self.index[g]: (self.index[p], j, c) for g, (p, (j, c)) in self.tags.items()
        }
        assert len(self.a) == len(self.pos)
        self.active = {}
        self.before = {}
        self.rates = {}
        d = z.d
        for i, c in enumerate(self.a):
            pre = ()
            n = 0
            for p, v in enumerate(c):
                H = one(p, d + 1)
                active = v == H or any(
                    c[g] and self.a[g][p] == H for g in range(p + 1, i)
                )
                self.active[p, i] = active
                self.before[p, i] = pre + word((d,) * n)
                if active and v and v[0][1] == p:
                    pre = val(d, 0, self.pos[p])
                    n = 0
                if v == one(p, d):
                    n += 1
                if v != H:
                    continue
                assert self.users[i][0] == p
                j, k0 = self.users[i][1:]
                beta = []
                for g in range(p + 1, i):
                    if c[g] < z.price(p, g, 0):
                        continue
                    assert self.a[g][p] == H
                    t = w.degree(c[g])
                    assert c[g] == z.price(p, g, t)
                    while beta and beta[-1] < t:
                        beta.pop()
                    beta.append(t)
                if k0 < 0:
                    top = z.inner[:j]
                    b = z.inner[j]
                    role = "+"
                else:
                    top = z.inner
                    K = z.labels[k0][0]
                    role = z.phase(k0)
                    b = K - int(role != "+")
                assert tuple(beta[: len(top)]) == top, (z, j, k0, beta, top)
                rest = beta[len(top) :]
                if role == "-":
                    power = sum(x == b for x in rest)
                    top = top + (b,) * power
                    rest = rest[power:]
                assert not rest or rest[0] < b, (z, j, k0, rest, b)
                self.rates[i] = (top, b)

    def cost(self, x, h):
        if not h:
            return ()
        p, u = h[0][1:]
        z = self.z
        d = z.d

        def poly(a, b):
            v = cn.price(a, ((),) * len(self.a), (b,))
            return tuple(
                o.named(self.pos[i], t // 2) if t % 2 else (t // 2, ()) for t, i in v
            )

        P = self.pos[p]
        if len(h) == 2:
            if u <= d:
                return val(d, u, P)
            parent, _, k = self.users[x]
            assert parent == p
            A = val(d, d, P) + word(z.inner)
            if k < 0:
                return A
            if k or not z.hidden:
                return high(z, P)
            if z.phase(0) == "+":
                return high(z, P)[:-1]
            s = len(self.rates[x][0]) - len(z.inner)
            return A + word((z.labels[0][0] - 1,) * (s + 2))
        g = h[1][1]
        if u == z.h + 1 and (g in self.users and self.users[g][0] == p):
            seq, b = self.rates[g]
            assert b >= 0
            return val(d, z.h, P) + word(seq) + poly(h[1:], b)
        return val(d, 0, P) + poly(h, u)

    def audit(self, stat):
        z = self.z
        self.projection()
        rows = []
        for i, r in enumerate(self.f):
            W = ()
            row = []
            for p, h in r:
                W = o.add(W, gr.key(h, i))
                row.append((p, W))
            rows.append(row)
        for x, c in enumerate(self.a):
            prev = ()
            for h in sorted(set(c)):
                if h:
                    W = self.cost(x, h)
                    assert W > prev, (x, h, prev, W, self.tags)
                    prev = W
            for p, h in enumerate(c):
                if not h:
                    continue
                amount = self.cost(x, h)
                y = self.pos[x]
                while y > self.pos[p]:
                    y = next((j for j, v in rows[y] if v >= amount), -1)
                assert y == self.pos[p], (x, p, h, W, self.tags)
                stat["paid"] += 1
        for g, (p, (stage, k)) in self.tags.items():
            if k < 0:
                continue
            P = self.pos[self.index[p]]
            Y = self.pos[self.index[g]]
            if k or not z.hidden:
                assert rows[Y][-1] == (P, high(z, P))
            if k and z.hidden:
                if z.phase(0) == "+":
                    assert self.f[Y][-1] == (P, B) and rows[Y][-2][1] == high(z, P)[:-1]
                else:
                    assert self.f[Y][-1][1][1] == (((Y, B),),)
            for i in range(k):
                t = g + i + 1
                K, I = z.labels[i]
                assert (
                    self.full[t]
                    == self.full[g][:p]
                    + (one(p, I),)
                    + self.full[g][p + 1 :]
                    + (z.price(p, g, K),)
                    + ((),) * i
                )
                assert w.bad_root(self.full[t]) == (p if z.phase(i) == "+" else g)
                if i >= z.hidden:
                    assert self.f[Y + i + 1 - z.hidden] == z.row(
                        i, Y + i + 1 - z.hidden, Y, P
                    )
                stat["marker"] += 1
        assert not self.pos or len(self.f) == self.pos[-1] + 1 + max(
            0, self.count() - z.hidden
        )

    def count(self):
        x = self.raw[-1]
        return max(0, self.tags.get(x, (0, (0, 0)))[1][1])

    def advance(self, n, stat, cert=False):
        z = self.z
        root = w.bad_root(self.full[-1])
        later = raw.step(self.full, n)
        g = self.raw[-1]
        k = self.count()
        if k:
            p, (j, _) = self.tags[g]
            role = z.phase(k - 1)
            assert root == (p if role == "+" else g)
            b = self.pos[self.index[root]]
            if k == 1 and z.hidden:
                x = self.pos[-1]
                P = self.pos[self.index[p]]
                if role == "-":
                    r = gr.step(self.f, len(later) + len(self.f[x]) + 5)
                    V = r[:-1] + (r[-1][:-1] + ((P, B),),)
                    f = gr.step(V, n + 1)
                    pos = self.pos[:-1] + tuple(x + j * (x - P) for j in range(n + 1))
                else:
                    c = self.index[p]
                    F = gr.step(self.f, 2 * n + 1)
                    pairs = self.pos[c:-1]
                    width = len(pairs)
                    pos = self.pos[:c] + tuple(
                        u + i * (x - P) for i in range(2 * n + 2) for u in pairs
                    )
                    for r in range(n):
                        i = c + r * (width + 1)
                        y = pos[i + width]
                        p0 = pos[i]
                        cap = pos[-width]
                        E = high(z, p0)[:-1]
                        assert gr.strength(F[y], y) == E
                        F = write(F[: cap + 1], y, E, 1, cert)
                        pos = (
                            pos[: i + width + 1]
                            + (cap,)
                            + tuple(u + cap - y for u in pos[i + width + 1 : -width])
                        )
                    pos = pos[: c + (n + 1) * (width + 1)]
                    f = F
                stat["hidden" + role] += 1
            else:
                dx = len(self.f) - 1 - b
                f = open_b(z, k - 1, self.pos[self.index[p]], self.pos[-1], self.f, n)
                pos = self.pos + tuple(
                    u + h * dx
                    for h in range(1, n + 1)
                    for u in self.pos[self.index[root] :]
                )
            tags = moved(
                self.tags | {g: (p, (j, k - 1))}, root, len(self.full) - 1 - root, n
            )
            stat[role] += 1
            if z.phase(k) != role:
                stat["switch"] += 1
        else:
            tags = moved(
                {s: t for s, t in self.tags.items() if s < len(self.full) - 1},
                root,
                len(self.full) - 1 - root,
                n,
            )
            if root < 0 or not n:
                pos = self.pos[:-1]
                f = self.f
            else:
                c = self.index[root]
                base = self.pos[c]
                gap = self.pos[-1] - base
                pos = self.pos[:-1] + tuple(
                    t + i * gap for i in range(1, n + 1) for t in self.pos[c:-1]
                )
                t1 = State(z, later, tags, pos, ())
                t1.projection()
                assert t1.a == raw.step(self.a, n)
                x = len(self.a) - 1
                W = ()
                for i in range(n):
                    r = c + i * (x - c)
                    y = r + x - c
                    v = max(t1.cost(y, h) for h in t1.a[y][r:y])

                    def back(k, i=i):
                        return (
                            (0, k[1] - i * gap)
                            if not k[0] and k[1] >= base + i * gap
                            else k
                        )

                    W = max(W, tuple((a, gr._move(h, back)) for a, h in v))
                assert W < self.cost(x, self.a[x][c])
                f = write(self.f, base, W, n, cert)
            stat["move"] += 1
        v1 = State(z, later, tags, pos, f)
        v1.projection()
        l = pos[-1] + 1 + max(0, v1.count() - z.hidden) if pos else 0
        assert l <= len(f)
        v1.f = f[:l]
        assert v1.f < self.f
        if cert:
            assert bt_standard(gr.decode(v1.f))
            assert reachable(gr.decode(self.f), gr.decode(v1.f))
            stat["cert"] += 1
        return v1


def start(z, n, cert=False):
    Y = raw.step(z.table(), n)
    d = z.d
    b = z.width
    m = z.m
    width = m - z.hidden
    if z.phase(-1) == "+" and m == z.hidden:
        from experimental.fork_series import Block, Series
        from experimental.fork_series_cover import start as xstart

        a = xstart(Series(d, (), Block(d, z.inner + (z.labels[0][0],), d)), n, cert)
        tags = {
            p + i: (p, (i - 1, 0 if i == b else -1))
            for p in range(0, len(Y), b + m)
            for i in range(1, b + 1)
        }
        return State(z, Y, tags, a.pos, a.f)
    if z.phase(-1) == "+":
        f = gr.step(z.form(), 2 * n + 1)
        pos = tuple(j * (width + 1) + k for j in range(2 * n + 2) for k in (0, 1))
        for j in range(n + 1):
            t = j * (b + 1)
            p, g = pos[t : t + 2]
            end = pos[-1]
            dx = end - g
            W = val(d, z.h, p) + word(z.inner)
            f = write(f[: end + 1], g, W, b - 1, cert)
            pos = (
                pos[: t + 2]
                + tuple(g + i * dx for i in range(1, b))
                + tuple(x + (b - 1) * dx for x in pos[t + 2 : -2])
            )
        tags = {
            p + i: (p, (i - 1, m - 1 if i == b else -1))
            for p in range(0, len(Y), b + m)
            for i in range(1, b + 1)
        }
        f = f[: pos[-1] + width]
    else:
        l = n + b - 1
        if m == z.hidden:
            r = gr.step(z.form(), l + 5)
            v = r[:-1] + (r[-1][:-1] + ((0, B),),)
            f = gr.step(v, l + 1)
            pos = tuple(range(n + b + 1))
        else:
            f = open_b(z, -1, 0, 1, z.form(), l)
            pos = (0,) + tuple(1 + j * width for j in range(n + b))
        tags = {j: (0, (j - 1, -1)) for j in range(1, b)}
        tags.update({b + j * m: (0, (b - 1, m - 1)) for j in range(n + 1)})
    return State(z, Y, tags, pos, f)
