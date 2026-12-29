"""末列同名、同次的多个附高，每笔可再接独立闭段。见 j_open_lists.md。"""

from functools import lru_cache
from math import inf

from full import blocks
from full import weak_y as wy
from full.embedding import bt_standard
from full.normal_y import normalize
from full.ordinal_y import thin

from . import j_open_trees as trees
from .j_exterior import _mixed, _path
from .j_prices import _decode
from .reverse_open import _need
from .shift_y import concatenate


class _Capture(trees._Writer):
    final = False

    def write(self, i, k, last):
        previous = self.final
        self.final = last
        try:
            super().write(i, k, last)
        finally:
            self.final = previous

    def _shift_first(self):
        if self.final:
            self.early = self.W.copy(), self.original.copy()
        return super()._shift_first()

    def _payload(self, f, s, named):
        if self.final and named:
            self.late = self.W.copy(), self.original.copy()
            return
        super()._payload(f, s, named)


def _term(head, body):
    x = len(head) - 1
    p, h = head[x][0]
    d, q, _ = trees.key(x, h)
    _need(0 <= q < inf and body, "只允许有旧名且至少一笔的末列")
    return head[:-1] + (tuple((p, trees.height(x, d, q, b)) for b in body),)


def _read_slots(term):
    x = len(term) - 1
    p, h = term[x][0]
    d, q, _ = trees.key(x, h)
    head = term[:-1] + (((p, trees.height(x, d, q)),),)
    body = tuple(trees.key(x, k)[2] for _, k in term[x])
    _need(_term(head, body) == term, "末列的次数、父或旧名不一致")
    return head, body


@lru_cache(maxsize=2048)
def _header(head, first):
    x = len(head) - 1
    q = trees.key(x, head[x][0][1])[1]
    index = _path(head).index(q)
    state = trees._build(_term(head, (first,)), _Capture)
    W0, o0 = state.early
    W, o = state.late
    u = _mixed(W0[:-2], o0[index])
    p = _decode(W)
    c = _mixed(W[:-2], o[index])
    return p, u, c[-1] - c[-2]


def _opening(head, body):
    first = body[0]
    p, u, delta = _header(head, first + ((),))
    if first:
        prior = _header(head, first)[0]
        if prior != p:
            body = body[1:]
    elif normalize(u) != trees.invert(head):
        if len(body) == 2:
            return u, (), 0
        body = body[1:]
    return p, body, delta


def _write(head, body):
    if len(body) == 1:
        return trees.invert(_term(head, body))
    p, rest, delta = _opening(head, body)
    if not rest:
        return normalize(p)
    words = tuple(thin(trees.invert(b)) if b else () for b in rest)
    raw = concatenate(p, p[-2], words)
    if not rest[-1]:
        _need(0 < delta <= raw[-1] - raw[-2], "最后一枚混合点的终结位置不合法")
        raw = raw[:-1] + (raw[-2] + delta,)
    return normalize(raw)


@lru_cache(maxsize=4096)
def _encode(t):
    _need(t and not t[0] and bt_standard(t), "要给标准单根表")
    if len(t) == 1 or len(t[-1]) == 1:
        return trees.invert(t)
    head, body = _read_slots(t)
    _need(all(a >= b for a, b in zip(body, body[1:])), "内段应按原生次序弱降")
    y = _write(head, body)
    _need(wy.standard(y), "写出的 Y 不是标准词")
    return y


def invert(t):
    """逐分量写单槽树，允许每一分量最后一列有相同父、次数、旧名的多笔。"""
    y = blocks.pack_y(_encode(z) for z in blocks.split_bt(tuple(t)))
    _need(wy.standard(y), "合并后未通过原生标准性")
    return y


def _more(t, book):
    if len(t) == 1:
        return
    x = len(t) - 1
    p, h = t[x][-1]
    d, q, prior = trees.key(x, h)
    if not 0 <= q < inf:
        return
    bodies = (b for e, named, b in book if e == d and named and b <= prior)
    for b in list(bodies) + [()]:
        added = (p, trees.height(x, d, q, b))
        yield t[:-1] + (t[-1] + (added,),)


def _choices(t, book, D):
    yield from _more(t, book)
    if len(t[-1]) <= 1:
        yield from trees._choices(t, book, D)


@lru_cache(maxsize=2048)
def _read(y, max_nodes):
    if len(y) == 1:
        return ((),)
    book = trees._bodies(y, max_nodes)
    D = y[1] - 2
    bound = sum(y) if max_nodes is None else max_nodes
    t = ((),)
    for _ in range(1, bound):
        for z in _choices(t, book, D):
            try:
                u = _encode(z)
            except (ValueError, ArithmeticError, IndexError, KeyError):
                continue
            if u > y:
                continue
            if u == y:
                return z
            t = z
            break
        else:
            raise ValueError("没有合法的下一笔")
    raise ValueError("已达尝试笔数界")


def predict(y, *, max_nodes=None):
    """从 Y 向前读父表，每一步同时尝试续写当前列或新开一列。"""
    y = tuple(y)
    t = blocks.pack_bt(_read(z, max_nodes) for z in blocks.split_y(y))
    _need(bt_standard(t) and invert(t) == y, "整体复写不一致")
    return t
