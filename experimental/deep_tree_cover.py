"""带私人前树、分散的高位和暂不公开的同胞叶的完整列模拟。"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache

from experimental.crest_path_cover import Live as Burst
from experimental.deep_tree import B, DeepTree, form, one, write_y
from experimental.sibling_path_cover import (
    Live,
    compact,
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


@lru_cache(4000)
def lengths(row):
    a = b = 0
    for node in row:
        u, v = lengths(node.kids)
        a += u + node.row.width + node.row.m
        b += v + 1 + node.row.m - node.row.absorbed
    return a, b


def shift(d, r, c, n):
    return d | {k + i * c: v for k, v in d.items() if k >= r for i in range(1, n + 1)}


def burst(f, g, Q, n):
    if Q.kind == "-":
        a = gr.step(f, 4 + len(f[g]) + (n + 1) * len(f))
        f = a[:-1] + (a[-1][:-1] + ((g, B),),)
    return gr.step(f, n)


@dataclass
class Grove(Live):
    z: DeepTree
    pending: dict

    @classmethod
    def make(cls, z):
        a, f = z.make()
        return cls(z, a, {}, (0,), f, {0: z.roots})

    def hidden(self, g):
        if g not in self.tags:
            return 0
        _, (j, c, z) = self.tags[g]
        return c if j == z.qs[c].b - 1 else 0

    def view(self):
        hide = set()
        for p, row in self.pending.items():
            hide.update(range(p + 1, p + 1 + lengths(row)[0]))
        for g, (p, (j, c, z)) in self.tags.items():
            if self.hidden(g):
                hide.update(range(g + 1, g + 1 + c + z.width - z.qs[c].b))
        self.a, self.picks, self.rank = compact(self.full, hide)
        self.pub = {
            self.rank[g]: (self.rank[p], j, z.qs[c])
            for g, (p, (j, c, z)) in self.tags.items()
        }
        assert len(self.pos) == len(self.a)

    def length(self):
        if not self.pos:
            return 0
        y = self.picks[-1]
        return (
            self.pos[-1]
            + 1
            + lengths(self.pending.get(y, ()))[1]
            + max(
                0,
                self.hidden(y) - (self.tags[y][1][2].absorbed if y in self.tags else 0),
            )
        )

    def cost(self, h, x):
        if not h:
            return ()
        p, d = h[0][1:]
        U = self.z.d
        P = self.pos[p]
        if len(h) == 2 and d == U + 1:
            rt, (i, c, z) = self.tags[self.picks[x]]
            assert rt == self.picks[p]
            q = z.qs[c]
            C = gr.strength(z.G(P + 1, P), P + 1)
            if not z.top:
                return C
            A = val(U, U, P) + word(z.qs[0].L[:-1])
            if i < q.b - 1:
                return A
            if c or not z.absorbed:
                return C
            if z.qs[0].kind == "+":
                return C[:-1]
            k = z.qs[0].k
            if z.qs[0].h>U:return val(U,0,P)+word((U,)*(len(self.rate[x][1])+2))
            return A + word((k - 1,) * (len(self.rate[x][1]) - len(q.L) + 3))
        self.high[x, p] = True
        return super().cost(h, x)

    def check(self, st):
        self.profile()
        d = self.z.d
        assert len(self.f) == self.length()
        rows = []
        for i, r in enumerate(self.f):
            W = ()
            rr = []
            for p, h in r:
                W = o.add(W, gr.key(h, i))
                rr.append((p, W))
            rows.append(rr)
        for i, c in enumerate(self.a):
            prev = ()
            for t in sorted(set(c)):
                if t:
                    W = self.cost(t, i)
                    assert W > prev
                    prev = W
            for p, h in enumerate(c):
                if not h:
                    continue
                v = self.cost(h, i)
                x = self.pos[i]
                while x > self.pos[p]:
                    x = next((k for k, s in rows[x] if s >= v), -1)
                assert x == self.pos[p]
                st["fees"] += 1
        for p, row in self.pending.items():
            x = self.pos[self.rank[p]]
            b = gr._move(form(row)[1:], lambda j, x=x: x + j)
            assert self.f[x + 1 : x + 1 + len(b)] == b
            a = list(self.full[: p + 1])
            write_y(a, p, row)
            assert tuple(a) == self.full[: len(a)]
            st["private"] += len(row)
        for g, (p, (j, c, z)) in self.tags.items():
            if not self.hidden(g):
                continue
            x = self.pos[self.rank[g]]
            P = self.pos[self.rank[p]]
            assert rows[x][-1] == (P, gr.strength(z.G(P + 1, P), P + 1))
            left = self.full[g]
            l = z.width - j - 1
            for i, q in enumerate(z.qs[:c]):
                t1 = tuple(q.branch(p, g + v, j + v) for v in range(q.b - j))
                expected = (
                    left[:p]
                    + (one(p, q.i),)
                    + left[p + 1 :]
                    + t1
                    + ((),) * (i + z.width - q.b)
                )
                assert self.full[g + 1 + l + i] == expected
                if i >= z.absorbed:
                    t = x + 1 + i - z.absorbed
                    assert self.f[t] == q.row(d, t, x, P)
                st["held"] += 1

    def reveal(self, n, st, cert):
        d = self.z.d
        p = self.picks[-1]
        x = self.pos[-1]
        pend = self.pending.copy()
        line = pend.pop(p)
        tags = self.tags.copy()
        slots = []
        jobs = []
        while True:
            prior = line[:-1]
            if prior:
                pend[p] = prior
            last = line[-1]
            z = last.row
            q = last.q
            h, r = lengths(prior)
            g = p + h + 1
            u = x + r + 1
            for j in range(q.b):
                tags[g + j] = (p, (j, z.m - 1, z))
            if not last.kids:
                break
            assert q.kind == "+"
            fused = z.m == z.absorbed
            jobs.append((len(slots), q, q.b - 1 + int(fused), fused))
            slots.append(x)
            if not fused:
                slots.append(u)
            line = last.kids
            p = g + z.width + z.m - 1
            x = u + z.m - z.absorbed
            st["inner"] += 1
        c = w.bad_root(self.full[-1])
        assert c == (p if q.kind == "+" else g + q.b - 1)
        gap = len(self.full) - 1 - c
        a = raw.step(self.full, n)
        tags = moved(tags, c, gap, n)
        pend = shift(pend, c, gap, n)
        fused = z.m == z.absorbed
        rem = z.m - z.absorbed
        if q.kind == "+":
            span = len(self.f) - 1 - x
            unit = 1 if fused else 2
            jobs.extend(
                (len(slots) + unit * j, q, q.b - 1 + int(fused and j < n), fused)
                for j in range(n + 1)
            )
            count = n + int(fused) + sum(amount > 0 for _, _, amount, _ in jobs)
            f = gr.step(self.f, count)
            for j in range(count + 1):
                slots.append(x + j * span)
                if not fused:
                    slots.append(u + j * span)
        else:
            slots.append(x)
            count = n + q.b - 1 + sum(amount > 0 for _, _, amount, _ in jobs)
            unit = 1
            if fused:
                assert q.kind == "-"
                v = gr.step(self.f, len(self.f[x]) + len(self.f) + count + 4)
                f = gr.step(v[:-1] + (v[-1][:-1] + ((x, B),),), count + 1)
                slots.extend(u + j * (u - x) for j in range(count + 1))
            else:
                f = burst(self.f, u, q, count)
                slots.extend(u + j * rem for j in range(count + 1))
        pos = tuple(slots)
        used = 0
        for j, v, more, isone in jobs:
            if not more:
                continue
            l = j + used
            P, U = pos[l : l + 2]
            y = pos[-1]
            delta = y - U
            W = val(d, v.h, P) + word(v.L if isone else v.L[:-1])
            if y + more * delta > 12000:
                raise OverflowError
            f = write(f[: y + 1], U, W, more, cert)
            pos = (
                pos[: l + 2]
                + tuple(U + delta * i for i in range(1, more + 1))
                + tuple(k + more * delta for k in pos[l + 2 : -unit])
            )
            used += more
            st["repair"] += 1
            st["fused"] += int(isone)
        st["first" + q.kind] += 1
        return Grove(
            self.z, a, tags, self.pos[:-1] + pos, f[: pos[-1] + max(1, rem)], pend
        )

    def open_mark(self, n, st, cert):
        g = self.picks[-1]
        p, (j, c, z) = self.tags[g]
        q = z.qs[c - 1]
        more = q.b - j - 1
        a = raw.step(self.full, n)
        root = p if q.kind == "+" else g + more
        assert root == w.bad_root(self.full[-1])
        gap = len(self.full) - 1 - root
        tags = self.tags | {g + i: (p, (j + i, c - 1, z)) for i in range(more + 1)}
        tags = moved(tags, root, gap, n)
        pend = shift(self.pending, root, gap, n)
        trial = Burst(z, self.full, {}, self.pos, self.f)
        trial.rank = self.rank
        trial = trial.wake(p, g, c, j + 1, n, st, cert)
        f = trial.f
        pos = trial.pos
        st["held" + q.kind] += 1
        return Grove(self.z, a, tags, pos, f, pend)

    def ordinary(self, n, st, cert):
        x = self.picks[-1]
        p = w.bad_root(self.full[-1])
        a = raw.step(self.full, n)
        tags = moved({g: row for g, row in self.tags.items() if g < x}, p, x - p, n)
        pend = shift(self.pending, p, x - p, n) if p >= 0 else self.pending.copy()
        if p < 0 or n == 0:
            pos = self.pos[:-1]
            z = Grove(self.z, a, tags, pos, self.f, pend)
            z.view()
            z.f = z.f[: z.length()]
            return z
        k = self.rank[p]
        root = self.pos[k]
        gap = self.pos[-1] - root
        pos = self.pos[:-1] + tuple(
            v + j * gap for j in range(1, n + 1) for v in self.pos[k:-1]
        )
        z = Grove(self.z, a, tags, pos, (), pend)
        z.profile()
        assert z.a == raw.step(self.a, n)
        t = len(self.a) - 1
        W = ()
        for j in range(n):
            v = k + j * (t - k)
            y = v + t - k
            charge = max(z.cost(h, y) for h in z.a[y][v:y])

            def back(b, j=j):
                return (0, b[1] - j * gap) if not b[0] and b[1] >= root + j * gap else b

            W = max(W, tuple((k, gr._move(h, back)) for k, h in charge))
        assert W < self.cost(self.a[-1][k], t)
        f = write(self.f, root, W, n, cert)
        z.f = f[: z.length()]
        return z

    def move(self, n, st, cert=False):
        x = self.picks[-1]
        if x in self.pending:
            z = self.reveal(n, st, cert)
        elif self.hidden(x):
            z = self.open_mark(n, st, cert)
        else:
            z = self.ordinary(n, st, cert)
        assert z.f < self.f
        if cert:
            assert bt_standard(gr.decode(z.f))
            assert reachable(gr.decode(self.f), gr.decode(z.f))
            st["cert"] += 1
        return z
