"""每个组内部既可转交也可终止。文档和条件见 fork_tree.md。"""

from __future__ import annotations

from dataclasses import dataclass
from itertools import pairwise

from experimental.fork_forest import charges, one
from experimental.fork_series import Block
from full import grades as gr
from full import weak_y as w
from full.embedding import bt_standard


@dataclass(frozen=True)
class Arm:
    q: Block
    kids: tuple[Arm, ...] = ()
    count: int = 1


def pack_y(a, p, d, row):
    for u in row:
        g = len(a)
        left = a[p] + (one(p, d + 1),) + ((),) * (g - p - 1)
        give = tuple(w.moved(h, p + 1, g - p - 1) for h in u.q.q(p))
        for k in range(u.q.m):
            a.append(left + give[:k])
        for j in range(u.count - 1):
            a.append(
                a[p] + (one(p, u.q.r + 1),) + ((),) * (g - p - 1) + give + ((),) * j
            )
        a.append(
            a[p]
            + (one(p, u.q.r + int(not u.kids)),)
            + ((),) * (g - p - 1)
            + give
            + ((),) * (u.count - 1)
        )
        if u.kids:
            pack_y(a, len(a) - 1, d, u.kids)


def pack_b(f, p, d, row):
    for u in row:
        g = len(f)
        if u.count == 1:
            f.extend(charges(d, p, g, u.q, not u.kids))
        else:
            f.append(charges(d, p, g, u.q, False)[0])
            for i in range(u.count):
                t = u.q.charge(d, len(f), g, p)
                if u.q.r > u.q.h:
                    t += ((p, (u.q.r, ())),)
                if i + 1 < u.count or not u.kids:
                    t += ((p, gr.BARE),)
                f.append(t)
        if u.kids:
            pack_b(f, len(f) - 1, d, u.kids)


def form(d, row):
    b = [()]
    pack_b(b, 0, d, row)
    return tuple(b)


def table(d, row):
    a = [()]
    pack_y(a, 0, d, row)
    return tuple(a)


@dataclass(frozen=True)
class ForkTree:
    d: int
    roots: tuple[Arm, ...]

    def __post_init__(self):
        if type(self.d) is not int or self.d < 0 or not self.roots:
            raise ValueError("需要非负档号和非空组表")

        def check(row):
            for u in row:
                u.q.valid(self.d)
                if (
                    type(u.count) is not int
                    or u.count < 1
                    or (u.count > 1 and u.q.high(self.d))
                ):
                    raise ValueError("重复个数为正整数，最高档组只写一次")
                if u.kids:
                    check(u.kids)

        check(self.roots)

    def make(self):
        return table(self.d, self.roots), form(self.d, self.roots)

    def terms(self, check=True):
        a, f = self.make()
        y, b = w.decode(a), gr.decode(f)
        if check and not (w.standard(y) and bt_standard(b)):
            raise ValueError("有一侧不是原生标准项")
        return y, b

    def at(self, bt):
        return self.terms()[int(bt)]

    def y(self):
        return self.at(False)

    def bt(self):
        return self.at(True)

    def label(self):
        def show(arm):
            q = arm.q
            name = ",".join(map(str, (q.h,) + q.tail + (q.r,)))
            if arm.count > 1:
                name += "@" + str(arm.count)
            return name + (
                "(" + "/".join(map(show, arm.kids)) + ")" if arm.kids else ""
            )

        return str(self.d) + "|" + "/".join(map(show, self.roots))

    @classmethod
    def parse(cls, s):
        d, body = s.replace("，", ",").replace(" ", "").split("|")
        i = 0

        def row():
            nonlocal i
            parts = []
            while True:
                a = i
                while i < len(body) and body[i] not in "()/":
                    i += 1
                block, sep, m = body[a:i].partition("@")
                count = int(m) if sep else 1
                h, *vals, r = map(int, block.split(","))
                kids = ()
                if i < len(body) and body[i] == "(":
                    i += 1
                    kids = row()
                    if i == len(body) or body[i] != ")":
                        raise ValueError("右括号缺失")
                    i += 1
                parts.append(Arm(Block(h, tuple(vals), r), kids, count))
                if i == len(body) or body[i] != "/":
                    return tuple(parts)
                i += 1

        result = cls(int(d), row())
        if i != len(body):
            raise ValueError("余下未读的字符")
        return result

    @classmethod
    def read(cls, bt, t):
        try:
            a = gr.encode(t, check=False) if bt else w.encode(t, check=False)
            d = a[1][0][1][0] if bt else t[1] - 3

            def split(p, n):
                def first(c):
                    return c and (c[0][0] == p if bt else c[p] and not any(c[p + 1 :]))

                ticks = [i for i in range(p + 1, n) if first(a[i])] + [n]
                if ticks[0] != p + 1:
                    raise ValueError
                answer = []
                for g, j in pairwise(ticks):
                    if bt:
                        v = a[g + 1] if g + 1 < j else ()
                        K = (d, (((g + 1, gr.BARE), (p, gr.BARE)),))
                        regular = v and v[0] == (g, K)
                        x = g + int(bool(regular))
                        if regular:
                            while x + 1 < j and a[x + 1] and a[x + 1][0][0] == g:
                                x += 1
                        count = x - g if regular else 1
                        active = x + 1 < j
                        c = a[x] if active else a[x][:-1]
                        f = gr._move((c,), lambda i, g=g: 0 if i == p else i - g + 1)[0]
                        q = Block.pure(d, 0, f) if x == g else Block.from_f(0, f)
                    else:
                        t1 = g + 1
                        while t1 < j and a[t1][p] == one(p, d + 1) and a[t1][t1 - 1]:
                            t1 += 1
                        if t1 == j or not a[t1][t1 - 1]:
                            t1 -= 1
                        if t1 <= g:
                            raise ValueError
                        x = t1
                        while x + 1 < j and not a[x + 1][x]:
                            x += 1
                        count = x - t1 + 1
                        active = x + 1 < j
                        q = Block.from_q(
                            p, w.degree(a[x][p]) - int(not active), a[x][g:t1]
                        )
                    answer.append(Arm(q, split(x, j) if active else (), count))
                return tuple(answer)

            z = cls(d, split(0, len(a)))
            if z.at(bt) == t:
                return z
        except (ValueError, ArithmeticError, IndexError, TypeError):
            pass
        return None


def translate(t, bt=False):
    z = ForkTree.read(bt, t)
    if z is None:
        raise ValueError("不是这类分叉树标准项")
    return z.at(not bt)
