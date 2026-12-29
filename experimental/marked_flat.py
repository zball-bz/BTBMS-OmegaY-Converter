"""同根的各档高材料之后，任意多列普通次数串。"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache

from full import weak_y as w
from full.embedding import bt_standard
from full.normal_y import normalize
from full.raw_steps import Lookup

from .flat_words import Flat, emit, terminal
from .mixed_roots import Chart
from .root_diagonal import L, S, thin, thin_power
from .root_powers import normal

BASE = ((), (L,), (L, S))
W0 = (0, 0)


def reference(a, p, s):
    """q,p,g,u,t 各处使用的实际列。间隙里的其它私段在计数时已经略去。"""
    A = a[p]
    low = Lookup(a)
    t = tuple(min(e, low.floor(i, s)) for i, e in enumerate(A)) + (s, L, L)
    g = A + (w.extend((), p, 1),)
    u = g + (L,)
    v = w.decode(tuple(a[: p + 1]) + (g, u, t), check=False)
    return v[-3:]


def marks(P, f, g, t):
    out = []
    for row in P.rows:
        d = row.d
        out.append(f + d)
        if row.named:
            out.extend((g + d, t + d))
        elif row.material:
            out.extend(g + d + n - 1 for n in thin(row.material))
        out.extend(f + d + n - 1 for n in thin_power(row.exponent)[1:])
    return tuple(out)


def fill(P, a, n, y, s=S):
    is_parent = set(w.bad_root(r) for r in a[n + 1 :])
    out = list(y[:n])
    for i in range(n, len(a)):
        out.append(y[i])
        if i in is_parent:
            out.extend(marks(P, *reference(a, i, s)))
    return tuple(out)


def raw(P, rows):
    a = list(BASE)
    emit(a, 2, W0, rows)
    y = w.decode(tuple(a), check=False)
    return fill(P, a, 2, y)


def term(P, rows):
    b = P.bt()
    return b + tuple(terminal(W, 0, i) for i, W in enumerate(rows, len(b)))


def ordinary(t, which, Pwidth, d):
    a = w.encode(t, check=False)
    seen = set()
    children = {}
    i = which
    while i < len(a):
        c = a[i]
        if i != which:
            q = w.bad_root(c)
            if q not in seen:
                raise ValueError
            h = c[q]
            if h != w.extend((), q, w.degree(h)):
                raise ValueError
            children.setdefault(q, []).append((w.degree(h), i))
        seen.add(i)
        if i + 1 < len(a) and a[i + 1][i] == w.extend((), i, d + 1):
            i += Pwidth
        i += 1
    if i != len(a):
        raise ValueError

    def read(x, V):
        r = ()
        for e, j in children.get(x, ()):
            n = next((n for n, k in enumerate(V) if k < e), len(V))
            U = V[:n] + (e,)
            if j in children:
                y = read(j, U)
                if (
                    y[: len(r)] != r
                    or len(y) == len(r)
                    or any(s[: n + 1] != U or len(s) == n + 1 for s in y[len(r) :])
                ):
                    raise ValueError
                r = y
            else:
                r += (U,)
        return r

    return read(which, (0,) * which)


@dataclass(frozen=True)
class Pattern:
    chart: Chart
    rows: tuple

    def __post_init__(self):
        if (
            not self.rows
            or self.rows[-1] <= W0
            or self.rows[0][0] > self.chart.rows[-1].d
        ):
            raise ValueError("普通次数串应严格大于 (0,0) 且首项不超过高表的末档")
        Flat(self.rows)

    @property
    def d(self):
        return self.chart.rows[0].d

    def convert(self, send):
        return Pattern(self.chart.convert(send), self.rows)

    @lru_cache(maxsize=512)
    def raw(self):
        return raw(self.chart, self.rows)

    @lru_cache(maxsize=512)
    def y(self):
        if self.chart.rows[0].named:
            return normal(self.d, self.raw())
        return normalize(self.raw())

    @lru_cache(maxsize=512)
    def bt(self):
        return term(self.chart, self.rows)

    def at(self, bt):
        return self.bt() if bt else self.y()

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
                    P = Chart.slice(d, t[j + 1 : k], base, gap)
                    if not P or t[k] >= P.rows[-1].d + base:
                        continue
                    rows = ordinary(pre + t[j:], len(pre), k - j - 1, d)
                    if not rows or len(rows[0]) < 2:
                        continue
                    z = cls(P, rows)
                    if z.y() == t:
                        return z
                except (ValueError, ArithmeticError, IndexError):
                    pass
        return None

    @classmethod
    def from_bt(cls, t):
        if len(t) < 3:
            return None
        i = next((i for i, c in enumerate(t) if len(c) > 1 and c[0][0] == 0), len(t))
        if i == len(t):
            return None
        P = Chart.from_bt(t[:i])
        if not P:
            return None
        return cls(P, tuple(tuple(len(h) for p, h in c) for c in t[i:]))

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
        except (IndexError, ValueError, ArithmeticError):
            pass
        return None
