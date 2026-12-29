"""直接树任意右路的两笔同额，最后一列重用紧前列的纯价格。"""

from dataclasses import dataclass

from experimental import direct_cover as dc
from experimental import direct_words as dt
from full import weak_y as w
from full.embedding import bt_standard
from low.native_bt import bt_step


def steps(rows):
    while rows:
        yield rows
        rows = rows[-1][1]


@dataclass(frozen=True, order=True)
class OuterLoop:
    rows: tuple

    def __post_init__(self):
        if not dt.valid(self.rows):
            raise ValueError("需要直接树")
        T = tuple(steps(self.rows))
        if len(T) < 2:
            raise ValueError("末叶上方需要一枚实际记录")
        v = T[-2][-1][0]
        if not v[0] and len(v) < 3:
            raise ValueError("短纯裸母点不在本接口")
        if T[-1][-1][0] != v + (0,):
            raise ValueError("末叶费用词应是母点加一个零")
        if not w.standard(self.y()) or not bt_standard(self.bt()):
            raise ValueError("两侧必须标准")
        if self.rows[-1][0] == (0,):
            OuterLoop(self.rows[-1][1])

    @property
    def tree(self):
        return dt.Direct(self.rows)

    @property
    def V(self):
        return tuple(steps(self.rows))[-2][-1][0]

    def y(self):
        y = self.tree.y()
        t = w.encode(y, check=False)
        p = w.bad_root(t[-1])
        return w.decode(t + (t[-1] + (w.extend((), p, 0),),), check=True)

    def bt(self):
        b = self.tree.bt()
        x = len(b) - 1
        return b + (tuple((x, dt.dm._L(x + 1, k)) for k in self.V + (0,)),)

    def at(self, bside):
        return self.bt() if bside else self.y()

    @classmethod
    def read(cls, bside, t):
        t = tuple(t)
        base = dt.read(t[:-1], bside)
        if not base:
            raise ValueError("去末以后非直接树")
        obj = cls(base.rows)
        if obj.at(bside) != t:
            raise ValueError("未命中本族")
        return obj

    def branch(self, n, check=True):
        B = bt_step(self.bt(), n)
        y = w.step(self.y(), n)
        u = dc.State.start(self.tree).reveal()
        t = u.units[-1]
        if check:
            assert t.v == self.V + (0,) and t.rows[-1] == (t.v, ())
            assert t.b == B[-1][-1][0]
        a = dc.Unit(t.y, t.b, t.v, t.rows[:-1])
        tail = tuple(
            dc.Unit(len(self.y()) - 2 + j, len(self.bt()) - 2 + j, t.v + (0,), ())
            for j in range(n + 1)
        )
        z = dc.State(y, B, u.units[:-1] + (a,) + tail)
        return z.check() if check else z


def translate(t, bside=False):
    return OuterLoop.read(bside, t).at(not bside)
