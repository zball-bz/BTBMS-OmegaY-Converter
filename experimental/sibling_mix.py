"""同一组高位置接受依次不增的不同费用。"""

from __future__ import annotations

from dataclasses import dataclass

from experimental.fork_series import B, Block, G, Series, one
from full import grades as gr
from full import weak_y as w
from full.embedding import bt_standard


def fee(d, q, x, g, p, plus=False):
    return (
        q.charge(d, x, g, p)
        + (((p, (q.r, ())),) if q.r > q.h else ())
        + (((p, B),) if plus else ())
    )


@dataclass(frozen=True)
class SiblingMix:
    d: int
    types: tuple[Block, ...]

    def __post_init__(self):
        t = self.types
        if not t:
            raise ValueError("缺少末列")
        Series(self.d, t)
        first = t[0].q(0)[:-1]
        for q in t:
            if q.high(self.d):
                raise ValueError("最高档单列不能由同一高位置保留")
            if q.q(0)[:-1] != first:
                raise ValueError("须有同一批早高位置")

    @property
    def width(self):
        return self.types[0].m

    @property
    def q(self):
        return self.types[-1]

    @property
    def m(self):
        return len(self.types)

    def table(self):
        g = self.q.q(0)
        return (
            ((),)
            + tuple((one(0, self.d + 1),) + g[:i] for i in range(self.width))
            + tuple(
                (one(0, q.r + 1),) + q.q(0) + ((),) * j
                for j, q in enumerate(self.types)
            )
        )

    def front(self, p, k, full=False):
        return (
            (G(self.d, p),)
            + tuple(
                fee(self.d, t, p + j + 2, p + 1, p, True)
                for j, t in enumerate(self.types[:k])
            )
            + ((fee(self.d, self.types[k], p + k + 2, p + 1, p),) if full else ())
        )

    def form(self, n=None):
        if n is None:
            return ((),) + self.front(0, self.m)
        return ((),) + sum(
            (self.front(j * (self.m + 1), self.m - 1, j < n) for j in range(n + 1)), ()
        )

    def y(self):
        return w.decode(self.table())

    def bt(self):
        return gr.decode(self.form())

    def at(self, bt):
        return self.bt() if bt else self.y()

    def terms(self):
        y, b = self.y(), self.bt()
        if not w.standard(y) or not bt_standard(b):
            raise ValueError("未通过原生标准性检查")
        return y, b

    def label(self):
        return Series(self.d, self.types).label()[:-2]

    @classmethod
    def parse(cls, s):
        a = Series.parse(s + "/*")
        return cls(a.d, a.blocks)

    @classmethod
    def read(cls, bt, t):
        try:
            if bt:
                a = gr.encode(t, check=False)
                d = a[1][0][1][0]
                qs = tuple(Block.from_f(0, c[:-1]) for c in a[2:])
            else:
                a = w.encode(t, check=False)
                d = t[1] - 3
                j = 1
                while j + 1 < len(a) and a[j + 1][-1]:
                    j += 1
                qs = tuple(Block.from_q(0, w.degree(c[0]) - 1, c[1:j]) for c in a[j:])
            z = cls(d, qs)
            if z.at(bt) == t:
                z.terms()
                return z
        except (TypeError, IndexError, ValueError, ArithmeticError):
            pass
        return None


def translate(t, bt=False):
    u = SiblingMix.read(bt, t)
    if u is None:
        raise ValueError("未匹配同组多费")
    return u.at(not bt)
