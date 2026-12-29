"""末高度以 [x,0] 停止时，两端在独立闭段上的循环。"""

from dataclasses import dataclass
from functools import lru_cache

from full import weak_y as wy
from full.embedding import bt_standard
from full.normal_y import normalize
from full.ordinal_y import thin
from low.native_bt import _copy, bt_step

from . import j_open_trees as trees
from .j_prices import _decode
from .reverse_open import _need
from .shift_y import shift, weak_entry


@dataclass(frozen=True)
class Entry:
    upper: tuple
    raw: tuple
    base: tuple
    depth: int
    index: int
    host: int
    automatic: bool = False

    def put(self, z):
        return shift(self.raw[:-2], self.raw[-2], z)

    def graft(self, T):
        residue = (((self.host, ()),),) + _copy(T[1:], 0, self.index)
        return _copy(self.upper, 0, 0, self.depth, residue)

    def compare(self, n):
        _need(type(n) is int and n >= 1, "需要正份数")
        B = bt_step(self.upper, n)
        _need(B == self.graft(bt_step(self.upper, n - 1)), "BT 装入式不符")
        R = wy.step(self.raw, n, check=False)
        prev = wy.step(self.raw, n - 1, check=False)
        _need(R == self.put(prev), "Y 平移式不符")
        z = thin(self.base)
        for _ in range(n):
            z = self.put(z)
        y = normalize(z)
        low = normalize(prev)
        high = normalize(R)
        _need(low < y <= high, "相邻支检查不符")
        if self.automatic:
            _need(trees.invert(B) == y, "单名树的装入公式不符")
        return B, low, y, high


def vertical(t, raw, base):
    """全高度的原生装入定理。base 是零支的候选 Y，可直接给标准词。"""
    _need(t and not t[0] and all(t[1:]) and bt_standard(t), "要求首根是唯一空根")
    f = t
    start = depth = 0
    while f[-1] and f[-1][-1][1]:
        start += len(f)
        depth += 1
        f = f[-1][-1][1]
    _need(
        depth and f[-1] == ((start - 1, ()), (0, ())), "最终查询应为单裸宿主，末父为 0"
    )
    raw = tuple(raw)
    z = tuple(base)
    _need(
        len(raw) >= 5 and raw[:2] == (1, 2) and all(i > 2 for i in raw[2:]),
        "需要一次弱根且不再回到 2",
    )
    R = wy.rows(raw, check=False)
    m = len(raw) - 2
    _need(
        R[-1] == ((wy.extend((), 0, 0), m), (wy.extend((), 1, 0), 1))
        and raw[-1] == raw[m] + 2,
        "末混合点没有回到最初实锚",
    )
    _need(weak_entry(raw[:-2], raw[m]), "入口不在弱孩子之下")
    _need(
        len(z) >= 2 and wy.standard(z) and z <= normalize(raw[:-1]), "零支不在所需位置"
    )
    return Entry(t, raw, z, depth, start + len(f) - 1, start - 1)


@lru_cache(maxsize=512)
def certify(t):
    _need(
        len(t) >= 2 and bt_standard(t) and all(len(c) == 1 for c in t[1:]),
        "需要标准单槽树",
    )
    x = len(t) - 1
    d, q, b = trees.key(x, t[-1][0][1])
    _need(q == 0 and not b and d >= 1, "末笔应为 N_d(0)")
    B = bt_step(t, 0)
    _need(
        all(not c or trees.key(j, c[0][1])[2] < B for j, c in enumerate(t[:-1])),
        "有早期独立段已达零支",
    )
    raw = _decode(trees._build(t, trees._Writer).W)
    z = trees.invert(B)
    trial = vertical(t, raw, z)
    return Entry(t, raw, z, trial.depth, trial.index, trial.host, True)


@lru_cache(maxsize=1024)
def charged(t):
    """末笔是一列多名付款，最后一个旧名的高度为 [u,0]。"""
    from . import j_many_names as many
    from . import j_nested_names as nested
    from . import j_unary as unary
    from .chain_probe import _direct
    from .j_exterior import _mixed

    _need(bt_standard(t), "需要真标准输入")
    head, fields = many._read(t)
    _need(fields[-1][1] == 0, "最末价格不回到根 0")
    base = many.invert(bt_step(t, 0))
    if len(fields) > 1:
        raw = many._write(head, fields)
    else:
        W, state, a, _ = nested._plan(head, (1, 0, ()))
        _need(state.original[0] <= a, "没有使用初始锚")
        nested._lift(W, unary._at(a))
        _direct(W, a, unary._at(a, 1))
        raw = _mixed(W, state.original[0])
    _need(normalize(raw) == many.invert(t), "上端的原词不相同")
    return vertical(t, raw, base)
