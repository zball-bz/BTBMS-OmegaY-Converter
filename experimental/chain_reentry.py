"""每个普通层的公共根回填头。假设和推导见 chain_reentry.md。"""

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
    t = b + (((len(p.b) + 3, ()),) * 2,)
    if not bt_standard(t):
        raise Outside("回填头重入上界不是标准项")
    return t, ny.normalize(ty.strong(p.y) + MARK + (6, 11, 16, 18, 9))


class Reentry(c.Charged):
    expose = 1
    ceiling = staticmethod(top)


def test():
    r = Reentry()
    for seq in ((1, 0), (1, 1), (2,), (2, 1, 0), (3, 2, 0, 0)):
        p = Point.at(seq)
        b, y = top(seq)
        print(plain_y.show_y(y), "↔", show_bt(b))
        assert r.from_BT(b) == y and r.to_BT(y) == b
        base = ty.strong(p.y) + MARK + (6, 11, 16, 18)
        for j in range(5):
            t = bt_step(b, j)
            w = wy.step(base + (9,), j, check=False)
            assert w == ty.strong(p.y) + MARK + tuple(
                x + 2 * k for k in range(j + 1) for x in (6, 11, 16, 18)
            )
            v = r.from_BT(t)
            assert v == ny.normalize(w) and r.to_BT(v) == t
            for n in range(3):
                z = bt_step(t, n)
                u = r.from_BT(z)
                assert r.to_BT(u) == z


if __name__ == "__main__":
    test()
