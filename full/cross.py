"""双向比较归约。全段的两个前缀估计尚无证明。

调用方可以更换 j、h，或为已经证明的较低区间提供精确比较。
一个判定真时才搜索后续覆盖支。停机及正确性定理见 fan.md。
"""

from __future__ import annotations

from functools import lru_cache

from low import bridge as low
from low.native_bt import _prefix, bt_step

from . import embedding as emb
from . import weak_y as wy
from .fan import BudgetExceeded, Inconsistent, layer_upper, size


def bt_parent(b):
    return _prefix(b, max(size(b) - 1, 0))


def default_j(y):
    return max(3, len(y) + 2)


def default_h(b):
    return size(b) + 2


def solved(y, b):
    """可以直接比较时返回 sign(ρ_Y(y)−ρ_B(b))，其余返回 None。"""
    if y <= low.Y_MAX:
        if b > low.BT_MAX:
            return -1
        exact = low.to_BT(y, check=False)
        return (exact > b) - (exact < b)
    if b <= low.BT_MAX:
        return 1
    return None


def step(side, value, i):
    return wy.step(value, i, check=False) if side == 0 else bt_step(value, i)


def successor(side, value):
    return value[-1] == (1 if side == 0 else ())


def _first(accept):
    lo, hi = -1, 0
    while not accept(hi):
        lo, hi = hi, max(1, 2 * hi)
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if accept(mid):
            hi = mid
        else:
            lo = mid
    return hi


class Compare:
    """cross.less(0,y,b) 判 ρ_Y(y)<ρ_BT(b)，方向 1 对调两边。"""

    def __init__(self, j=default_j, h=default_h, known=solved, *, budget=None):
        self.indices = (j, h)
        self.known = known
        self.budget = budget
        self.calls = 0
        self.less = lru_cache(maxsize=65536)(self._less)

    def _less(self, side, s, t):
        if self.budget is not None and self.calls >= self.budget:
            raise BudgetExceeded("已到比较预算，本次没有结论")
        self.calls += 1
        if not t:
            return False
        if not s:
            return True
        if self.known is not None:
            r = self.known(t, s) if side else self.known(s, t)
            if r is not None:
                return r > 0 if side else r < 0
        if successor(1 - side, t):
            return not self.less(1 - side, t[:-1], s)
        if successor(side, s):
            return self.less(side, s[:-1], t)
        u = step(side, s, self.indices[side](s))
        if not self.less(side, u, t):
            return False
        k = _first(lambda n: not self.less(1 - side, step(1 - side, t, n), u))
        return not self.less(1 - side, step(1 - side, t, k + 1), s)

    def compare(self, y, b, *, check=True):
        y = tuple(y)
        if check and (not wy.standard(y) or not emb.bt_standard(b)):
            raise ValueError("需要两边的标准项，且 BT 项须低于 M")
        return int(self.less(1, b, y)) - int(self.less(0, y, b))

    def _find(self, side, s, top):
        while self.less(side, s, top):
            k = _first(lambda n: not self.less(1 - side, step(1 - side, top, n), s))
            top = step(1 - side, top, k)
        if self.less(1 - side, top, s):
            raise Inconsistent("已知上界或比较规则失效")
        return top

    def forward(self, y):
        y = tuple(y)
        return self._find(0, y, emb.embed(y))

    def backward(self, b):
        if not emb.bt_standard(b):
            raise ValueError("需要低于 M 的标准 BT 项")
        if not b:
            return ()
        return self._find(1, b, layer_upper(b))
