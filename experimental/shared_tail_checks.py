"""闭串后的任意次串。标记真支，复算上界与两次压低位置。"""

from collections import Counter
from itertools import combinations_with_replacement
from random import Random

from experimental import cnf_upper as cn
from experimental import p2_price as p
from experimental import shared_tail as s
from experimental.pocket_insert import (
    Replay,
    _fire,
    _lower,
    _run,
    _shift,
    one,
)
from full import weak_y as w
from full.embedding import bt_standard
from full.normal_y import normalize
from low.native_bt import bt_step, show_bt


def head(d, m, ds):
    yy = s.high(d, len(m), ds)
    r = p.State(yy, d, {3 + 2 * j: t for j, t in enumerate(m)})
    r.tags = {z: t for z, t in zip(range(2 + 2 * len(m), len(yy)), ds)}
    r.limit = ds
    assert r.real() == s.raw(d, m, ds)
    return r


class Chart(p.Chart):
    def clock(self, x, src, b):
        c = self.c
        h = w.extend((), src, self.d + 1)
        t = []
        for j in sorted(self.s.tags):
            if src < j < b and j < x and c.a[x][j] >= w.extend(h, j, 0):
                a = c.a[x][j]
                assert (
                    len(a) == 3
                    and a[0] == h[0]
                    and a[1][1] == j
                    and a[1][2] <= self.s.tags[j]
                )
                k = a[1][2]
                while t and t[-1] < k:
                    t.pop()
                t.append(k)
        return tuple(t)

    def price(self, x, i, h):
        if not h:
            return ()
        c = self.c
        a, k = h[0][1:]
        if a == c.start[x] or k <= self.d:
            return super().price(x, i, h)
        if len(h) > 2:
            b = h[1][1]
            u, t = self.seen(x, a, b)
            if self.c.live(b, x):
                assert h == w.extend(w.extend((), a, self.d + 1), b, 0)
                return u
            if b in self.s.tags:
                assert len(u) > 1
                seq = self.s.limit
                mark = self.clock(b, a, b)
                idx = next(
                    j for j, z in enumerate(seq) if j >= len(mark) or mark[j] != z
                )
                assert self.clock(x, a, b) == mark
                k = seq[idx]
                assert h[1][2] <= k
                after = cn.price(h[1:], ((),) * (b + 1), (k,))
                return (
                    u
                    + cn.word(seq[:idx])
                    + tuple((r, self.s.f[z] if r % 2 else z) for r, z in after)
                )
        if x in self.s.tags and len(h) == 2:
            u, t = self.seen(x, a, x)
            assert len(u) > 1
            return u + cn.word(self.s.limit)
        return super().price(x, i, h)

    def verify(self):
        c = self.c
        for i, z in self.s.tags.items():
            assert i in c.high and i not in c.marks
            a = c.high[i][0]
            h = w.extend((), a, self.d + 1)
            clock = self.clock(i, a, i)
            out = clock
            while out and out[-1] < z:
                out = out[:-1]
            assert out + (z,) <= self.s.limit
            for j in range(i + 1, len(c.a)):
                assert c.a[j][i] <= w.extend(h, i, z)
                if j in c.high and c.high[j][0] == a and c.a[j][i] >= w.extend(h, i, 0):
                    assert j in self.s.tags
            ar = [u for u, g in self.s.heads[i] if c.high[u][0] == a]
            assert ar
            for k in range(ar[-1] + 1, i):
                if c.a[i][k] >= w.extend(h, k, 0):
                    assert k in self.s.tags
        for i, C in enumerate(c.a):
            prices = {
                h: self.price(i, j, h) for j, h in enumerate(C) if h and h != c.weak[i]
            }
            cost = [v for h, v in sorted(prices.items())]
            assert all(a < b for a, b in zip(cost, cost[1:])), (
                "order",
                self.s.y,
                i,
                prices,
            )


def follow(u, n):
    t, z = u.move(n)
    if t == "price":
        z.tags = dict(u.tags)
    else:
        yy = u.y if t == "ordinary" else u.y + (u.header(len(u.y) - 1),)
        a = p.jump.origin(yy, n)
        z.tags = {j: u.tags[g] for j, g in enumerate(a) if g in u.tags}
    z.limit = u.limit
    return t, z


def run(d, m, ds, n0, ns, check=True):
    old = head(d, m, ds)
    assert w.bad_root(old.c.a[-1]) == 1
    kind, u = follow(old, n0)
    seq = [u]
    kinds = []
    for n in ns:
        if not u.y or len(u.y) > 28 or len(u.real()) > 60 or u.y[-1] > 10**7:
            break
        typ, u = follow(u, n)
        seq.append(u)
        kinds.append(typ)
    levels = sorted(
        {normalize(t) for v in seq for t in v.bags.values()}
        | {normalize(t) for t in m}
        | {()}
    )
    num = {t: i for i, t in enumerate(levels)}
    items = [Chart(v, num) for v in seq]
    fees = [p.entry(d, ((),) * num[normalize(t)])[1][1] for t in m]
    base = (
        (),
        p.bound(d)[1][:1] + tuple(fees) + tuple((0, p.K(1, 1) * k) for k in ds + (0,)),
    )
    assert bt_standard(base)
    b = bt_step(base, items[0].s.width - 1)
    items[0].verify()
    assert items[0].covers(b)
    for n, typ, x, z in zip(ns, kinds, items, items[1:]):
        z.verify()
        b = p.advance(x, z, b, n, typ, check=check)
    return Counter(kinds)


