"""一条常前段路径最后允许任意正格横截面。研究公式，见 terminal_path.md。"""

from __future__ import annotations

from dataclasses import dataclass
from functools import cached_property
from itertools import pairwise

from full import grades as gr
from full import raw_steps as rs
from full import weak_y as w
from full.embedding import bt_standard

from .constant_path import Ribbon
from .dormant_copy import Leaf
from .fan import K, L, Ls, col, plus
from .fan_drop import suffix
from .fan_return import bill, jj

B = gr.BARE


def first(c, x):
    return gr.strength(tuple(v for v in c if v[0] == x - 1), x)


def project(old, i, limit):
    """相邻两个供价位置的投影及是否重放。"""

    def move(j):
        return j if j <= i else j - 1

    out = []
    for j, c in enumerate(old):
        row = []
        for k, (p, (d, t)) in enumerate(c):
            last = j + 1 == len(old) and k + 1 == len(c)
            if p == i:
                row.append((i, B))
                hit = not last or (d, t) != B
                return tuple(out) + (tuple(row),), hit, "cross"
            row.append((move(p), (d, gr._move(t, move))))
            if t and len(t[0]) > 1 and t[0][1][0] == i:
                return tuple(out) + (tuple(row),), not last, "name"
        out.append(tuple(row))
    c = out[-1]
    hit = c[-1] == (i, B) and gr.strength(c, i + len(out)) <= limit
    return tuple(out), hit, "ordinary"


def reduce(f, trace=None):
    out = f[-1:]
    for i in reversed(range(len(f) - 2)):
        anchor = f[i + 1 : i + 2]
        cur = first(anchor[0], i + 1)
        if cur >= first(out[0], i + 2):
            out = anchor + out
            continue
        p, hit, kind = project(out, i, cur)
        if trace is not None:
            trace.append((i, p, hit, kind))
        if hit:
            r = len(p)
            out = p + gr._move(anchor + out, lambda j, i=i, r=r: j + r if j > i else j)
        else:
            out = p
    return f[:1] + out


def expose(r):
    """包括被吸收的所有物理位置。"""
    out = [()]
    for j, E in enumerate(r.fees):
        c = col(E, 0, j)
        if j and j != r.q:
            t = gr.rest(out[-1], j, c, j + 1)
            c += gr._move((t,), lambda b, j=j: b + int(b >= j))[0]
        out.append(c)
    return tuple(out)


def price(r, h):
    if not h:
        return ()
    p = h[0][1]
    head = r.levels
    W = Ls(head[:p])
    t = head[p]
    for j, (_, a, k) in enumerate(h[:-1]):
        if not 0 <= k <= t:
            raise ValueError
        if k < t:
            W += K(t - 1, a)
        if j + 2 == len(h):
            return W + L(k) if k or k == t else W
        u = h[j + 1][1]
        if r.data[2][u] == h[: j + 1] + (w.END,):
            W = r.fees[u][:-1]
            t = w.degree(r.s[u])
        else:
            t = k
    raise ValueError


