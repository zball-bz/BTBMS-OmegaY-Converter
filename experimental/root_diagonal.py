"""在混合根表以后以原根为父，另写一串普通对角费用。"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache

from full import weak_y as w
from full.embedding import bt_standard
from full.normal_y import normalize

from .mixed_roots import Chart, thin, thin_power
from .packet_cover import Q
from .root_powers import normal
from .strong_anchors import K

L = Q(0)
S = Q(1)


@lru_cache(maxsize=2048)
def digits(d, D):
    p = len(D)
    T = tuple(D[:i] for i in range(p + 1))
    a = D + (Q(p, d + 1),)
    b = D + (Q(p, 1), L)
    c = (L,) + (S,) * p + (L, L)
    return w.decode(T + (a, b, c), check=False)[-3:]


def one(row, D):
    f, g, t = digits(row.d, D)
    head = (
        (f, g, t) if row.named else (f,) + tuple(g + n - 1 for n in thin(row.material))
    )
    return head + tuple(f - 1 + n for n in thin_power(row.exponent)[1:])


def raw(P, v):
    D = tuple(Q(i, e) for i, e in enumerate((0, 0) + v))
    y = w.decode(tuple(D[:i] for i in range(len(D) + 1)), check=False)
    x = (1, 2)
    for i in range(2, len(D)):
        x += (y[i],) + tuple(t for r in P.rows for t in one(r, D[:i]))
    return x + y[-1:]


def term(B, v):
    G = B.bt()
    z = len(G)
    A = tuple((0, K(z, z) * e) for e in v)
    if v[-1]:
        A = A[:-1] + ((0, K(z, z) * (v[-1] - 1) + (((z, ()),),)),)
    return G + (A,)


@dataclass(frozen=True)
class Tagged:
    chart: Chart
    levels: tuple[int, ...]

    def __post_init__(self):
        h = self.levels
        if (
            len(h) < 2
            or any(type(d) is not int or d < 0 for d in h)
            or any(x < y for x, y in zip(h, h[1:]))
            or not 0 < h[0] <= self.chart.rows[-1].d
        ):
            raise ValueError("要求至少两个非增次数，首项正且不超过表中最小次数")

    @property
    def d(self):
        return self.chart.rows[0].d

    def raw(self):
        return raw(self.chart, self.levels)

    def y(self):
        y = self.raw()
        return normal(self.d, y) if self.chart.rows[0].named else normalize(y)

    def bt(self):
        return term(self.chart, self.levels)

    def at(self, bt):
        return self.bt() if bt else self.y()

    def convert(self, send):
        return Tagged(self.chart.convert(send), self.levels)

    @classmethod
    def from_y(cls, d, t):
        for root, prefix, base, gap in (
            (4, (1, 2), 9, 5),
            (2, (1,), 5, 3),
            (1, (), 3, 2),
        ):
            if root not in t:
                continue
            j = len(t) - 1 - t[::-1].index(root)
            if t[j + 1 : j + 2] != (d + base,):
                continue
            for k in range(j + 2, len(t) - 2):
                if not base <= t[k] < d + base or (len(t) - j - 1) % (k - j):
                    continue
                try:
                    marks = Chart.slice(d, t[j + 1 : k], base, gap)
                    if not marks:
                        continue
                    a = prefix + t[j :: k - j]
                    D = w.encode(a, check=False)[-1]
                    if not all(
                        h and len(h) == 2 and h[0][1] == i for i, h in enumerate(D)
                    ):
                        continue
                    if D[: len(prefix)] != (L, S)[: len(prefix)]:
                        continue
                    z = cls(marks, tuple(h[0][2] for h in D[len(prefix) :]))
                    if z.y() == t:
                        return z
                except (IndexError, ValueError, ArithmeticError):
                    pass
        return None

    @classmethod
    def read(cls, bt, d, t):
        try:
            if d < 1:
                return None
            if bt:
                if (
                    len(t) < 3
                    or len(t[-1]) < 2
                    or not t[-1][0][1]
                    or any(p for p, _ in t[-1])
                ):
                    return None
                marks = Chart.from_bt(t[:-1])
                if not marks:
                    return None
                z = cls(marks, tuple(len(h) for _, h in t[-1]))
            else:
                z = cls.from_y(d, t)
            if not z or z.d != d:
                return None
            ok = bt_standard if bt else w.standard
            if any(
                a >= t or not ok(a)
                for r in z.chart.rows
                for a in (r.material, r.exponent)
                if a
            ):
                return None
            return z if z.at(bt) == t else None
        except (ValueError, IndexError, ArithmeticError):
            return None
