"""任意分叉、每个非根点恰好一笔的候选。费用限于裸、J₁、K、L₁、J₂。"""

from functools import lru_cache
from math import inf

from full import weak_y as wy
from full.embedding import bt_standard
from full.normal_y import normalize

from . import j_unary as path
from .chain_probe import _direct
from .j_exterior import _mixed, _path
from .j_prices import _decode
from .reverse_open import _need


class _Trail(path._State):
    """保留当前首父链上每个点的支付信息。名字暂用链内序号。"""

    def __init__(self):
        super().__init__()
        self.masks = {0: {}}
        self.zero = {0: 0}
        self.history = {0: [1]}
        self.bases = {0: 1}
        self.operation = "init"
        self.probe = None

    def _move(self, r, w):
        for i, x in self.live.items():
            if x < r:
                continue
            costs = {a + w if a >= r else a: k for a, k in self.masks[i].items()}
            if self.operation == "initial":
                self.bases[i] = r + w
            elif self.operation == "turn":
                costs[r] = self.probe, inf
            elif self.operation == "renew":
                costs[r] = self.cost[r]
            self.masks[i] = costs
            if self.zero[i] > r:
                self.zero[i] += w
            positions = [a + w if a > r else a for a in self.history[i]]
            if r in positions:
                positions.insert(positions.index(r) + 1, r + w)
            self.history[i] = positions
        super()._move(r, w)

    def _shift_first(self):
        old = self.operation
        self.operation = "initial"
        try:
            return super()._shift_first()
        finally:
            self.operation = old

    def _expose(self, r, d, s, last):
        old = self.operation
        self.operation = "turn"
        self.probe = d
        try:
            return super()._expose(r, d, s, last)
        finally:
            self.operation = old

    def _activate(self, r, dest, named):
        old = self.operation
        self.operation = "renew"
        try:
            super()._activate(r, dest, named)
        finally:
            self.operation = old

    def enter(self, i, k):
        self.write(i, k, False)
        self.masks[i] = self.cost.copy()
        self.zero[i] = self.bare[1]
        self.history[i] = [self.x]
        self.bases[i] = self.base

    def _root(self, r, k):
        if not k[0]:
            return self.zero[r]
        return next(
            (
                h
                for h in self.history[r]
                if h >= self.bases[r] and self.masks[r].get(h, (-1, -1)) >= k
            ),
            self.live[r],
        )

    def _back(self, r, k):
        self.x = self._root(r, k)
        self.base = self.bases[r]
        self.bare = tuple(self.W), self.zero[r]
        self.cost = {a: t for a, t in self.masks[r].items() if a < self.x}
        self.live[r] = self.x
        for data in (
            self.live,
            self.original,
            self.masks,
            self.zero,
            self.history,
            self.bases,
        ):
            for key in list(data):
                if key > r:
                    del data[key]

    def _finish_pending(self, k):
        if self.pending and k < self.pending:
            path._complete(self.W)
            self.x += self._shift_first()
            self.bare = tuple(self.W), self.x
        self.pending = None

    def _finish_name(self, last, r, k):
        d, s = last
        p = len(self.live) - 1
        external = (
            r > s or r == s and (r > 0 and k >= (d, inf) or r == 0 and k > (d, inf))
        )
        a = self._select(last)
        dest = self._root(r, k)
        if a < self.x and self.live[s] <= a and (dest < a or dest == a and k <= last):
            external = False
        if (
            r == s
            and s < p
            and external
            and k == (d, inf)
            and self.live[s] == a
            and self.cost.get(a, (0,))[0] > d
        ):
            self._expose(a, d, s, True)
            self.W.pop()
        elif s < p and external:
            self.enter(p + 1, last)
            self.W = list(self.bare[0])
        else:
            self._expose(a, d, s, True)
            target = self._root(r, k)
            parent = self.W[-1][0][1]
            old = self.original[s]
            use = max(
                (
                    j
                    for j in self.history[s]
                    if j <= min(max(target, 1), parent, self.live[s])
                ),
                default=old,
            )
            _mixed(self.W, max(old, use))
            h = wy.root(self.W[-1][1][0])
            if target > h or target == h and k[0]:
                self._shift_first()

    def leave(self, last, r, k):
        """last 是当前叶的费用。下一列改向链内位置 r 付 k。"""
        d, s = last
        self._finish_pending(last)
        p = len(self.live) - 1
        if not d:
            self.write(p + 1, last, True)
        elif s == -1:
            a = self._select(last)
            target = self._root(r, k)
            if a < self.x and (target > a or target == a and k > last):
                self.enter(p + 1, last)
                self.W = list(self.bare[0])
                if d > 1:
                    pt = self.W[-1][0][1]
                    self.W.pop()
                    _direct(self.W, pt, path._at(a))
            else:
                self.write(p + 1, last, True)
        elif s == inf:
            self.write(p + 1, last, True)
            h = wy.root(self.W[-1][1][0])
            u = self._root(r, k)
            if u > h or u == h and k[0]:
                self._shift_first()
        else:
            self._finish_name(last, r, k)
        self._back(r, k)

    def _pack(self, a, x, d, count):
        def digit(level):
            W = self.W.copy()
            _direct(W, x, path._at(a, level))
            return W[-1], _decode(W)[-1]

        low, l = digit(0)
        high, h = digit(d - 1)
        _need(h >= l, "叶段宽度不能为负")
        n, rem = divmod(count, h - l + 1)
        self.W.extend([high] * n)
        if rem == 1:
            self.W.append(low)
        elif rem > 1:
            y = _decode(self.W) + (l + rem - 1,)
            self.W.append(wy.rows(y, check=False)[-1])

    def group(self, k, count, r, h):
        """连续同父、同为 J₂ 的多个叶。"""
        self._finish_pending(k)
        a = self._select(k)
        d = k[0]
        if a == self.x:
            for _ in range(count):
                _direct(self.W, a, path._at(a, d))
        else:
            close = (
                r is None or self._root(r, h) < a or self._root(r, h) == a and h <= k
            )
            if not close:
                self.enter(len(self.live), k)
                self.W = list(self.bare[0])
                x = self.W[-1][0][1]
                a = wy.root(self.W[-1][-1][0])
                self.W.pop()
            else:
                x = self.x
            self._pack(a, x, d, count)
            if close:
                _direct(self.W, a, path._at(a, d))
        if r is not None:
            self._back(r, h)


