"""直接树共用头、各档根表与高度内再次释放的实际覆盖。"""

from __future__ import annotations

from collections import Counter
from random import Random

from full import raw_steps as raw
from full import weak_y as w
from full.embedding import bt_standard
from low.native_bt import _word, bt_step, reachable

from . import direct_words as dw
from . import marked_flat as mf
from . import root_material_cover as mc
from .direct_profile import family
from .marked_flat_cover import Box, Lane, Q, Site, Walk
from .marked_trees_checks import samples
from .packet_cover import cut, floor, seen, shifted, wire


class Zone(Site):
    def __post_init__(self):
        super().__post_init__()
        self.head = []
        self.threshold = []
        a = 0
        prev = -1
        q = ()
        for j, tag in enumerate(self.d[: len(self.Y)]):
            if not isinstance(tag, Box):
                if prev >= 0 and self.loc[j] and self.loc[j] == self.loc[prev]:
                    a = j
                    x = self.d[prev]
                    v = x.bound if isinstance(x, Lane) else ((0,) if x == 0 else (0, 0))
                    q = tuple(floor(k) for k in v)
                prev = j
            self.head.append(a)
            self.threshold.append(q)

    def cutoff(self, j):
        return self.head[j]

    def ordered(self, j, a, b):
        return a < b or a == b == self.threshold[j]

    def cost(self, j, h):
        if h and h[0][1] < self.head[j] and h != self.minimum(j):
            c = self.d[h[0][1]]
            if not isinstance(c, tuple) or c[0] >= 0:
                return self.threshold[j]
        return super().cost(j, h)

    def ordinary(self, n, check):
        x = self.x
        h = self.head[x]
        if not h or x in self.G:
            return super().ordinary(n, check)
        c = w.bad_root(self.T[x])
        assert c >= h, (x, h, c, self.Y, self.d)
        last = h + 1 + int(h + 1 < x and isinstance(self.d[h + 1], Box)) == x
        drop = n == 0
        if drop and not last:
            return super().ordinary(n, check)
        m = self.threshold[x]
        y = w.step(self.Y, n, check=False)
        dest = self.loc[x]
        if not drop:
            shift = type(self)(self.moved(1), y[: x + 1], self.B, self.loc)
            fee = max(m, *(shift.cost(x, t) for t in shift.T[x][c:]))
        else:
            assert c == h
            fee = m
        free = c == h and fee == m
        if drop:
            assert free
        assert fee < self.cost(x, self.T[x][c]), ("overspend", c, h, m, fee)
        b1 = wire(self.B, dest, fee, self.id(c), check)
        ready = type(self)(self.d, self.Y, b1, self.loc).settle()
        u = ready.loc
        b2 = bt_step(ready.B, n + int(free))
        loc = u[: c if free else x] + shifted(u, c, x, n + int(free), u[x])
        end = next(k for k in reversed(loc) if k)
        return cut(b2, end), loc

    def audit(self, D, st):
        super().audit(D, st)
        for i, tag in enumerate(self.d):
            h = self.head[i]
            if (
                not h
                or i == h
                or isinstance(tag, Box)
                or i in self.G
                or i in self.U
                or i in self.X
            ):
                continue
            assert self.T[i][h] >= Q(h), (h, i, self.T[i], self.d)
        if self.Y:
            assert (
                self.head[self.x] < self.x - int(isinstance(self.d[-1], Box))
                or not self.x
            )
        return self


