"""在第二层回到本根前允许任意较大的直接前段。"""

from dataclasses import dataclass

from experimental import lifted_back as lb
from experimental import lifted_cover as lc
from experimental import lifted_tree as lt
from full import grades as bt
from full import weak_y as w
from low.native_bt import bt_step, reachable

leaf = ((0,), ())


def suffix(H, d, a, v, y, n):
    """y 是第一组主点。各次恢复把 H 当作同一张原表重排。"""
    out = ()
    for i in range(n + 1):
        if i:
            j = y + len(out) + 1
            out += (((j - 1, bt.BARE),) + tuple((v, h) for h in lb.stem(d, a, v, j)),)
        out += lt.priced(H + (leaf,), d, a, v, y + len(out))
    return out


@dataclass(frozen=True, order=True)
class Shelf:
    d: int
    first: int
    before: tuple

    def __post_init__(self):
        if self.before and self.before[-1] == leaf:
            raise ValueError("前段末枚必须高于孤立零叶")
        self.tree

    @property
    def tree(self):
        return lt.LiftedTree(self.d, self.before + (leaf,), self.first)

    def raw(self):
        y = self.tree.raw()
        return y + (y[-1] + self.first + 3,)

    def y(self):
        y = self.tree.y()
        return y + (y[-1] + self.first + 3,)

    def bt(self):
        h = self.tree.compact()[1][0][1][1]
        return bt.decode(
            ((), ((0, (self.d, h + (((len(h) + 1, bt.BARE), (2, bt.BARE)),))),))
        )

    def actual(self, n):
        if type(n) is not int or n < 0:
            raise ValueError("需要非负整数")
        h = self.tree.compact()[1][0][1][1][:1] + suffix(
            self.before, self.d, self.first, 0, 2, n
        )
        return bt.decode(((), ((0, (self.d, h)),)))

    def at(self, bside):
        return self.bt() if bside else self.y()

    @classmethod
    def read(cls, bside, t):
        t = tuple(t)
        if bside:
            if len(t) != 2 or t[0] or len(t[1]) != 1:
                raise ValueError("外层形状不合")
            d, h = bt.encode(t)[1][0][1]
            if len(h) < 3:
                raise ValueError("内层形状不合")
            prev = bt.decode(((), ((0, (d, h[:-1])),)))
        else:
            if len(t) < 11 or not w.standard(t):
                raise ValueError("需要本类的标准词")
            prev = t[:-1]
        x = lt.LiftedTree.read(bside, prev)
        o = cls(x.d, x.first, x.rows[:-1])
        if o.at(bside) != t:
            raise ValueError("未命中本族")
        return o

    def branch(self, n, check=True):
        D = bt.encode(self.actual(n + 2), check=False)[1][0][1]
        J = bt.encode(self.actual(n + 1), check=False)[1][0][1]
        full = (
            (),
            ((0, D),),
            ((1, lc.remap(D, 1, 2)),),
            ((2, lc.remap(D, 1, 3)), (2, lc.remap(J, 1, 3))),
        )
        z = lb.LiftedBack(self.d, self.first)
        y = w.step(z.raw(), n, check=False)
        U = (None,) * 5 + tuple(
            lc.Part((0,) * (i % 2 + 1), self.before if i % 2 == 0 else ())
            for i in range(len(y) - 5)
        )
        f = [0, 1, 2, 3, 4]
        gap = 2 + lt.dt.width(self.before)
        for i in range(n + 1):
            f.extend((4 + (i + 1) * gap, 4 + (i + 2) * gap - 1))
        t = lc.Frame(y, self.d, full, tuple(f), U, self.first, D)
        if check:
            assert t.real() == w.step(self.raw(), n, check=False)
            assert self.actual(n) == bt_step(self.bt(), n)
            assert reachable(self.actual(n + 3), bt.decode(full))
        return t.check(check)


def translate(t, bside=False):
    return Shelf.read(bside, t).at(not bside)
