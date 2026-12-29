"""回填头上可到 ω 行。相对算法和依赖见 chain_firstomega.md。"""

from functools import lru_cache

from full import normal_y as ny
from full import theta_y as ty
from full import weak_y as wy
from full.embedding import bt_standard
from low import bridge, plain_y
from low.native_bt import bt_step, show_bt

from . import chain_charged as c
from . import chain_many as m
from . import cnf_upper as cnf
from .chain_lift import Outside, Point
from .chain_splice import MARK


@lru_cache(maxsize=512)
def top(levels):
    b, _ = m.top(levels)
    p = Point.at(levels)
    x = len(b) - 1
    t = b + (((x, (((x + 1, ()), (0, ())),)),),)
    if not bt_standard(t):
        raise Outside("回填头 ω 行上端不标准")
    return t, ny.normalize(ty.strong(p.y) + MARK + (6, 11, 16, 18, 11, 15, 24, 33, 35))


class FirstOmega(c.Charged):
    expose = -3
    ceiling = staticmethod(top)

    def _to(self, y):
        if y >= (1, 3, 9):
            levels = cnf.height(y)
            z, v = top(levels)
            if m.top(levels)[1] < y < v:
                # 先检查三个实际上端，避免首支中无关的大指数。
                for k in (0, 1, len(y) + 1):
                    t = c.charge(z[:-1], ((),) * k)
                    w = self._from(t)
                    if w == y:
                        return t
                    if w > y:
                        return bridge._locate(t, y, bt_step, self._from)
        return super()._to(y)


def test():
    conv = FirstOmega()
    for seq in ((1, 0), (1, 1), (2,), (2, 1, 0), (3, 2, 0, 0)):
        p = Point.at(seq)
        b, y = top(seq)
        print(plain_y.show_y(y), "↔", show_bt(b))
        assert conv.to_BT(y) == b and conv.from_BT(b) == y
        w = ty.strong(p.y) + MARK + (6, 11, 16, 18, 11, 15, 24, 33, 35)
        low = ()
        for j in range(4):
            t = bt_step(b, j)
            v = wy.step(w, j, check=False)
            if j:
                prev = bt_step(b, j - 1)
                assert t == c.charge(b[:-1], prev)
                assert v == w[:-2] + tuple(
                    x + 32 for x in wy.step(w, j - 1, check=False)
                )
            z = conv.from_BT(t)
            assert low < z < ny.normalize(v)
            assert conv.to_BT(z) == t
            low = ny.normalize(v)
        for k in range(1, 4):
            u = c.charge(b[:-1], ((),) * k)
            v = conv.from_BT(u)
            assert conv.to_BT(v) == u
        assert conv.from_BT(c.charge(b[:-1], ((), ()))) == ny.normalize(w[:-1])


if __name__ == "__main__":
    test()
