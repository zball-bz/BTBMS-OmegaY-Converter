"""允许带公共根回填头的点用任意有限裸行互相付款。见 chain_many.md。"""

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
    u = len(p.b) + 3
    t = b + (((u, (((len(b), ()),),)),),)
    if not bt_standard(t):
        raise Outside("回填头有限行上界不标准")
    return t, ny.normalize(ty.strong(p.y) + MARK + (6, 11, 16, 18, 11))


class Many(c.Charged):
    expose = -1
    ceiling = staticmethod(top)


def test():
    r = Many()
    for seq in ((1, 0), (1, 1), (2,), (2, 1, 0), (3, 2, 0, 0)):
        p = Point.at(seq)
        b, y = top(seq)
        print(plain_y.show_y(y), "↔", show_bt(b))
        assert r.from_BT(b) == y and r.to_BT(y) == b
        base = ty.strong(p.y) + MARK + (6, 11, 16, 18)
        for j in range(1, 6):
            u = bt_step(b, j + 2)
            low = bt_step(b, j + 1)
            t = bt_step(u, 1)
            w = wy.step(base + (11,), j, check=False)
            v = r.from_BT(t)
            assert v == ny.normalize(w) and r.to_BT(v) == t
            assert r.from_BT(low) < v < r.from_BT(u)
            assert r.to_BT(r.from_BT(u)) == u


if __name__ == "__main__":
    test()
