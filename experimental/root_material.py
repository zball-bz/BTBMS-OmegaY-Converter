"""同一根的任意多个独立 K 列后，再安装一份闭材料。"""

from __future__ import annotations

from dataclasses import dataclass

from full import ordinal_y as oy
from full import weak_y as w
from full.closed_fees import canonical
from full.embedding import bt_standard
from full.normal_y import normalize
from low.native_bt import _copy

from .root_packets import Packet, crown, triplet


def thin(y):
    return tuple(t for block in oy.components(y) for t in canonical(block))


@dataclass(frozen=True, order=True)
class Shelf:
    d: int
    m: int

    def __post_init__(self):
        if any(type(u) is not int or u < 0 for u in (self.d, self.m)):
            raise ValueError("次数和已写的外名数应为自然数")

    def anchor(self):
        return Packet(self.d, self.m + 1)

    def upper(self, bt):
        return self.anchor().at(bt)

    def raw(self, T):
        d = self.d
        return (1, 2, 4) + triplet(d) * self.m + (d + 9,) + tuple(d + 13 + v for v in T)

    def B(self, b):
        x = self.m + 1
        ff = _copy(b, 0, x + self.d + 1)
        rest = tuple(c or ((x, ()),) for c in ff)
        h = (((x, ()), (x, ())),) * self.d + rest
        return self.anchor().bt()[:-1] + (((0, h),),)

    def build(self, bt, t):
        if t >= self.upper(bt):
            raise ValueError("实参已越过下一外名")
        if bt:
            return self.B(t if any(t) else ((),) + t)
        u = self.raw(thin(t))
        if self.m:
            z = crown(self.d) + u[2:]
            if w.standard(z):
                return z
        return normalize(u)

    def guess(self, bt, t):
        if bt:
            x = self.m + 1
            c = t[x]
            h = c[0][1][self.d :]
            if h[:1] != (((x, ()),),):
                return None
            b = _copy(
                tuple(() if z == ((x, ()),) else z for z in h),
                x + self.d + 1,
                -(x + self.d + 1),
            )
            return b if any(b) else b[:-1]
        if not self.m:
            raise ValueError("第一外名下的闭区使用旧读法")
        q = Packet(self.d, self.m, 1).y()
        if t[: len(q)] != q:
            return None
        tail = t[len(q) :]
        n = next((j for j, u in enumerate(tail) if u < self.d + 14), len(tail))
        v = tuple(u - self.d - 13 for u in tail[:n])
        if not oy.is_thin(v):
            return None
        return normalize(v)

    def read(self, bt, t):
        if not self.m or not Packet(self.d, self.m, 1).at(bt) <= t < self.upper(bt):
            return None
        r = self.guess(bt, t)
        if r is None or not r < t or not r < self.upper(bt):
            return None
        if r and not (bt_standard if bt else w.standard)(r):
            return None
        return r if self.build(bt, r) == t else None


def count(bt, t, d):
    if bt:
        j = 1
        while j < len(t):
            col = t[j]
            if len(col) != 1 or col[0][0] != 0:
                break
            h = col[0][1]
            if (
                len(h) != d + 1
                or h[-1] != ((j, ()), (0, ()))
                or any(z != ((j, ()), (j, ())) for z in h[:-1])
            ):
                break
            j += 1
        return j - 1
    prefix = crown(d) + (4,)
    if t[:8] != prefix:
        return 0
    j = 8
    while t[j : j + 3] == triplet(d):
        j += 3
    return (j - 8) // 3


def read(bt, t, d):
    k = count(bt, t, d)
    if not k:
        return None
    h = Shelf(d, k)
    r = h.read(bt, t)
    if r is not None:
        return h, r
    return None
