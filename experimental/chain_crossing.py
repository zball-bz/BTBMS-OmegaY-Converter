"""回填头的实际高度也可取 ω。候选组合证明见 chain_crossing.md。"""

from functools import lru_cache

from full import normal_y as ny
from full import theta_y as ty
from full import weak_y as wy
from full.embedding import bt_standard
from low import plain_y
from low.native_bt import bt_step, show_bt

from . import chain_charged as c
from . import chain_firstomega as e
from . import chain_many as m
from .chain_lift import Outside, Point
from .chain_splice import MARK


@lru_cache(maxsize=512)
def top(levels):
    b, _ = m.top(levels)
    p = Point.at(levels)
    t = b[:-1] + (b[-1] + ((len(p.b) + 3, ()),),)
    if not bt_standard(t):
        raise Outside("ω 行回填头首款上端不标准")
    return t, ny.normalize(
        ty.strong(p.y) + MARK + (6, 11, 16, 18, 11, 15, 24, 33, 35, 23)
    )


class Crossing(c.Charged):
    expose = -4
    ceiling = staticmethod(top)


def test():
    conv = Crossing()
    for seq in ((1, 0), (1, 1), (2,), (2, 1, 0), (3, 2, 0, 0)):
        p = Point.at(seq)
        b, y = top(seq)
        print(plain_y.show_y(y), "↔", show_bt(b))
        assert conv.to_BT(y) == b and conv.from_BT(b) == y
        w = ty.strong(p.y) + MARK + (6, 11, 16, 18, 11, 15, 24, 33, 35, 23)
        assert bt_step(b, 1) == e.top(seq)[0]
        for j in range(1, 6):
            t = bt_step(b, j)
            v = wy.step(w, j - 1, check=False)
            z = conv.from_BT(t)
            assert z == ny.normalize(v), (z, ny.normalize(v))
            assert conv.to_BT(z) == t


if __name__ == "__main__":
    test()
