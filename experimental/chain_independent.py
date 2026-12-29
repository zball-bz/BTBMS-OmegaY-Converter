"""任意闭高度与紧随其后的公共根自回填。见 chain_independent.md。"""

from functools import lru_cache

from full import normal_y as ny
from full import theta_y as ty
from full import weak_y as wy
from full.embedding import bt_standard
from low import plain_y
from low.native_bt import bt_step, show_bt

from . import chain_charged as c
from .chain_lift import Outside, Point
from .chain_splice import MARK


@lru_cache(maxsize=512)
def top(levels):
    b, _ = c.top(levels)
    p = Point.at(levels)
    x = len(b) - 1
    t = b + (((x, ()),),)
    if not bt_standard(t):
        raise Outside("同根重入上端不标准")
    return t, ny.normalize(ty.strong(p.y) + MARK + (6, 11, 16, 18, 12))


class Independent(c.Charged):
    expose = -5
    ceiling = staticmethod(top)


def test():
    conv = Independent()
    for seq in ((1, 0), (1, 1), (2,), (2, 1, 0), (3, 2, 0, 0)):
        p = Point.at(seq)
        b, y = top(seq)
        print(plain_y.show_y(y), "↔", show_bt(b))
        assert conv.to_BT(y) == b and conv.from_BT(b) == y
        w = ty.strong(p.y) + MARK + (6, 11, 16, 18, 12)
        for j in range(4):
            t = bt_step(b, j)
            v = wy.step(w, j, check=False)
            assert v == w[:-4] + (11, 16, 18) * (j + 1)
            z = conv.from_BT(t)
            assert z == ny.normalize(v) and conv.to_BT(z) == t
            prev = ()
            for i in range(3):
                r = bt_step(t, i)
                h = conv.from_BT(r)
                assert prev < h < ny.normalize(wy.step(v, i, check=False))
                assert conv.to_BT(h) == r
                prev = ny.normalize(wy.step(v, i, check=False))


if __name__ == "__main__":
    test()
