"""高位使用长度可变化，末列允许正、负与留父。"""

from __future__ import annotations

from dataclasses import dataclass

from experimental.fork_rows import B, G, channel, letter, one, pay
from full import grades as gr
from full import weak_y as w
from full.embedding import bt_standard


@dataclass(frozen=True, order=True)
class Charge:
    h: int
    L: tuple
    i: int

    @property
    def b(self):
        return max(1, len(self.L))

    @property
    def kind(self):
        return "+" if self.i > self.h else ("-" if not self.L or self.L[-1] else "=")

    @property
    def direct(self):
        return not self.L and self.kind == "-"

    @property
    def virtual(self):
        return (self.h - 1, (self.h,)) if self.direct else (self.h, self.L)

    @property
    def k(self):
        return self.L[-1] if self.L else self.h

    def branch(self, p, g, j):
        if not self.L:
            return one(p, self.h)
        return channel(p, self.h + 1, g, self.L[j])

    def K(self, d, x, g, p):
        return pay(g, d, (0 if self.direct else self.h), x, p) + tuple(
            (g, (k, ())) for k in self.L[:-1]
        )

    def row(self, d, x, g, p):
        v = self.K(d, x, g, p)
        if self.kind != "+":
            return v + ((g, letter(x, self.k)),)
        v += tuple((g, (k, ())) for k in self.L[-1:])
        if self.i - 1 > self.h:
            v += ((p, (self.i - 1, ())),)
        return v + ((p, B),)

    def label(self):
        return ",".join(map(str, (self.h,) + self.L + (self.i,)))

    @classmethod
    def read_f(cls, c):
        plus = c[-1][0] == 0
        if plus:
            c = c[:-1]
        i = None
        if c[-1][0] == 0:
            i = c[-1][1][0] + 1
            c = c[:-1]
        if not plus:
            _, (d, t) = c[-1]
            last = (d + int(bool(t)),)
            c = c[:-1]
        else:
            last = ()
        if not plus and len(c) == 1 and last[0]:
            return cls(last[0], (), last[0])
        h = c[1][1][0] if len(c) > 1 else 0
        L = tuple(k for v, (k, t) in c[1 + int(h > 0) :]) + last
        return cls(h, L, i if i is not None else h + int(plus))


@dataclass(frozen=True)
class Path:
    d: int
    qs: tuple[Charge, ...]

    @property
    def width(self):
        return self.qs[0].b

    @property
    def m(self):
        return len(self.qs)

    def __post_init__(self):
        if not self.qs or self.d < 0:
            raise ValueError
        old = self.qs[0]
        for q in self.qs:
            if not 0 <= q.h <= self.d or not q.h <= q.i <= self.d + 1:
                raise ValueError
            if q.L:
                if (
                    q.h == self.d
                    or not 0 <= q.L[-1] <= q.L[0] <= q.h
                    or tuple(sorted(q.L, reverse=True)) != q.L
                ):
                    raise ValueError
            elif q.i == q.h == 0:
                raise ValueError
            if old < q or old.b < q.b:
                raise ValueError
            if q.b > 1 and (old.h != q.h or old.L[: q.b - 1] != q.L[:-1]):
                raise ValueError
            old = q

    def table(self):
        q0 = self.qs[0]
        b = q0.b
        g = (one(0, self.d + 1),) + tuple(q0.branch(0, j, j - 1) for j in range(1, b))
        return tuple(g[:j] for j in range(b + 1)) + tuple(
            (one(0, q.i),)
            + tuple(q.branch(0, j, j - 1) for j in range(1, q.b + 1))
            + ((),) * (b - q.b + i)
            for i, q in enumerate(self.qs)
        )

    def form(self):
        return ((), G(self.d, 0)) + tuple(
            q.row(self.d, i + 2, 1, 0) for i, q in enumerate(self.qs)
        )

    def y(self):
        return w.decode(self.table())

    def bt(self):
        return gr.decode(self.form())

    def terms(self):
        y, b = self.y(), self.bt()
        if not w.standard(y) or not bt_standard(b):
            raise ValueError("原生标准检查失败")
        return y, b

    def at(self, bt):
        return self.terms()[int(bt)]

    def label(self):
        return str(self.d) + "/" + "/".join(q.label() for q in self.qs)

    @classmethod
    def parse(cls, s):
        d, *rest = s.split("/")

        def q(r):
            h, *t, i = map(int, r.split(","))
            return Charge(h, tuple(t), i)

        return cls(int(d), tuple(map(q, rest)))

    @classmethod
    def read(cls, bt, t):
        try:
            if bt:
                f = gr.encode(t, check=False)
                z = cls(f[1][0][1][0], tuple(Charge.read_f(c) for c in f[2:]))
            else:
                a = w.encode(t, check=False)
                j = 1
                while j + 1 < len(a) and a[j + 1][-1]:
                    j += 1

                def get(c):
                    if len(c[1]) == 2:
                        return Charge(w.degree(c[1]), (), w.degree(c[0]))
                    if len(c[1]) != 3:
                        raise ValueError
                    return Charge(
                        c[1][0][2] - 1,
                        tuple(w.degree(k) for k in c[1:j] if k),
                        w.degree(c[0]),
                    )

                z = cls(t[1] - 3, tuple(map(get, a[j:])))
            if z.at(bt) == t:
                return z
        except (ValueError, IndexError, TypeError, ArithmeticError):
            pass
        return None


def translate(t, bt=False):
    z = Path.read(bt, t)
    if not z:
        raise ValueError("不是本稿的叶串")
    return z.at(not bt)
