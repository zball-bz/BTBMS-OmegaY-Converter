"""多名头双宿主真支的直接平移证书。见 j_high_returned.md 第五节。"""

from dataclasses import dataclass
from functools import lru_cache

from full import weak_y as wy
from full.normal_y import normalize

from . import j_crossing_names as names
from . import j_high_returned as high
from .reverse_open import _need


@dataclass(frozen=True)
class Witness:
    entry: high.Entry
    lower: tuple

    def move(self, y, n):
        p = self.entry.p
        c = self.entry.gap
        r = self.entry.raw[p:-1]
        return (
            y[:p]
            + tuple(v + k * c for k in range(n) for v in r)
            + tuple(v + n * c for v in y[p:])
        )

    def word(self, n):
        _need(type(n) is int and n >= 1, "须取正份")
        return self.move(self.lower, n)

    def compare(self, n):
        q, b, lo, w, hi = self.entry.compare(n)
        z = self.word(n)
        _need(self.entry.actual(n) == z, "逐笔真支与整体平移不符")
        u = normalize(z)
        _need(lo < w < u < hi, "真支不在截短式和上界之间")
        for j in range(len(z) - 4, len(z) - 1):
            r = wy.step(z[:j] + (z[j] + 1,), 2, check=False)
            _need(
                r[j] == z[j] and r[j + 1] >= z[j + 1] + int(j + 2 < len(z)),
                "三步下降未通过",
            )
        return q, b, w, u, hi


@lru_cache(maxsize=1024)
def certify(t):
    e = high.certify(t)
    s, d = high._prepare(t)
    prior, mark, low = s.previous
    u, a, offset, p = high._activate(s, d)
    high._restore(s, u, (prior, wy.moved(mark, a, offset), low), p, 0, False)
    v = (
        names._Stack._end(s, s.actor, float("inf"), False)
        if d == 2
        else high._activate(s, d - 1)[0]
    )
    _need(len(u) == len(v) and u[:-4] == v[:-4], "收取剩余次数以后需另作一次探测")
    x = len(u) - 4
    b = wy.rows(u, check=False)[p][0][1]
    _need(
        u[b] < v[p] <= u[p] and u[x] - e.reduction <= v[x] < u[x],
        "实锚或终结点超出范围",
    )

    def inside(z):
        return all(c[p] for c in wy.encode(z, check=False)[p + 1 :])

    _need(inside(v), "下端的尾部未留在实锚内")
    ell = wy.extend((), 0, 0)
    for j in range(x, x + 3):
        z = v[:j] + (v[j] + 1,)
        A, _, r = wy.cut(z, check=False)
        _need(inside(z) and z[p] <= u[p], "抬高一步后越界")
        _need(
            r >= p or (0 <= r < p - 1 and wy.peak(A[-1]) > ell),
            "搬移后无法沿用这次付款父",
        )
        w = wy.step(z, 2, check=False)[: j + 2]
        _need(
            len(w) == j + 2
            and inside(w)
            and w[j] == v[j]
            and w[j + 1] >= v[j + 1] + int(j < x + 2),
            "抬高一步的预测不足",
        )
    return Witness(e, v)
