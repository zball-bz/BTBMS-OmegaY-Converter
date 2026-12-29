"""允许回填列的后代越过所属点已有行。闭合语法和反查的承诺域见 chain_support.md。"""

from functools import lru_cache

from full import weak_y as wy
from full.embedding import bt_standard
from low import bridge
from low.native_bt import bt_step

from . import chain_charged as c
from . import chain_open as o
from . import cnf_upper as cnf
from .chain_lift import Outside


@lru_cache(maxsize=512)
def bound(levels):
    b, _ = c.top(levels)
    r = len(b)
    t = b + (((r - 1, ()), (r - 2, (((r, ()), (0, ())),))),)
    if not bt_standard(t):
        raise Outside("支持界不标准")
    return t


class Supported(o.Open):
    allow_crossing = True

    @staticmethod
    def ceiling(levels):
        return bound(levels), None

    def _from(self, b):
        if b >= cnf.left((1, 0)) and b == bound(cnf.bt_height(b, check=False)):
            raise Outside("当前只处理支撑界的严格前驱")
        return super()._from(b)

    def _to(self, y):
        if y < (1, 3, 9):
            return super()._to(y)
        levels = cnf.height(y)
        if y <= o.top(levels)[1]:
            return o.Open(self.lower_y, self.lower_b).to_BT(y, check=False)
        raise Outside("超过已校准的端点，请用 reverse_below 提供可检查上界")

    def reverse_below(self, y, b, *, check=True):
        y = tuple(y)
        if check and (not wy.standard(y) or not bt_standard(b)):
            raise ValueError("需要标准项")
        w = self._from(b)
        if y > w:
            raise Outside("给定上界不足")
        if w == y:
            return b
        root = bound(cnf.height(y)) if y >= (1, 3, 9) else b
        return bridge._locate(root, y, bt_step, self._from)


def test():
    a = Supported()
    for seq in ((1, 0), (2,), (2, 1, 0)):
        t = bound(seq)
        y0 = ()
        for n in range(4):
            b = bt_step(t, n)
            y = a.from_BT(b)
            assert y > y0 and wy.standard(y)
            if n:
                assert a.reverse_below(y0, b) == bt_step(t, n - 1)
            y0 = y
        print(seq, y0)


if __name__ == "__main__":
    test()
