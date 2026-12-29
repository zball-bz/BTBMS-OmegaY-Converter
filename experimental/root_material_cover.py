"""带真闭材料的四点组覆盖试验。只在能独立求到实际材料代表时运行。"""

from __future__ import annotations

from collections import Counter
from random import Random

from full import weak_y as w
from full.embedding import bt_standard
from full.normal_y import normalize
from low.native_bt import _copy, _key, _word, bt_step, reachable

from .packet_cover import Chart, cut, move, norm, pay, repair, seen
from .root_material import Shelf
from .strong_anchors import K


def height(d, x, b):
    return K(x, x) * d + tuple(c or ((x, ()),) for c in _copy(b, 0, x + d + 1))


def ground(d, x, A):
    v = A[d:]
    assert v[0] == ((x, ()),)
    return _copy(
        tuple(() if a == ((x, ()),) else a for a in v), x + d + 1, -(x + d + 1)
    )


def fee(t):
    if not t:
        return ((),)
    from convert import pair

    f = pair("y", normalize(t), roundtrip=True)[1]
    return f if any(f) else ((),) + f


def closed_slot(loc, pos, h):
    x = loc[-1]
    return loc[:-1] + ((x, pos), x + len(h))


def start(h, T, n, check=False):
    """P(T,1)[n] 的首覆盖，T 可以空。"""
    d, m = h.d, h.m
    b = fee(T)
    x = m + 1
    step = 1 + 3 * m + 1 + int(bool(T))
    a = w.step(h.raw((1,) * int(bool(T)) + (1,)), n, check=False)
    D = height(d, x, b)
    top = h.B(b + ((),))
    width = 2 * n + 6
    f = bt_step(top, width)
    assert f[-1] == ((0, D),) * (width + 1)
    paid = f[:-1] + (f[-1][:-1] + ((0, ()),),)
    rows = bt_step(paid, 2 * n + 3)
    loc = [(0,), (x,)]
    for i in range(n + 1):
        p = (2 + 2 * i) * x
        g = p + x
        loc.append((p,))
        for j in range(m):
            loc += [(p + 1 + j,), None, None]
        loc.append((g,))
        if T:
            loc.append(closed_slot((g,), i, D))
    rows = cut(rows, loc[-1])
    assert len(loc) == 2 + (n + 1) * step
    if check:
        assert reachable(f, rows)
    model = Chart(d, a, rows, loc)
    model.check()
    return View(model, {b: T})


class View:
    def __init__(self, chart, names):
        self.c = chart
        self.names = names

    def bag(self, g):
        z = self.c
        x = z.id(g)
        h = seen(z.B, z.loc[g])[z.real[g]][1]
        return self.names[ground(z.degree(g), x, h)]

    def raw(self):
        z = self.c
        ans = []
        for i, v in enumerate(z.Y):
            if i in z.U and z.closed_bag(z.U[i]):
                ans.extend(u + v - 1 for u in self.bag(z.U[i]))
            else:
                ans.append(v)
        return tuple(ans)

    def step(self, n, st, check=False):
        z = self.c
        before = self.raw()
        t = z.x
        if t in z.U and z.closed_bag(z.U[t]):
            g = z.U[t]
            s = self.bag(g)
            z = self.pay(g, s, n, st, check)
        else:
            st["ordinary"] += 1
            st["opened"] += t in z.X
            st["pop"] += t in z.U
            z = z.step(n, check=check)
        out = View(z, self.names)
        assert out.raw() == w.step(before, n, check=False)
        assert z.B < self.c.B
        if check:
            assert reachable(self.c.B, z.B)
        st["steps"] += 1
        return out

    def pay(self, g, s, n, st, check):
        z = self.c
        if hasattr(z,"promote"):
            z=z.promote()
        d=z.degree(g)
        X = z.loc[g]
        x = X[-1]
        c = seen(z.B, X)
        j = z.real[g]
        r, H = c[j]
        low = s[-1] == 1
        t = s[:-1] if low else w.step(s, n, check=False)
        b = fee(t)
        if b not in self.names:
            self.names[b] = t
        else:
            assert normalize(t) == normalize(self.names[b])
        y = height(d, x, b)
        assert y < H
        key = _key(y, x)
        p = z.G[g]
        q = z.id(p)
        V = z.accum(g, p)
        prefix = repair(c[:j], x, V, key, r)
        times = 2 * n + 1 if low else 1
        amt = norm(*V, *([key] * times))
        assert norm(*pay(prefix, x), *([key] * times)) == amt
        u = prefix + ((r, y),) * times
        st["charged"] += 1
        if not n or not low:
            bb = cut(z.B, X, u)
            loc = z.loc[: g + 1]
            if t:
                loc.append(closed_slot(X, len(prefix), y))
            labels=z.d[:len(loc)]if isinstance(z.d,tuple)else d
            res = type(z)(labels, z.Y[: len(loc)], bb, loc).settle()
            res.check()
            return res

        st["split"] += 1
        W = cut(z.B, X, u + ((q, ()),))
        if check:
            assert reachable(z.B, W)
        b = bt_step(W, times)
        loc = z.loc[: g + 1]
        zp = z.loc[p]
        for i in range(n + 1):
            k = 2 * i * (x - q)
            if i:
                new = zp[:-1] + (q + k,)
                loc.extend(move(f, zp, new) for f in z.loc[p : g + 1])
            if t:
                loc.append(closed_slot(loc[-1], len(prefix) + i, y))
        b = cut(b, loc[-1])
        a = w.step(z.Y, n, check=False)
        if t:
            span = g + 1 - p
            f = list(a[:p])
            for i in range(n + 1):
                upto = p + span * i
                f.extend(a[upto : upto + span])
                f.append(2 * f[-1] - a[upto] - d)
            a = tuple(f)
        labels=z.d[:p]+(z.d[p:g+1]+(d,)*bool(t))*(n+1) if isinstance(z.d,tuple) else d
        res = type(z)(labels, a, b, loc).settle()
        res.check()
        return res


def run(d, N, seed=613):
    st = Counter()
    rng = Random(seed)
    names = [
        (1,),
        (1, 1),
        (1, 1, 1),
        (1, 2),
        (1, 2, 1),
        (1, 2, 3),
        (1, 2, 2),
        (1, 2, 4),
        (1, 2, 4, 7),
    ]
    for i in range(N):
        m = 1 + i % 3
        h = Shelf(d, m)
        T = rng.choice(names)
        n = rng.randrange(3)
        trace = []
        try:
            s = start(h, T, n, i < 3)
            assert s.raw() == w.step(h.raw(T + (1,)), n, check=False)
            for _ in range(35):
                if not s.c.Y:
                    break
                lng = len(tuple(_word(s.c.B)))
                if lng > 690:
                    break
                cert = not st["steps"] % 129 and lng < 141
                if len(s.c.Y) > 60 or lng > 276:
                    k = 0
                else:
                    k = rng.choice((0, 0, 0, 0, 0, 1, 1, 2))
                trace.append(k)
                z = s.step(k, st, cert)
                st["tested"] += cert
                if cert:
                    assert bt_standard(z.c.B)
                s = z
        except Exception:
            print("FAIL", h, T, n, trace, st, flush=True)
            raise
    print(d, st)


if __name__ == "__main__":
    import sys

    run(*map(int, sys.argv[1:]))