class Proof(Walk):
    put = staticmethod(dw.emit)

    def stash_box(self, q, V, T):
        return Box(V, T)

    def enter(self, W, F):
        return Box(W, F)

    def width(self, T, q=None):
        return 1 + len(self.P.rows) + sum(self.width(F) if F else 1 for _, F in T)

    def open(self, n, st, initial=False, check=False):
        old = self.z
        assert isinstance(old.d[-1], Box)
        q = old.d[-1]
        last = old.x - 1
        v = old.d[last].bound
        p = old.id(last)
        frame = old.loc[last][:-1]
        labels = list(old.d[:last])
        loc = list(old.loc[:last])
        a = list(old.T[: last + 1])

        def stash(M, V, T, b, write=True):
            z = len(a) - 1
            labels.append(Lane(M[:-1], M[-1]))
            loc.append(frame + (b,))
            marker = self.stash_box(q, V, T)
            if marker is not None:
                if write:
                    a.append(a[z] + (Q(z, M[-1]),))
                labels.append(marker)
                loc.append(frame + (b + self.width(T, q) - 1,))
            return z

        while True:
            W, F = q.rows[-1]
            earlier = q.rows[:-1]
            k = dw.fissure(q.base, W)
            if not F:
                break
            st["active"] += 1
            for i in range(k, len(W)):
                v = W[: i + 1]
                active = (
                    tuple(r for r in earlier if r[0][: i + 1] > v)
                    if i < len(W) - 1
                    else earlier
                )
                t = stash(v, v[:-1], active, p)
                dw.child(a, t, W[i])
                st["shared"] += i + 1 < len(W)
            p += self.width(earlier, q)
            v = W + (0,)
            q = self.enter(W, F)
            initial = False
            if not q.rows:
                stash(v,W,(),p)
                site=Zone(tuple(labels),w.decode(tuple(a),check=False),old.B,loc)
                st["last_marker"]+=1
                return type(self)(site,self.P,self.names).step(n,st,check=check)

        A = W[:-1]
        j = W[-1]
        extra = len(v) + 1
        step = self.width(earlier, q)
        b = p + 2 * step if initial else p
        if initial:
            assert last == 2
            loc = [(0,), (step,)]
        for i in range(k, len(A)):
            v = W[: i + 1]
            own = tuple(r for r in earlier if r[0][: i + 1] > v)
            t = stash(v, v[:-1] if not v[-1] else v, own, b)
            dw.child(a, t, W[i])
            b += step
        if j:
            src = bt_step(old.B, extra + n + int(bool(A)))
            slot = old.loc[-1]
            cap = cut(src, slot, seen(src, slot)[:-1] + ((p, ()),))
            if check:
                assert reachable(src, cap)

            def lane(l):
                return A + (j - 1,) * (extra + l + 1)
        else:
            cap = old.B

            def lane(l):
                return W

        body = bt_step(cap, n + len(A) - k + 2 * int(initial))
        y0 = lane(0)
        u = stash(y0, y0[:-1] if not y0[-1] else y0, earlier, b)
        dw.child(a, u, j)
        a = raw.step(tuple(a), n)
        for l in range(1, n + 1):
            tag = lane(l)
            stash(tag, tag if tag[-1] else tag[:-1], earlier, b + l * step, False)
        st["series"] += 1
        st["positive"] += bool(j)
        st["intermediate"] += len(A) - k
        site = Zone(tuple(labels), w.decode(a, check=False), body, loc).settle()
        return type(self)(site, self.P, self.names)

    def step(self, n, st, check=False):
        old = self.z
        v = super().step(n, st, check)
        if old.head[-1]:
            st["alias_steps"] += 1
            st["release"] += not v.z.head or old.head[-1] > v.z.head[-1]
        return v


def start(y, b, n, st, check=False):
    reserve = 3 + max(len(r[-1][0]) for r in family(y.rows))
    t = b.bt()
    z = Zone(
        (0, (-1, reserve), Lane((0, 0), 0), Box((0, 0), y.rows)),
        (1, 2, 4, 8),
        t,
        [(0,), (0,), (0,), (len(t) - 1,)],
    )
    names = {
        mc.fee(mf.thin(r.material)): mf.thin(r.material)
        for r in y.chart.rows
        if r.material
    }
    s = Proof(z, y.chart, names)
    assert s.real() == y.raw()
    v = s.open(n, st, initial=True, check=check)
    v.z.audit(y.chart.rows[-1].d, st)
    assert v.real() == w.step(y.raw(), n, check=False)
    if check:
        assert reachable(t, v.z.B)
    return v


def run(d, N, seed=1357, steps=100):
    rng = Random(seed)
    st = Counter()
    for i, (y, b) in enumerate(samples(d, N, seed, False)):
        if not bt_standard(b.bt()):
            continue
        n = rng.randrange(3)
        path = [n]
        try:
            s = start(y, b, n, st, i % 30 == 0)
            for _ in range(steps):
                v = s.z
                if not v.Y:
                    break
                size = len(tuple(_word(v.B)))
                if size > 980:
                    break
                n = (
                    rng.choice([0] * 7 + [1, 1, 2])
                    if size < 190 and len(v.Y) < 60
                    else 0
                )
                path.append(n)
                s = s.step(n, st, check=st["total"] % 183 == 1 and size < 130)
        except Exception:
            print("FAIL", y, b, path, flush=True)
            raise
    print(d, st, flush=True)


if __name__ == "__main__":
    import sys

    run(*map(int, sys.argv[1:]))
