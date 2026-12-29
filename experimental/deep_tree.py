"""高位路径组成的有序树。每个节点可以混合正负等并收短。"""

from __future__ import annotations

from dataclasses import dataclass
from itertools import pairwise

from experimental.crest_path import DeepPath
from experimental.sibling_path import B, Charge, G, one
from experimental.sibling_path import Path as Basic
from full import grades as gr
from full import weak_y as w
from full.embedding import bt_standard


@dataclass(frozen=True)
class Row(DeepPath):
    @property
    def top(self):
        q = self.qs[0]
        return q.h>self.d or q.h == self.d and bool(q.L)

    @property
    def absorbed(self):
        return int(self.top and self.qs[0].kind != "=")

    def __post_init__(self):
        if not self.qs:
            raise ValueError
        if self.top and self.width > 1:
            return DeepPath.__post_init__(self)
        if self.top:
            old = self.qs[0]
            for q in self.qs:
                if (
                    q.b != 1
                    or q > old
                    or not 0 <= q.h <= self.d+1
                    or (q.h>self.d and bool(q.L))
                    or not q.h <= q.i <= self.d + 1
                ):
                    raise ValueError
                if q.L and not 0 <= q.k <= q.h:
                    raise ValueError
                if not q.L and not q.i:
                    raise ValueError
                old = q
        else:
            Basic.__post_init__(self)

    def G(self, x, p):
        if self.top:
            if self.qs[0].h>self.d:
                return self.qs[0].row(self.d,x,p,p)
            return super().G(x,p)
        return gr._move((G(self.d, 0),), lambda i: x if i else p)[0]

    @classmethod
    def from_parts(cls, d, front, rest):
        qs = tuple(Charge.read_f(c) for c in rest)
        if len(front)==2 and front[1][1]==(d,(((1,B),),)):
            z=cls(d,(Charge(d+1,(),d+1),)+qs)
            if z.form()==((),front)+rest:return z
            raise ValueError
        suffix = front[1 + int(d > 0) :]
        l, U = suffix[-1][1]
        L = tuple(k for p, (k, s) in suffix[:-1])
        cand = [(Charge(d, L + (l + 1,), d),)] if U else [(Charge(d, L, d + 1),), ()]
        for t in cand:
            try:
                z = cls(d, t + qs)
                if z.absorbed != len(t):
                    continue
                if z.form() == ((), front) + rest:
                    return z
            except (IndexError, ValueError):
                pass
        raise ValueError


@dataclass(frozen=True)
class Arm:
    row: Row
    kids: tuple[Arm, ...] = ()

    @property
    def q(self):
        return self.row.qs[-1]


def write_y(target, p, arms):
    for a in arms:
        row = a.row
        t = row.table()
        shift = len(target) - p - 1
        for j, c in enumerate(t[1:], 1):
            h = (
                one(p, a.q.i - 1)
                if j + 1 == len(t) and a.kids
                else one(p, w.degree(c[0]))
            )

            def fix(k, shift=shift):
                if not k:
                    return ()
                return tuple(
                    (m, p if i == 0 else p + shift + i, b) for m, i, b in k[:-1]
                ) + (w.END,)

            target.append(
                target[p] + (h,) + ((),) * shift + tuple(fix(k) for k in c[1:])
            )
        if a.kids:
            write_y(target, len(target) - 1, a.kids)


def write_b(target, p, arms):
    for a in arms:
        y = len(target)
        target.append(a.row.G(y, p))
        for q in a.row.qs[a.row.absorbed :]:
            target.append(q.row(a.row.d, len(target), y, p))
        if a.kids:
            target[-1] = target[-1][:-1]
            write_b(target, len(target) - 1, a.kids)


def form(arms):
    f = [()]
    write_b(f, 0, arms)
    return tuple(f)


def table(arms):
    a = [()]
    write_y(a, 0, arms)
    return tuple(a)


