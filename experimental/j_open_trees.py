"""单槽树允许同一笔外名后续独立闭段。见 j_open_trees.md。"""

from fractions import Fraction
from functools import lru_cache
from math import inf

from full import blocks
from full import weak_y as wy
from full.embedding import bt_standard
from full.normal_y import normalize
from full.ordinal_y import thin
from low.native_bt import _copy

from . import closed_forests as closed
from . import j_layered_trees as layered
from . import j_unary as unary
from .j_exterior import _mixed, _path
from .j_named_forest import _transport
from .j_prices import _decode
from .reverse_open import _need
from .shift_y import simple_roots


def height(x, d, q, body=()):
    """q=-1 代表 J_d 或同档闭段，q=inf 代表双宿主，其余代表旧名。"""
    if not body:
        return unary._price(x, d, q)
    if q == -1:
        return closed.height(x, (d - 1, body))
    _need(0 <= q < x and d > 0, "旧名或次数无效")
    raw = _copy(body, 0, x + d + 1)
    return unary._price(x, d, q) + tuple(c or ((x, ()),) for c in raw)


def key(x, h):
    try:
        d, q = layered._key(x, h)
        if isinstance(q, tuple):
            return d, -1, q
        return d, q, ()
    except ValueError:
        pass
    d = 1
    while d <= len(h) and h[d - 1] == ((x, ()),) * 2:
        d += 1
    _need(d < len(h), "旧名后没有独立闭段")
    d, q = unary._key(x, h[:d])
    _need(0 <= q < x, "高度不含早名")
    rest = tuple(() if c == ((x, ()),) else c for c in h[d:])
    _need(all(r > x + d for r in closed._names(rest)), "闭段里含有外名")
    body = _copy(rest, x + d + 1, -x - d - 1)
    _need(bt_standard(body) and height(x, d, q, body) == h, "闭段的父或复写不一致")
    return d, q, body


def _open(s):
    return 0 < s < inf and int(s) != s


class _Writer(layered._Writer):
    def __init__(self, book):
        super().__init__(book)
        self.reopen = None
        self.renewed = None

    def _finish_pending(self, k):
        if self.reopen is not None:
            i, price, self_name, lower = self.reopen
            self.reopen = None
            if k > price or k[0] and not self_name:
                self.W.append(lower)
                self.x = len(self.W) - 1
                if self_name:
                    self.history[i].append(self.x)
                    self.masks[i][self.live[i]] = price
                else:
                    self.history[i] = [self.x]
                    self.original[i] = self.x
                self.live[i] = self.x
            return
        super()._finish_pending(k)

    def _expose(self, r, d, s, last):
        fresh = self.renewed
        self.renewed = None
        if fresh != s or not last:
            return super()._expose(r, d, s, last)
        u = self.original[s]
        self.original[s] = self.live[s]
        try:
            return super()._expose(r, d, s, last)
        finally:
            self.original[s] = u

    def _payload(self, f, s, named):
        y = _decode(self.W)
        inner = self.book[s]
        if not any(inner):
            payload = (1,) * (len(inner) - int(not named))
        else:
            payload = thin(invert(inner))
        shift = 2 * y[f] - y[self.W[f][0][1]] - 1
        self.W = list(wy.rows(y + tuple(i + shift for i in payload), check=False))

    def _emit_body(self, s):
        if s != -1:
            self._payload(len(self.W) - 1, s, False)

    def _write_open(self, i, k):
        d, s = k
        self._finish_pending(k)
        q = int(s)
        above = q + 1 if q < i - 1 else inf
        self._expose(self._select(k), d, above, True)
        if above == inf:
            f = len(self.W) - 1
            unary._point(self.W, f, self.W[f][-1][0])
        _mixed(self.W, self.live[q])
        self._shift_first()
        f = len(self.W) - 3
        self._payload(f, s - q - 1, True)
        return f

    def _renew_open(self, i, k, f):
        g = self.W[f][-1][0]
        b = self.W[f][0][1]
        p = self.W[f - 1][0][1]
        h = self.W[f - 1][-1][0]
        if p <= b or h != (wy.extend(g, b, 0) if b > wy.root(g) else unary._at(b)):
            return False
        if self.cost.get(wy.root(g)) == k:
            self.W = self.W[:f]
            self.x = f - 1
            self.original[i] = self.live[i] = self.x
            self.bare = tuple(self.W), self.x
            return True
        y = _decode(self.W)
        m = len(y)
        self.W.append(wy.rows(y + (y[f + 1] - 1,), check=False)[-1])
        self.W = list(_transport(self.W, b, m, f - 1))
        self.cost[b] = k
        old = self.operation
        self.operation = "renew"
        try:
            self._move(b, m - b)
        finally:
            self.operation = old
        del self.cost[b]
        self.x = unary._point(self.W, p + m - b, h)
        self.original[i] = self.live[i] = self.x
        self.bare = tuple(self.W), self.x
        return True

    def write(self, i, k, last):
        d, s = k
        if not _open(s):
            self._finish_pending(k)
            return super().write(i, k, last)
        f = self._write_open(i, k)
        if last:
            return
        r = wy.root(self.W[f][-1][0])
        renewed = self._renew_open(i, k, f)
        self.cost = {h: v for h, v in self.cost.items() if h < r}
        self.cost[r] = k
        if renewed:
            return
        self_name = int(s) == i - 1
        self.x = f - int(self_name)
        self.original[i] = self.live[i] = self.x
        self.bare = tuple(self.W), self.x
        self.reopen = i, k, self_name, self.W[f + 1][:-1]

    def leave(self, last, r, k):
        _, s = last
        if not _open(s):
            return super().leave(last, r, k)
        i = len(self.live)
        f = self._write_open(i, last)
        if r > int(s) + 1 or r == int(s) + 1 and k > last:
            if self._renew_open(i, last, f) and r == int(s) + 1:
                self.renewed = r
        self._back(r, k)


