"""在直接树所有非叶上放入共同根表。"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache

from full import weak_y as w
from full.embedding import bt_standard
from full.normal_y import normalize

from . import direct_words as dw
from . import marked_flat as mf
from .mixed_roots import Chart
from .root_diagonal import Q
from .root_powers import normal


def move(t, j, p):
    return tuple(tuple((a + j if a else p, move(h, j, p)) for a, h in c) for c in t)


def output(b, p, H, T):
    b.extend(move(H.bt()[1:], len(b) - 1, p))
    for W, F in T:
        x = len(b)
        if F:
            b.append(tuple((p, dw.dm._L(x, k)) for k in W))
            output(b, x, H, F)
        else:
            b.append(dw.terminal(W, p, x))


def tree(H, T):
    b = [()]
    output(b, 0, H, T)
    return tuple(b)


def raw(P, T):
    a = list(mf.BASE)
    dw.emit(a, 2, mf.W0, T)
    return mf.fill(P, a, 2, w.decode(tuple(a), check=False))


def unpack(H, v):
    mat = H.bt()[1:]
    n = len(mat)

    def local(p, i, j):
        if i + n > j or v[i : i + n] != move(mat, i - 1, p):
            raise ValueError
        i += n
        rows = []
        while i < j:
            c = v[i]
            if not c or c[0][0] != p:
                raise ValueError
            W = tuple(len(h) for m, h in c)
            k = next((k for k in range(i + 1, j) if not v[k] or v[k][0][0] < i), j)
            F = local(i, i + 1, k) if k > i + 1 else ()
            rows.append((W, F))
            i = k
        if not rows:
            raise ValueError
        return tuple(rows)

    return local(0, 1, len(v))


def read_ordinary(y, offset, top, span):
    cols = w.encode(y, check=False)
    n = len(cols)
    kids = {}
    i = offset
    while i < n:
        c = cols[i]
        if i > offset:
            p = w.bad_root(c)
            if p not in kids or c[p] != Q(p, w.degree(c[p])):
                raise ValueError
            kids[p].append((w.degree(c[p]), i))
        kids[i] = []
        if i + 1 < n and cols[i + 1][i] == Q(i, top + 1):
            i += span
        i += 1
    if i != n:
        raise ValueError

    def read(x, V):
        T = ()
        for e, j in kids[x]:
            a = dw.digits(V, e)
            F = read(j, a)
            h = tuple(r for r in T if r[0] > a)
            if F > h:
                if h != T or F[: len(T)] != T:
                    raise ValueError
                T = F
            else:
                T += ((a, F),)
        return T

    return read(offset, (0,) * offset)


@dataclass(frozen=True)
class Family:
    chart: Chart
    rows: tuple

    def __post_init__(self):
        if (
            not self.rows
            or self.rows[0][0][0] > self.chart.rows[-1].d
            or not dw.valid(self.rows, mf.W0)
        ):
            raise ValueError("要求非空、以两裸为背景的直接树，首次数不高于表内最小次数")

    @property
    def d(self):
        return self.chart.rows[0].d

    def convert(self, send):
        return Family(self.chart.convert(send), self.rows)

    @lru_cache(maxsize=512)
    def raw(self):
        return raw(self.chart, self.rows)

    @lru_cache(maxsize=512)
    def y(self):
        return (
            normal(self.d, self.raw())
            if self.chart.rows[0].named
            else normalize(self.raw())
        )

    @lru_cache(maxsize=512)
    def bt(self):
        return tree(self.chart, self.rows)

    def at(self, bt):
        return self.bt() if bt else self.y()

    @classmethod
    def from_bt(cls, t):
        if len(t) < 4 or t[0]:
            return None
        j = next(
            (
                k
                for k, c in enumerate(t)
                if c
                and c[0][0] == 0
                and (len(c) > 1 or c[0][1] == dw.dm._L(k, len(c[0][1])))
            ),
            len(t),
        )
        if j == len(t):
            return None
        for i in reversed(range(2, j + 1)):
            if not t[i] or t[i][0][0]:
                continue
            try:
                H = Chart.from_bt(t[:i])
                if H:
                    a = cls(H, unpack(H, t))
                    if a.bt() == t:
                        return a
            except (ArithmeticError, ValueError, IndexError):
                pass
        return None

    @classmethod
    def from_y(cls, d, t):
        for root, base, gap, pre in ((4, 9, 5, (1, 2)), (2, 5, 3, (1,)), (1, 3, 2, ())):
            if root not in t:
                continue
            j = len(t) - 1 - t[::-1].index(root)
            if t[j + 1 : j + 2] != (d + base,):
                continue
            for k in range(j + 2, len(t)):
                if not base - 1 <= t[k] < d + base:
                    continue
                try:
                    H = Chart.slice(d, t[j + 1 : k], base, gap)
                    if not H or t[k] >= H.rows[-1].d + base:
                        continue
                    R = read_ordinary(pre + t[j:], len(pre), d, k - j - 1)
                    if not R:
                        continue
                    a = cls(H, R)
                    if a.y() == t:
                        return a
                except (ArithmeticError, ValueError, IndexError):
                    pass
        return None

    @classmethod
    def read(cls, bt, d, t):
        try:
            q = cls.from_bt(t) if bt else cls.from_y(d, t)
            if not q or q.d != d:
                return None
            ok = bt_standard if bt else w.standard
            if any(
                a >= t or not ok(a)
                for r in q.chart.rows
                for a in (r.material, r.exponent)
                if a
            ):
                return None
            if q.at(bt) == t:
                return q
        except (ValueError, IndexError, ArithmeticError):
            pass
        return None