@dataclass(frozen=True)
class DeepTree:
    roots: tuple[Arm, ...]

    @property
    def d(self):
        return self.roots[0].row.d

    def __post_init__(self):
        if not self.roots:
            raise ValueError("树不能为空")

        def check(t):
            for a in t:
                if self.d != a.row.d or (a.kids and a.q.kind != "+"):
                    raise ValueError("每次转交要求同档正号")
                check(a.kids)

        check(self.roots)

    def make(self):
        return table(self.roots), form(self.roots)

    def terms(self, check=True):
        a, f = self.make()
        y, b = w.decode(a), gr.decode(f)
        if check and not (w.standard(y) and bt_standard(b)):
            raise ValueError("原生标准检查失败")
        return y, b

    def at(self, bt):
        return self.terms()[int(bt)]

    def label(self):
        def line(t):
            return "|".join(
                a.row.label().split("/", 1)[-1]
                + ("(" + line(a.kids) + ")" if a.kids else "")
                for a in t
            )

        return str(self.d) + "|" + line(self.roots)

    @classmethod
    def parse(cls, s):
        d, body = s.replace(" ", "").split("|", 1)
        i = 0

        def read():
            nonlocal i
            el = []
            while True:
                j = i
                while i < len(body) and body[i] not in "|()":
                    i += 1
                row = Row.parse(d + "/" + body[j:i])
                t = ()
                if body[i : i + 1] == "(":
                    i += 1
                    t = read()
                    if body[i : i + 1] != ")":
                        raise ValueError("缺右括号")
                    i += 1
                el.append(Arm(row, t))
                if body[i : i + 1] != "|":
                    return tuple(el)
                i += 1

        q = cls(read())
        if i != len(body):
            raise ValueError("余下字符")
        return q

    @classmethod
    def read(cls, bt, t):
        try:
            a = gr.encode(t, check=False) if bt else w.encode(t, check=False)
            d = a[1][0][1][0] if bt else t[1] - 3

            def read(p, n):
                def start(c):
                    return c and (c[0][0] == p if bt else c[p] and not any(c[p + 1 :]))

                indexes = [j for j in range(p + 1, n) if start(a[j])] + [n]
                if indexes[0] != p + 1:
                    raise ValueError
                out = []
                for g, end in pairwise(indexes):
                    qs = []
                    if bt:
                        x = g
                        while (
                            x + 1 < end
                            and a[x + 1]
                            and a[x + 1][0] == (g, (d, (((x + 1, B), (p, B)),)))
                        ):
                            x += 1
                        b = gr._move(
                            a[g : x + 1], lambda u, g=g: 0 if u == p else u - g + 1
                        )
                        if x + 1 < end:
                            b = b[:-1] + (b[-1] + ((0, B),),)
                        qs = Row.from_parts(d, b[0], b[1:]).qs
                    else:
                        j = g + 1
                        while j < end and a[j][p] == one(p, d + 1) and a[j][j - 1]:
                            j += 1
                        if j == end or not a[j][j - 1]:
                            j -= 1
                        if j <= g:
                            raise ValueError
                        x = j
                        while x + 1 < end and not a[x + 1][x]:
                            x += 1
                        for u in range(j, x + 1):
                            h = a[u][g]
                            if len(h) not in (2, 3):
                                raise ValueError
                            i = w.degree(a[u][p]) + int(u == x and x + 1 < end)
                            if len(h) == 2:
                                qs.append(Charge(w.degree(h), (), i))
                            else:
                                qs.append(
                                    Charge(
                                        h[0][2] - 1,
                                        tuple(w.degree(r) for r in a[u][g:j] if r),
                                        i,
                                    )
                                )
                    if x >= end:
                        raise ValueError
                    out.append(
                        Arm(Row(d, tuple(qs)), read(x, end) if x + 1 < end else ())
                    )
                return tuple(out)

            z = cls(read(0, len(a)))
            if z.at(bt) == t:
                return z
        except (ValueError, ArithmeticError, IndexError, TypeError):
            pass
        return None


def translate(t, bt=False):
    z = DeepTree.read(bt, t)
    if not z:
        raise ValueError("不属于共用高位的有序树")
    return z.at(not bt)
