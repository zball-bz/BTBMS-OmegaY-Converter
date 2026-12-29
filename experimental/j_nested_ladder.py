"""重复同一旧名与给它付单根附高。见 j_nested_names.md。"""

from dataclasses import dataclass
from functools import lru_cache

from full import weak_y as wy
from full.embedding import bt_standard
from full.normal_y import normalize
from low.native_bt import bt_step

from . import j_nested_names as nested
from . import j_open_heads as heads
from . import j_open_lists as lists
from . import j_open_trees as trees
from .chain_probe import _direct
from .j_exterior import _path
from .j_prices import _decode
from .reverse_open import _need


class _Trace(lists._Capture):
    def _shift_first(self):
        if self.final:
            self.snapshot = {q: tuple(h) for q, h in self.history.items()}
            self.active = self.live.copy()
        return super()._shift_first()


@dataclass(frozen=True)
class Entry:
    upper: tuple
    raw: tuple
    anchor: int
    active: int
    final: int
    offset: int

    def compare(self, n):
        """返回真 BT 支、Y 下界、算法候选及 Y 上界，n 从 1 起。"""
        _need(type(n) is int and n >= 1, "至少移动一次")
        w = len(self.raw) - 1 - self.anchor
        top = wy.step(self.raw, n, check=False)
        low = wy.step(self.raw, n - 1, check=False)
        A, p = wy._unpack(top, False)
        v = self.final + n * w
        h = wy.extend((), self.anchor + (n - 1) * w, 0)
        tail = tuple(min(t, p[i].floor(h)) for i, t in enumerate(A[-1]) if i > v)
        term = wy.decode(A[:-1] + (A[-1][: v + 1] + tail,))
        g = bt_step(self.upper, n + self.offset)
        y = normalize(term)
        lower = normalize(low)
        higher = normalize(top)
        _need(
            lower < y <= higher and heads.invert(g) == y, "实算的原生包夹与多名程序不符"
        )
        return g, lower, y, higher


@lru_cache(maxsize=2048)
def certify(head):
    """head 是末笔只有一枚普通旧名的真标准表。仅检查固定的有限入口。"""
    x = len(head) - 1
    d, q, _ = trees.key(x, head[-1][0][1])
    upper = nested.set_price(head, trees.height(x + d, 1, -1))
    _need(bt_standard(upper), "该名不能加单根附高")
    body = max(trees.key(i, c[0][1])[2] for i, c in enumerate(head[1:], 1)) + ((),)
    state = trees._build(lists._term(head, (body,)), _Trace)
    W, _ = state.early
    i = _path(head).index(q)
    _need(len(W[-1]) == 2, "需要两行混合点")
    (low, m), (h, j) = W[-1]
    _need(
        low == wy.extend((), 0, 0) and m == len(W) - 2 and j == state.active[i],
        "混合列或活动位置不符",
    )
    for count in range(1, j + 2):
        a = wy.root(h)
        _need(h == wy.extend((), a, 0) and 0 < a <= j, "追加行不再是低标")
        v = min(u for u in state.snapshot[i] if a <= u <= j)
        raw_w = _decode(W)
        table = wy.encode(raw_w, check=False)
        try:
            V = W.copy()
            _direct(V, a, wy.extend((), a, 1))
            raw = _decode(V)
        except (ValueError, IndexError):
            _need(W == state.W, "未能在首次复制前停止")
            nxt = heads._row(state, i, False)
            _need(wy.root(nxt[0]) > a and nxt[1] == j, "新行没有严格推进")
            W[-1] += (nxt,)
            state.W = W
            h = nxt[0]
            continue
        _need(table[-1][v] == h, "该名早先的位置未收到所需的行")
        _need(nested.invert(upper) == normalize(raw), "给旧名附高时局部入口改变")
        return Entry(upper, raw, a, j, v, count)
    raise ValueError("沿已有低标未找到合适入口")
