"""连续弱降早名的一条直接子链。"""

from full import weak_y as wy
from full.embedding import bt_standard
from full.normal_y import normalize

from . import j_mixed_names as names
from . import j_named_forest as forest
from . import j_two_names as double
from .chain_probe import _direct
from .j_exterior import _mixed
from .j_prices import _decode
from .j_trees import price
from .reverse_open import _need


def _chain(x):
    return ((),) + tuple(((i - 1, price(2, i)),) for i in range(1, x + 1))


def pair(x, labels):
    """x 为首个含早名的宿主号。首名须为正，只允许在最末出现 0。"""
    labels = tuple(labels)
    _need(
        type(x) is int
        and x >= 2
        and labels
        and all(type(v) is int and 0 <= v < x for v in labels)
        and labels[0]
        and all(a >= b and a for a, b in zip(labels, labels[1:])),
        "需要一串弱降的合法早名",
    )
    q = labels[0]
    b = _chain(x)
    t, y = names.pair(b, (1,), q)
    if len(labels) == 1:
        return t, y
    pos, (W, u, a), _ = double._positions(b, (1,), q)
    g = wy.extend((), a, 1)
    for s in labels[1:]:
        t = double._add(t, s)
        h = wy.extend(g, pos[s], 0) if s else wy.extend((), a, 0)
        _direct(W, u, h)
        u = len(W) - 1
    s = labels[-1]
    _direct(W, pos[s] if s else a, g)
    result = normalize(_mixed(W, pos[s]))
    _need(bt_standard(t) and wy.standard(result), "结果未通过原生标准性")
    return t, result


def invert(t):
    t = tuple(t)
    _need(t and not t[0] and bt_standard(t), "单根标准式的开头应为空列")
    x = next((i for i, c in enumerate(t[1:], 1) if c != ((i - 1, price(2, i)),)), None)
    _need(x is not None and x >= 2, "缺少 J₂ 主干或第一笔早名")
    labels = []
    for i in range(x, len(t)):
        c = t[i]
        _need(
            len(c) == 1 and len(c[0][1]) == 1 and len(c[0][1][0]) == 2,
            "末链的各列都应单独支付一笔早名",
        )
        labels.append(c[0][1][0][1][0])
    result, y = pair(x, labels)
    _need(t == result, "末链列号或宿主不符")
    return y


def predict(y):
    """沿实付款的同一行前缀读回各个旧名。"""
    y = tuple(y)
    _need(len(y) > 4 and wy.standard(y), "需要合法的标准 Y")
    for b, levels, q in forest._possible(y):
        x = len(b) - 1
        if levels != (1,) or b != _chain(x):
            continue
        first, t = names.pair(b, (1,), q)
        if y == t:
            return first
        pos, (W, u, a), _ = double._positions(b, levels, q)
        lookup = {wy.extend((), a, 0): 0}
        g = wy.extend((), a, 1)
        for s in range(1, q + 1):
            lookup[wy.extend(g, pos[s], 0)] = s
        for v in names._forms(y):
            if len(v) <= len(W) + 3 or v[: len(W)] != _decode(W):
                continue
            R = wy.rows(v, check=False)
            labels = [q]
            old = u
            for i in range(len(W), len(v) - 3):
                if not R[i] or any(p != old for _, p in R[i]):
                    break
                s = lookup.get(R[i][-1][0])
                if s is None or s > labels[-1] or not labels[-1]:
                    break
                labels.append(s)
                old = i
            else:
                result, z = pair(x, labels)
                if z == y:
                    return result
    first = names.predict(y)
    _need(invert(first) == y, "未能按弱降旧名直接读回")
    return first


def coefficients(x, q, s):
    """已在第 x 列付 K_q，下面继续付 K_s。返回同名段数字的二项式系数。"""
    _need(
        all(type(k) is int for k in (x, q, s)) and 0 < s <= q < x, "要求 0 < s ≤ q < x"
    )
    pos, (W, u, a), _ = double._positions(_chain(x), (1,), q)
    raw = _decode(W)
    _, profiles = wy._unpack(raw + (1,), False)
    p = profiles[u]
    h = wy.extend(wy.extend((), a, 1), pos[s], 0)
    _need(
        h in p.available and all(not wy.degree(k) for k in p.available if k <= h),
        "目标行不在纯低标初段",
    )
    r = p.available.index(h)
    weights = tuple(b - a0 for b, a0 in zip(p.sums[:r], (0,) + p.sums))
    return (p.value,) + weights + (1,)


def repeat_digit(x, q, s, n):
    """第 x 列付 K_q，此后连续付 K_s，直接算其中第 n 个实数字，n 从 1 开始。"""
    from math import comb

    _need(type(n) is int and n >= 1, "重复编号从 1 开始")
    return sum(comb(n + j - 1, j) * v for j, v in enumerate(coefficients(x, q, s)))
