"""第一复制点以内，按最高价的第二对计算康托尔正规和。见 ridge_profile.md。"""

from __future__ import annotations

from dataclasses import dataclass
from random import Random

from full import weak_y as wy
from full.embedding import bt_standard
from low.native_bt import bt_step

from . import cnf_upper as cn
from . import dormant
from .strong_anchors import I, K


def _check(d, degrees):
    if (
        type(d) is not int
        or d < 1
        or not degrees
        or any(type(t) is not int or not 0 <= t <= d for t in degrees)
        or tuple(sorted(degrees, reverse=True)) != degrees
    ):
        raise ValueError("需要 d≥1，次数串非空、弱降且每项介于 0 和 d 之间")


def edge(d, degrees, *, plus=True):
    """Z⁺ 或 Z⁻ 的实 Y 词。"""
    ds = tuple(degrees)
    _check(d, ds)
    high = wy.extend((), 0, d + 1)
    low = wy.extend((), 0, d)
    tab = [(), (high,)]
    q = []
    for j, r in enumerate(ds, 1):
        q.append(wy.extend(high, j, r))
        tab.append((high if plus or j < len(ds) else low,) + tuple(q))
    return wy.decode(tuple(tab), check=True)


def target(d, degrees, *, plus=True):
    """对应端点已证的 BT 上界。"""
    ds = tuple(degrees)
    _check(d, ds)
    pre = ((0, K(1, 1) * d + K(1, 0)), (0, K(1, 1) * d))
    if plus or ds[-1] == 0:
        return ((), pre + tuple((0, K(1, 1) * e) for e in ds) + ((0, ()),))
    return (
        (),
        pre
        + tuple((0, K(1, 1) * e) for e in ds[:-1])
        + ((0, K(1, 1) * (ds[-1] - 1) + I(1)),),
    )


def profile(y, d):
    """对每个主号 p 及终点 x，返回 γ_p(x) 的次数串。"""
    a = wy.encode(y)
    ret = {}
    for x, col in enumerate(a):
        for p, h in enumerate(col):
            if h and h[0][2] > d + 1:
                raise ValueError("首次数越界")
            high = wy.extend((), p, d + 1)
            if h == high and any(v >= high for v in col[p + 1 :]):
                raise ValueError("出现三点最高同价")
            ds = []
            for q in range(p + 1, x):
                if a[q][p] != high:
                    continue
                pay = col[q]
                if pay >= wy.extend(high, q, 0):
                    assert len(pay) == 3 and pay[0] == high[0] and pay[1][1] == q
                    r = pay[1][2]
                    while ds and ds[-1] < r:
                        ds.pop()
                    ds.append(r)
            ret[p, x] = tuple(ds)
    return ret


@dataclass(frozen=True)
class Chart:
    a: tuple
    d: int
    ds: tuple
    gam: dict

    @classmethod
    def read(cls, y, d, ds):
        a = wy.encode(y)
        g = profile(y, d)
        for (p, x), seq in g.items():
            assert seq <= ds and (seq < ds or a[x][p] != wy.extend((), p, d + 1))
        return cls(a, d, ds, g)

    def price(self, h):
        if not h:
            return ()
        d = self.d
        p, k = h[0][1:]
        price = ((2 * d + 1, p),)
        if k <= d:
            return price + cn.price(h, ((),) * (p + 1), (d,))
        base = price + ((2 * d, 0),)
        if len(h) == 2:
            return base + cn.word(self.ds)
        q = h[1][1]
        return base + cn.price(h[1:], (self.gam[p, q],) * (q + 1), self.ds)

    def covers(self, b):
        if len(b) != len(self.a):
            return False
        paths = tuple(dormant._column(c, x, self.d) for x, c in enumerate(b))
        for x, c in enumerate(self.a):
            if b[x] and not b[x][0][1]:
                return False
            for i, h in enumerate(c):
                if not h:
                    continue
                pay = self.price(h)
                t = x
                while t > i:
                    t = next((p for z, p in paths[t] if z >= pay), -1)
                if t != i:
                    return False
        return True


def start(y, d, degrees, *, check=True):
    """覆盖严格早于 Z⁺ 的任意标准 y。"""
    ds = tuple(degrees)
    if not y:
        return ()
    if not y < edge(d, ds):
        raise ValueError("Y 词不在指定开初段内")
    b = bt_step(target(d, ds), len(y) - 1)
    if check:
        assert bt_standard(b) and Chart.read(y, d, ds).covers(b)
    return b


def descend(y, b, d, degrees, n, *, check=True):
    ds = tuple(degrees)
    c = Chart.read(y, d, ds)
    if check:
        assert bt_standard(b) and c.covers(b)
    if not y or y[-1] == 1 or n == 0:
        return y[:-1], b[:-1]
    a = wy.bad_root(c.a[-1])
    v = wy.step(y, n)
    nxt = Chart.read(v, d, ds)
    x = len(y) - 1
    w = max(nxt.price(h) for h in nxt.a[x][a:])
    assert w < c.price(c.a[x][a])
    form = dormant._ordinary(b, a, w, d, check)
    t = bt_step(form, n)
    if check:
        assert t < b and bt_standard(t) and nxt.covers(t)
    return v, t


def test(degree=3, maxwidth=3, trials=5, hard=True):
    from itertools import combinations_with_replacement

    rng = Random(543)
    count = moves = 0
    for d in range(1, degree + 1):
        pairs = []
        for m in range(1, maxwidth + 1):
            for tail in combinations_with_replacement(range(d + 1), m):
                ds = tail[::-1]
                u, v = edge(d, ds, plus=False), edge(d, ds)
                c, b = target(d, ds, plus=False), target(d, ds)
                assert (
                    wy.standard(u)
                    and wy.standard(v)
                    and u[:-1] == v[:-1]
                    and v[-1] == u[-1] + 1
                )
                assert bt_standard(b) and bt_standard(c) and c <= b
                pairs.append((ds, u, v))
                count += 1
                for k in range(trials):
                    y = wy.step(v, k % 3) if k else u
                    t = start(y, d, ds, check=hard)
                    for _ in range(6):
                        if len(y) < 2 or len(y) > 18 or max(y) > 30000:
                            break
                        chart = Chart.read(y, d, ds)
                        for row in wy.rows(y):
                            vals = [chart.price(h) for h, p in row]
                            assert all(a < b for a, b in zip(vals, vals[1:])), (
                                d,
                                ds,
                                y,
                                row,
                                vals,
                            )
                        n = rng.choice((0, 1, 1, 2))
                        y, t = descend(y, t, d, ds, n, check=hard)
                        moves += 1
        pairs.sort()
        assert all(l[2] < r[1] for l, r in zip(pairs, pairs[1:]))
    return count, moves


if __name__ == "__main__":
    print(test())
