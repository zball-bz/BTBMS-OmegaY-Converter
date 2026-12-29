"""同一高位置承接多枚同额子叶。参数与次数串沿用 fork_series。"""

from __future__ import annotations

from dataclasses import dataclass

from experimental.fork_series import B, Block, G, Series
from full import grades as gr
from full import weak_y as w
from full.embedding import bt_standard


@dataclass(frozen=True)
class Siblings:
    d: int
    q: Block
    m: int

    def __post_init__(self):
        self.q.valid(self.d)
        if self.d < 0 or self.m < 1 or self.q.high(self.d):
            raise ValueError("需要正个常规子列")

    @property
    def width(self):
        return self.q.m

    def table(self):
        c = Series(self.d, (), self.q).table()
        return c[:-1] + tuple(c[-1] + ((),) * j for j in range(self.m))

    def F(self, x, g, p, plus=False):
        return (
            self.q.charge(self.d, x, g, p)
            + (((p, (self.q.r, ())),) if self.q.r > self.q.h else ())
            + (((p, B),) if plus else ())
        )

    def front(self, p, k, full=False):
        return (
            (G(self.d, p),)
            + tuple(self.F(p + 2 + j, p + 1, p, True) for j in range(k))
            + ((self.F(p + 2 + k, p + 1, p),) if full else ())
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

    def terms(self, check=True):
        y, b = self.y(), self.bt()
        if check and not (w.standard(y) and bt_standard(b)):
            raise ValueError("未通过原生标准检查")
        return y, b

    def label(self):
        return Series(self.d, (), self.q).label().removesuffix("+") + "@" + str(self.m)

    @classmethod
    def read(cls, bt, t):
        try:
            if bt:
                f = gr.encode(t, check=False)
                d = f[1][0][1][0]
                q = Block.from_f(0, f[2][:-1])
                u = cls(d, q, len(f) - 2)
            else:
                a = w.encode(t, check=False)
                d = t[1] - 3
                k = 1
                while k + 1 < len(a) and a[k + 1][-1]:
                    k += 1
                q = Block.from_q(0, w.degree(a[k][0]) - 1, a[k][1:])
                u = cls(d, q, len(a) - k)
            if u.at(bt) == t:
                u.terms()
                return u
        except (IndexError, ValueError, ArithmeticError):
            pass
        return None

    @classmethod
    def parse(cls, label):
        data, n = label.split("@")
        v = Series.parse(data + "+")
        if v.blocks:
            raise ValueError("只应有一个组")
        return cls(v.d, v.end, int(n))


def translate(t, bt=False):
    u = Siblings.read(bt, t)
    if u is None:
        raise ValueError("未匹配同供给者多叶公式")
    return u.at(not bt)
