"""任意次数的对角点及末尾复制族。两向秩界的纸面稿见 copies.md 和 copies_zero.md。"""

from __future__ import annotations

from dataclasses import dataclass

from full import weak_y as wy
from low.native_bt import bt_step

from . import cnf_upper as cnf
from .strong_anchors import I, K


@dataclass(frozen=True, order=True)
class Point:
    """共同参数。levels 是弱降指数串，copies 是末列额外复制数。"""

    levels: tuple[int, ...]
    copies: int = 0

    def __post_init__(self):
        if not isinstance(self.levels, tuple):
            raise TypeError("指数串用元组")
        cnf._valid(self.levels)
        if type(self.copies) is not int or self.copies < 0:
            raise ValueError("额外复制数须为非负整数")

    def y(self):
        from full.chain_mass import direct
        return direct(self.levels, self.copies)

    def bt(self):
        v, n = self.levels, self.copies
        if not n:
            return cnf.left(v)
        if not v:
            return ((),) * (n + 1)
        if not v[-1]:
            return cnf.bt_diagonal(v, n + 2)
        d = v[-1] - 1
        prefix = cnf.bt_diagonal(v, n)
        double = K(n, n)
        head = tuple((n - 1, double * j) for j in v[:-1])
        tail = ((n - 1, double * d + K(n, n - 1)), (n - 1, double * d + I(n)))
        return prefix + (head + tail,)

    def branch(self, n):
        """不经 ω-Y 展开算对角点的第 n 支参数。"""
        if self.copies or not self.levels:
            raise ValueError("支公式只用于非空指数串的对角点")
        if type(n) is not int or n < 0:
            raise ValueError("支号须为非负整数")
        v, k = self.levels[:-1], self.levels[-1]
        if not k:
            return Point(v, n)
        return Point(v + (k - 1,) * n)

    def cover(self, n):
        """BT 母项的哪一支初次覆盖 Y 第 n 支的参数像，及是否相等。"""
        self.branch(n)
        k = self.levels[-1]
        if not k:
            if len(self.levels) == 1:
                return n, True
            return (max(n, 1), False) if self.levels[-2] else (n + 1, True)
        if n:
            return n - int(len(self.levels) == 1), k == 1
        return 0, False

    @classmethod
    def from_y(cls, y):
        y = tuple(y)
        if not y:
            raise ValueError("空词另算")
        t = cnf.height(y)
        p = cls(t, len(y) - 1 - len(t))
        if p.y() != y:
            raise ValueError("不属于对角及末尾复制族")
        return p

    @classmethod
    def from_bt(cls, b):
        b = tuple(b)
        if not b:
            raise ValueError("空表另算")
        t = cnf.bt_height(b, check=False)
        if not t:
            p = cls((), len(b) - 1)
        elif b == cnf.left(t):
            p = cls(t)
        else:
            p = cls(t, len(b) - (1 if t[-1] else 2))
        if p.bt() != b:
            raise ValueError("不属于对角及末尾复制族")
        return p


def predict(y):
    return Point.from_y(y).bt() if y else ()


def invert(b):
    return Point.from_bt(b).y() if b else ()


def verify(v, n):
    """独立用两套原生步核对公式，返回 (Y 第 n 支, 参数像, 覆盖号, 是否相等)。"""
    p = Point(tuple(v))
    q = p.branch(n)
    t = p.bt()
    y = wy.step(p.y(), n)
    b = q.bt()
    k, exact = p.cover(n)
    upper = bt_step(t, k)
    if (
        q.y() != y
        or b > upper
        or (b == upper) != exact
        or (k and bt_step(t, k - 1) >= b)
    ):
        raise AssertionError((v, n, y, b, k, exact))
    return y, b, k, exact
