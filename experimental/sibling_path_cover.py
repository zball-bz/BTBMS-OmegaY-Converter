"""按实际叶串作收短与复长，独立真实列作为验证对象。"""

from __future__ import annotations

from dataclasses import dataclass

from experimental.sibling_path import B, Path, channel, one
from experimental.sibling_sign_cover import (
    cn,
    compact,
    high,
    moved,
    o,
    val,
    word,
    write,
)
from full import grades as gr
from full import raw_steps as raw
from full import weak_y as w
from full.embedding import bt_standard
from low.native_bt import reachable


@dataclass
class Live:
    z: Path
    full: tuple
    tags: dict
    pos: tuple
    f: tuple

    def hidden(self, g):
        if g not in self.tags:
            return 0
        _, (j, c) = self.tags[g]
        return c if j == self.z.qs[c].b - 1 else 0

    def view(self):
        z = self.z
        hide = set()
        for g in self.tags:
            c = self.hidden(g)
            if c:
                hide.update(range(g + 1, g + 1 + c + z.width - z.qs[c].b))
        self.a, self.picks, self.rank = compact(self.full, hide)
        self.pub = {
            self.rank[g]: (self.rank[p], j, z.qs[c])
            for g, (p, (j, c)) in self.tags.items()
        }
        assert len(self.picks) == len(self.pos)

    def profile(self):
        self.view()
        z = self.z
        self.inactive = {}
        self.high = {}
        self.rate = {}
        d = z.d
        for x, c in enumerate(self.a):
            pre = (o.token,) if not d else ()
            n = 0
            for p, h in enumerate(c):
                H = one(p, d + 1)
                yes = h == H or any(c[u] and self.a[u][p] == H for u in range(p + 1, x))
                self.high[x, p] = yes
                self.inactive[x, p] = pre + word((d,) * n)
                if yes and h and h[0][1] == p:
                    pre = val(d, 0, self.pos[p])
                    n = 0
                if h == one(p, d):
                    n += 1
                if h != H:
                    continue
                P, j, q = self.pub[x]
                assert P == p
                H1, L = q.virtual
                if not L:
                    continue
                beta = []
                for i in range(p + 1, x):
                    if c[i] < channel(p, H1 + 1, i, 0):
                        continue
                    assert self.a[i][p] == H
                    P1, j1, a = self.pub[i]
                    assert P1 == p and a.virtual[0] == H1 and a.virtual[1] and a <= q, (
                        a,
                        q,
                        j1,
                        j,
                        c[i],
                    )
                    t = w.degree(c[i])
                    assert c[i] == channel(p, H1 + 1, i, t)
                    while beta and beta[-1] < t:
                        beta.pop()
                    beta.append(t)
                prefix = L[:j]
                t = L[j]
                assert tuple(beta[:j]) == prefix
                rest = beta[j:]
                if j == q.b - 1 and q.kind != "+":
                    t -= 1
                    n0 = sum(k == t for k in rest)
                    assert tuple(rest[:n0]) == (t,) * n0
                    prefix += (t,) * n0
                    rest = rest[n0:]
                assert not rest or rest[0] < t, (q, prefix, rest)
                self.rate[x] = (H1, prefix, t)

    def cost(self, h, x):
        if not h:
            return ()
        p, u = h[0][1:]
        d = self.z.d

        def poly(a, b):
            vals = cn.price(a, ((),) * (x + 1), (b,))
            return tuple(
                o.named(self.pos[j], k // 2) if k % 2 else (k // 2, ()) for k, j in vals
            )

        if not self.high[x, p]:
            return self.inactive[x, p] + poly(h, d)
        P = self.pos[p]
        if len(h) == 2:
            return high(d, P) if u == d + 1 else val(d, u, P)
        g = h[1][1]
        if g in self.rate and self.pub[g][0] == p and self.rate[g][0] + 1 == u:
            t, b, e = self.rate[g]
            assert e >= 0
            return val(d, t, P) + word(b) + poly(h[1:], e)
        return val(d, 0, P) + poly(h, u)

    def check(self, st):
        self.profile()
        z = self.z
        edges = []
        for x, c in enumerate(self.f):
            W = ()
            line = []
            for p, h in c:
                W = o.add(W, gr.key(h, x))
                line.append((p, W))
            edges.append(line)
        for x, c in enumerate(self.a):
            prev = ()
            for t in sorted(set(c)):
                if t:
                    new = self.cost(t, x)
                    assert prev < new, (c, self.tags, prev, new)
                    prev = new
            for p, t in enumerate(c):
                if not t:
                    continue
                amount = self.cost(t, x)
                i = self.pos[x]
                while i > self.pos[p]:
                    i = next((k for k, u in edges[i] if u >= amount), -1)
                assert i == self.pos[p], (p, x, t, self.a[x], self.tags)
                st["fees"] += 1
        for g, (p, (j, c)) in self.tags.items():
            if not self.hidden(g):
                continue
            y = self.pos[self.rank[g]]
            P = self.pos[self.rank[p]]
            assert edges[y][-1] == (P, high(z.d, P))
            q = z.qs[c]
            m = z.width - q.b
            left = self.full[g]
            for u in range(m):
                top = z.qs[0]
                end = g + u + 1
                tail = tuple(top.branch(p, g + l, j + l) for l in range(u + 1))
                assert self.full[end] == left + tail
            for i, u in enumerate(z.qs[:c]):
                tail = tuple(u.branch(p, g + l, j + l) for l in range(u.b - j))
                end = g + m + i + 1
                expected = (
                    left[:p]
                    + (one(p, u.i),)
                    + left[p + 1 :]
                    + tail
                    + ((),) * (z.width - u.b + i)
                )
                assert self.full[end] == expected
                assert w.bad_root(expected) == (p if u.kind == "+" else g + u.b - q.b)
                assert self.f[y + 1 + i] == u.row(z.d, y + 1 + i, y, P)
                st["mark"] += 1
        if self.pos:
            assert self.pos[-1] + 1 + self.hidden(self.picks[-1]) == len(self.f)
        else:
            assert not self.f

    @classmethod
    def start(cls, z, n, st):
        obj = cls(z, z.table(), {}, (0, 1), z.form())
        obj.rank = {0: 0}
        return obj.wake(0, 1, z.m, 1, n, st)

    def wake(self, p, g, c, oldwidth, n, st, cert=False):
        z = self.z
        d = z.d
        q = z.qs[c - 1]
        more = q.b - oldwidth
        assert more >= 0
        y = raw.step(self.full, n)
        base = p if q.kind == "+" else g + more
        assert w.bad_root(self.full[-1]) == base
        tags = self.tags | {
            g + i: (p, (oldwidth - 1 + i, c - 1)) for i in range(more + 1)
        }
        tags = moved(tags, base, len(self.full) - 1 - base, n)
        x = self.pos[-1]
        if q.kind == "+":
            reserve = n + int(more > 0) * (n + 1)
            f = gr.step(self.f, reserve)
            start = self.rank[p]
            width = len(self.pos) - start
            span = len(self.f) - 1 - self.pos[start]
            pos = self.pos + tuple(
                t + j * span for j in range(1, reserve + 1) for t in self.pos[start:]
            )
            if more:
                for i in range(n + 1):
                    j = start + (width + more) * i
                    P = pos[j]
                    k = j + width - 1
                    G = pos[k]
                    end = pos[-1]
                    gap = end - G
                    amount = val(d, q.h, P) + word(q.L[:-1])
                    f = write(f[: end + 1], G, amount, more, cert)
                    pos = (
                        pos[: k + 1]
                        + tuple(G + l * gap for l in range(1, more + 1))
                        + tuple(t + gap * more for t in pos[k + 1 : -width])
                    )
                    st["fill"] += 1
            f = f[: pos[-1] + c]
        else:
            f = self.f
            reps = n + more
            if q.kind == "-":
                upper = len(self.f) * (reps + 1) + len(f[x]) + 4
                v = gr.step(f, upper)
                f = v[:-1] + (v[-1][:-1] + ((x, B),),)
            f = gr.step(f, reps)
            pos = self.pos + tuple(x + j * c for j in range(1, reps + 1))
        st["wake" + q.kind] += 1
        if more:
            st["more" + q.kind] += 1
        v = Live(z, y, tags, pos, f)
        assert f < self.f
        return v

    def move(self, n, st, cert=False):
        z = self.z
        g = self.picks[-1]
        m = self.hidden(g)
        if m:
            p = self.tags[g][0]
            v = self.wake(p, g, m, z.qs[m].b, n, st, cert)
        else:
            a = raw.step(self.full, n)
            p = w.bad_root(self.full[-1])
            old = {j: v for j, v in self.tags.items() if j < g}
            tags = moved(old, p, g - p, n)
            if p < 0 or not n:
                pos = self.pos[:-1]
                v = Live(z, a, tags, pos, self.f)
            else:
                s = self.rank[p]
                X = self.pos[s]
                dx = self.pos[-1] - X
                pos = self.pos[:-1] + tuple(
                    t + j * dx for j in range(1, n + 1) for t in self.pos[s:-1]
                )
                v = Live(z, a, tags, pos, ())
                v.profile()
                assert v.a == raw.step(self.a, n)
                W = ()
                x = len(self.a) - 1
                for j in range(n):
                    i = s + j * (x - s)
                    u = i + x - s
                    charge = max(v.cost(h, u) for h in v.a[u][i:u])

                    def back(t, j=j):
                        return (
                            (0, t[1] - dx * j) if not t[0] and t[1] >= X + dx * j else t
                        )

                    W = max(W, tuple((k, gr._move(h, back)) for k, h in charge))
                assert W < self.cost(self.a[-1][s], x)
                v.f = write(self.f, X, W, n, cert)
            v.view()
            k = pos[-1] + 1 + v.hidden(v.picks[-1]) if pos else 0
            v.f = v.f[:k]
        assert v.f < self.f
        if cert:
            assert bt_standard(gr.decode(v.f)) and reachable(
                gr.decode(self.f), gr.decode(v.f)
            )
            st["cert"] += 1
        return v
