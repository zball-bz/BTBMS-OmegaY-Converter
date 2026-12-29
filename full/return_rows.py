"""给同一最高地址的若干早父依次付款。参见 return_rows.md。

母列、内高的号及参数表下标都从 0 起。圆括号显示时移到一基。
"""

from __future__ import annotations

from dataclasses import dataclass
from itertools import groupby

from experimental import cnf_upper as cn
from experimental.middle_relay import letters, one
from full import grades as gr
from full import weak_y as w
from full.embedding import bt_standard


def cat(pieces):
    return tuple(v for part in pieces for v in part)


def blocks(items):
    """相邻同父的次数并到一组。"""
    return tuple(
        (p, tuple(k for _, k in part)) for p, part in groupby(items, key=lambda t: t[0])
    )


@dataclass(frozen=True)
class Relay:
    levels: tuple[int, ...]
    groups: tuple[tuple[int, tuple[int, ...]], ...]
    stop: int
    limit: int | None = None

    def __post_init__(self):
        cn._valid(self.levels)
        if not self.levels or not self.levels[-1] or not self.groups:
            raise ValueError("主串须以正次结束，至少有一组后付")
        for i, (p, v) in enumerate(self.groups):
            if type(p) is not int or p < 0 or i and p >= self.groups[i - 1][0]:
                raise ValueError("付款父号须严格递减")
            cn._valid(v)
            if not v or v[0] > self.d:
                raise ValueError("每组需要非空弱降次数串，首项须低于主串末次")
        if (
            not self.copies
            or type(self.stop) is not int
            or not 0 <= self.stop <= self.groups[-1][0]
        ):
            raise ValueError("要求至少一个完整列，最后的父不晚于各组的父")
        if self.limit is not None:
            if type(self.limit) is not int or not 0 <= self.limit <= self.d:
                raise ValueError("极限的重复次数须低于主串末次")
            if self.stop == self.groups[-1][0] and self.limit >= self.groups[-1][1][-1]:
                raise ValueError("同一父的末极限须严格低于前一笔")

    @property
    def copies(self):
        return self.groups[0][0]

    @property
    def p(self):
        return len(self.levels) - 1

    @property
    def d(self):
        return self.levels[-1] - 1

    @property
    def head(self):
        return self.levels[:-1]

    @property
    def width(self):
        return sum(len(v) for _, v in self.groups)

    @property
    def span(self):
        return self.copies - self.stop + 1

    @property
    def D(self):
        return self.d + 1, ()

    def table(self):
        p = self.p
        H = one(p, self.d + 1)
        a = tuple(one(i, k) for i, k in enumerate(self.head)) + (H,) * (self.copies + 1)
        rows = [a[:j] for j in range(len(a))]
        last = self.copies
        for u, values in self.groups + ((self.stop, ()),):
            if u != last:
                a = (
                    a[: p + u + 1]
                    + tuple(
                        w.extend(H, i, self.d) for i in range(p + u + 1, p + last + 1)
                    )
                    + a[p + last + 1 :]
                )
                last = u
            for k in values:
                rows.append(a)
                a += (w.extend(H, len(a), k),)
        rows.append(a)
        if self.limit is not None:
            if self.limit == self.d:
                rows.append(a + (H,))
            else:
                low = (one(p, self.d),) + tuple(
                    w.extend(H, j, self.d) for j in range(p + 1, p + last + 1)
                )
                rows.append(
                    a[:p]
                    + low
                    + a[p + last + 1 :]
                    + (w.extend(H, len(a), self.limit + 1),)
                )
        return tuple(rows)

    def amount(self, x, b):
        return letters(x, b, b, self.d, self.head, self.groups[0][1])

    def tail(self, chain):
        return cat(tuple((chain[u], (k, ())) for k in v) for u, v in self.groups[1:])

    def V(self, x, b):
        return self.amount(x, b) + self.tail(tuple(range(b - self.copies, b + 1)))

    def first(self, i):
        return tuple((i - 1, (k, ())) for k in self.levels)

    def form(self):
        r = self.copies
        end = gr.BARE if self.limit is None else (self.limit, (((r + 1, gr.BARE),),))
        return (
            ((),)
            + tuple(self.first(i) for i in range(1, r + 1))
            + (self.V(r + 1, r) + ((self.stop, end),),)
        )

    def y(self):
        return w.decode(self.table())

    def bt(self):
        return gr.decode(self.form())

    def at(self, bt):
        return self.bt() if bt else self.y()

    def branch(self, n):
        if type(n) is not int or n < 0:
            raise ValueError("支号须为自然数")
        if self.limit is not None:
            f = self.form()
            return f[:-1] + (f[-1][:-1] + ((self.stop, (self.limit, ())),) * n,)
        b = list(self.form()[:-1])
        for _ in range(n):
            x = len(b)
            b.append(
                self.V(x, x - 1) + (((self.stop - 1, self.D),) if self.stop else ())
            )
            for _ in range(self.span - 1):
                b.append(self.first(len(b)))
        return tuple(b)

    def repeat(self, n):
        """极限型的第 n 条 Y 正支。"""
        if self.limit is None or type(n) is not int or n < 1:
            raise ValueError("需要末极限和正支号")
        g = blocks(
            tuple((p, k) for p, v in self.groups for k in v)
            + ((self.stop, self.limit),) * n
        )
        return Relay(self.levels, g, self.stop)

    @classmethod
    def from_form(cls, f):
        r = len(f) - 2
        if r < 1 or not f[1] or not f[-1]:
            raise ValueError("缺少完整列或后付列")
        levels = tuple(h[0] for p, h in f[1])
        if not levels:
            raise ValueError("空次数串")
        j = len(levels) + int(levels[-1] > 1)
        s, (k, t) = f[-1][-1]
        tail = f[-1][j:-1]
        v = cls(levels, blocks(tuple((p, h[0]) for p, h in tail)), s, k if t else None)
        if v.form() != f:
            raise ValueError("不是依次回父的 BT 表")
        return v

    @classmethod
    def from_table(cls, a):
        if len(a) < 4 or not a[-1] or not a[-1][-1]:
            raise ValueError("没有末格")
        levels = max(map(cn.summary, a))
        p = len(levels) - 1
        if p < 0 or not levels[-1]:
            raise ValueError("缺少正末次")
        H = one(p, levels[-1])
        q = p
        while q + 2 < len(a) and a[q + 2][q + 1] == H:
            q += 1
        end = len(a) - 1
        k = None
        if w.bad_root(a[-1]) == end - 1:
            k = w.degree(a[-1][-1]) - 1
            end -= 1
        items = tuple(
            (w.bad_root(a[j]) - p, w.degree(a[j + 1][j])) for j in range(q + 1, end)
        )
        v = cls(levels, blocks(items), w.bad_root(a[end]) - p, k)
        if v.table() != a:
            raise ValueError("不是依次回父的 Y 表")
        return v

    @classmethod
    def read(cls, bt, t, *, check=True):
        try:
            return (
                cls.from_form(gr.encode(t, check=check))
                if bt
                else cls.from_table(w.encode(t, check=check))
            )
        except (ValueError, IndexError):
            return None


def translate(t, bt=False):
    v = Relay.read(bt, t)
    if not v:
        raise ValueError("该项不在多次回父表内")
    result = v.at(not bt)
    if (
        not (w.standard if bt else bt_standard)(result)
        or Relay.read(not bt, result, check=False) != v
    ):
        raise ArithmeticError("没有通过原生标准性与双向读回")
    return result