def _local(t, i, ids):
    c = t[i]
    _need(len(c) == 1 and c[0][0] == ids[-1], "每点须付一笔给其首父")
    d, q = path._key(i, c[0][1])
    _need((d, q) <= (2, -1), "费用超过 J₂")
    return d, ids.index(q) if 0 <= q < inf else q


@lru_cache(maxsize=8192)
def _write(t):
    _need(t and not t[0] and bt_standard(t), "要求原生标准单根表")
    if len(t) == 1:
        return (1,)
    state = _Trail()
    ids = [0]
    i = 1
    while i < len(t):
        k = _local(t, i, ids)
        j = i + 1
        if k == (2, -1):
            while j < len(t) and t[j] == ((ids[-1], path._price(j, *k)),):
                j += 1
        if j > i + 1:
            if j == len(t):
                state.group(k, j - i, None, None)
            else:
                r = ids.index(t[j][0][0])
                ids = ids[: r + 1]
                state.group(k, j - i, r, _local(t, j, ids))
        elif j == len(t):
            state.write(len(ids), k, True)
        elif t[j][0][0] == i:
            state.enter(len(ids), k)
            ids.append(i)
        else:
            r = ids.index(t[j][0][0])
            ids = ids[: r + 1]
            state.leave(k, r, _local(t, j, ids))
        i = j
    y = normalize(_decode(state.W))
    _need(wy.standard(y), "生成词不是标准 Y")
    return y


def invert(t):
    """从先序 BT 表直接生成标准 Y 候选。"""
    t = tuple(t)
    _need(all(len(c) == 1 for c in t[1:]), "只处理每列恰有一笔的单根树")
    return _write(t)


def _choices(t):
    x = len(t)
    ids = _path(t) + [x - 1] if x > 1 else [0]
    for j in range(len(ids) - 1, -1, -1):
        for k in (
            [(2, -1), (1, inf)]
            + [(1, q) for q in reversed(ids[: j + 1])]
            + [(1, -1), (0, inf)]
        ):
            yield t + (((ids[j], path._price(x, *k)),),)


def predict(y, *, max_nodes=None):
    """逐列按合法父和费用的次序定位。最终要求逐项复写成功。"""
    y = tuple(y)
    _need(y and wy.standard(y), "须给原生标准单根 Y")
    if len(y) == 1:
        return ((),)
    _need(y[1] <= 4 and all(v > 1 for v in y[1:]), "超出单根二次树的候选范围")
    bound = sum(y) if max_nodes is None else max_nodes
    t = ((),)
    while len(t) < bound:
        for b in _choices(t):
            try:
                z = _write(b)
            except (ValueError, ArithmeticError, KeyError, IndexError):
                continue
            if z > y:
                continue
            if z == y:
                return b
            t = b
            break
        else:
            raise ValueError("没有可以接上的父和费用")
    raise ValueError("读入树未能在尝试范围内结束")
