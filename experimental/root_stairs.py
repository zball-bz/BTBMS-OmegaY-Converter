"""同一根上的多档外名、闭材料和独立弱区以后，另写任意长度的裸列。"""

from __future__ import annotations

from dataclasses import dataclass

from full import weak_y as w
from full.embedding import bt_standard
from full.graft_y import thin_power
from full.normal_y import normalize

from .mixed_roots import Chart, Row, thin
from .root_powers import normal


def entry(row: Row, a: int):
    """a 是本次主点的值。"""
    f = 2 * a + 1 + row.d
    g = 3 * a + 2 + row.d
    if row.named:
        part = (f, g, g + a // 2 + 1)
    else:
        part = (f,) + tuple(g - 1 + n for n in thin(row.material))
    return part + tuple(f - 1 + n for n in thin_power(row.exponent)[1:])


@dataclass(frozen=True)
class Stairs:
    chart: Chart
    k: int

    def __post_init__(self):
        if type(self.k) is not int or self.k < 3:
            raise ValueError("末尾裸列至少三笔")

    @property
    def d(self):
        return self.chart.rows[0].d

    def level(self, i):
        a = 1 << i
        return (a,) + tuple(n for r in self.chart.rows for n in entry(r, a))

    def raw(self):
        return (
            (1, 2)
            + tuple(n for i in range(2, self.k) for n in self.level(i))
            + (1 << self.k,)
        )

    def y(self):
        z = self.raw()
        return normal(self.d, z) if self.chart.rows[0].named else normalize(z)

    def bt(self):
        return self.chart.bt() + (((0, ()),) * self.k,)

    def convert(self, send):
        return Stairs(self.chart.convert(send), self.k)

    def at(self, bt):
        return self.bt() if bt else self.y()

    @classmethod
    def from_y(cls, d, t):
        if not t or t[-1] < 8 or t[-1] & (t[-1] - 1):
            return None
        k = t[-1].bit_length() - 1
        if len(t) < 2 * k - 1:
            return None
        j = len(t) - 2
        while j >= 2:
            if t[j : j + 2] == (4, d + 9):
                try:
                    end = t.index(8, j + 2)
                    v = Chart.slice(d, t[j + 1 : end], 9, 5)
                    if v:
                        s = cls(v, k)
                        if t[j:] == s.raw()[2:] and s.y() == t:
                            return s
                except (IndexError, ValueError, ArithmeticError):
                    pass
            j -= 1

    @classmethod
    def read(cls, bt, d, t):
        try:
            if bt:
                if len(t) < 3 or len(t[-1]) < 3 or t[-1] != ((0, ()),) * len(t[-1]):
                    return None
                u = Chart.from_bt(t[:-1])
                if not u:
                    return None
                s = cls(u, len(t[-1]))
            else:
                s = cls.from_y(d, t)
            if not s or d != s.d:
                return None
            valid = bt_standard if bt else w.standard
            if any(
                a >= t or not valid(a)
                for r in s.chart.rows
                for a in (r.material, r.exponent)
                if a
            ):
                return None
            if s.at(bt) == t:
                return s
        except (ValueError, IndexError, ArithmeticError):
            pass
        return None
