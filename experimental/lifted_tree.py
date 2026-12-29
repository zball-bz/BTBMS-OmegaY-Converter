"""在同根外名的第二列中接一张任意直接树。"""

from dataclasses import dataclass

from experimental import direct_words as dt
from experimental import second_diagonal as diag
from full import grades as gr
from full import weak_y as w


def ybase(d, a):
    u = diag.ol.raw(d)[:-1]
    return u[:-1] + (u[-1] + a,)


def yraw(z, d=0, a=0):
    first = ybase(d, a)
    c = list(w.encode(first, check=False))
    dt.emit(c, len(c) - 1, (), z.rows)
    return w.decode(tuple(c), check=False)


def ycode(z, d=0, a=0):
    return diag.ol.standard(d)[:4] + yraw(z, d, a)[1:]


def prefee(d, a, p, x):
    return (diag.sc.K(x, p, d),) + (((a, ()),) if a else ())


def priced(rows, d, a, p, x):
    """保留 x 自己，在其后按真实列号写全部记录。"""
    out = []

    def rec(b, R):
        for word, F in R:
            z = x + len(out) + 1
            t = tuple((j, ()) for j in word)
            prefix = prefee(d, a, p, z)
            if not F and word[-1]:
                if a and word == (a + 1,):
                    prefix = prefix[:1]
                t = t[:-1] + ((word[-1] - 1, (((z, gr.BARE),),)),)
            out.append(tuple((b, h) for h in prefix + t))
            rec(z, F)

    rec(x, rows)
    return tuple(out)


def bc(z, d=0, a=0):
    return (
        (),
        ((0, (d, diag.height(1, 0, d, (), 0, a)[1] + priced(z.rows, d, a, 0, 2))),),
    )


def debase(t, start):
    out = []
    for raw in t[start:]:
        c = []
        for h in raw[start:]:
            if not h:
                c.append(())
            else:
                if h[0][1] < start:
                    raise ValueError("有指向早槽的查询")
                c.append(tuple((0, i - start, k) for _, i, k in h[:-1]) + (w.END,))
        out.append(tuple(c))
    return w.decode(tuple(out), check=True)


@dataclass(frozen=True, order=True)
class LiftedTree:
    d: int
    rows: tuple
    first: int = 0

    def __post_init__(self):
        if (
            type(self.d) is not int
            or type(self.first) is not int
            or not 0 <= self.first <= self.d
        ):
            raise ValueError("需要 0≤first≤d")
        if not self.rows or not dt.valid(self.rows):
            raise ValueError("需要非空直接树记录")
        if self.rows[0][0] > ((self.first or self.d) + 1,):
            raise ValueError("直接树最高次数过大")

    @property
    def source(self):
        return dt.Direct(self.rows)

    @classmethod
    def from_direct(cls, d, tree, first=0):
        return cls(d, tree.rows, first)

    def raw(self):
        return yraw(self, self.d, self.first)

    def y(self):
        return ycode(self, self.d, self.first)

    def compact(self):
        return bc(self, self.d, self.first)

    def bt(self):
        return gr.decode(self.compact())

    def at(self, bside):
        return self.bt() if bside else self.y()

    def branch(self, n, check=False):
        from experimental.lifted_cover import init

        if type(n) is not int or n < 0:
            raise ValueError("支号应非负")
        return init(self, self.d, self.first).move(n, boot=True, check=check)[0]

    @classmethod
    def read(cls, bside, t):
        t = tuple(t)
        if bside:
            if len(t) != 2 or t[0] or len(t[1]) != 1:
                raise ValueError("需要单根单槽")
            d, pack = gr.encode(t, check=False)[1][0][1]
            if len(pack) < 2 or len(pack[0]) not in (2, 3):
                raise ValueError("需要首裸及后续记录")
            a = pack[0][2][1][0] if len(pack[0]) == 3 else 0
            children = [[] for _ in pack]
            for i, c in enumerate(pack[1:], 1):
                if len(c) < 2:
                    raise ValueError("需要局部整价")
                p = c[0][0] - 2
                if not 0 <= p < i:
                    raise ValueError("树内付款越界")
                k = 2 if a and len(c) > 2 else 1
                v = tuple(j + int(bool(H)) for _, (j, H) in c[k:])
                children[p].append((v, i))

            def rec(p):
                return tuple((v, rec(j)) for v, j in children[p])

            obj = cls(d, rec(0), a)
        else:
            if len(t) < 10 or type(t[1]) is not int or t[1] < 3:
                raise ValueError("需要至少十位")
            cols = w.encode((1,) + t[4:], check=False)
            a = w.degree(cols[5][1])
            z = dt.read(debase(cols, 5))
            if not z:
                raise ValueError("不属于直接树")
            obj = cls(t[1] - 3, z.rows, a)
        if obj.at(bside) != t:
            raise ValueError("非标准的入口或付款")
        return obj
