"""单个最高根反复付满时，后接一位的通式。父号零基。"""

from __future__ import annotations

from bisect import bisect_left
from dataclasses import dataclass

from experimental.dormant_copy import Leaf
from experimental.three import letter

from . import grades as gr
from .copied_digit import B, DigitRow, G, line


def relocate(row, x, y):
    return gr._move((row,), lambda i: y if i == x else i)[0]


@dataclass(frozen=True, order=True)
class Plateau:
    D: int
    r: int
    c: int

    def __post_init__(self):
        if (
            type(self.D) is not int
            or self.D < 1
            or type(self.r) is not int
            or self.r < 1
        ):
            raise ValueError("要求正的单次数和复制数")
        if type(self.c) is not int or not 1 <= self.c <= self.maximum:
            raise ValueError(f"末数须在 1 至 {self.maximum} 内")

    @property
    def levels(self):
        return (self.D,)

    @property
    def d(self):
        return self.D - 1

    @property
    def top(self):
        return line((self.D,), self.r)

    @property
    def ceiling(self):
        return self.top[-2]

    @property
    def maximum(self):
        return self.top[-1]

    @property
    def g(self):
        return bisect_left(self.top, self.c) - 1

    @property
    def tip(self):
        return self.c > 1 and self.c == self.top[self.g] + 1

    @property
    def tail(self):
        return self.r + 1 - self.g

    @property
    def base(self):
        return Leaf(self.levels, self.r)

    def y(self):
        return self.top[:-1] + (self.c,)

    def form(self):
        if self.c > self.ceiling + 1:
            return DigitRow(self.levels, self.r).form(self.c)
        if self.c == self.ceiling + 1:
            return self.base.limit().form()
        f = self.base.form()
        if self.c == 1:
            return f + ((),)
        if not self.g:
            return f + (((0, letter(self.r + 1, self.c - 2)),),)
        if self.tip:
            return f + (((self.g, B),),)
        g = self.g
        row = DigitRow(self.levels, g - 1)
        c = row.write(row.column(self.c), separate=True)[-1]
        return f + (relocate(c, g + 1, self.r + 1),)

    def bt(self):
        return gr.decode(self.form())

    def at(self, bt):
        return self.bt() if bt else self.y()

    @classmethod
    def from_y(cls, t):
        if len(t) < 4 or t[0] != 1 or t[1] < 3:
            return None
        try:
            v = cls(t[1] - 2, len(t) - 3, t[-1])
        except ValueError:
            return None
        return v if v.y() == t else None

    @classmethod
    def from_form(cls, f):
        if len(f) < 3 or f[0] or not f[1] or f[1][0][0]:
            return None
        e, h = f[1][0][1]
        D = e + int(bool(h))
        if D < 1:
            return None
        n = 0
        while n + 1 < len(f) and f[n + 1] == ((n, (D, ())),):
            n += 1
        if n + 1 == len(f):
            return None
        if n and f[n + 1] != Leaf((D,), n + 1).form()[-1]:
            c = DigitRow((D,), n).read_form(f)
            if c is not None:
                return cls(D, n, c)
            return None
        # 一枚完整复制点本身也可能是较短一行的最大值。
        if len(f) == n + 2 and n:
            z = cls(D, n, line((D,), n)[-1])
            return z if z.form() == f else None
        r = n + 1
        if len(f) not in (r + 2, r + 3):
            return None
        if len(f) == r + 3:
            c = line((D,), r)[-2] + 1
        elif not f[-1]:
            c = 1
        else:
            g = f[-1][0][0]
            if not 0 <= g <= r:
                return None
            if g == 0:
                if len(f[-1]) > 1:
                    return None
                e, h = f[-1][0][1]
                c = e + 2 + int(bool(h))
            elif f[-1] == ((g, B),):
                c = line((D,), r)[g] + 1
            else:
                f0 = f[:g] + (G(D - 1, g - 1), relocate(f[-1], r + 1, g + 1))
                c = DigitRow((D,), g - 1).read_form(f0, separate=True)
                if c is None:
                    return None
        try:
            z = cls(D, r, c)
        except ValueError:
            return None
        return z if z.form() == f else None

    @classmethod
    def read(cls, bt, t):
        return cls.from_form(gr.encode(t, check=False)) if bt else cls.from_y(t)

    @classmethod
    def parse(cls, s):
        p, sep, end = s.strip().partition("/")
        d, at, r = p.partition("@")
        if not at or not sep:
            raise ValueError("写 单次数@正复制数/末数，也可用 * 取最大值")
        v = cls(int(d), int(r), 1)
        return cls(v.D, v.r, v.maximum if end.strip() == "*" else int(end))

    def neighbors(self, bt, t):
        """在本行定位。BT 的压缩键序与物理键序相同，精确反读不作二分。"""
        if bt:
            f = gr.encode(t, check=False)
            exact = Plateau.from_form(f)
            if exact and (exact.D, exact.r) == (self.D, self.r):
                return exact, None
            lo, hi = 0, self.maximum + 1
            while lo + 1 < hi:
                c = (lo + hi) // 2
                z = Plateau(self.D, self.r, c)
                if f < z.form():
                    hi = c
                else:
                    lo = c
        else:
            if t < self.top[:-1] + (1,):
                lo = 0
            elif t >= self.top:
                lo = self.maximum
            else:
                lo = t[len(self.top) - 1]
        left = Plateau(self.D, self.r, lo) if lo else None
        if left and (lo == self.maximum or not bt and left.y() == t):
            return left, None
        return left, Plateau(self.D, self.r, lo + 1)


