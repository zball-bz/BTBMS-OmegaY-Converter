"""末段连续两个含早名的宿主，旧名可不同。见 j_two_names.md。"""

from full import weak_y as wy
from full.embedding import bt_standard
from full.normal_y import normalize

from . import j_mixed_names as names
from . import j_named_child as child
from . import j_named_forest as forest
from .chain_probe import _direct
from .j_exterior import _copy_once, _mixed, _path
from .j_grade_names import _crop
from .j_mixed_rows import _write
from .j_named_column import _primed
from .j_prices import _decode
from .reverse_open import _need


def _add(t, s):
    x = len(t)
    return t + (((x - 1, (((x, ()), (s, ())),)),),)


def _positions(b, levels, q):
    """追踪旧名原来的逻辑位置。付款使用的临时父不会改变旧名本身。"""
    u, pos = names._locate(b)
    a = wy.rows(u, check=False)[-1][-1][1]
    w = len(u) - 1 - a
    W, dest = names._open(b, levels, q)
    g = W[-1][-1][0]
    t = wy.root(g)
    exposed = dest > t and W[-2] and W[-2][-1][0] == wy.extend(g, dest, 0)
    coords = {k: r + len(levels) * w if r > a else r for k, r in pos.items()}
    if not exposed:
        if q == b[-1][-1][0] and dest < t:
            dest = t
        _mixed(W, dest)
        old = wy.root(W[-1][1][0])
        try:
            _, delta = _copy_once(W.copy(), old)
            coords = {k: r + delta if r > old else r for k, r in coords.items()}
        except ValueError:
            pass
    low = child._seat(b, levels, q, 1)
    high = child._seat(b, levels, q, 2)
    coords[len(b) - 1] = low[1]
    return coords, low, high


def _next(b, levels, q, s):
    pos, low, high = _positions(b, levels, q)
    _need(s in pos, "第二个旧名没有实际坐标")
    dest = pos[s]
    W, x, a = high
    r = child._earliest(W, x, a, 2)
    if r != x:
        # 较早的二次锚可以独立承担这一笔。借一次原生展开恢复复合地址。
        _direct(W, x, wy.extend((), r, 0))
        _direct(W, r, wy.extend((), r, 2))
        u = _decode(W)
        w = len(u) - 1 - r
        g = wy.extend((), r, 1)
        if dest <= r:
            z = _write(u, 0, False, 1)
            return list(wy.rows(z, check=False)), dest
        dest += w
        v = wy.step(u, 1, check=False)
        own = s == len(b) - 1
        stop = g if own else wy.extend(g, dest, 0)
        rows = _crop(v, stop, wy.extend((), r + w, 0))
        if not own:
            _direct(rows, dest, g)
        return rows, dest

    W, x, a = low
    for h, _ in W[x]:
        r = wy.root(h)
        if len(h) != 2 or wy.degree(h) or r < a:
            continue
        if not child._role(W, x, r) or _primed(W, x, r):
            continue
        g = wy.extend((), r, 1)
        if dest <= r:
            _direct(W, x, h)
            _direct(W, r, g)
            return W, dest
        if s > q and len(levels) == 1:
            continue
        # 可能漏过目标旧名，按第一个不早于它的可用复合地址截取。
        eta = next(
            (
                v
                for v, _ in W[x]
                if v[:-2] == g[:-1] and not wy.degree(v) and wy.root(v) >= dest
            ),
            None,
        )
        if eta is not None:
            _direct(W, x, eta)
            _direct(W, wy.root(eta), g)
            return W, dest
        if any(v == g for v, _ in W[x]):
            _direct(W, x, g)
            return W, dest
    W, x, _ = high
    _direct(W, x, wy.extend((), x, 1))
    return W, dest


def _encode(b, levels, q, s):
    W, dest = _next(b, levels, q, s)
    return normalize(_mixed(W, dest))


def pair(b, n, q, s):
    """q 为正早名，s 可以是 0，也可以引用 q 所在的宿主。"""
    _need(
        type(n) is int and n >= 0 and type(q) is int and q > 0,
        "只取非负计数和正的第一个旧名",
    )
    levels = (1,) * (n + 1)
    t = forest._parent(tuple(b), levels, q)
    _need(type(s) is int and s in _path(t) + [len(t) - 1], "第二个旧名不在首父链上")
    goal = _add(t, s)
    _need(bt_standard(goal), "两个旧名在此处不能相接")
    y = _encode(b, levels, q, s)
    _need(wy.standard(y), "所得 Y 未通过原生标准性")
    return goal, y


def invert(t):
    t = tuple(t)
    x = len(t) - 1
    _need(
        x > 1 and len(t[-1]) == 1 and t[-2] and bt_standard(t), "需要末列单笔的标准式"
    )
    p, h = t[-1][0]
    g = t[-2][-1][1]
    _need(
        p == x - 1 and len(h) == len(g) == 1 and len(h[0]) == len(g[0]) == 2,
        "末两列的单早名结构不符",
    )
    q, s = g[0][1][0], h[0][1][0]
    b, levels = names._upper(t[:-1], 1)
    result, y = pair(b, len(levels) - 1, q, s)
    _need(result == t, "两个旧名的位置复写不符")
    return y


def predict(y):
    """从已有的实体或截短入口识别第一段，再按首父链逐个核对末名。"""
    y = tuple(y)
    _need(len(y) > 4 and wy.standard(y), "需要带完整末段的标准 Y")
    for b, levels, q in forest._possible(y):
        t = names._make(b, levels, q)
        for s in _path(t) + [len(t) - 1]:
            try:
                goal = _add(t, s)
                if bt_standard(goal) and invert(goal) == y:
                    return goal
            except (ValueError, ArithmeticError, IndexError, KeyError):
                continue
    raise ValueError("没有可完整复写的两处早名")
