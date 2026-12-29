"""同一正列连续添格的原生定价。实际插入可很大。"""

from full import grades as gr
from full import raw_steps as rs
from full import weak_y as w

from .constant_path import Ribbon

B = gr.BARE
import itertools

from experimental.fan_cover import State as Ordinary
from experimental.fan_cover import cn, o, read, write
from experimental.fork_rows_cover import word


def outline(v):
    f = v.raw()
    am = list(range(len(f)))
    for i, p, gap in tr(v):
        d = len(p) if gap else -1
        am[i + 1 :] = [a + d for a in am[i + 1 :]]
    return tuple(am)


def tr(v):
    t = []
    v.form(t)
    return t


def dict_rows(f):
    nodes = []
    for x, c in enumerate(f):
        row = []
        w0 = ()
        for p, v in c:
            w0 = o.add(w0, gr.key(v, x))
            row.append((p, w0))
        nodes.append(row)
    return nodes


def follows(nodes, x, i, z):
    j = x
    while j > i:
        j = next((k for k, u in nodes[j] if u >= z), -1)
    return j == i


class Reach(Ordinary):
    def chart(self, st):
        super().chart(st)
        self.ps = tuple(cn.summary(c) for c in self.a)
        self.hi = {}
        v = self.v
        for i, c in enumerate(self.a):
            for p, h in enumerate(c):
                if (
                    h
                    and len(h) == 2
                    and h[0][1] == p
                    and self.last(p)
                    and w.degree(h) == v.d + 1
                ):
                    js = tuple(u for u, t in enumerate(c) if t == h)
                    assert len(js) <= v.q - v.r + 1
                    self.hi[i] = js

    def last(self, p):
        return (
            self.ps[p] < self.v.levels
            and cn.first_gap(self.ps[p], self.v.levels) == self.v.r
        )

    def price(self, h, x=None):
        if not h:
            return ()
        v = self.v
        p = h[0][1]
        b = cn.first_gap(self.ps[p], v.levels)
        z = word(v.levels[:b])
        t = v.levels[b]
        if len(h) == 2 and h[0][2] == t and b == v.r and t > 0:
            if x is None:
                x = len(self.a) - 1
            ends = self.hi[x]
            if len(ends) < v.q - v.r + 1:
                return z + word((t,))
            return read(v.cap[: len(v.cap) - int(v.tight)], {v.q: self.pos[ends[-1]]})
        for i, (_, r, j) in enumerate(h[:-1]):
            assert j <= t, (self.v, h, i, j, t)
            if j < t:
                z += (o.named(self.pos[r], t - 1),)
            if len(h) == i + 2:
                return z + word((j,)) if j or j == t else z
            u = h[i + 1][1]
            J = h[: i + 1] + (w.END,)
            if u in self.marks and J == self.marks[u][0]:
                _, a, tail = self.marks[u]
                if j == t or a > r:
                    z += (o.named(self.pos[a], j - 1),)
                if j > 1:
                    z += word((j - 1,))
                cnt = cn.first_gap(self.gam[u], tail)
                z += word(tail[:cnt])
                t = tail[cnt]
            else:
                t = j

    def check(self, st):
        self.chart(st)
        assert len(self.a) == len(self.pos) and self.pos[-1] + 1 == len(self.f)
        assert all(i < j for i, j in zip(self.pos, self.pos[1:]))
        nodes = dict_rows(self.f)
        for x, c in enumerate(self.a):
            money = {}
            for i, h in enumerate(c):
                if not h:
                    continue
                charge = self.price(h, x)
                money[h] = charge
                assert follows(nodes, self.pos[x], self.pos[i], charge), (
                    self.v.label(),
                    "at",
                    i,
                    x,
                    h,
                    "need",
                    charge,
                    self.pos,
                    len(self.a),
                    len(self.f),
                )
                st["fees"] += 1
            order = [money[h] for h in sorted(money)]
            assert all(a < b for a, b in itertools.pairwise(order)), (
                self.v.label(),
                x,
                money,
                self.pos,
            )
        return self

    def move(self, n, st, cert=False):
        u = super().move(n, st, cert)
        return Reach(u.v, u.a, u.f, u.pos, u.marks)


def start(v: Ribbon, n, st, cert=False, limit=None):
    assert not v.whole
    f = v.form()
    pos0 = outline(v)
    q = v.q
    p = pos0[q]
    width = pos0[-1] - p
    assert f[-1][-1] == (p, B), (v.label(), pos0)
    if v.tight:
        assert width == 1
        block = (p,) + (p + 1,) * v.top
        stride = 2
    else:
        block = pos0[q:-1]
        stride = 1
    skip = int(v.d < 0 and q == v.r and q > 0 and pos0[q] == pos0[q - 1])
    tailwidth = len(block)
    pos = pos0[:q] + tuple(
        a + (i * stride + skip) * width for i in range(n + 1) for a in block
    )
    jobs = []
    z = 0
    for u, g in itertools.groupby(pos):
        span = len(tuple(g))
        if span > 1:
            jobs.append((z, span))
        z += span
    start = skip + n * stride + int(v.tight)
    extra = [p + j * width for j in range(start + 1, start + 1 + len(jobs))]
    f = gr.step(f, start + len(jobs))
    pos = list(pos)
    assert not extra or len(f) > extra[-1]
    a = rs.step(v.table(), n)
    assert len(pos) == len(a), (pos, len(a))
    marks = {}
    tags = v.data[2]
    starts = v.data[1]
    for i in range(q + 1, len(v.s)):
        J = tags[i]
        if J is None:
            continue
        anchor = starts[i] - 1
        end = next(
            (u for u in range(i + 1, len(tags)) if starts[u] != starts[i]), len(tags)
        )
        tail = tuple(map(w.degree, v.s[anchor + 1 : end]))
        for k in range(n + 1):
            shift = k * tailwidth
            marks[i + shift] = (w.moved(J, q, shift), anchor + shift, tail)
    for z, span in jobs:
        u = pos[z]
        tip = extra.pop()
        gap = tip - u
        j = z + span - 1
        old = j if j < q else q + (j - q) % tailwidth
        offset = j - old
        before = old - 1
        W = read(
            v.fees[before], {k: pos[k if k < q else k + offset] for k in range(old)}
        )
        assert W
        if limit and u + span * gap > limit:
            raise OverflowError("width")
        nodes = dict_rows(f[: tip + 1])
        assert follows(nodes, tip, u, W + word((0,))), (
            v.label(),
            j,
            old,
            W,
            u,
            tip,
            v.label(),
        )
        f = write(f[: tip + 1], u, W, span - 1, cert)
        for j in range(z + 1, len(pos)):
            pos[j] += min(j - z, span - 1) * gap
        extra = [k + gap * (span - 1) for k in extra]
        st["repair"] += 1
    return Reach(v, a, f[: pos[-1] + 1], tuple(pos), marks)
