"""最高次上的共同第二次数串。"""

from __future__ import annotations

from dataclasses import dataclass

from experimental.fork_rows import letter
from experimental.sibling_sign import B, Signed
from full import grades as gr


@dataclass(frozen=True)
class Crest(Signed):
    def __post_init__(self):
        if not self.d == self.h or self.d < 0 or not self.labels or not self.inner:
            raise ValueError
        if (
            not (0 <= self.inner[-1] <= self.inner[0] <= self.d)
            or tuple(sorted(self.inner, reverse=True)) != self.inner
        ):
            raise ValueError
        if not all(
            0 <= k <= self.inner[-1] and i in (self.d, self.d + 1)
            for k, i in self.labels
        ):
            raise ValueError
        if tuple(sorted(self.labels, reverse=True)) != self.labels:
            raise ValueError

    @property
    def hidden(self):
        return int(self.phase(0) != "=")

    def main(self, p, x):
        k, i = self.labels[0]
        C = self.core(x, p, p)
        if i > self.d:
            C += ((p, (k, ())),)
        return C + ((p, letter(x, k) if i == self.d else B),)

    def form(self):
        return ((), self.main(0, 1)) + tuple(
            self.row(i, i + 2 - self.hidden, 1, 0) for i in range(self.hidden, self.m)
        )

    @classmethod
    def read(cls, bt, t):
        if not bt:
            z = super().read(bt, t)
            if z:
                z.terms()
                return z
            return None
        try:
            f = gr.encode(t, check=False)
            d = f[1][0][1][0]
            v = f[1][1 + int(d > 0) :]
            a, U = v[-1][1]
            options = []
            if U:
                options.append((v[:-1], ((a + 1, d),)))
            else:
                options.append((v[:-1], ()))
                if len(v) > 1:
                    options.append((v[:-2], ((v[-2][1][0], d + 1),)))
            other = []
            for c in f[2:]:
                pos = c[-1][0] == 0
                q, r = c[-2 if pos else -1][1]
                other.append((q + int(bool(r)), d + int(pos)))
            for prefix, first in options:
                try:
                    z = cls(
                        d, d, tuple(q for k, (q, v) in prefix), first + tuple(other)
                    )
                    if z.at(bt) == t:
                        z.terms()
                        return z
                except ValueError:
                    pass
        except (ValueError, IndexError, TypeError, ArithmeticError):
            pass
        return None


def translate(t, bt=False):
    z = Crest.read(bt, t)
    if z is None:
        raise ValueError("不在最高次多高位同胞列族")
    return z.at(not bt)
