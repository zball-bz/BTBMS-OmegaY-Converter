"""同一根上不同次数的首次外名和独立闭材料。"""

from __future__ import annotations

from dataclasses import dataclass

from full import ordinal_y as oy
from full import weak_y as w
from full.embedding import bt_standard
from full.graft_y import thin_power, thin_standard
from full.normal_y import normalize
from low.native_bt import _copy

from . import root_powers as power
from .root_forest import paid, thin
from .root_packets import triplet
from .strong_anchors import K


@dataclass(frozen=True)
class Row:
    d: int
    material: tuple | None = None
    exponent: tuple = ()

    @property
    def named(self):
        return self.material is None

    def key(self):
        return self.d, self.named, self.material, self.exponent

    def convert(self, send):
        return Row(
            self.d, None if self.named else send(self.material), send(self.exponent)
        )

    def raw(self):
        a = triplet(self.d) if self.named else paid(self.d, thin(self.material))
        return a + tuple(x + self.d + 8 for x in thin_power(self.exponent)[1:])

    def append(self, b):
        x = len(b)
        if self.named:
            a = b + (((0, K(x, x) * self.d + K(x, 0)),),)
        else:
            a = power.add_closed(self.d, b, self.material)
        return a + power.attach(x, self.exponent)


@dataclass(frozen=True)
class Chart:
    rows: tuple[Row, ...]

    def __post_init__(self):
        if not self.rows or any(type(v.d) is not int or v.d < 0 for v in self.rows):
            raise ValueError("要求非空，次数须为自然数")
        if any(p.key() < q.key() for p, q in zip(self.rows, self.rows[1:])):
            raise ValueError("实际根块递增")

    def convert(self, send):
        return Chart(tuple(v.convert(send) for v in self.rows))

    def bt(self):
        s = ((),)
        for v in self.rows:
            s = v.append(s)
        return s

    def raw(self):
        a = (1, 2, 4) + tuple(z for v in self.rows for z in v.raw())
        if self.rows[-1].named and not self.rows[-1].exponent:
            return a[:-1] + (a[-1] - 1,)
        return a

    def y(self):
        t = self.raw()
        return power.normal(self.rows[0].d, t) if self.rows[0].named else normalize(t)

    def at(self, bt):
        return self.bt() if bt else self.y()

    @classmethod
    def from_bt(cls, t):
        if not t or t[0]:
            return None
        rows = []
        i = 1
        while i < len(t):
            if len(t[i]) != 1 or t[i][0][0] != 0:
                return None
            h = t[i][0][1]
            d = 0
            while d < len(h) and h[d] == ((i, ()), (i, ())):
                d += 1
            if h[d:] == K(i, 0):
                b = None
            elif d < len(h) and h[d] == ((i, ()),):
                u = _copy(
                    tuple(() if c == ((i, ()),) else c for c in h[d:]),
                    i + d + 1,
                    -i - d - 1,
                )
                b = u if any(u) else u[1:]
            else:
                return None
            j = next(
                (j for j in range(i + 1, len(t)) if not t[j] or t[j][0][0] < i), len(t)
            )
            rows.append(Row(d, b, power.inside(i, t[i + 1 : j])))
            i = j
        return cls(tuple(rows))

    @classmethod
    def from_y(cls, d, t):
        for value, start, stride in ((4, 9, 5), (2, 5, 3)):
            j = len(t) - 1
            while j > 0:
                if t[j] == d + start and t[j - 1] == value:
                    try:
                        q = cls.slice(d, t[j:], start, stride)
                    except (IndexError, ValueError, ArithmeticError):
                        q = None
                    if q and q.y() == t:
                        return q
                j -= 1
        if t[1:] == tuple(sorted(t[1:], reverse=True)) and min(t[1:]) >= 3:
            return cls(tuple(Row(v - 3, ()) for v in t[1:]))
        return None

    @classmethod
    def slice(cls, d, a, start, stride):
        i = 0
        rows = []
        while i < len(a):
            first = a[i]
            k = first - start
            if k < 0 or k > d:
                return None
            high = first + stride
            if a[i:] == (first, high, high + 2):
                rows.append(Row(k))
                break
            if a[i : i + 3] == (first, high, high + 3):
                j = i + 3
                body = None
            else:
                j = i + 1
                while j < len(a) and a[j] >= high:
                    j += 1
                T = tuple(n - high + 1 for n in a[i + 1 : j])
                if not oy.is_thin(T):
                    return None
                body = normalize(T)
            u = j
            while u < len(a) and a[u] > first:
                u += 1
            tail = (1,) + tuple(n - first + 1 for n in a[j:u])
            if not thin_standard(tail):
                return None
            rows.append(Row(k, body, oy.log_omega(tail)))
            i = u
        return cls(tuple(rows))

    @classmethod
    def read(cls, bt, d, t, *, same=False):
        try:
            q = cls.from_bt(t) if bt else cls.from_y(d, t)
            if not q or q.rows[0].d != d:
                return None
            if not same and d == q.rows[-1].d:
                return None
            valid = bt_standard if bt else w.standard
            if any(
                v >= t or not valid(v)
                for r in q.rows
                for v in (r.exponent, r.material)
                if v
            ):
                return None
            hi = q.rows[0]
            if hi.named:
                if t >= power.limit(bt, d):
                    return None
            elif t >= power.Packet(d).at(bt):
                return None
            if q.at(bt) == t:
                return q
        except (IndexError, ValueError, ArithmeticError):
            pass
        return None
