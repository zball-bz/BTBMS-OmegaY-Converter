"""所有严格正、每一列恰在上列末尾增一格的弱 ω-Y 词。

按实位置先定价，再倒序消掉价格严格上升的接缝。
候选输出必须重新通过原生标准检查。完整秩结论见 constant_path.md。
"""

from __future__ import annotations

import itertools
from dataclasses import dataclass
from functools import cached_property

from full import grades as gr
from full import weak_y as w
from full.embedding import bt_standard

from .fan import Frame, K, L, Ls, col, opt, plus, prefix
from .fan_return import bill, jj


def canonical(old: tuple, x: int):
    """将 x+1 重叠到 x。在首个 K(x) 的末字处截断。"""

    def slide(b):
        return b if b <= x else b - 1

    out = []
    for c in old:
        z = []
        for p, (d, t) in c:
            if p == x:
                raise ValueError("较低的段未被后一位置吸收")
            z.append((slide(p), (d, gr._move(t, slide))))
            if t and t[0][1][0] == x:
                out.append(tuple(z))
                return tuple(out), True
        out.append(tuple(z))
    return tuple(out), False


def close(f, fees, *, trace=None):
    """由右向左。在最后一次保留的副本上继续保有原号。"""
    z = f[-1:]
    for i in range(len(f) - 3, -1, -1):
        head = f[i + 1 : i + 2]
        if fees[i] >= fees[i + 1]:
            z = head + z
            continue
        p, gap = canonical(z, i)
        if trace is not None:
            trace.append((i, p, gap))
        if gap:
            delta = len(p)

            def shift(j, i=i, r=delta):
                return j if j <= i else j + r

            z = p + gr._move(head + z, shift)
        else:
            z = p
    return f[:1] + z


def charge(s, i, fees, tags, starts):
    h = s[i]
    own = w.root(h) == i
    u = prefix(h) if own else h
    if own and tags[-1] == u:
        return fees[-1] + L(w.degree(h)), u, starts[-1]
    marker = ()
    state = None
    for _, r, j in u[:-1]:
        if not marker:
            k = w.degree(s[r])
            D = Ls(tuple(map(w.degree, s[:r])))
        elif tags[r] == marker:
            k = w.degree(s[r])
            D = fees[r][:-1]
        else:
            if s[r] < marker or j >= w.degree(marker):
                raise ValueError("早号不支持前缀")
            k = w.degree(marker)
            D = state.amount
        if not 0 <= j <= k:
            raise ValueError("可用次数不足")
        marker = plus(marker, r, j)
        state = Frame(marker, D if j == k else D + K(k - 1, r), j == k)
    if state is None:
        raise ValueError("非自由段须有非空首价")
    if own:
        return state.lead(i - 1) + L(w.degree(h)), u, i
    return state.total(), None, i


def valid(s):
    if not s:
        return False
    for i, h in enumerate(s):
        if not h or len(h) < 2 or h[-1] != w.END:
            return False
        if i and h > w.moved(s[i - 1], i - 1, 1):
            return False
        prev = ()
        for m, j, k in h[:-1]:
            if m or type(k) is not int or type(j) is not int or not 0 <= j <= i:
                return False
            prev = plus(prev, j, k)
            if j < i and s[j] < prev:
                return False
    return True


