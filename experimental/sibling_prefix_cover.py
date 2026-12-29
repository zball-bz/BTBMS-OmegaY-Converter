"""保持早位并在内串复长时补出更多高位置。"""

from __future__ import annotations

from dataclasses import dataclass
from itertools import pairwise

from experimental.sibling_cover import compact, moved
from experimental.sibling_cover import start as start_equal
from experimental.sibling_mix import fee, one
from experimental.sibling_mix_cover import Chart, Tariff, o, word, write
from experimental.sibling_prefix import SiblingPrefix
from full import grades as gr
from full import raw_steps as raw
from full import weak_y as w


@dataclass
class Wide(Chart):
    z: SiblingPrefix

    def compact(self):
        z = self.z
        hidden = {
            g + j
            for g, (_, c) in self.held.items()
            for j in range(1, z.width - z.types[c].m + c + 1)
        }
        a, picks, index = compact(self.full, hidden)
        rates = {index[g]: (index[p], z.types[k]) for g, (p, k) in self.rates.items()}
        t = Tariff(
            z.d, a, self.f[: self.pos[-1] + 1] if self.pos else (), self.pos, rates
        )
        return t, picks, index

    def audit(self, st):
        z = self.z
        w0, _, idx = self.compact()
        w0.check()
        for x, c in enumerate(w0.a):
            vals = [w0.price(h, x) for h in sorted(set(c)) if h]
            assert all(t < u for t, u in pairwise(vals)), (x, c, vals)
        for g, (p, m) in self.held.items():
            assert self.rates[g] == (p, m)
            u = z.types[m].m
            h = z.width - u

            def suffix(q, p=p, g=g, u=u):
                return tuple(w.moved(v, p + u, g - p - u) for v in q.q(p)[u - 1 :])

            top = suffix(z.types[m])[-1]
            assert all(self.full[g][i] < top for i in range(p + 1, g))
            assert all(t[g] <= top for t in self.full[g + h + m + 1 :])
            A = self.full[g]
            for k in range(1, h + 1):
                assert (
                    self.full[g + k]
                    == A[:p] + (one(p, z.d + 1),) + A[p + 1 :] + suffix(z.types[0])[:k]
                )
                st["latent"] += 1
            for j, Q in enumerate(z.types[:m]):
                expected = (
                    A[:p]
                    + (one(p, Q.r + 1),)
                    + A[p + 1 :]
                    + suffix(Q)
                    + ((),) * (z.width - Q.m + j)
                )
                assert self.full[g + h + j + 1] == expected
                a = self.pos[idx[g]]
                assert self.f[a + j + 1] == fee(
                    z.d, Q, a + j + 1, a, self.pos[idx[p]], True
                )
                st["held"] += 1

    def move(self, n, st, cert=False):
        s, pp, I = self.compact()
        g = pp[-1]
        if g not in self.held:
            z = self.z
            x = len(pp) - 1
            p = w.bad_root(self.full[-1])
            c = I[p] if p >= 0 else -1
            full = raw.step(self.full, n)
            old = {k: v for k, v in self.rates.items() if k < len(self.full) - 1}
            tags = moved(old, p, len(self.full) - 1 - p, n)
            held = moved(self.held, p, len(self.full) - 1 - p, n)
            if c < 0 or not n:
                pos = self.pos[:-1]
                f = self.f
            else:
                root = self.pos[c]
                dx = self.pos[-1] - root
                pos = self.pos[:-1] + tuple(
                    y + j * dx for j in range(1, n + 1) for y in self.pos[c:-1]
                )
                u = Wide(z, full, held, tags, pos, ())
                t = u.compact()[0]
                assert t.a == raw.step(s.a, n)
                s.features()
                t.features()
                W = ()
                for j in range(n):
                    a = c + j * (x - c)
                    y = a + x - c
                    cost = max(t.price(h, y) for h in t.a[y][a:y])

                    def lower(q, j=j):
                        return (
                            (0, q[1] - j * dx)
                            if not q[0] and q[1] >= root + j * dx
                            else q
                        )

                    W = max(W, tuple((k, gr._move(u, lower)) for k, u in cost))
                assert W < s.price(s.a[x][c], x)
                f = write(self.f, root, W, n, cert)
            b = Wide(z, full, held, tags, pos, f)
            order = b.compact()[1]
            b.f = f[: pos[-1] + 1 + held.get(order[-1], (0, 0))[1]] if pos else ()
            assert b.f < self.f
            return b
        z = self.z
        p, c = self.held[g]
        assert p == w.bad_root(self.full[-1])
        Q = z.types[c - 1]
        extra = Q.m - z.types[c].m
        roles = self.rates | {j: (p, c - 1) for j in range(g, g + extra + 1)}
        tags = self.held.copy()
        del tags[g]
        if c > 1:
            tags[g + extra] = (p, c - 1)
        L = len(self.full) - 1 - p
        full = raw.step(self.full, n)
        rates = moved(roles, p, L, n)
        held = moved(tags, p, L, n)
        start = I[p]
        size = len(self.pos) - start
        reserve = n + (n + 1) * bool(extra)
        f = gr.step(self.f, reserve)
        gap = len(self.f) - 1 - self.pos[start]
        pos = self.pos + tuple(
            y + j * gap for j in range(1, reserve + 1) for y in self.pos[start:]
        )
        if extra:
            W = word((Q.h,) * bool(Q.h) + Q.tail[:-1])
            for i in range(n + 1):
                t = start + i * (size + extra)
                root = pos[t]
                j = t + size - 1
                q = pos[j]
                e = pos[-1]
                delta = e - q
                charge = (o.named(root, z.d),) + W
                f = write(f[: e + 1], q, charge, extra, cert)
                pos = (
                    pos[: j + 1]
                    + tuple(q + l * delta for l in range(1, extra + 1))
                    + tuple(x + extra * delta for x in pos[j + 1 : -size])
                )
                st["longer"] += 1
        b = Wide(z, full, held, rates, pos, f[: pos[-1] + c])
        st["released"] += 1
        assert b.f < self.f
        return b


def start(z, n, cert=False):
    a = start_equal(z, n, cert)
    ids = range(0, len(a.full), z.width + z.m)
    L = z.q.m
    roles = {p + j: (p, z.m - 1) for p in ids for j in range(1, L + 1)}
    held = {p + L: (p, z.m - 1) for p in ids} if z.m > 1 else {}
    return Wide(z, a.full, held, roles, a.pos, a.f)
