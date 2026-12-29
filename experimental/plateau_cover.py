"""同根各次复制后增加任意较低的一位。直接重放覆盖。"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from random import Random

from experimental.dormant_copy import J
from experimental.dormant_copy_upper import Cover, Rate
from experimental.fan import plus, prefix
from experimental.fan_cover import State
from experimental.fork_rows_cover import cn, o, word, write
from full import grades as gr
from full import raw_steps as raw
from full import weak_y as w
from full.copied_digit import B, direct
from full.plateau import Plateau
from low.native_bt import reachable

from .direct_user_cover import tab


def start(z, n, cert=False):
    a = w.encode(z.y())
    r = z.r
    g = z.g
    s = w.bad_root(a[-1])
    f = z.form()
    t = raw.step(a, n)
    b = raw.step(a, 1)[len(a) - 1][g]
    if g == 0:
        assert z.c > 2
        v = gr.step(f, n + 2)
        f = gr.step(v[:-1] + (v[-1][:-1] + ((0, B),),), n)
        if cert:
            assert reachable(z.bt(), gr.decode(f))
        pos = tuple(
            x
            for j in range(n + 1)
            for x in (*range(j * (r + 1), (j + 1) * (r + 1)), -1)
        )
        low = {j * (r + 2): (z.c - 3, j) for j in range(n + 1)}
        return Body(z, t, f, pos, {}, low)
    selfpaid = w.root(b) == g
    if s == g and selfpaid:
        v = gr.step(f, n + 5)
        f = gr.step(v[:-1] + (v[-1][:-1] + ((g, B),),), n)
    else:
        f = gr.step(f, n)
    if cert:
        assert reachable(z.bt(), gr.decode(f))
    pos = tuple(range(s))
    width = r + 2 - s
    marks = {}
    for j in range(n + 1):
        i = s + j * (width - 1)
        pos += tuple(range(i, i + width - 1)) + (-1,)
        if selfpaid:
            u = g + j * width
            h = w.moved(b, s, j * width)
            marks[u] = (
                prefix(h),
                u - 1 if s < g else g - 1,
                (w.degree(h),) * (1 if s < g else n + 1),
            )
    return Body(z, t, f, pos, marks)


class Costs(Rate):
    def __init__(self, s, stat):
        self.z = s.v
        self.s = s
        super().__init__(s.a, s.v.levels, s.v.r)
        self.style = State(s.v, s.a, s.f, s.pos, s.marks)
        self.style.gam = {}
        z = s.v
        for g, (h, anchor, ds) in s.marks.items():
            # 私段里既不收新的预约数也不检查末价。
            assert g + z.tail in self.hidden
            T = plus(h, g, ds[-1])
            g0 = []
            for i in range(anchor + 1, g):
                u = s.a[g][i]
                if u < plus(h, i, 0):
                    continue
                assert i in s.marks and s.marks[i] == (h, anchor, ds), (
                    g,
                    i,
                    s.marks,
                    u,
                )
                e = w.degree(u)
                assert u == plus(h, i, e)
                while g0 and g0[-1] < e:
                    g0.pop()
                g0.append(e)
            assert tuple(g0) < ds, (s.v, g, ds, g0)
            self.style.gam[g] = tuple(g0)
            for c in s.a[g + z.tail + 1 :]:
                assert c[g] <= T, (z, g, h, T, c[g])
            stat["live"] += 1

    def charge(self, x, h, pos):
        if not h or not self.last(h[0][1]):
            return super().charge(x,h,pos)
        start=word(self.v[:-1])
        if len(h) == 2 and h[0][2] == self.d + 1:
            return super().charge(x, h, pos)
        if h and len(h) > 2 and h[0][2] == self.d + 1:
            p = h[0][1]
            g = h[1][1]
            if (p, g) in self.last_point and (
                g not in self.s.marks or self.s.marks[g][0] != h[:1] + (w.END,)
            ):
                # 原有标记点若向后仅有更低价，不会直接进入这个分支
                return super().charge(x, h, pos)
        if h and h[0][1] in self.s.low:
            p = h[0][1]
            d, n = self.s.low[p]
            a = cn.price(h, ((),) * (p + 1), (d,))
            return start + word((d,) * n) + tuple(
                o.named(pos[j], k // 2) if k % 2 else (k // 2, ()) for k, j in a
            )
        return start + self.style.price(h)


@dataclass
class Body(Cover):
    marks: dict
    low: dict = None

    def check(self, cnt, standard=False):
        if self.low is None:
            self.low = {}
        self.costs = Costs(self, cnt)
        return super().check(cnt, standard, allow_bare=self.v.g == 0)

    def chart(self):
        return self.costs

    def move(self, n, cnt, cert=False):
        t = self.costs
        x = len(self.a) - 1
        c = w.bad_root(self.a[-1])
        a = raw.step(self.a, n)
        z = self.v
        f = self.f
        marks = self.marks.copy()
        low = {p: a for p, a in self.low.items() if p < x}
        if self.pos[-1] < 0:
            assert c == x - 1
            u = self.pos[c]
            b, j = f[u][-1]
            assert j == J(z.d, u)
            assert b == self.pos[t.last_point[t.src[c], c]]
            k = len(a) + 3
            l = f[u][:-1] + ((b, (z.d, ())),) * k + (((b, B),) if n else ())
            f = f[:u] + (l,)
            if n:
                f = gr.step(f, n + 1)
            pos = self.pos[:c] + tuple(u + j * (u - b) for j in range(n + 1))
            f = f[: max(pos) + 1]
            if cert:
                assert reachable(gr.decode(self.f), gr.decode(f))
            assert all(u + z.tail <= x for u in marks)
            marks.pop(x - z.tail, None)
            low.pop(t.src[c], None)
            assert all(v < c for v in low)
            cnt["release"] += 1
        elif c < 0 or not n:
            pos = self.pos[:-1]
            f = f[: max(pos) + 1] if pos else ()
            cnt["del"] += 1
        else:
            W = max((t.charge(x, h, self.pos) if h else () for h in a[x][c:]))
            assert W < t.charge(x, self.a[x][c], self.pos)
            base = self.pos[c]
            delta = self.pos[x] - base
            f = write(f, base, W, n, cert)
            pos = self.pos[:-1] + tuple(
                b + j * delta if b >= 0 else -1
                for j in range(1, n + 1)
                for b in self.pos[c:-1]
            )
            f = f[: max(pos) + 1]
            for j in range(1, n + 1):
                mv = lambda a: a if a < c else a + j * (x - c)
                for p, v in self.low.items():
                    if c <= p < x:
                        low[mv(p)] = v
                for b, (h, p, ds) in self.marks.items():
                    if b >= c:
                        marks[mv(b)] = w.moved(h, c, j * (x - c)), mv(p), ds
            cnt["move"] += 1
        assert f < self.f
        cnt["step"] += 1
        return Body(z, a, f, pos, marks, low)


def sweep(D, r, count=0, L=24, seed=477):
    seq = direct((D,), r)
    rng = Random(seed)
    vals = range(3, seq[-1] + 1)
    if count:
        vals = sorted(
            set(
                [rng.randint(3, seq[-1]) for _ in range(count)]
                + [v + i for v in seq[1:-1] for i in (1, 2)]
                + list(seq[2:])
                + list(range(3, D + 3))
            )
        )

    cnt = Counter()
    for c in vals:
        z = Plateau(D, r, c)
        cnt["terms"] += 1
        for n in range(1, 4):
            v = start(z, n, n == 1)
            try:
                v.check(cnt)
            except:
                print(
                    "start",
                    z,
                    z.g,
                    n,
                    tab(v.a),
                    gr.format_compact(v.f),
                    v.pos,
                    flush=True,
                )
                raise
            path = []
            for i in range(L):
                if not v.a:
                    break
                k = (
                    0
                    if len(v.f) > 47 or len(v.a) > 32
                    else rng.choice([0, 0, 0, 1, 1, 2, 3])
                )
                path.append(k)
                try:
                    u = v.move(k, cnt, cert=n == 1 and i % 9 == 0)
                    if u.a:
                        u.check(cnt)
                except:
                    print("err", z, z.g, n, path, flush=True)
                    print(
                        "before",
                        tab(v.a),
                        gr.format_compact(v.f),
                        v.pos,
                        v.marks,
                        flush=True,
                    )
                    if "u" in locals():
                        print(
                            "after",
                            tab(u.a),
                            gr.format_compact(u.f),
                            u.pos,
                            u.marks,
                            flush=True,
                        )
                    raise
                v = u
    print(cnt, flush=True)


if __name__ == "__main__":
    import sys

    sweep(*map(int, sys.argv[1:]))
