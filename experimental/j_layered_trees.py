"""可任意分叉的单槽树，允许各有限次数和递归闭附高。见 j_layered_trees.md。"""

from fractions import Fraction
from functools import lru_cache
from math import inf

from full import blocks
from full import weak_y as wy
from full.embedding import bt_standard
from full.normal_y import normalize
from full.ordinal_y import thin

from . import closed_forests as closed
from . import j_single_trees as single
from . import j_unary as unary
from .chain_probe import _direct
from .j_exterior import _path
from .j_named_forest import _transport
from .j_prices import _decode
from .reverse_open import _need
from .shift_y import simple_roots


class _Writer(single._Trail):
    def __init__(self, book):
        super().__init__()
        self.book = book

    def _emit_body(self, s):
        if s == -1:
            return
        f = len(self.W) - 1
        y = _decode(self.W)
        p = self.W[f][0][1]
        shift = 2 * y[f] - y[p] - 1
        inner = self.book[s]
        if not any(inner):
            payload = (1,) * (len(inner) - 1)
        else:
            payload = thin(invert(inner))
        self.W = list(wy.rows(y + tuple(i + shift for i in payload), check=False))

    def _lower_point(self, s):
        f = len(self.W) - 1
        row = self.W[f]
        self._emit_body(s)
        self.W.append(((row[0][0], f),) + row[1:-1])
        return len(self.W) - 1

    def _lower_price(self, k, r):
        d, s = k
        old = self.operation
        self.operation = "renew"
        try:
            stop = len(self.W) - 2
            u = self.W[-2][0][1]
            m = self._lower_point(s)
            self.W = list(_transport(self.W, r, m, stop))
            self._move(r, m - r)
            self.x = unary._point(self.W, u + m - r, unary._at(r, d - 1))
            self.bare = tuple(self.W), self.x
        finally:
            self.operation = old

    def write(self, i, k, last):
        d, s = k
        if s >= 0:
            super().write(i, k, last)
            return
        self._finish_pending(k)
        r = self._select(k)
        upper = self.cost.get(r, (0, -1))
        self._expose(r, d, -1, last)
        if last:
            self._emit_body(s)
            return
        self.cost = {h: v for h, v in self.cost.items() if h <= r}
        self.cost[r] = k
        if r == self.x:
            f = len(self.W) - 1
            self.x = self._lower_point(s)
            self.bare = tuple(self.W[:-1]), f
        elif k < upper:
            self._lower_price(k, r)
        else:
            self.W.pop()
            self.W.pop()
            self.x = unary._point(self.W, self.x, unary._at(r, d - 1))
            self.bare = tuple(self.W), self.x
        self.original[i] = self.live[i] = self.x

    def leave(self, last, r, k):
        d, s = last
        if s >= 0:
            super().leave(last, r, k)
            return
        self._finish_pending(last)
        p = len(self.live) - 1
        a = self._select(last)
        target = self._root(r, k)
        if a < self.x and (target > a or target == a and k > last):
            self.enter(p + 1, last)
            self.W = list(self.bare[0])
            if d > 1:
                pt = self.W[-1][0][1]
                self.W.pop()
                _direct(self.W, pt, unary._at(a))
        else:
            self.write(p + 1, last, True)
        self._back(r, k)

    def group(self, k, count, r, h):
        self._finish_pending(k)
        a = self._select(k)
        d, s = k
        if a == self.x:
            for _ in range(count):
                _direct(self.W, a, unary._at(a, d))
                self._emit_body(s)
        else:
            close = (
                r is None or self._root(r, h) < a or self._root(r, h) == a and h <= k
            )
            if not close or self.cost.get(a, (0, 0)) > k:
                self.enter(len(self.live), k)
                self.W = list(self.bare[0])
                x = self.W[-1][0][1]
                a = wy.root(self.W[-1][-1][0])
                self.W.pop()
            else:
                x = self.x
            self._pack(a, x, d, count)
            if close:
                _direct(self.W, a, unary._at(a, d))
                self._emit_body(s)
        if r is not None:
            self._back(r, h)


def _key(x, h):
    try:
        return unary._key(x, h)
    except ValueError:
        pass
    d, t = closed.key(x, h)
    _need(
        len(t) > 1 and bt_standard(t) and closed.height(x, (d, t)) == h,
        "附高不是允许的独立闭段",
    )
    return d + 1, t


def _prices(t):
    keys = [_key(i, c[0][1]) for i, c in enumerate(t[1:], 1)]
    bodies = sorted({s for _, s in keys if isinstance(s, tuple)})
    # 用精确有理数记录有限个不同的闭段在 J_d 与 N_d(0) 之间的次序。
    ranks = {z: Fraction(i, len(bodies) + 1) - 1 for i, z in enumerate(bodies, 1)}
    fees = [None] + [(d, ranks.get(s, s)) for d, s in keys]
    return fees, {v: k for k, v in ranks.items()}


