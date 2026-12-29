"""严格低于 (1,3,8) 的 ω-Y → BT 候选，另列上端点猜想。

现有程序用可见列、开放高度和横向投影。其等秩性仍须证明。
所有父号零基。列内按遇到的行序结算，不把 K_q 当成固定的可数幂。
"""

from __future__ import annotations

from functools import lru_cache

from full import embedding as emb
from full import weak_y as wy
from full.fan import BudgetExceeded, Inconsistent
from low.native_bt import parse_bt

from . import query_price as qp
from .canonical_scope import remap, scope

Y_TOP = (1, 3, 8)
B_TOP = parse_bt("(0)(1^(2,1),1^(2))")


def _ends(y, weak):
    ans = [len(y)] * len(y)
    stack = []
    for i, v in enumerate(y):
        while stack and (v < y[stack[-1]] or (weak and v == y[stack[-1]])):
            ans[stack.pop()] = i
        stack.append(i)
    return ans


class Projection:
    """暂用 0,…,N−1 表示原位置，N+j 表示相对宿主向右 j 列。"""

    def __init__(self, y, *, check=True):
        self.y = tuple(y)
        self.N = len(y)
        self.end = _ends(y, True)
        self.until = _ends(y, False)
        self.parents, self.names, self.mark = [], [], []
        self.main = set()
        self.cover = [{} for _ in y]
        for x, row in enumerate(wy.rows(self.y, check=check)):
            top = -1
            lower = []
            keys = []
            for h, p in row:
                if top != -1:
                    raise ValueError("此投影只处理唯一的顶层高事件")
                if wy.degree(h) == 0:
                    lower.append(p)
                    keys.append(wy.root(h))
                elif h == wy.extend((), p, 1):
                    top = p
                else:
                    raise ValueError("出现共享高父或超出本段的行型")
            self.parents.append(tuple(lower))
            self.names.append(tuple(keys))
            self.mark.append(top)
            if top >= 0 and lower[0] == top:
                self.main.add(x)
                for t in range(x, self.end[x]):
                    self.cover[t][top] = x

        # 同源的相邻满列先按实际长度计价，再自右向左删去无后续的重复点。
        self.width = [1] * self.N
        self.hidden = set()
        following = self.N
        for x in range(self.N - 1, 0, -1):
            if (
                self.mark[x] >= 0
                and self.mark[x] == self.mark[x - 1]
                and self.parents[x] == (x - 1,) * (len(self.parents[x - 1]) + 1)
            ):
                self.width[x - 1] = self.width[x] + 1
                if self.end[x] <= following:
                    self.hidden.add(x)
                    continue
            following = x
        self.busy = set()
        self.rates = {}

    def K(self, p):
        return (((self.N, ()), (p, ())),)

    def active(self, x, r):
        owner = self.cover[x].get(self.names[x][r])
        return owner is not None and (
            r + 1 < len(self.parents[x])
            or self.mark[x] >= 0
            or x + 1 < self.until[owner]
        )

    def folded_leaf(self, x):
        """只剩连续满列的消隐后点时，x 也没有可见的底后裔。"""
        return all(i in self.hidden for i in range(x + 1, self.end[x]))

    def price(self, x, r):
        q = self.names[x][r]
        if not self.active(x, r):
            return ()
        if (
            r + 1 == len(self.parents[x])
            and self.mark[x] < 0
            and x + 1 in self.main
            and self.mark[x + 1] == q
        ):
            h, full, after = self.rate(x + 1)
            # 饱和主列的高标另有一枚裸槽，前一列只借到 K，不能代收这笔。
            if not full and after == self.end[x + 1]:
                self.hidden.add(x + 1)
            return h
        owner = self.cover[x][q]
        return self.K(q) if owner in self.busy else self.rate(owner)[0]

    def column(self, x, skip=0):
        slots = []
        for r in range(skip, len(self.parents[x])):
            p = self.parents[x][r]
            h = self.price(x, r)
            while slots and slots[-1][0] == p and slots[-1][1] < h:
                slots.pop()
            slots.append((p, h))
        if self.mark[x] >= 0:
            p = self.mark[x]
            owner = self.cover[x][p]
            extra = (
                1 if owner in self.busy else self.width[x] if self.rate(owner)[1] else 0
            )
            slots.extend([(p, ())] * extra)
        return tuple(slots)

    def _attach(self, slots, host, positions):
        def replace(p):
            return host + (p - self.N) if p >= self.N else positions.get(p, p)

        return tuple((positions.get(p, p), remap(h, replace)) for p, h in slots)

    def rate(self, i):
        if i not in self.rates:
            if i in self.busy:
                raise Inconsistent("高度递归再次请求自身")
            self.busy.add(i)
            self.rates[i] = self._fold(i)
            self.busy.remove(i)
        return self.rates[i]

    def _fold(self, i):
        a = self.mark[i]
        j, stop = i + 1, self.end[i]
        if j < stop and (
            (self.mark[j] == a and self.parents[j][-1] != a)
            or self.parents[j][1:2] == (i,)
            or self.active(j, 0)
        ):
            return self.K(a), True, j
        body = []
        positive = False
        while (
            j < stop
            and self.mark[j] == a
            and self.parents[j][0] == i
            and self.parents[j][-1] == a
        ):
            k, t = j + 1, self.end[j]
            if self.parents[j][1:2] != (a,) or self.active(j, 0):
                return self.K(a), True, j
            if body and body[0] == self.K(a)[0]:
                return self.K(a), True, t if k == t else j
            positive |= k < t
            if k < t and len(self.parents[k]) > 1:
                q = self.parents[k][1]
                over = (
                    len(self.parents[k]) > 2
                    or self.mark[k] >= 0
                    or self.active(k, 1)
                    or k + 1 < t
                )
                if q > a or (q == a and over):
                    return self.K(a), True, j
                charge = ((q, ()),) if q == a else self.column(k, skip=1)
                head = ((self.N, ()),) + self._attach(
                    charge, self.N + 1 + len(body), {}
                )
                tail = self.emit(j, t, offset=len(body), omit=self.folded_leaf(k))
                body.append(head)
                body.extend(tail[1:])
            else:
                body.extend(self.emit(j, t, offset=len(body)))
            j = t
        if not positive:
            body.append(((self.N, ()),))
        h = scope(tuple(body), self.N)
        return h, False, j

    def emit(self, start, stop, *, offset=None, omit=False):
        private = offset is not None
        keep = []
        x = start
        while x < stop:
            keep.append(x)
            if x in self.main and not (private and x == start):
                x = self.rate(x)[2]
            else:
                x += 1
        if x != stop:
            raise Inconsistent("内部子树越过右界")
        positions = {}
        out = []
        for x in keep:
            if x in self.hidden or (omit and x == start + 1):
                continue
            host = (self.N + 1 + offset if private else 0) + len(out)
            positions[x] = host
            if private and x == start:
                out.append(((self.N, ()),))
            else:
                col = self.column(x)
                if not private and any(p not in positions for p, h in col):
                    raise Inconsistent("后列仍引用已消去的父号")
                out.append(self._attach(col, host, positions))
        return tuple(out)

    def raw(self):
        return self.emit(0, self.N)