@dataclass(frozen=True)
class Cut:
    old: Ribbon
    last: tuple

    @cached_property
    def m(self):
        return len(self.old.s)

    @cached_property
    def root(self):
        return w.bad_root(self.last)

    @cached_property
    def pred(self):
        return rs.Lookup(self.old.table()).floor(self.root, self.last[self.root], True)

    @property
    def full(self):
        return self.last[:-1] == self.old.s

    def table(self):
        return self.old.table() + (self.last,)

    def y(self):
        return w.decode(self.table())

    def __post_init__(self):
        if len(self.last) != self.m + 1 or not self.last[-1]:
            raise ValueError("末列须在紧前号有正格")

    def settings(self):
        """返回原表及最后阶段的类型。"""
        m = self.m
        if self.full:
            return Ribbon(self.last).form(), "equal"
        j = self.root
        v = self.pred
        if j == m:
            if not v:
                a = self.old
                if a.whole:
                    if a.d >= 0 and a.r < a.q:
                        return Leaf(a.levels, a.q - a.r, 0).form(), "tip"
                    f = a.form()
                else:
                    f = reduce(expose(a))
                return f + (((len(f) - 1, B),),), "tip"
            r = Ribbon(self.old.s + (v,))
            f = expose(r)
            W = r.fees[m]
            if w.root(v) < m:
                return f[:-1] + (bill(W, m, m + 1) + ((m, B),),), "repeat"
            h = w.degree(v)
            while W and W[-1] == (h, -1):
                W = W[:-1]
            if r.tight:
                q = r.q
                return f[: q + 1] + (
                    bill(W, q, q + 1) + ((q, jj(h + 1, q + 1)),),
                ), "highest"
            return f[:-1] + (bill(W, m, m + 1) + ((m, jj(h + 1, m + 1)),),), "price"
        r = Ribbon(self.old.s + (self.last[-1],))
        f = expose(r)
        current = ()
        row = ()
        for i in range(m, j - 1, -1):
            h = self.last[i] if i > j else v
            W = price(r, h)
            if current < W:
                row += bill(suffix(current, W), i, m + 1)
                current = W
        if r.tight:
            q = r.q
            if j >= q:
                raise ValueError("最高组未从早号退出")
            return f[: q + 1] + (bill(current, q, q + 1) + ((j, B),),), "tight"
        return f[:-1] + (row + ((j, B),),), "exit"

    def form(self, trace=None):
        f, c = self.settings()
        if c in ("equal", "tip"):
            return f
        return reduce(f, trace)

    def bt(self):
        return gr.decode(self.form())

    def terms(self):
        y, b = self.y(), self.bt()
        if not w.standard(y) or not bt_standard(b):
            raise ValueError("整表未通过原生标准检查")
        return y, b

    def at(self, bt):
        return self.terms()[int(bt)]

    def label(self):
        return (
            self.old.label()
            + ";"
            + "/".join(
                ".".join(f"{i},{d}" for i, d in w.pairs(h)) or "-" for h in self.last
            )
        )

    @classmethod
    def parse(cls, s):
        before, after = s.split(";")
        seq = []
        for t in after.split("/"):
            h = ()
            if t != "-":
                for z in t.split("."):
                    i, d = map(int, z.split(","))
                    h = plus(h, i, d)
            seq.append(h)
        return cls(Ribbon.parse(before), tuple(seq))

    @classmethod
    def from_y(cls, t):
        if len(t) < 3 or any(a >= b for a, b in pairwise(t)):
            return None
        a = w.encode(t)
        if any(c[:-1] != p for p, c in pairwise(a[:-1])):
            return None
        return cls(Ribbon(a[-2]), a[-1])

    @classmethod
    def from_bt(cls, t):
        if len(t) < 2 or t[0] or any(not z for z in t[1:]):
            return None
        f = gr.encode(t, check=False)
        D = len(t[1][0][1])
        z = Ribbon((plus((), 0, D),))
        y = (1, D + 2)
        for _ in range(sum(map(len, t)) + 1):
            p = len(z.s)
            cap = w.moved(z.s[-1], p - 1, 1)
            prof = w.packed(y + (1,), False)[1]
            l = 0
            r = prof[-1].mass(cap) + 1
            best = None
            while l + 1 < r:
                m = (l + r) // 2
                c = w._read(prof, y[-1] + m)
                obj = cls(z, c)
                new = obj.form()
                if new == f:
                    return obj
                if new < f:
                    best = obj
                    l = m
                else:
                    r = m
            if not best or not best.full:
                return None
            z = Ribbon(best.last)
            y += (y[-1] + l,)
        return None

    @classmethod
    def read(cls, bt, t):
        try:
            x = cls.from_bt(t) if bt else cls.from_y(t)
            if x and x.at(bt) == t:
                return x
        except (ValueError, IndexError, TypeError, ArithmeticError):
            pass
        return None


def translate(t, bt=False):
    z = Cut.read(bt, t)
    if not z:
        raise ValueError("非本族输入或无法读回")
    return z.at(not bt)
