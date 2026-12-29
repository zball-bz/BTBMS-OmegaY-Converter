"""不同位置有不同的高度表。共同次数以下的直接树，见 varying_tree.md。"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache

from full import ordinal_y as oy
from full import weak_y as w
from full.embedding import bt_standard
from full.graft_y import thin_standard
from full.normal_y import normalize

from . import direct_words as dw
from . import marked_flat as mf
from .marked_trees import move
from .mixed_roots import Chart, Row
from .root_diagonal import Q
from .root_powers import normal


@dataclass(frozen=True)
class Node:
    labels: tuple[Row, ...]
    rows: tuple

    def order(self):
        return tuple(r.key() for r in self.labels), tuple(
            (W, z.order() if z else ()) for W, z in self.rows
        )

    def specs(self):
        yield from self.labels
        for W, v in self.rows:
            if v:
                yield from v.specs()

    def words(self):
        for W, z in self.rows:
            yield W
            if z:
                yield from z.words()

    def accept(self, V=mf.W0):
        if self.labels:
            Chart(self.labels)
        prev = None
        for i, (W, z) in enumerate(self.rows):
            if not W or W <= V:
                raise ValueError("费用未过背景")
            dw.cn._valid(W)
            if i == 0 or W != prev[0]:
                top = Node(self.labels, self.rows[:i])
            key = W, z.order() if z else ()
            if prev is not None and prev < key:
                raise ValueError("同一母点的普通根递增")
            if z:
                if not z.rows and (not z.labels or z.labels[-1].named and not z.labels[-1].exponent) or z.order()>top.order():
                    raise ValueError("末节点缺允许的闭字或弱尾，或子表超过母点前段")
                z.accept(W)
            prev = key
        return self

    def check(self):
        if not self.labels or not self.rows:
            raise ValueError("缺第一张根表或后续普通列")
        self.accept()
        if min(r.d for r in self.specs()) < max(W[0] for W in self.words()):
            raise ValueError("没有将两类费用分开的共同次数")
        return self

    @property
    def d(self):
        return self.labels[0].d

    def convert(self, send):
        return Node(
            tuple(r.convert(send) for r in self.labels),
            tuple((W, z.convert(send) if z else None) for W, z in self.rows),
        )

    @lru_cache(maxsize=2048)
    def bt(self):
        a = [()]
        if self.labels:
            a.extend(Chart(self.labels).bt()[1:])
        for W, z in self.rows:
            x = len(a)
            if z:
                a.append(tuple((0, dw.dm._L(x, k)) for k in W))
                a.extend(move(z.bt()[1:], x, x))
            else:
                a.append(dw.terminal(W, 0, x))
        return tuple(a)

    def build(self, a, t, p, V):
        if self.labels:
            t[p] = Chart(self.labels)
        if not self.rows:
            return
        U, j, k, e = dw.split(V, self.rows)
        if j:
            Node(self.labels, self.rows[:j]).build(a, t, p, V)
        if k > j:
            x = dw.child(a, p, e)
            Node(self.labels, self.rows[:k]).build(a, t, x, U)
        for _, z in self.rows[k:]:
            x = dw.child(a, p, e)
            if z:
                z.build(a, t, x, U)

    @lru_cache(maxsize=512)
    def raw(self):
        a = list(mf.BASE)
        t = {}
        self.build(a, t, 2, mf.W0)
        y = w.decode(tuple(a), check=False)
        z = []
        for i, v in enumerate(y):
            z.append(v)
            if i in t:
                z.extend(mf.marks(t[i], *mf.reference(a, i, mf.S)))
        return tuple(z)

    @lru_cache(maxsize=512)
    def y(self):
        y = self.raw()
        return normal(self.d, y) if self.labels[0].named else normalize(y)

    def at(self, bt):
        return self.bt() if bt else self.y()

    @classmethod
    def from_bt(cls, t, D):
        if not t or t[0]:
            raise ValueError
        kids = [[] for _ in t]
        for i, c in enumerate(t[1:], 1):
            if not c:
                raise ValueError
            kids[c[0][0]].append(i)

        def take(p,end):
            j = next(
                (i for i in kids[p] if len(t[i])>1 or len(t[i][0][1])<=D),end
            )
            front = None
            if j > p + 1:
                h = rebased(t[p + 1 : j], p)
                front = Chart.from_bt(((),) + h)
            if j > p + 1 and not front:
                raise ValueError
            rows = tuple(
                (tuple(len(a) for _, a in t[i]), take(i,stop) if kids[i] else None)
                for i,stop in zip(kids[p],kids[p][1:]+[end])
                if i>=j
            )
            return cls(front.rows if front else (), rows)

        return take(0,len(t)).check()

    @classmethod
    def from_y(cls, t, D, cap=2):
        a = w.encode(t, check=False)
        kids = {}
        groups = {}
        i = cap
        while i < len(a):
            p = i
            if i > cap:
                q = w.bad_root(a[i])
                if q not in kids or a[i][q] != Q(q, w.degree(a[i][q])):
                    raise ValueError
                kids[q].append((w.degree(a[i][q]), i))
            kids[p] = []
            labels = []
            i += 1
            while i < len(a) and a[i][p] >= Q(p, D + 1) and not any(a[i][p + 1 :]):
                if a[i][p] != Q(p, w.degree(a[i][p])):
                    raise ValueError
                j = i + 1
                while j < len(a) and a[j][i]:
                    j += 1
                labels.append(local_row(t[i:j], w.degree(a[i][p]) - 1, t[p], cap))
                i = j
            groups[p] = tuple(labels)

        def read(x, V):
            R = ()
            for e, j in kids[x]:
                h = dw.digits(V, e)
                F = read(j, h)
                C = tuple(r for r in R if r[0] > h)
                if F and F.order() > cls(groups[x], C).order():
                    if C != R or groups[x] != F.labels or F.rows[: len(R)] != R:
                        raise ValueError
                    R = F.rows
                else:
                    R += ((h, F),)
            return cls(groups[x], R) if (R or groups[x]) else None

        z = read(cap, (0,) * cap)
        if not z:
            raise ValueError
        return z.check()

    @classmethod
    def read(cls, bt, d, t):
        ok = bt_standard if bt else w.standard
        if bt:
            if len(t) < 4 or t[0]:
                return None
            candidates = ((t, 2, {0} | {len(c[0][1]) for c in t if c}),)
        else:
            candidates = anchors(t, d)
        for seq, cap, degrees in candidates:
            for k in sorted(degrees, reverse=True):
                if k > d:
                    continue
                try:
                    v = cls.from_bt(seq, k) if bt else cls.from_y(seq, k, cap)
                    if v.d != d:
                        continue
                    if any(
                        u >= t or not ok(u)
                        for z in v.specs()
                        for u in (z.exponent, z.material)
                        if u
                    ):
                        continue
                    if v.at(bt) == t:
                        return v
                except (IndexError, ValueError, ArithmeticError, KeyError):
                    pass
        return None


def rebased(t, p):
    if any(q < p for c in t for q, _ in c):
        raise ValueError
    return tuple(tuple((q - p, rebased(h, p)) for q, h in c) for c in t)


def local_row(t, d, parent, cap=2):
    f = t[0]
    g = 2 * f - parent - d
    j = 1
    z = ()
    if len(t) > 1 and t[1] == g:
        if len(t) > 2 and t[2] > g + 1:
            z = None
            j = 3
        else:
            while j < len(t) and t[j] >= g:
                j += 1
            A = tuple(a - g + 1 for a in t[1:j])
            if not oy.is_thin(A):
                raise ValueError
            z = normalize(A)
    rem = (1,) + tuple(a - f + 1 for a in t[j:])
    if not thin_standard(rem):
        raise ValueError
    return Row(d, z, oy.log_omega(rem))


def anchors(t, d):
    for m, base, pre in ((4, 9, (1, 2)), (2, 5, (1,)), (1, 3, ())):
        if m not in t:
            continue
        j = len(t) - 1 - t[::-1].index(m)
        if t[j + 1 : j + 2] != (d + base,):
            continue
        u = pre + t[j:]
        try:
            r = w.encode(u, check=False)
        except (IndexError, ValueError):
            continue
        yield (
            u,
            len(pre),
            {0}
            | {
                w.degree(c[q])
                for c in r
                for q in (w.bad_root(c),)
                if q >= 0 and w.root(c[q]) == q
            },
        )
