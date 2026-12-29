"""把每个仍需保留的私段暂以末列位置登记，最后真要使用时按实际两侧宽度展开。"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from random import Random

from full import weak_y as w
from full.embedding import bt_standard
from full.raw_steps import Lookup
from low.native_bt import _word, bt_step, reachable

from . import marked_flat as mf
from . import root_material_cover as mc
from .flat_words import child, emit, fissure
from .graded_packets import Var
from .marked_cover import Lane
from .packet_cover import Q, cut, floor, norm, pay, seen, single, view


@dataclass(frozen=True)
class Box:
    base: tuple
    rows: tuple


class Site(Var):
    def degree(self, i):
        n = self.d[i]
        if isinstance(n, Box):
            return 0
        if isinstance(n, Lane):
            return n.degree
        if isinstance(n, tuple):
            return max(n[0], 0)
        return super().degree(i)

    def is_marker(self, j, p):
        return isinstance(self.d[j], int) and super().is_marker(j, p)

    def promote(self):
        x = self.x
        if x in self.X:
            g = self.U[self.X[x]]
        elif x in self.U:
            g = self.U[x]
        elif x in self.G:
            g = x
        else:
            return self
        p = self.G[g]
        d = self.degree(g)
        assert d >= self.degree(p)
        return type(self)(
            self.d[:p] + ((d, self.d[1][1]),) + self.d[p + 1 :],
            self.Y,
            self.B,
            self.loc,
        )

    def cost(self, j, h):
        if not h or h == self.minimum(j):
            return Var.cost(self, j, h)
        p = h[0][1]
        marker = self.d[p]
        if marker == 0 or isinstance(marker, tuple) and marker[0] < 0:
            return ((), ())
        if (
            (j in self.G and self.G[j] == p)
            or (j in self.U and self.G[self.U[j]] == p)
            or p in self.cover[j]
        ):
            return super().cost(j, h)
        if isinstance(marker, Lane):
            assert not self.accum(j, p)
            A = marker.price(h)
            return tuple(
                single(k // 2, self.id(i)) if k % 2 else floor(k // 2) for k, i in A
            )
        assert isinstance(marker, tuple), (p, marker, h, self.Y, self.d)
        d = self.degree(p)
        before = tuple(x for x in self.accum(j, p) if x >= floor(d))
        A = super().cost(j, h)
        assert A[: len(before)] == before, (before, A)
        return before + (floor(d),) * marker[1] + A[len(before) :]

    def small(self, p):
        return next(
            Q(i)
            for i, h in enumerate(self.T[p])
            if h == Q(i) and isinstance(self.d[i], tuple) and self.d[i][0] < 0
        )

    def audit(self, D, st):
        self.check()
        for j, tag in enumerate(self.d):
            if isinstance(tag, Box):
                assert isinstance(self.d[j - 1], Lane)
                self.small(j - 1)
                continue
            if j in self.G or j in self.U or j in self.X:
                continue
            if isinstance(tag, Lane):
                d = D
            elif isinstance(tag, tuple) and tag[0] >= 0:
                d = tag[0]
            else:
                continue
            V = seen(self.B, self.loc[j])
            R = V if V and V[0][1] else V[1:]
            if R:
                assert norm(*pay(R, self.id(j))) <= (single(d, R[0][0]),)
                st["caps"] += 1
        return self


class Walk:
    put = staticmethod(emit)

    def __init__(self, z, layout, names):
        self.z = z
        self.P = layout
        self.names = names

    def real(self):
        z = self.z
        shell = mc.View(z, self.names)
        a = []
        for i, x in enumerate(z.Y):
            tag = z.d[i]
            if isinstance(tag, Box):
                p = i - 1
                s = z.small(p)
                t = list(z.T[:i])
                start = len(t)
                self.put(t, p, tag.base, tag.rows)
                if tag.rows:
                    v = mf.fill(self.P, t, p, w.decode(tuple(t), check=False), s)
                    a.extend(v[start:])
                else:
                    a.extend(mf.marks(self.P, *mf.reference(t, p, s)))
            elif i in z.U and z.closed_bag(z.U[i]):
                a.extend(e + x - 1 for e in shell.bag(z.U[i]))
            else:
                a.append(x)
        return tuple(a)

    def show_last(self):
        z = self.z
        p = z.x - 1
        s = z.small(p)
        x = z.id(p)
        a = list(z.T[:-1])
        g = list(z.d[:-1])
        loc = list(z.loc[:-1])
        for i, c in enumerate(self.P.rows, 1):
            assert not c.exponent
            d = c.d
            gap = len(a) - p - 1
            a.append(a[p] + (Q(p, d + 1),) + ((),) * gap)
            g.append(-1 - d)
            loc.append(z.loc[p][:-1] + (x + i,))
            if c.named or c.material:
                a.append(a[p] + (Q(p, 1),) + ((),) * gap + (mf.L,))
                g.append(d)
                if c.named:
                    loc.append(None)
                    pre = Lookup(a[:p])
                    a.append(
                        tuple(min(v, pre.floor(k, s)) for k, v in enumerate(a[p]))
                        + (s,)
                        + ((),) * gap
                        + (mf.L, mf.L)
                    )
                    g.append(d)
                    loc.append(None)
                else:
                    h = view(z.B, z.loc[p][:-1] + (x + i,))[x + i][0][1]
                    loc.append(mc.closed_slot(z.loc[p][:-1] + (x + i,), 0, h))

        n = type(z)(tuple(g), w.decode(tuple(a), check=False), z.B, loc)
        return type(self)(n, self.P, self.names)

    def open(self, n, st, initial=False, check=False):
        old = self.z
        q = old.d[-1]
        p = old.x - 1
        W = q.rows[-1]
        A = W[:-1]
        k = fissure(q.base, W)
        oldm = old.d[p].bound
        count = len(self.P.rows) + len(q.rows)
        width = len(self.P.rows)
        kept = q.rows[:-1]
        a = list(old.T[: p + 1])
        labels = list(old.d[:p])
        loc = list(old.loc[:p])
        frame = old.loc[p][:-1]
        b = 2 * count if initial else old.id(p)
        if initial:
            loc = [(0,), (count,)]
        extra = len(oldm) + 1

        def stash(M, T, x):
            u = len(a) - 1
            a.append(a[u] + (Q(u, M[-1]),))
            labels.extend((Lane(M[:-1], M[-1]), Box(M[:-1] if not M[-1] else M, T)))
            loc.extend((frame + (x,), frame + (x + width + len(T),)))
            return u

        for i in range(k, len(A)):
            v = A[: i + 1]
            first = tuple(t for t in kept if t[: i + 1] > v)
            u = stash(v, first, b)
            child(a, u, W[i])
            b += count
        j = W[-1]
        if j:
            d = j - 1
            parent = 0 if initial else old.id(p)
            src = bt_step(old.B, extra + n + int(bool(A)))
            slot = old.loc[-1]
            cap = cut(src, slot, seen(src, slot)[:-1] + ((parent, ()),))
            if check:
                assert reachable(src, cap)

            def lane(l):
                return A + (d,) * (extra + l + 1)
        else:
            cap = old.B

            def lane(l):
                return W

        body = bt_step(cap, n + len(A) - k + 2 * int(initial))
        u = stash(lane(0), kept, b)
        child(a, u, j)
        from full.raw_steps import step

        a = step(tuple(a), n)
        for l in range(1, n + 1):
            tag = lane(l)
            labels.extend(
                (Lane(tag[:-1], tag[-1]), Box(tag if tag[-1] else tag[:-1], kept))
            )
            loc.extend((frame + (b + l * count,), frame + (b + l * count + count - 1,)))
        st["series"] += 1
        st["positive"] += bool(j)
        st["intermediate"] += len(A) - k
        site = Site(tuple(labels), w.decode(a, check=False), body, loc).settle()
        return Walk(site, self.P, self.names)

    def step(self, n, st, check=False):
        old = self.z
        y = self.real()
        u = self
        if isinstance(old.d[-1], Box) and not old.d[-1].rows:
            u = self.show_last()
            assert u.real() == y
            st["expose"] += 1
        if isinstance(u.z.d[-1], Box):
            v = u.open(n, st, check=check)
        else:
            v = type(self)(
                mc.View(u.z, self.names).step(n, st, check).c, self.P, self.names
            )
        v.z.audit(self.P.rows[-1].d, st)
        assert v.z.B < old.B
        if check:
            assert reachable(old.B, v.z.B)
        target = w.step(y, n, check=False)
        assert target == v.real(), (y, n, v.real(), target)
        st["total"] += 1
        return v


def start(a, b, n, st, check=False):
    d = 3 + max(map(len, a.rows))
    z = Site(
        (0, (-1, d), Lane((0, 0), 0), Box((0, 0), a.rows)),
        (1, 2, 4, 8),
        b.bt(),
        [(0,), (0,), (0,), (len(b.bt()) - 1,)],
    )
    names = {
        mc.fee(mf.thin(r.material)): mf.thin(r.material)
        for r in a.chart.rows
        if r.material
    }

    obj = Walk(z, a.chart, names)
    assert obj.real() == a.raw()
    v = obj.open(n, st, initial=True, check=check)
    if check:
        assert reachable(b.bt(), v.z.B)
    v.z.audit(a.chart.rows[-1].d, st)
    assert v.real() == w.step(a.raw(), n, check=False)
    return v


def run(d, N, seed=1340):
    from .marked_flat_checks import tables

    st = Counter()
    rng = Random(seed)
    for i, (a, b) in enumerate(tables(d, N, seed)):
        if not bt_standard(b.bt()):
            continue
        n = rng.randrange(3)
        trace = [n]
        try:
            w0 = start(a, b, n, st, i % 15 == 0)
            for _ in range(105):
                s = w0.z
                if not s.Y:
                    break
                x = len(tuple(_word(s.B)))
                if x > 999:
                    break
                n = (
                    rng.choice((0, 0, 0, 0, 0, 1, 1, 2))
                    if x < 205 and len(w0.real()) < 51
                    else 0
                )
                trace.append(n)
                w0 = w0.step(n, st, check=st["total"] % 176 == 1 and x < 115)
        except Exception:
            print("error", d, a, trace, flush=True)
            raise
    print(d, st)


if __name__ == "__main__":
    import sys

    run(*map(int, sys.argv[1:]))