@lru_cache(maxsize=4096)
def _compute(y, verify):
    if y == Y_TOP:
        return B_TOP
    p = Projection(y, check=False)
    return qp.normalize(p.raw(), verify)


def predict(y, *, check=True, verify=False):
    y = tuple(y)
    if y > Y_TOP:
        raise ValueError("候选投影的上端点为 1,3,8")
    if check and not wy.standard(y):
        raise ValueError("输入不是标准 ω-Y 词")
    b = _compute(y, verify)
    if check and not emb.bt_standard(b):
        raise Inconsistent("候选输出未通过真实 BT 可达性")
    return b


def invert(b, *, budget=None):
    """按原生 ω-Y 支反查，最后强制要求重新投影得到输入。"""
    if b > B_TOP or not emb.bt_standard(b):
        raise ValueError("需要候选区间内的标准 BTBMS 表")
    top = Y_TOP
    calls = 0
    while True:
        image = predict(top, check=False)
        if image == b:
            return top
        if image < b or not top:
            raise Inconsistent("反查越过输入")

        def branch(n):
            nonlocal calls
            if budget is not None and calls >= budget:
                raise BudgetExceeded("已到反查预算，本次没有结论")
            calls += 1
            s = wy.step(top, n, check=False)
            value = predict(s, check=False)
            if value >= image:
                raise Inconsistent("原生分支的候选值没有严格下降")
            return value, s

        lo, hi = -1, 0
        value, s = branch(hi)
        while value < b:
            previous = s
            lo, hi = hi, max(1, hi * 2)
            value, s = branch(hi)
            if s == previous:
                raise Inconsistent("未找到覆盖目标的分支")
        while lo + 1 < hi:
            mid = (lo + hi) // 2
            v, z = branch(mid)
            if v < b:
                lo = mid
            else:
                hi, s = mid, z
        top = s


def invert_digits(b, *, budget=None):
    """逐位二分的候选逆。入口会核对 BT，返回前重算正向。"""
    if b > B_TOP or not emb.bt_standard(b):
        raise ValueError("需要候选区间内的标准 BT 项")
    top = ()
    calls = 0
    while True:

        def below(v):
            nonlocal calls
            if budget is not None and calls >= budget:
                raise BudgetExceeded("已到逐位反查预算，本次没有结论")
            calls += 1
            t = top + (v,)
            if t > Y_TOP or not wy.standard(t):
                return False
            return predict(t, check=False) <= b

        if predict(top, check=False) == b:
            return top
        lo, hi = 0, 1
        while below(hi):
            lo, hi = hi, 2 * hi
        while hi - lo > 1:
            mid = (hi + lo) // 2
            if below(mid):
                lo = mid
            else:
                hi = mid
        if not lo:
            raise Inconsistent("逐位查找未遇到目标")
        top += (lo,)