@dataclass(frozen=True)
class Ribbon:
    s: tuple

    def __post_init__(self):
        if not valid(self.s):
            raise ValueError("不是非空常前段地址表")

    @cached_property
    def r(self):
        return next((i for i, h in enumerate(self.s) if h[0][1] != i), len(self.s)) - 1

    @cached_property
    def q(self):
        return (
            next(
                (
                    i
                    for i in range(self.r + 1, len(self.s))
                    if self.s[i] != self.s[self.r]
                ),
                len(self.s),
            )
            - 1
        )

    @cached_property
    def top(self):
        J = self.s[self.r]
        return (
            next(
                (
                    i
                    for i in range(self.q + 1, len(self.s))
                    if w.root(self.s[i]) != i or prefix(self.s[i]) != J
                ),
                len(self.s),
            )
            - self.q
            - 1
        )

    @cached_property
    def levels(self):
        return tuple(w.degree(h) for h in self.s[: self.r + 1])

    @property
    def lead(self):
        return Ls(self.levels[:-1])

    @property
    def d(self):
        return self.levels[-1] - 1

    @property
    def whole(self):
        return self.q == len(self.s) - 1

    @property
    def tight(self):
        return self.q + 1 + self.top == len(self.s)

    @cached_property
    def cap(self):
        if self.d < 0:
            return self.lead + L(0)
        return (
            self.lead
            + K(self.d, self.q)
            + opt(self.d)
            + Ls(tuple(map(w.degree, self.s[self.q + 1 : self.q + 1 + self.top])))
            + L(0)
        )

    def table(self):
        return tuple(self.s[:i] for i in range(len(self.s) + 1))

    def y(self):
        return w.decode(self.table())

    def label(self):
        return "/".join(".".join(f"{j},{k}" for j, k in w.pairs(h)) for h in self.s)

    @classmethod
    def parse(cls, s):
        levels = []
        for field in s.strip().replace("，", ",").split("/"):
            h = ()
            for bits in field.split("."):
                i, k = map(int, bits.split(","))
                h = plus(h, i, k)
            levels.append(h)
        return cls(tuple(levels))

    @cached_property
    def data(self):
        if self.whole:
            raise ValueError("纯对角和重复末额另行读取")
        v = self.levels
        fees = [Ls(v[: i + 1]) for i in range(self.r)]
        fees.extend((Ls(v),) * (self.q - self.r))
        fees.append(self.cap)
        starts = list(range(self.q + 1))
        tags = [None] * (self.q + 1)
        for i in range(self.q + 1, len(self.s)):
            f, tag, a = charge(self.s, i, fees, tags, starts)
            fees.append(f)
            tags.append(tag)
            starts.append(a)
        return tuple(fees), tuple(starts), tuple(tags)

    @property
    def fees(self):
        return self.data[0]

    def raw(self):
        f = [()]
        for j, E in enumerate(self.fees):
            if self.tight and j > self.q:
                break
            c = col(E, 0, j)
            if j and j != self.q:
                r = gr.rest(f[-1], j, c, j + 1)
                c += gr._move((r,), lambda t, j=j: t + int(t >= j))[0]
            f.append(c)
        return tuple(f)

    def end(self):
        d = self.levels[-1]
        F = self.lead
        if not d:
            return ((),) + tuple(
                bill(F + L(0), i, i + 1) for i in range(self.q - self.r + 1)
            )
        if self.r == self.q:
            return (), bill(F, 0, 1) + ((0, jj(d, 1)),)
        q = self.q - self.r - 1
        prefix = tuple(bill(F + L(d), i, i + 1) for i in range(q))
        return (
            ((),) + prefix + (bill(F + K(d - 1, q), q, q + 1) + ((q, jj(d, q + 1)),),)
        )

    def form(self, trace=None):
        if self.whole:
            return self.end()
        return close(self.raw(), self.fees, trace=trace)

    def bt(self):
        return gr.decode(self.form())

    def terms(self):
        y, b = self.y(), self.bt()
        if not w.standard(y) or not bt_standard(b):
            raise ValueError("未通过完整标准性检查")
        return y, b

    def at(self, bt):
        return self.terms()[int(bt)]

    @classmethod
    def from_y(cls, t):
        if len(t) < 2 or any(j >= k for j, k in itertools.pairwise(t)):
            return None
        a = w.encode(t)
        if any(c[:-1] != p for c, p in zip(a[1:], a)):
            return None
        return cls(a[-1])

    @classmethod
    def from_bt(cls, t):
        if len(t) < 2 or t[0] or any(not c for c in t[1:]):
            return None
        f = gr.encode(t, check=False)
        D = len(t[1][0][1])
        here = cls((plus((), 0, D),))
        y = (1, D + 2)
        budget = sum(map(len, t))
        while True:
            b = here.form()
            if b == f:
                return here
            if b > f or len(here.s) >= budget:
                return None
            cap = w.moved(here.s[-1], len(here.s) - 1, 1)
            a = w.packed(y + (1,))[1][-1]
            lo, hi = 0, a.mass(cap) + 1
            current = None
            while hi > lo + 1:
                m = (lo + hi) // 2
                h, value = a.take(m)
                obj = cls(here.s + (h,))
                new = obj.form()
                if new == f:
                    return obj
                if new < f:
                    lo = value
                    current = obj
                else:
                    hi = m
            if current is None:
                return None
            here = current
            y += (y[-1] + lo,)

    @classmethod
    def read(cls, bt, t):
        try:
            t = tuple(t)
            z = cls.from_bt(t) if bt else cls.from_y(t)
            if z and z.at(bt) == t:
                return z
        except (ValueError, TypeError, IndexError, ArithmeticError):
            pass
        return None


def translate(t, bt=False):
    z = Ribbon.read(bt, t)
    if z is None:
        raise ValueError("不是常前段表或未能读回")
    return z.at(not bt)