def _prices(t):
    records = [key(i, c[0][1]) for i, c in enumerate(t[1:], 1)]
    bodies = sorted({b for _, _, b in records if b})
    ranks = {z: Fraction(i, len(bodies) + 1) for i, z in enumerate(bodies, 1)}
    fees = [None] + [(d, q + ranks.get(b, 0)) for d, q, b in records]
    return fees, {v - 1: k for k, v in ranks.items()}


def _build(t, writer):
    _need(
        t and not t[0] and all(len(c) == 1 for c in t[1:]) and bt_standard(t),
        "需要单根、非根列各一笔的标准树",
    )
    fees, book = _prices(t)
    state = writer(book)
    ids = [0]

    def cost(i):
        _need(t[i][0][0] == ids[-1], "当前父不在首父路上")
        d, s = fees[i]
        return d, ids.index(int(s)) + (s - int(s)) if 0 <= s < inf else s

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
    return state


@lru_cache(maxsize=8192)
def _encode(t):
    if t == ((),):
        return (1,)
    state = _build(t, _Writer)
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
            h, _ = R[f][-1]
            p = R[f][0][1]
            d = wy.degree(h)
            m = f + 1
            if (
                not d
                or len(h) != 2
                or v[m] != 2 * v[f] - v[p]
                or R[m] != ((R[f][0][0], f),) + R[f][1:]
            ):
                continue
            mixed = (
                m + 2 < len(v)
                and R[m + 2] == R[m]
                and len(R[m + 1]) == 2
                and R[m + 1][0][1] == m
            )
            for start in (m, m + 2) if mixed else (m,):
                j = start + 1
                while j < len(v) and v[j] >= v[m]:
                    j += 1
                payload = tuple(k + 1 - v[m] for k in v[start:j])
                if not simple_roots(payload):
                    continue
                try:
                    if all(z == 1 for z in payload):
                        inner = ((),) * (len(payload) + int(start == m))
                    else:
                        reduced = normalize(payload)
                        if reduced >= y:
                            continue
                        inner = predict(reduced, max_nodes=max_nodes)
                    if bt_standard(inner):
                        pool.add((d, start != m, inner))
                except (ValueError, IndexError, KeyError, ArithmeticError):
                    continue
    return sorted(pool, reverse=True)


def _choices(t, book, D):
    i = len(t)
    ids = _path(t) + [i - 1] if i > 1 else [0]
    for j in range(len(ids) - 1, -1, -1):
        p = ids[j]
        for d in range(D, 0, -1):
            yield t + (((p, height(i, d, inf)),),)
            for q in list(reversed(ids[: j + 1])) + [-1]:
                for e, named, b in book:
                    if e == d and named == (q >= 0):
                        yield t + (((p, height(i, d, q, b)),),)
                yield t + (((p, height(i, d, q)),),)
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
