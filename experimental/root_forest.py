"""独立 K 列、不同闭高度根与各根的独立弱区。"""

from __future__ import annotations

from dataclasses import dataclass

from full import ordinal_y as oy
from full import weak_y as w
from full.embedding import bt_standard
from full.graft_y import thin_power, thin_standard
from full.normal_y import normalize
from low.native_bt import _copy

from . import root_powers as r
from .root_material import thin
from .root_packets import crown, triplet
from .strong_anchors import K


def paid(d, v):
    a = d + 9
    return (a,) + tuple(z + a + 4 for z in v)


def zone(d, W, A):
    a = d + 9
    out = (1, 2, 4) + r.mark(d, W)
    for charge, tail in A:
        head = paid(d, charge)
        for c in oy.components(tail):
            out += head + tuple(z + a - 1 for z in c[1:])
    return out


@dataclass(frozen=True, order=True)
class Shapes:
    d: int
    earlier: tuple
    # 每一对先给 1+β 中的 β，再给一个幂指数。
    rows: tuple

    def __post_init__(self):
        if type(self.d) is not int or self.d < 0:
            raise ValueError("需要自然数档号")
        if not self.rows:
            raise ValueError("至少一枚闭高度")
        for t in (self.earlier, self.rows):
            if any(q < s for q, s in zip(t, t[1:])):
                raise ValueError("根块与同价指数均须非增")

    def convert(self, send):
        return Shapes(
            self.d,
            tuple(map(send, self.earlier)),
            tuple((send(a), send(z)) for a, z in self.rows),
        )

    def raw(self):
        a = r.exponents(False, self.earlier)
        return zone(self.d, a, tuple((thin(c), thin_power(b)) for c, b in self.rows))

    def y(self):
        h = self.raw()
        if self.earlier:
            return r.normal(self.d, h)
        return normalize(h)

    def bt(self):
        out = r.power(self.d, self.earlier)
        for a, v in self.rows:
            x = len(out)
            out = r.add_closed(self.d, out, a) + r.attach(x, v)
        return out

    def at(self, bt):
        return self.bt() if bt else self.y()

    @classmethod
    def from_bt(cls, d, t):
        if not t or t[0]:
            return None
        i = 1
        W = []
        A = []
        while i < len(t):
            if len(t[i]) != 1 or t[i][0][0] != 0:
                return None
            fee = t[i][0][1]
            if len(fee) <= d or fee[:d] != K(i, i) * d:
                return None
            j = next(
                (k for k in range(i + 1, len(t)) if not t[k] or t[k][0][0] < i), len(t)
            )
            V = r.inside(i, t[i + 1 : j])
            if fee[d:] == K(i, 0):
                if A:
                    return None
                W.append(V)
            else:
                if fee[d] != ((i, ()),):
                    return None
                h = _copy(
                    tuple(() if c == ((i, ()),) else c for c in fee[d:]),
                    i + 1 + d,
                    -i - 1 - d,
                )
                if not any(h):
                    h = h[:-1]
                A.append((h, V))
            i = j
        return cls(d, tuple(W), tuple(A))

    @classmethod
    def from_y(cls, d, t):
        if t == (1, d + 3, d + 4):
            return cls(d, (), (((), (1,)),))
        if len(t) >= 2 and t == (1,) + (d + 3,) * (len(t) - 1):
            return cls(d, (), (((), ()),) * (len(t) - 1))
        f = d + 9
        W = []
        A = []
        if t[:8] == crown(d) + (4,):
            z = t[8:]
            step = 5
        elif t[:5] == (1, d + 3, d + 4, 2, d + 5):
            f = d + 5
            z = t[4:]
            step = 3
        else:
            return None
        i = 0
        while i < len(z):
            if z[i] != f:
                return None
            named = z[i : i + 3] == triplet(d) and f == d + 9
            if named:
                if A:
                    return None
                j = i + 3
            else:
                j = i + 1
                while j < len(z) and z[j] >= f + step:
                    j += 1
                w0 = tuple(n - f - step + 1 for n in z[i + 1 : j])
                if not oy.is_thin(w0):
                    return None
                h = normalize(w0)
            u = j
            while u < len(z) and z[u] > f:
                u += 1
            w1 = (1,) + tuple(n - f + 1 for n in z[j:u])
            if not thin_standard(w1):
                return None
            v = oy.log_omega(w1)
            if named:
                W.append(v)
            else:
                A.append((h, v))
            i = u
        return cls(d, tuple(W), tuple(A))

    @classmethod
    def read(cls, bt, d, t):
        try:
            a = (cls.from_bt if bt else cls.from_y)(d, t)
            if a is None:
                return None
            valid = bt_standard if bt else w.standard
            if any(
                v >= t or not valid(v)
                for v in a.earlier + tuple(u for p in a.rows for u in p)
            ):
                return None
            if a.earlier and a.earlier[0] >= r.limit(bt, d):
                return None
            if t >= r.cutoff(bt, d, a.earlier):
                return None
            if a.at(bt) == t:
                return a
        except (ArithmeticError, ValueError, IndexError):
            return None
        return None
