"""末笔为 Δ^(d−1) 接 [x,q^H]。见 j_nested_names.md。"""

from fractions import Fraction
from functools import lru_cache
from math import inf

from full import weak_y as wy
from full.embedding import bt_standard
from full.normal_y import normalize
from full.ordinal_y import thin

from . import j_open_lists as lists
from . import j_open_trees as trees
from . import j_unary as unary
from .chain_probe import _delta, _direct
from .j_exterior import _mixed, _path
from .j_grade_names import _crop
from .j_named_child import _role
from .j_prices import _decode
from .reverse_open import _need
from .shift_y import shift


class _Pending(trees._Writer):
    final = False

    def write(self, i, k, last):
        prior = self.final
        self.final = last
        try:
            super().write(i, k, last)
        finally:
            self.final = prior

    def _write_open(self, i, k):
        if not self.final:
            return super()._write_open(i, k)
        d, s = k
        q = int(s)
        above = q + 1 if q < i - 1 else inf
        self._finish_pending((d, above))
        self._expose(self._select(k), d, above, True)
        if above == inf:
            unary._point(self.W, len(self.W) - 1, self.W[-1][-1][0])
        _mixed(self.W, self.live[q])
        return len(self.W) - 3


@lru_cache(maxsize=2048)
def _start(t):
    upper = max(trees.key(i, c[0][1])[2] for i, c in enumerate(t[1:], 1)) + ((),)
    return trees._build(lists._term(t, (upper,)), _Pending)


def _lift(W, h):
    j = W[-1][-1][1]
    V = W[:-1]
    _direct(V, j, h)
    # 混合点在较早各行可能换过父，从地址本身确定未付款的部分。
    previous = W[-1][-1][0]
    W[-1] += tuple((u, r) for u, r in V[-1] if u > previous)
    _need(W[-1][-1][0] == h, "混合点不能按要求续付")


def _body_code(book, b):
    if not b:
        return -1
    for tag, body in book.items():
        if body == b:
            return tag
    lo = max((tag for tag, body in book.items() if body < b), default=Fraction(-1))
    hi = min((tag for tag, body in book.items() if body > b), default=Fraction(0))
    return (lo + hi) / 2


def _plan(t, key):
    _, q, _ = trees.key(len(t) - 1, t[-1][0][1])
    ids = _path(t)
    r = ids.index(q)
    state = _start(t)
    W = state.W.copy()
    _, j = W[-1][-1]
    d, s, b = key
    if s == -1:
        cost = _body_code(state.book, b)
    elif s == inf:
        cost = inf
    else:
        _need(s in ids and s <= q and not b, "内名应为不晚于 q 的单名")
        cost = ids.index(s)
    a = next(
        (
            u
            for h, _ in W[j]
            for u in (wy.root(h),)
            if len(h) == 2
            and not wy.degree(h)
            and u >= state.bases[r]
            and state.masks[r].get(u, (-1, -1)) >= (d, cost)
        ),
        j,
    )
    return W, state, a, cost


def _probe(W, a, d):
    _lift(W, unary._at(a))
    m = unary._point(W, a, unary._at(a, d + 1))
    return wy.step(_decode(W), 1, check=False), m


def _write(t, key):
    W, state, a, cost = _plan(t, key)
    d, s, inner = key
    g = unary._at(a, d)
    if s == inf:
        if _role(W, len(W) - 1, a) > d:
            u, m = _probe(W, a, d)
            W = _crop(u, g, unary._at(m))
        else:
            _lift(W, g)
        unary._complete(W)
    elif s == -1:
        _lift(W, unary._at(a))
        _direct(W, a, g)
        if inner:
            y = _decode(W)
            z = thin(trees.invert(inner)) if any(inner) else (1,) * (len(inner) - 1)
            return normalize(shift(y, 2 * y[-1] - y[a], z))
    else:
        k = final = state.original[cost]
        if k > a:
            k = max(k, state._root(cost, (d, cost)))
            if _role(W, len(W) - 1, a) > d:
                v, m = _probe(W, a, d)
                k += m - a
                final += m - a
                W = _crop(v, wy.extend(g, k, 0), unary._at(m))
            else:
                _lift(W, wy.extend(g, k, 0))
            a = k
        else:
            _lift(W, unary._at(a))
        _direct(W, a, g)
        _mixed(W, final)
    return normalize(_decode(W))


def set_price(t, h):
    """t 末笔为普通的 N_d(q)，把 h 挂到其中的 q。"""
    x = len(t) - 1
    p, H = t[-1][0]
    d, q, _ = trees.key(x, H)
    _need(H == trees.height(x, d, q) and 0 <= q < inf, "终点需要一枚单名")
    return t[:-1] + (((p, _delta(x) * (d - 1) + (((x, ()), (q, h)),)),),)


@lru_cache(maxsize=4096)
def invert(v):
    """将单根表末槽高度中的一枚有价旧名写成 Y 终结式。"""
    _need(
        len(v) >= 2 and all(len(c) == 1 for c in v[1:]) and bt_standard(v),
        "需给非平凡的单槽单根标准树",
    )
    x = len(v) - 1
    p, H = v[-1][0]
    d = len(H)
    _need(d and len(H[-1]) == 2, "末付费不含单独的旧名")
    q, h = H[-1][1]
    _need(h and 0 <= q < x, "旧名要有非空附高")
    t = v[:-1] + (((p, trees.height(x, d, q)),),)
    _need(set_price(t, h) == v, "不支持的外部形状")
    key = trees.key(x + d, h)
    y = _write(t, key)
    _need(wy.standard(y), "未写出原生标准 Y")
    return y


def _heights(t, book, D):
    x = len(t) - 1
    d, q, _ = trees.key(x, t[-1][0][1])
    path = [u for u in _path(t) if u <= q]
    for m in range(1, D + 1):
        yield trees.height(x + d, m, -1)
        for e, named, b in book:
            if e == m and not named:
                yield trees.height(x + d, m, -1, b)
        for r in path:
            yield trees.height(x + d, m, r)
        yield trees.height(x + d, m, inf)


def predict(y, *, max_nodes=None):
    """先从 Y 逐列定出普通头，再在末头上读旧名的价格。"""
    y = tuple(y)
    _need(len(y) >= 3 and wy.standard(y) and 1 not in y[1:], "需给单根标准 Y")
    t = ((),)
    D = y[1] - 2
    book = trees._bodies(y, max_nodes)
    bound = sum(y) if max_nodes is None else max_nodes
    for _ in range(1, bound):
        for z in trees._choices(t, book, D):
            try:
                v = trees._encode(z)
            except (ValueError, IndexError, ArithmeticError, KeyError):
                continue
            if v >= y:
                continue
            t = z
            break
        else:
            raise ValueError("没有合法的下一列")
        x = len(t) - 1
        d, q, _ = trees.key(x, t[-1][0][1])
        if not 0 <= q < inf:
            continue
        bare = t[:-1] + (((t[-1][0][0], trees.height(x, d, q)),),)
        for h in _heights(bare, book, D):
            try:
                u = set_price(bare, h)
                if invert(u) == y:
                    return u
            except (ValueError, IndexError, ArithmeticError, KeyError):
                continue
    raise ValueError("超过允许的尝试范围")
