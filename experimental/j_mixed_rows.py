"""混合树的末槽降次和两条原生共尾序列。见 j_mixed_rows.md。"""

from full import weak_y as wy
from full.embedding import bt_standard
from full.normal_y import normalize

from . import graded_trees as graded
from .chain_probe import _delta, _direct, _one
from .j_prices import _decode
from .reverse_open import _need


def _write(y, n, root_parent, target=None):
    _need(type(n) is int and n >= 0, "费用笔数须为非负整数")
    y = tuple(y)
    row = wy.rows(y, check=False)[-1]
    h, a = row[-1]
    d = wy.degree(h)
    _need(
        all(p == a for g, p in row) and h == wy.extend((), a, d) and d >= 2,
        "末标必须为直付的至少二次标",
    )
    target = d - 1 if target is None else target
    _need(type(target) is int and 1 <= target < d, "要降到更小的正次数")
    v = wy.step(y, n, check=False)
    W = list(wy.rows(v, check=False))
    t = a + n * (len(y) - 1 - a)
    if not root_parent:
        h = wy.extend((), t, 0)
        j = next((i for i, (g, p) in enumerate(W[-1]) if g == h), None)
        _need(j is not None, "缺少低接触")
        if j + 1 < len(W[-1]):
            crop = W[-1][: j + 1]
            W[-1] = wy.rows(v[:-1] + (v[-1] - 1,), check=False)[-1]
            W.append(crop)
    _direct(W, t, wy.extend((), t, target))
    return _decode(W)


def lower_raw(raw, n=0, root_parent=False, *, target=None):
    """raw 采用虚根 (1,2,...)，末等级为全树最小值。n>0 时只试降一档。"""
    _need(raw[:2] == (1, 2) and raw[-1] >= 6, "要求用虚根并在至少二次标停止")
    if n:
        _need(target is None or target == raw[-1] - 5, "正支只试降一档")
    return _write(raw, n, root_parent, target)


def end_at_one(raw, n, root_parent=False):
    """D=2 时，末笔先付 n 笔 Δ 再付 I 的标准候选。"""
    _need(raw and raw[-1] == 6, "此接口要求末标为二次")
    return normalize(lower_raw(raw, n, root_parent))


def pair(b, n):
    """把混合树末槽 J_D 换成 n 笔 Δ^(D−1) 再一笔 J_(D−1)，并给标准 Y 候选。"""
    _need(type(n) is int and n >= 0, "重复数必须为非负整数")
    _need(len(b) >= 2 and bt_standard(b), "须给非平凡标准树")
    graded.shape(b)
    x = len(b) - 1
    p, h = b[-1][0]
    d = len(h)
    _need(d >= 2, "末槽须有至少二次")
    target = b[:-1] + (
        ((p, _delta(x) * (d - 1)),) * n + ((p, _delta(x) * (d - 2) + _one(x)),),
    )
    if n == 0:
        return target, graded.invert(target)
    y = graded.invert(b)
    z = _write(y, n, p == 0)
    _need(wy.standard(z), "实相位没有通过原生 Y 检验")
    _need(wy.step(y, n - 1) < z <= wy.step(y, n + 1), "不在应有的共尾区间内")
    return target, z