def test(d, N, seed=11):
    r = Random(seed)
    atlas = [(), (1,), (1, 1), (1, 2), (1, 2, 1), (1, 2, 5), (1, 2, 5, 8, 1)]
    c = Counter()
    for j in range(N):
        m = tuple(
            sorted(r.choices(atlas, k=r.randrange(1, 4)), key=normalize, reverse=True)
        )
        ds = tuple(sorted(r.choices(range(d + 1), k=r.randrange(5)), reverse=True))
        n0 = r.randrange(3)
        ns = [r.choice([0, 0, 0, 0, 0, 1, 1, 2]) for _ in range(25)]
        try:
            c.update(run(d, m, ds, n0, ns, j % 9 == 0))
        except Exception:
            print(j, m, ds, n0, ns, flush=True)
            raise

    return c


def start(d, m, ds, groups=2):
    old = head(d, m, ds)
    _, base = follow(old, groups)
    actual = base.real()
    H = len(old.y) - 2
    last = 1 + groups * H
    bags = {g - 1: t for g, t in base.bags.items() if g < last}
    f = []
    idx = 0
    for j in range(last + 3):
        f.append(idx)
        idx += 1 + len(bags.get(j - 1, ()))
    assert base.y[last + 1 : last + 3] == actual[f[last + 1] : f[last + 2] + 1]
    s = f[last + 2] + 1
    v = w.step(actual[:s], 7, check=False)
    e = w.step(base.y[: last + 3], 7, check=False)
    t = w.encode(e[:-1], check=False)
    f = tuple(f[:-1]) + tuple(range(s - 1, len(v) - 1))
    v = v[:-1] + (v[-2] + 2,)
    r = Replay(d, t, v, f, bags, len(t) - 2, ())
    r.check()
    return r, H


def fire(r, c, u, h):
    assert len(r.rail) >= 2
    v = _lower(r.y, r.f[c], r.f[u], _shift(h, r.f))
    delta = r.rail[-1] - r.f[c]
    r.rail = tuple(i + delta for i in r.rail[:-1])
    r.y = _run(v, 1)[: r.rail[-1] + 1]
    r.f = r.f[:u] + tuple(i + delta for i in r.f[c:])
    r.bags = {i: t for i, t in r.bags.items() if i + 1 < u} | {
        i + u - c: t for i, t in r.bags.items() if i >= c
    }
    r.es = _fire(r.es, c, u, h)
    r.marker += (u - c) * (r.marker >= c)
    r.check()


def channel(p, q, d, k):
    return w.extend(one(p, d + 1), q, k)


def case(d, m, ds, i):
    r, H = start(d, m, ds)
    p = 1 + H
    s = len(m)
    q = p + 2 * s - 1
    at = q if not i else q + 1 + i
    toll = channel(p, at, d, ds[i - 1] if i else 0)
    origin = one(p, d + 1)
    r.allocate(4)
    # 先在第一枚专用对以前添加一枚普通点。
    r.fire(p + 1)
    q += 1
    at += 1
    toll = channel(p, at, d, ds[i - 1] if i else 0)
    assert r.es[q][p + 1] >= channel(p, p + 1, d, d)
    z = len(r.es) - 1
    assert r.es[z][at] >= toll
    fire(r, at, z, toll)
    assert r.es[z][p] == origin
    assert r.es[z][p + 1] >= channel(p, p + 1, d, d)
    fire(r, p, z, origin)
    assert r.es[z][p] == one(p, d)
    assert r.es[-1][p + 1] >= channel(p, p + 1, d, d)
    assert r.es[z][p + 1] >= channel(p, p + 1, d, d)
    if i:
        assert r.es[-1][q] >= channel(p, q, d, 0)
        assert r.es[z][q] >= channel(p, q, d, 0)
    # 原边界以前再给出一完整首块
    moved = z
    fire(r, moved, moved + 2, one(moved, d + 1))
    assert all(
        r.es[-1][j] >= channel(moved, j, d, d) for j in range(moved + 1, moved + 2)
    )
    assert r.es[moved + 2][moved] == one(moved, d)
    r.close(next(k for k in r.plain() if k < r.marker))
    return len(r.y), len(r.bags)


def ports():
    c = Counter()
    for d in range(3):
        for m in [((1,),), ((1, 2), ()), ((1, 2, 4), (1,))]:
            for seq in [(), (0, 0), (d, 0)]:
                for i in range(len(seq) + 1):
                    size, bags = case(d, m, seq, i)
                    c["length"] = max(size, c["length"])
                    c["bags"] += bags
                    c["paths"] += 1
    return c


def inversion():
    c = Counter()
    for d in range(4):
        count = 0
        for j in range(5):
            for ul in combinations_with_replacement(range(d + 1), j):
                v = ul[::-1]
                for m in [((),), ((1,),), ((1, 2), ()), ((1, 3), (1, 2), (1, 1))]:
                    z = s.build(False, d, m, v)
                    assert s.read(False, d, z) == (m, v), (z, m, v, s.read(False, d, z))
                    count += 1
                for n in [((),), (((),), ()), (((), ((0, ()),)), ((),), ())]:
                    b = s.build(True, d, n, v)
                    assert s.read(True, d, b) == (n, v), (
                        show_bt(b),
                        n,
                        v,
                        s.read(True, d, b),
                    )
                    count += 1
        c[d] = count
    return c


if __name__ == "__main__":
    print(inversion())
    print(ports())
    for d in range(4):
        print(d, test(d, 700))
