"""在每个公共根回填私列上挂一个独立森林。见 chain_payload.md。"""

from functools import lru_cache

from full import normal_y as ny
from full import theta_y as ty
from full import weak_y as wy
from full.embedding import bt_standard
from low import plain_y
from low.native_bt import bt_step, show_bt

from . import chain_charged as c
from .chain_lift import Outside, Point, _plant
from .chain_splice import MARK


@lru_cache(maxsize=512)
def top(levels):
    b, _ = c.top(levels)
    p = Point.at(levels)
    t = b + (((len(b) - 1, ()), (0, ())),)
    if not bt_standard(t):
        raise Outside("私列弱块上端不标准")
    return t, ny.normalize(ty.strong(p.y) + MARK + (6, 11, 16, 18, 13))


class Payload(c.Charged):
    expose = -6
    ceiling = staticmethod(top)


def test():
    conv = Payload()
    for seq in ((1, 0), (1, 1), (2,), (2, 1, 0), (3, 2, 0, 0)):
        p = Point.at(seq)
        b, y = top(seq)
        print(plain_y.show_y(y), "↔", show_bt(b))
        assert conv.to_BT(y) == b and conv.from_BT(b) == y
        w = ty.strong(p.y) + MARK + (6, 11, 16, 18, 13)
        for j in range(4):
            t = bt_step(b, j)
            v = wy.step(w, j, check=False)
            if j:
                assert t == b[:-1] + _plant(len(b) - 2, len(b) - 1, bt_step(b, j - 1))
                assert v == w[:-1] + tuple(
                    x + 10 for x in wy.step(w, j - 1, check=False)[1:]
                )
            z = conv.from_BT(t)
            assert z == ny.normalize(v)
            assert conv.to_BT(z) == t


if __name__ == "__main__":
    test()