@lru_cache(maxsize=8192)
def _encode(t):
    _need(
        t and not t[0] and all(len(c) == 1 for c in t[1:]) and bt_standard(t),
        "需要单根、非根列各一笔的标准树",
    )
    if len(t) == 1:
        return (1,)
    fees, book = _prices(t)
    state = _Writer(book)
    ids = [0]

    def cost(i):
        _need(t[i][0][0] == ids[-1], "当前父不在首父路上")
        d, s = fees[i]
        return d, ids.index(s) if 0 <= s < inf else s

    i = 1
    while i < len(t):
        k = cost(i)
        j = i + 1
        if k[0] >= 2 and k[1] < 0:
            while j < len(t) and t[j][0][0] == ids[-1] and fees[j] == k:
                j += 1
        if j > i + 1:
            if j == len(t):
                state.group(k, j - i, None, None)
            else:
                r = ids.index(t[j][0][0])
                ids = ids[: r + 1]
                state.group(k, j - i, r, cost(j))
        elif j == len(t):
            state.write(len(ids), k, True)
        elif t[j][0][0] == i:
            state.enter(len(ids), k)
            ids.append(i)
        else:
            r = ids.index(t[j][0][0])
            ids = ids[: r + 1]
            state.leave(k, r, cost(j))
        i = j
    y = normalize(_decode(state.W))
    _need(wy.standard(y), "输出未通过标准性检查")
    return y


def invert(t):
    """从真实 BT 表生成候选标准 Y。内层可以有若干独立根。"""
    t = tuple(t)
    u = blocks.pack_y(_encode(z) for z in blocks.split_bt(t))
    _need(wy.standard(u), "独立根的接合不标准")
    return u


def _bodies(y, max_nodes):
    pool = set()
    for v in dict.fromkeys((y, thin(y))):
        R = wy.rows(v, check=False)
        for f in range(1, len(v) - 1):
            if not R[f]:
                continue
            h, p = R[f][-1]
            d = wy.degree(h)
            m = f + 1
            if (
                not d
                or len(h) != 2
                or wy.root(h) != p
                or R[f][0][1] != p
                or v[m] != 2 * v[f] - v[p]
                or R[m] != ((R[f][0][0], f),) + R[f][1:]
            ):
                continue
            j = m + 1
            while j < len(v) and v[j] >= v[m]:
                j += 1
            payload = tuple(k + 1 - v[m] for k in v[m:j])
            if not simple_roots(payload):
                continue
            try:
                if all(z == 1 for z in payload):
                    inner = ((),) * (1 + len(payload))
                else:
                    reduced = normalize(payload)
                    if reduced >= y:
                        continue
                    inner = predict(reduced, max_nodes=max_nodes)
                if bt_standard(inner):
                    pool.add((d, inner))
            except (ValueError, IndexError, KeyError, ArithmeticError):
                continue
    return sorted(pool, reverse=True)


def _choices(t, book, D):
    i = len(t)
    ids = _path(t) + [i - 1] if i > 1 else [0]
    for j in range(len(ids) - 1, -1, -1):
        p = ids[j]
        for d in range(D, 0, -1):
            yield t + (((p, unary._price(i, d, inf)),),)
            for s in reversed(ids[: j + 1]):
                yield t + (((p, unary._price(i, d, s)),),)
            for e, body in book:
                if e == d:
                    yield t + (((p, closed.height(i, (d - 1, body))),),)
            yield t + (((p, unary._price(i, d, -1)),),)
        yield t + (((p, ()),),)


@lru_cache(maxsize=2048)
def _read(y, max_nodes):
    if len(y) == 1:
        return ((),)
    book = _bodies(y, max_nodes)
    D = y[1] - 2
    bound = sum(y) if max_nodes is None else max_nodes
    t = ((),)
    while len(t) < bound:
        for z in _choices(t, book, D):
            try:
                v = _encode(z)
            except (ValueError, IndexError, KeyError, ArithmeticError):
                continue
            if v > y:
                continue
            if v == y:
                return z
            t = z
            break
        else:
            raise ValueError("合法的终结式里没有可继续的下一列")
    raise ValueError("未在读入节点数界内结束")


def predict(y, *, max_nodes=None):
    """先恢复可见的递归闭段，再用有限个合法终点试读各层。"""
    y = tuple(y)
    t = blocks.pack_bt(_read(z, max_nodes) for z in blocks.split_y(y))
    _need(bt_standard(t) and invert(t) == y, "合并或完整回读失败")
    return t
