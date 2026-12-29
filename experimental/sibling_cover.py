"""同额叶随高位置一起搬动，必要时直接打开。"""

from __future__ import annotations

from dataclasses import dataclass

from experimental.fork_series_cover import Cover, o, word, write
from experimental.sibling import Siblings
from full import grades as gr
from full import raw_steps as raw
from full import weak_y as w


def compact(full, hides):
    picks = []
    pure = []
    parent = {}
    for i, c in enumerate(full):
        if i in hides:
            continue
        parent[i] = len(picks)

        def take(t):
            return (
                tuple((k, parent[p], r) for k, p, r in t[:-1]) + (w.END,) if t else ()
            )

        pure.append(tuple(take(c[j]) for j in picks))
        picks.append(i)
    return tuple(pure), tuple(picks), parent


def moved(tags, root, dist, n):
    if root < 0:
        return tags.copy()
    return tags | {
        g + j * dist: (p + j * dist if p >= root else p, count)
        for g, (p, count) in tags.items()
        if g >= root
        for j in range(1, n + 1)
    }


@dataclass
class Chart:
    z: Siblings
    full: tuple
    held: dict
    pos: tuple
    f: tuple

    def state(self):
        hides = {g + j for g, (_, cnt) in self.held.items() for j in range(1, cnt + 1)}
        a, picks, index = compact(self.full, hides)
        assert len(a) == len(self.pos)
        t = Cover(
            self.z.d,
            a,
            self.f[: self.pos[-1] + 1] if a else (),
            self.pos,
            {i: self.z.q for i in range(len(a))},
        )
        return t, picks, index

    def inspect(self, st):
        case = self.z
        w0, picks, index = self.state()
        w0.check()
        for g, (p, n) in self.held.items():
            y = index[g]
            x = index[p]
            j = self.pos[y]
            s = self.pos[x]
            assert self.full[g][p] == w.extend((), p, case.d + 1)
            assert all(
                not c[g + l] for l in range(1, n + 1) for c in self.full[g + l + 1 :]
            )
            for i in range(1, n + 1):
                c = self.full[g + i]
                assert w.bad_root(c) == p and c[p] == w.extend((), p, case.q.r + 1)
                assert self.f[j + i] == case.F(j + i, j, s, True)
                st["leaf"] += 1
        assert not self.pos or self.pos[-1] + 1 + self.held.get(picks[-1], (-1, 0))[
            1
        ] == len(self.f)

    def advance(self, n, st, cert=False, limit=16000):
        z = self.z
        small, picks, idx = self.state()
        g = picks[-1]
        x = len(picks) - 1
        raw_target = raw.step(self.full, n)
        old = self.held.copy()
        if g in old and old[g][1]:
            p, cnt = old[g]
            if cnt == 1:
                del old[g]
            else:
                old[g] = (p, cnt - 1)
            st["release"] += 1
            c = idx[p]
            held = moved(old, p, len(self.full) - 1 - p, n)
            wk = len(self.f) - 1 - self.pos[c]
            pos = self.pos + tuple(
                t + k * wk for k in range(1, n + 1) for t in self.pos[c:]
            )
            f = gr.step(self.f, n)
        else:
            p = w.bad_root(self.full[-1])
            held = moved(old, p, len(self.full) - 1 - p, n)
            c = idx[p] if p >= 0 else -1
            assert c == w.bad_root(small.a[-1])
            if c < 0 or not n:
                pos = self.pos[:-1]
                f = self.f
            else:
                root = self.pos[c]
                dx = self.pos[-1] - root
                pos = self.pos[:-1] + tuple(
                    t + k * dx for k in range(1, n + 1) for t in self.pos[c:-1]
                )
                a = raw.step(small.a, n)
                u = Cover(z.d, a, (), pos, {i: z.q for i in range(len(a))})
                u.features()
                small.features()
                W = ()
                for k in range(n):
                    r = c + k * (x - c)
                    y = r + (x - c)
                    fee = max(u.price(h, y) for h in a[y][r:y])

                    def earlier(p0, k=k):
                        return (
                            (0, p0[1] - k * dx)
                            if not p0[0] and p0[1] >= root + k * dx
                            else p0
                        )

                    W = max(W, tuple((t, gr._move(b, earlier)) for t, b in fee))
                assert W < small.price(small.a[x][c], x)
                if limit and dx * n > limit:
                    raise OverflowError
                f = write(self.f, root, W, n, cert)
            st["ordinary"] += 1
        z1 = Chart(z, raw_target, held, pos, f)
        projected, r, _ = z1.state()
        if not self.held.get(g, (None, 0))[1]:
            assert projected.a == raw.step(small.a, n)
        length = pos[-1] + 1 + held.get(r[-1], (-1, 0))[1] if pos else 0
        assert len(f) >= length
        z1.f = f[:length]
        assert z1.f < self.f
        return z1


def start(z, n, check=False, limit=16000):
    g = z.q
    d = z.d
    L = g.m - 1
    m = z.m
    f = gr.step(z.form(), n + int(bool(L)) * (n + 1))
    slots = tuple(
        i * (m + 1) + k for i in range(n + 1 + int(bool(L)) * (n + 1)) for k in (0, 1)
    )
    if L:
        for i in range(n + 1):
            s = i * (g.m + 1)
            p, c = slots[s : s + 2]
            cap = slots[-1]
            gap = cap - c
            W = (o.named(p, d),) + word((g.h,) * bool(g.h) + g.tail[:-1])
            if limit and cap + gap * L > limit:
                raise OverflowError
            f = write(f[: cap + 1], c, W, L, check)
            slots = (
                slots[: s + 2]
                + tuple(c + j * gap for j in range(1, L + 1))
                + tuple(x + L * gap for x in slots[s + 2 : -2])
            )
    full = raw.step(z.table(), n)
    held = {x + g.m: (x, m - 1) for x in range(0, len(full), m + g.m)} if m > 1 else {}
    return Chart(z, full, held, slots, f[: slots[-1] + m])
