"""普通列按列首号计价，同时允许每一枚高位置有自己的预算。"""

from __future__ import annotations

from dataclasses import dataclass
from itertools import pairwise

from experimental.fork_series_cover import Cover, channel, cn, o, one, word, write
from experimental.sibling_cover import compact, moved
from experimental.sibling_cover import start as start_equal
from experimental.sibling_mix import SiblingMix, fee
from full import grades as gr
from full import raw_steps as raw
from full import weak_y as w


class Tariff(Cover):
    def features(self):
        d = self.d
        self.high = {}
        self.inactive = {}
        self.gam = {}
        for x, c in enumerate(self.a):
            prev = (o.token,) if not d else ()
            n = 0
            for p, e in enumerate(c):
                self.inactive[x, p] = prev + word((d,) * n)
                H = one(p, d + 1)
                active = e == H or any(
                    c[i] and self.a[i][p] == H for i in range(p + 1, x)
                )
                self.high[p, x] = active
                if active and e and e[0][1] == p:
                    prev = (o.named(self.pos[p], d),)
                    n = 0
                if e == one(p, d):
                    n += 1
                if e != H:
                    continue
                p0, q = self.types[x]
                assert p == p0
                beta = []
                for i in range(p + 1, x):
                    if not q.tail or c[i] < channel(p, q.j, i, 0):
                        continue
                    assert self.a[i][p] == H and self.types[i][0] == p
                    prior = self.types[i][1]
                    assert prior.tail and prior.h == q.h and prior.tail <= q.tail
                    t = w.degree(c[i])
                    assert c[i] == channel(p, q.j, i, t)
                    while beta and beta[-1] < t:
                        beta.pop()
                    beta.append(t)
                assert not q.tail or tuple(beta) < q.tail, (q, beta)
                self.gam[p, x] = tuple(beta)

    def price(self, h, x):
        if not h:
            return ()
        p, u = h[0][1:]
        d = self.d

        def poly(a, l, b=()):
            v = cn.price(a, (b,) * (x + 1), l)
            return tuple(
                o.named(self.pos[i], k // 2) if k % 2 else (k // 2, ()) for k, i in v
            )

        if not self.live(p, x):
            return self.inactive[x, p] + poly(h, (d,))
        K = (o.named(self.pos[p], d),)
        if u == 0:
            return K
        if len(h) == 2:
            return K + word((d,) * bool(d) + (0,) if u == d + 1 else (u,))
        g = h[1][1]
        if (p, g) in self.gam:
            q = self.types[g][1]
            if u == q.j and q.tail:
                return (
                    K + word((q.h,) * bool(q.h)) + poly(h[1:], q.tail, self.gam[p, g])
                )
        return K + poly(h, (u,))


@dataclass
class Chart:
    z: SiblingMix
    full: tuple
    held: dict
    rates: dict
    pos: tuple
    f: tuple

    def compact(self):
        hidden = {g + j for g, (_, m) in self.held.items() for j in range(1, m + 1)}
        a, picks, index = compact(self.full, hidden)
        rates = {
            index[g]: (index[p], self.z.types[k]) for g, (p, k) in self.rates.items()
        }
        y = Tariff(
            self.z.d, a, self.f[: self.pos[-1] + 1] if self.pos else (), self.pos, rates
        )
        return y, picks, index

    def audit(self, st):
        c, _, rank = self.compact()
        c.check()
        for x, L in enumerate(c.a):
            vals = [c.price(t, x) for t in sorted(set(L)) if t]
            assert all(t < u for t, u in pairwise(vals)), (x, L, vals, self.rates)
            st["fees"] += len(vals)
        for g, (p, m) in self.held.items():
            assert self.rates[g] == (p, m)
            q = self.z.types[m]
            cmax = w.moved(q.q(p)[-1], p + 1, g - p - q.m)
            assert all(self.full[g][i] < cmax for i in range(p + 1, g))
            assert all(v[g] <= cmax for v in self.full[g + m + 1 :])
            for i, a in enumerate(self.z.types[:m], 1):
                x = g + i
                edge = w.moved(a.q(p)[-1], p + 1, g - p - a.m)
                assert self.full[x] == self.full[g][:p] + (
                    one(p, a.r + 1),
                ) + self.full[g][p + 1 :] + (edge,) + ((),) * (i - 1)
                y = self.pos[rank[g]]
                assert self.f[y + i] == fee(
                    self.z.d, a, y + i, y, self.pos[rank[p]], True
                )
                st["held"] += 1
                st["mix"] += int(a != q)

    def move(self, n, st, cert=False):
        z = self.z
        s, picks, I = self.compact()
        g = picks[-1]
        x = len(picks) - 1
        after = raw.step(self.full, n)
        p = w.bad_root(self.full[-1])
        c = I[p] if p >= 0 else -1
        old = {k: v for k, v in self.rates.items() if k < len(self.full) - 1}
        tags = self.held.copy()
        if g in tags:
            P, m = tags[g]
            assert P == p
            old[g] = (p, m - 1)
            if m == 1:
                del tags[g]
            else:
                tags[g] = (p, m - 1)
        rates = moved(old, p, len(self.full) - 1 - p, n)
        held = moved(tags, p, len(self.full) - 1 - p, n)
        if g in self.held:
            dx = len(self.f) - 1 - self.pos[c]
            pos = self.pos + tuple(
                v + i * dx for i in range(1, n + 1) for v in self.pos[c:]
            )
            f = gr.step(self.f, n)
            st["release"] += 1
        elif c < 0 or not n:
            pos = self.pos[:-1]
            f = self.f
        else:
            root = self.pos[c]
            dx = self.pos[-1] - root
            pos = self.pos[:-1] + tuple(
                v + j * dx for j in range(1, n + 1) for v in self.pos[c:-1]
            )
            z1 = Chart(z, after, held, rates, pos, ())
            t = z1.compact()[0]
            assert t.a == raw.step(s.a, n)
            t.features()
            s.features()
            W = ()
            for j in range(n):
                a = c + j * (x - c)
                y = a + (x - c)
                val = max(t.price(h, y) for h in t.a[y][a:y])

                def back(k, j=j):
                    return (
                        (0, k[1] - j * dx) if not k[0] and k[1] >= root + j * dx else k
                    )

                W = max(W, tuple((k, gr._move(b, back)) for k, b in val))
            assert W < s.price(s.a[x][c], x)
            f = write(self.f, root, W, n, cert)
        v = Chart(z, after, held, rates, pos, f)
        t, y, _ = v.compact()
        N = pos[-1] + 1 + held.get(y[-1], (None, 0))[1] if pos else 0
        assert N <= len(f)
        v.f = f[:N]
        assert v.f < self.f
        return v


def start(z, n, cert=False):
    b = start_equal(z, n, cert)
    rates = {
        p + i: (p, z.m - 1)
        for p in range(0, len(b.full), z.m + z.width)
        for i in range(1, z.width + 1)
    }
    return Chart(z, b.full, b.held, rates, b.pos, b.f)
