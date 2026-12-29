"""第二层同额末裸的循环。下一直接叶取低一。"""

from dataclasses import dataclass

from experimental import lifted_back as lb
from experimental import lifted_cover as lc
from experimental import lifted_shelf as ls
from experimental import lifted_tree as lt
from full import grades as bt
from full import weak_y as wy
from low.native_bt import bt_step, reachable


def cycle(d, a, v, y, x, n):
    """以 x 为上一位置。每列向紧前点付 V，再回 y 付裸。"""
    return tuple(
        tuple((j, h) for h in lb.stem(d, a, v, j + 1)) + ((y, bt.BARE),)
        for j in range(x, x + n)
    )


@dataclass(frozen=True, order=True)
class Loop:
    d: int
    first: int = 0
    before: tuple = ()

    def __post_init__(self):
        ls.Shelf(self.d, self.first, self.before)

    @property
    def tree(self):
        return lt.LiftedTree(self.d, self.before + (ls.leaf,), self.first)

    def raw(self):
        c = wy.encode(self.tree.raw(), check=False)
        return wy.decode(c + (c[-1] + (wy.extend((), 5, 0),),), check=True)

    def y(self):
        return self.tree.y() + (self.raw()[-1],)

    def bt(self):
        h = self.tree.compact()[1][0][1][1]
        x = len(h) + 1
        h += (
            tuple((x, u) for u in lb.stem(self.d, self.first, 0, x + 1) + (bt.BARE,)),
        )
        return bt.decode(((), ((0, (self.d, h)),)))

    def actual(self, n):
        if type(n) is not int or n < 0:
            raise ValueError("需要非负整数")
        h = self.tree.compact()[1][0][1][1]
        return bt.decode(
            ((), ((0, (self.d, h + cycle(self.d, self.first, 0, 2, len(h) + 1, n))),))
        )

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
            if len(t) < 11 or not wy.standard(t):
                raise ValueError("需要本类的标准词")
            prev = t[:-1]
        r = lt.LiftedTree.read(bside, prev)
        obj = cls(r.d, r.first, r.rows[:-1])
        if obj.at(bside) != t:
            raise ValueError("未命中本族")
        return obj

    def branch(self, n, check=True):
        J = bt.encode(self.actual(n), check=False)[1][0][1]
        D = bt.encode(self.actual(n + 1), check=False)[1][0][1]
        B = (
            (),
            ((0, D),),
            ((1, lc.remap(D, 1, 2)),),
            ((2, lc.remap(D, 1, 3)), (2, lc.remap(J, 1, 3))),
        )
        init = Loop(self.d, self.first).raw()
        y = wy.step(init, n, check=False)
        b = 5 + lt.dt.width(self.before)
        f = (0, 1, 2, 3, 4, 4) + tuple(range(b, b + n + 1))
        U = (
            (None,) * 5
            + (lc.Part((0,), self.before),)
            + (lc.Part((0, 0), ()),) * (n + 1)
        )
        o = lc.Frame(y, self.d, B, f, U, self.first, D)
        if check:
            assert self.actual(n) == bt_step(self.bt(), n)
            assert o.real() == wy.step(self.raw(), n, check=False)
            assert reachable(self.actual(n + 2), bt.decode(B))
        return o.check(check)


def translate(t, bside=False):
    return Loop.read(bside, tuple(t)).at(not bside)