@dataclass(frozen=True)
class Run:
    D: int
    r: int
    g: int
    copies: int

    def __post_init__(self):
        if (
            any(
                type(i) is not int or i < 1
                for i in (self.D, self.r, self.g, self.copies)
            )
            or self.g > self.r
        ):
            raise ValueError

    @property
    def d(self):
        return self.D - 1

    @property
    def source(self):
        return Plateau(self.D, self.r, line((self.D,), self.r)[self.g] + 1)

    def form(self):
        start = self.source.base.form()[: self.g]
        block = self.source.base.form()[self.g :]
        width = len(block)
        return start + tuple(
            c
            for k in range(self.copies)
            for c in gr._move(block, lambda i: i + k * width if i >= self.g else i)
        )

    def y(self):
        y = self.source.y()[:-1]
        return y[: self.g] + y[self.g :] * self.copies

    def bt(self):
        return gr.decode(self.form())

    def at(self, bt):
        return self.bt() if bt else self.y()

    @classmethod
    def read(cls, bt, t):
        if bt:
            if len(t) < 3 or not t[1]:
                return None
            f = gr.encode(t, check=False)
            d, h = f[1][0][1]
            D = d + int(bool(h))
            q = next(
                (i for i, c in enumerate(f[1:], 1) if c != ((i - 1, (D, ())),)), None
            )
            if not q or q + 1 >= len(f) or not f[q + 1]:
                return None
            g = f[q + 1][0][0] + 1
            z = q - g + 1
            if z <= 0:
                return None
            m, e = divmod(len(f) - g, z)
            if m < 2 or e:
                return None
        else:
            if len(t) < 5 or t[0] != 1 or t[1] < 3:
                return None
            i = next((i for i in range(2, len(t)) if t[i] <= t[i - 1]), 0)
            if not i or i < 3:
                return None
            g = next((j for j in range(1, i) if t[j] == t[i]), None)
            if not g or g > i - 2:
                return None
            m, e = divmod(len(t) - g, i - g)
            if m < 2 or e:
                return None
            D = t[1] - 2
            q = i - 2
        try:
            u = cls(D, q, g, m)
        except ValueError:
            return None
        return u if (u.form() == f if bt else u.y() == t) else None
