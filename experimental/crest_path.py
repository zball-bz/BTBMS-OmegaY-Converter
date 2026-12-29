"""最高档的多位母表，允许后续改变末次、宽度与符号。"""

from __future__ import annotations

from dataclasses import dataclass

from experimental.sibling_path import B, Charge, Path, letter, pay
from full import grades as gr


@dataclass(frozen=True)
class DeepPath(Path):
    def __post_init__(self):
        if not self.qs or self.d < 0 or self.qs[0].h != self.d or self.width < 2:
            raise ValueError
        old = self.qs[0]
        for q in self.qs:
            if not 0 <= q.h <= self.d or not q.h <= q.i <= self.d + 1:
                raise ValueError
            if q.L:
                if (
                    not 0 <= q.L[-1] <= q.L[0] <= q.h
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

    @property
    def absorbed(self):
        return int(self.qs[0].kind != "=")

    def G(self, x, p):
        u = self.qs[0]
        L = pay(p, self.d, self.d, x, p) + tuple((p, (k, ())) for k in u.L[:-1])
        if u.kind == "+":
            L += ((p, (u.k, ())),)
        return L + ((p, letter(x, u.k) if u.kind == "-" else B),)

    def form(self):
        return ((), self.G(1, 0)) + tuple(
            q.row(self.d, i + 2, 1, 0) for i, q in enumerate(self.qs[self.absorbed :])
        )

    @classmethod
    def read(cls, bt, t):
        if not bt:
            return super().read(bt, t)
        try:
            f = gr.encode(t, check=False)
            d = f[1][0][1][0]
            suffix = f[1][1 + int(d > 0) :]
            L = tuple(k for p, (k, s) in suffix[:-1])
            k, v = suffix[-1][1]
            tail = tuple(Charge.read_f(c) for c in f[2:])
            choices = [Charge(d, L + (k + 1,), d)] if v else [Charge(d, L, d + 1), None]
            for x in choices:
                try:
                    z = cls(d, ((x,) if x else ()) + tail)
                    if z.at(True) == t:
                        return z
                except ValueError:
                    pass
        except (ValueError, IndexError, TypeError, ArithmeticError):
            pass
        return None


def translate(t, bt=False):
    q = DeepPath.read(bt, t)
    if not q:
        raise ValueError("不在最高档起始的三类叶串")
    return q.at(not bt)
