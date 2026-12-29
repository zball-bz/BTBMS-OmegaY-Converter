"""按单向分支不等式 H 尝试全域互译。全域的 H 仍属猜想。

任何被调用的分支都来自原生定义。只在局部定理范围以内使用已处理的互译。
模型中无额外步数上限的递归会停止，实际成本可能超过任何可运行的规模。
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from low import bridge as low
from low.native_bt import _word, bt_step

from . import embedding as emb
from . import weak_y as wy


class Inconsistent(ValueError):
    """候选规则或所给局部对应之间有可见矛盾。"""


class BudgetExceeded(RuntimeError):
    """尚未得到结果。"""


def size(b):
    return sum(1 for _ in _word(b))


def cover(t, b):
    """BT 的最小覆盖支。t 为标准式或 M，b 为其严格标准前驱。"""
    if not b < t:
        raise ValueError("需要 b < t")
    limit = size(b) + 1
    hi, lo = 0, -1
    z = bt_step(t, 0)
    while z < b:
        if hi == limit:
            raise Inconsistent("BT 词长界内没有覆盖支")
        lo = hi
        hi = min(limit, max(1, hi * 2))
        z = bt_step(t, hi)
    while lo + 1 < hi:
        mid = (lo + hi) // 2
        candidate = bt_step(t, mid)
        if candidate < b:
            lo = mid
        else:
            hi, z = mid, candidate
    return hi, z


def path(b):
    """依次给出贪心路径中的严格祖先及该处的支号。"""
    t = emb.LIMIT
    while t > b:
        i, s = cover(t, b)
        yield t, i
        t = s
    if t != b:
        raise Inconsistent("BT 目标不在 M 以下")


def candidates(u):
    """所有满足 t[1]<u<t 的标准极限祖先，按从大到小排列。"""
    return [(t, n) for t, n in path(u) if n > 1 and t != emb.LIMIT]


def lca(u, v):
    """最末的共同贪心祖先。若 u 是 v 的贪心后代，可返回 v。"""
    if v < u:
        u, v = v, u
    for t, i in path(v):
        if i and bt_step(t, i - 1) >= u:
            return t
    return v


@dataclass(frozen=True)
class Trace:
    y: tuple
    first: tuple
    index: int
    second: tuple
    b: tuple
    lower_branch: int
    upper_branch: int


def reconstruct(y, read: Callable[[tuple], tuple], *, check=True):
    """只验证单个极限点。read 负责更小词，可传入独立转换器。"""
    y = tuple(y)
    if not y or y[-1] < 2 or (check and not wy.standard(y)):
        raise ValueError("需要非空的标准极限词")
    u = read(wy.step(y, 3, check=False))
    pool = candidates(u)
    if not pool:
        raise Inconsistent("首个样本没有可用的极限祖先")
    j = 2 + max(i for t, i in pool)
    v = read(wy.step(y, j, check=False))
    if u >= v:
        raise Inconsistent("两个子式的像没有严格增加")
    allow = [(t, k) for t, k in pool if v < t and bt_step(t, k) < v]
    if len(allow) != 1:
        raise Inconsistent("两个样本没有分离出唯一的父项")
    b, k = allow[0]
    return Trace(y, u, j, v, b, k, cover(b, v)[0])


def layer_upper(b):
    """已发表序型界给出同秩 ω-Y 严格上界。见 fan.md。"""
    if b >= emb.LIMIT:
        raise ValueError("BT 项必须严格小于 M")
    n = 0
    while bt_step(emb.LIMIT, n) < b:
        n += 1
    return (1, n + 6)


class Trial:
    """给出可证伪的全域候选。超出低段时不保证等秩。"""

    def __init__(self, *, local=True, budget=None):
        if budget is not None and (type(budget) is not int or budget < 1):
            raise ValueError("预算须为正整数或 None")
        self.local = local
        self.memo = {(): ()}
        self.calls = 0
        self.budget = budget

    def _count(self):
        if self.budget is not None and self.calls >= self.budget:
            raise BudgetExceeded("已到递归节点预算，本次没有结论")
        self.calls += 1

    def forward(self, y, *, check=True):
        """迭代式后序求值。budget=None 表示不限制调用节点数。"""
        y = tuple(y)
        if check and not wy.standard(y):
            raise ValueError("需要标准 ω-Y 词")
        pending = [y]
        while pending:
            t = pending[-1]
            if t in self.memo:
                pending.pop()
                continue
            self._count()
            if self.local and t <= low.Y_MAX:
                self.memo[t] = low.to_BT(t, check=False)
            elif t[-1] == 1:
                if t[:-1] not in self.memo:
                    pending.append(t[:-1])
                    continue
                self.memo[t] = self.memo[t[:-1]] + ((),)
            else:
                try:
                    r = reconstruct(t, self.memo.__getitem__, check=False)
                except KeyError as missing:
                    pending.append(missing.args[0])
                    continue
                if self.local and r.b <= low.BT_MAX:
                    raise Inconsistent("高段候选进入已处理的低段")
                self.memo[t] = r.b
            pending.pop()
        return self.memo[y]

    def backward(self, b, *, check=True):
        """用固定参数在 ω-Y 中下降。若 H 成立，则必遇到所求词。"""
        if b >= emb.LIMIT or (check and not emb.bt_standard(b)):
            raise ValueError("需要严格小于 M 的标准 BT 项")
        if self.local and b <= low.BT_MAX:
            return low.from_BT(b, check=False)
        if not b:
            return ()
        if not b[-1]:
            i = len(b) - 1
            while i and not b[i - 1]:
                i -= 1
            return self.backward(b[:i], check=False) + (1,) * (len(b) - i)
        # 先利用种子界缩小上界。0 维适用于 b 为最小极限项的情况。
        p = layer_upper(b)
        t = (1, 2)
        while t < p:
            image = self.forward(t, check=False)
            if image == b:
                return t
            if image > b:
                break
            t = (1, t[1] + 1)
        n = size(b) + 3
        while t:
            self._count()
            t = wy.step(t, n, check=False)
            image = self.forward(t, check=False)
            if image == b:
                return t
            if image < b:
                raise Inconsistent("固定参数下降越过目标")
        raise Inconsistent("下降到零仍未遇到目标")
