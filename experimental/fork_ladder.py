"""每次转入下一主点以前可先写完整分叉表，见 fork_ladder.md。"""

from __future__ import annotations

from dataclasses import dataclass

from experimental.fork_forest import Forest, append, attach, charges, one
from experimental.fork_series import Block, Series
from full import grades as gr
from full import weak_y as w
from full.embedding import bt_standard


@dataclass(frozen=True)
class ForkLadder:
    d: int
    private: tuple[tuple[Block, ...], ...]
    steps: tuple[Block, ...]

    def __post_init__(self):
        if len(self.steps) + 1 != len(self.private) or not self.private[-1]:
            raise ValueError("要有一个非空结尾表")
        Series(self.d, self.steps)
        for i, t in enumerate(self.private):
            Series(self.d, t)
            if i < len(self.steps):
                q = self.steps[i]
                if q.tail:
                    raise ValueError("转交组须取单对")
                if t and q > t[-1]:
                    raise ValueError("转交组不可超过同点的最后一个整块")

    def make(self):
        a = [()]
        f = [()]
        y = b = 0
        for i, t in enumerate(self.private):
            attach(a, y, self.d, t)
            append(f, b, self.d, t)
            if i == len(self.steps):
                break
            q = self.steps[i]
            g = len(a)
            holes = ((),) * (g - y - 1)
            a.append(a[y] + (one(y, self.d + 1),) + holes)
            a.append(a[y] + (one(y, q.r),) + holes + (one(y, q.h),))
            f.extend(charges(self.d, b, len(f), q, False))
            y = g + 1
            b = len(f) - 1
        return tuple(a), tuple(f)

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
        def tag(q):
            return ",".join(map(str, (q.h,) + q.tail + (q.r,)))

        rows = []
        for i, t in enumerate(self.private):
            row = "/".join(tag(q) for q in t)
            if i < len(self.steps):
                row += ">" + tag(self.steps[i])
            rows.append(row)
        return str(self.d) + "|" + "|".join(rows)

    @classmethod
    def parse(cls, s):
        d, *rows = s.replace("，", ",").replace(" ", "").split("|")

        def block(s):
            a, *t, r = map(int, s.split(","))
            return Block(a, tuple(t), r)

        P = []
        Q = []
        for i, r in enumerate(rows):
            body, sep, u = r.partition(">")
            if bool(sep) != (i + 1 < len(rows)):
                raise ValueError("除末行，每行都有一个转交组")
            P.append(tuple(map(block, body.split("/"))) if body else ())
            if sep:
                Q.append(block(u))
        return cls(int(d), tuple(P), tuple(Q))

    @classmethod
    def read(cls, bt, t):
        try:
            a = gr.encode(t, check=False) if bt else w.encode(t, check=False)
            d = a[1][0][1][0] if bt else t[1] - 3
            p = 0
            P = []
            Q = []

            def parse(i):
                if i == p + 1:
                    return ()
                if bt:
                    z = Forest.read_form(
                        ((),) + gr._move(a[p + 1 : i], lambda u: u - p)
                    )
                else:
                    v = [()]
                    for c in a[p + 1 : i]:

                        def local(h):
                            if not h:
                                return ()
                            return tuple((k, u - p, e) for k, u, e in h[:-1]) + (w.END,)

                        v.append(tuple(map(local, c[p:])))
                    z = Forest.read_table(tuple(v))
                if z is None or z.d != d or z.leaves:
                    raise ValueError("未读完整分叉表")
                return z.blocks

            while p + 1 < len(a):

                def start(x, p=p):
                    return a[x] and (
                        a[x][0][0] == p if bt else a[x][p] and not any(a[x][p + 1 :])
                    )

                g = max(i for i in range(p + 1, len(a)) if start(i))
                if bt:
                    last = g + 2 >= len(a)
                else:
                    last = g + 2 >= len(a) or a[g + 1][p] == one(p, d + 1)
                if last:
                    P.append(parse(len(a)))
                    break
                P.append(parse(g))
                if bt:
                    f = gr._move(
                        (a[g + 1],), lambda i, p=p, g=g: 0 if i == p else i - g + 1
                    )[0]
                    u = Block.from_f(0, f)
                else:
                    u = Block(w.degree(a[g + 1][g]), (), w.degree(a[g + 1][p]))
                Q.append(u)
                p = g + 1
            z = cls(d, tuple(P), tuple(Q))
            if z.at(bt) == t:
                return z
        except (IndexError, ValueError, TypeError):
            pass
        return None


def translate(t, bt=False):
    a = ForkLadder.read(bt, t)
    if a is None:
        raise ValueError("不是前置分叉表和单对转交形式")
    return a.at(not bt)
