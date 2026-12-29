"""公共根回填以后可有多列单宿主高度。见 chain_repeat_h.md。"""

from functools import lru_cache

from full import normal_y as ny
from full import theta_y as ty
from full import weak_y as wy
from full.embedding import bt_standard
from low import plain_y
from low.native_bt import bt_step, show_bt

from . import chain_charged as c
from . import chain_many as m
from .chain_lift import Outside, Point
from .chain_splice import MARK


@lru_cache(maxsize=512)
def top(levels):
    b, _ = m.top(levels)
    p = Point.at(levels)
    x = len(b) - 1
    t = b + (((x, ()),),)
    if not bt_standard(t):
        raise Outside("单宿主重复上端不标准")
    return t, ny.normalize(ty.strong(p.y) + MARK + (6, 11, 16, 18, 11, 12))


class Repeated(c.Charged):
    expose = -2
    ceiling = staticmethod(top)


def test():
    c = Repeated()
    for seq in ((1, 0), (1, 1), (2,), (2, 1, 0), (3, 2, 0, 0)):
        p = Point.at(seq)
        b, y = top(seq)
        print(plain_y.show_y(y), "↔", show_bt(b))
        assert c.to_BT(y) == b and c.from_BT(b) == y
        w = ty.strong(p.y) + MARK + (6, 11, 16, 18, 11, 12)
        for j in range(5):
            t = bt_step(b, j)
            v = wy.step(w, j, check=False)
            assert v == w[:-2] + (11,) * (j + 1)
            assert c.from_BT(t) == ny.normalize(v) and c.to_BT(ny.normalize(v)) == t
            for n in range(1, 4):
                z = bt_step(bt_step(t, n + 2), 1)
                assert c.from_BT(z) == ny.normalize(wy.step(v, n, check=False))
                assert c.to_BT(c.from_BT(z)) == z


if __name__ == "__main__":
    test()
