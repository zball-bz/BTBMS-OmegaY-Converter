"""末名付单根时，在固定前价下计算全部重复支。"""

from copy import deepcopy
from dataclasses import dataclass

from full import weak_y as wy
from full.embedding import bt_standard
from full.normal_y import normalize
from low.native_bt import bt_step

from . import j_following_names as follow
from . import j_many_names as many
from . import j_nested_names as nested
from . import j_open_lists as lists
from . import j_open_trees as trees
from .chain_probe import _direct
from .j_named_child import _role
from .j_prices import _decode
from .reverse_open import _need


@dataclass(frozen=True)
class Entry:
    upper: tuple
    raw: tuple
    marker: tuple
    anchor: int
    active: int
    final: int
    offset: int

    def compare(self, n):
        return self._compare(n, many.invert)

    def _compare(self, n, encode):
        _need(type(n) is int and n >= 1, "需要正分支数")
        w = len(self.raw) - 1 - self.anchor
        hi = wy.step(self.raw, n, check=False)
        lo = wy.step(self.raw, n - 1, check=False)
        A, p = wy._unpack(hi, False)
        h = wy.moved(self.marker, self.anchor, n * w)
        v = self.final + (n * w if self.final >= self.anchor else 0)
        cut = wy.rows(hi, check=False)[-1][-2][0]
        _need(A[-1][v] == h, "终结父未保持最高标")
        tail = tuple(min(v0, p[i].floor(cut)) for i, v0 in enumerate(A[-1]) if i > v)
        raw = wy.decode(A[:-1] + (A[-1][: v + 1] + tail,))
        b = bt_step(self.upper, n + self.offset)
        y = normalize(raw)
        low = normalize(lo)
        high = normalize(hi)
        _need(low < y <= high and encode(b) == y, "实测分支不符合截尾公式")
        return b, low, y, high


def _before(head, fields):
    if fields[0][1] is None:
        top = max(trees.key(i, c[0][1])[2] for i, c in enumerate(head[1:], 1)) + ((),)
        state = trees._build(lists._term(head, (top,)), lists._Capture)
    else:
        state = deepcopy(nested._start(head))
    previous = (0, -1)
    for k, (i, s) in enumerate(fields[:-1]):
        if not k and s is None:
            continue
        if k:
            many._append(state, i, previous, False)
        if s is None:
            if wy.degree(state.W[-1][-1][0]) and not hasattr(state, "pivot"):
                state.pivot = len(state.W) - 1
            follow._next(state)
        else:
            many._continue(state, i, s, k == 0)
            previous = 1, s
    _need(previous[0] > 0, "此前至少要有一笔正费")
    return state, previous


def certify(upper):
    _need(bt_standard(upper), "需要标准表")
    head, fields = many._read(upper)
    _need(len(fields) > 1 and fields[-1][1] == -1, "末名应当取一枚单宿主")
    state, prior = _before(head, fields)
    i = fields[-1][0]
    for c in range(1, len(state.W) + 2):
        many._append(state, i, prior, False)
        a, g = follow._payment(state)
        W = state.W
        p = _decode(W)
        h, j = W[-1][-1]
        _need(j == state.live[i] and 0 < j < len(W) - 1, "末实父不是活动位置")
        try:
            V = W.copy()
            _direct(V, a, g)
            raw = _decode(V)
        except (ValueError, IndexError):
            continue
        if wy.degree(h):
            _need(
                a == len(W) - 1
                and h == g
                and len(h) == 2
                and wy.degree(h) == 1
                and _role(W, a, wy.root(h)) <= 1,
                "高标未完全转入当前层",
            )
            low = max(state.bases[i], wy.root(h))
        else:
            _need(
                a == wy.root(h) and len(h) in (2, 3) and g == wy.extend((), h[0][1], 1),
                "低标没有所需的一次后继",
            )
            low = a
        v = next(
            (
                u
                for u in state.history[i]
                if low <= u <= j and state.masks[i].get(u, (-1, -1)) > prior
            ),
            j,
        )
        _need(wy.encode(p, check=False)[-1][v] == h, "原来终结点未收到同一标")
        _need(normalize(raw) == many.invert(upper), "取单根时的末入口不同")
        return Entry(upper, raw, h, a, j, v, c)
    raise ValueError("没有找到准许的临时末标")
