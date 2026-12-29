"""多高位，共用第二次数串的前段，末次和最后支付方都可变化。"""

from __future__ import annotations

from dataclasses import dataclass

from experimental.fork_rows import B, G, channel, letter, one, pay
from full import grades as gr
from full import weak_y as w
from full.embedding import bt_standard


@dataclass(frozen=True)
class Signed:
    d: int
    h: int
    inner: tuple
    labels: tuple

    def __post_init__(self):
        if not (0 <= self.h < self.d and self.inner and self.labels):
            raise ValueError("需要至少两个高位置")
        if (
            not self.h >= self.inner[0]
            or not self.inner[-1] >= 0
            or tuple(sorted(self.inner, reverse=True)) != self.inner
        ):
            raise ValueError("内串不合")
        if not all(
            0 <= k <= self.inner[-1] and self.h <= r <= self.d + 1
            for k, r in self.labels
        ):
            raise ValueError("不合格的末次或首次数")
        if tuple(sorted(self.labels, reverse=True)) != self.labels:
            raise ValueError("末行需按次序排列")

    @property
    def m(self):
        return len(self.labels)

    @property
    def width(self):
        return len(self.inner) + 1

    def phase(self, i):
        k, r = self.labels[i]
        return "+" if r > self.h else "-" if k else "="

    def price(self, p, g, k):
        return channel(p, self.h + 1, g, k)

    def core(self, x, g, p):
        return pay(g, self.d, self.h, x, p) + tuple((g, (l, ())) for l in self.inner)

    def row(self, i, x, g, p):
        k, r = self.labels[i]
        v = self.core(x, g, p)
        if self.phase(i) != "+":
            return v + ((g, letter(x, k)),)
        v += ((g, (k, ())),)
        if r - 1 > self.h:
            v += ((p, (r - 1, ())),)
        return v + ((p, B),)

    def form(self):
        return ((), G(self.d, 0)) + tuple(
            self.row(i, i + 2, 1, 0) for i in range(self.m)
        )

    def table(self):
        t = self.width
        v = (one(0, self.d + 1),) + tuple(
            self.price(0, g, k) for g, k in enumerate(self.inner, 1)
        )
        return tuple(v[:j] for j in range(t + 1)) + tuple(
            (one(0, r),) + v[1:] + (self.price(0, t, k),) + ((),) * i
            for i, (k, r) in enumerate(self.labels)
        )

    def y(self):
        return w.decode(self.table())

    def bt(self):
        return gr.decode(self.form())

    def at(self, bt):
        return self.bt() if bt else self.y()

    def terms(self):
        y, b = self.y(), self.bt()
        if not w.standard(y) or not bt_standard(b):
            raise ValueError("原生标准检查失败")
        return y, b

    def label(self):
        return (
            str(self.d)
            + "/"
            + ",".join(map(str, (self.h,) + self.inner))
            + "/"
            + "/".join(str(k) + "," + str(r) for k, r in self.labels)
        )

    @classmethod
    def parse(cls, s):
        d, a, *q = s.split("/")
        h, *v = map(int, a.split(","))
        return cls(int(d), h, tuple(v), tuple(tuple(map(int, t.split(","))) for t in q))

    @classmethod
    def read(cls, bt, t):
        try:
            if bt:
                f = gr.encode(t, check=False)
                d = f[1][0][1][0]
                marks = []
                for c in f[2:]:
                    last = c[-1][0] == 0
                    if last:
                        c = c[:-1]
                    r = None
                    if c[-1][0] == 0:
                        r = c[-1][1][0]
                        c = c[:-1]
                    l, q = c[-1][1]
                    k = l + int(bool(q))
                    h = c[1][1][0]
                    base = tuple(l for g, (l, T) in c[1 + int(bool(h)) : -1])
                    marks.append((k, ((h if r is None else r) + 1) if last else h))
                v = cls(d, h, base, tuple(marks))
            else:
                a = w.encode(t, check=False)
                d = t[1] - 3
                j = 1
                while j + 1 < len(a) and a[j + 1][-1]:
                    j += 1
                h = a[j][1][0][2] - 1
                base = tuple(w.degree(v) for v in a[j][1:-1])
                labels = tuple((w.degree(c[j - 1]), w.degree(c[0])) for c in a[j:])
                v = cls(d, h, base, labels)
            if v.at(bt) == t:
                v.terms()
                return v
        except (ValueError, ArithmeticError, TypeError, IndexError, UnboundLocalError):
            pass
        return None


def translate(t, bt=False):
    z = Signed.read(bt, t)
    if z is None:
        raise ValueError("非该类多高位叶串")
    return z.at(not bt)
