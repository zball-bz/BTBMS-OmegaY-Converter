"""纯树末列含多个 K_q 时的反编译候选。见 j_exterior.md。"""

from full import weak_y as wy
from full.embedding import bt_standard
from full.normal_y import normalize
from low.native_bt import _copy

from .chain_probe import _delta, _direct
from .j_forest import _block, _charge, _code, _levels
from .j_prices import (
    _auxiliary,
    _body,
    _decode,
    _inside,
    _rows,
    last_prices,
)
from .j_prices import inverse as closed_inverse
from .reverse_all import successor
from .reverse_open import _need
from .shift_y import concatenate, following


def _path(b):
    path = [b[-1][0][0]]
    while path[-1]:
        path.append(b[path[-1]][0][0])
    return path[::-1]


def _mixed(W, p):
    _auxiliary(W)
    i = len(W) - 1
    h = successor(W[i], i, ())
    W.append(((h, i), (successor(W[p], p, h), p)))
    return _decode(W)


def _copy_once(W, a):
    """临时在 a 直付到一次标，取一份实展开，末列保留前两行。"""
    delta = len(W) - a
    _direct(W, a, wy.extend((), a, 1))
    v = wy.step(_decode(W), 1, check=False)
    U = list(wy.rows(v, check=False))
    _need(len(U[-1]) >= 2, "复制后的混合点没有第二行")
    U[-1] = U[-1][:2]
    return _decode(U), delta


def _early(levels, base, n, q):
    if not q:
        return base
    d = levels[q - 1]
    target = 9 if d == 1 else _block(d)[2]
    y = _code(levels)
    return max(k for k in range(4, len(y) - 2) if y[k] == target) + (n + 1) * (
        len(y) - 4
    )


def _charge_name(x, q):
    return (((x, ()), (q, ())),)


def _raw(b, levels, n, names, bodies, bare):
    path = _path(b)
    p = path[-1]
    head = names[0]
    next_name = (path + [None])[path.index(head) + 1]
    basic = max(levels) == 1
    a = 1 if basic else 3
    width = len(levels) if basic else len(_code(levels)) - 4

    if len(names) == 1 and len(path) > 1 and head == path[-2] and not bodies and bare:
        # 上一层的早名已能直接落在同父叶的最后 d 个数字里。
        y = _code(levels)
        d = levels[-1]
        delta = _block(d)[2] - y[-2]
        if bare == 1 and delta <= d:
            v = wy.step(y, n)
            if delta == d:
                return v
            return v[:-1] + (v[-1] - 1, v[-1] + delta - d)
        if not delta and bare > 1:
            v = wy.step(wy.step(y, n), bare)
            R = list(wy.rows(v))
            R[-1] = R[-1][:-1]
            return _decode(R)

    if len(names) == 1 and head == p and not bodies and bare == 1:
        W, u, _ = _rows(levels, p, n, p)
        _mixed(W, u if p else a + n * width)
        image, _ = _copy_once(W, a)
        return image + (image[-2],)

    W, _, _ = _rows(levels, p, n, next_name)
    coords = {q: _early(levels, a, n, q) for q in path if q}
    coords[0] = a + (n + int(bool(p))) * width
    for k, q in enumerate(names[1:], 1):
        final = k + 1 == len(names) and not bodies and not bare
        v = _mixed(W, a if final and not q else coords[q])
        if final:
            return v
        if k == 1:
            v, delta = _copy_once(W, a)
            coords = {u: i + delta for u, i in coords.items()}
        D, c = following(v[:-2], v[-2])
        W = list(wy.rows(v + D, check=False))
        if k + 1 == len(names):
            probe = W.copy()
            _auxiliary(probe)
            _need(_decode(probe)[-1] == c, "新主列的下一基数与旧接缝不符")

    _auxiliary(W)
    template = _decode(W)
    raw = concatenate(template[:-1], template[-1], bodies + (((),) if bare else ()))
    if not bare:
        return raw
    if head == p or head != path[-2]:
        return wy.step(raw, bare - 1, check=False)
    g = wy.rows(raw, check=False)[-1][-1][0]
    w = len(wy.step(raw, 1, check=False)) - len(raw) + 1
    v = wy.step(raw, bare, check=False)[: len(raw) + (bare - 1) * w]
    U = list(wy.rows(v, check=False))
    U[-1] = tuple((h, t) for h, t in U[-1] if h < g)
    _need(U[-1], "最后接缝经截断后不应为空")
    return _decode(U)


def named_list(b, n, names, insides=(), bare=0, *, words=None):
    """末列次序为 Δ×n、弱降 K 早名、闭附高、若干裸。返回 BT 式和候选标准 Y。"""
    _need(bt_standard(b) and len(b) >= 2, "须给真正的纯 J 树上盖")
    _need(
        type(n) is int and n >= 0 and type(bare) is int and bare >= 0,
        "计数应为非负整数",
    )
    levels = _levels(b)
    x = len(levels)
    path = _path(b)
    names = tuple(names)
    insides = tuple(insides)
    _need(
        names and all(type(q) is int and q in path for q in names),
        "要有至少一个合法早名",
    )
    _need(all(s >= t for s, t in zip(names, names[1:])), "旧名应弱降")
    if words is None:
        words = tuple(inverse(t) for t in insides)
    words = tuple(words)
    _need(len(words) == len(insides), "内部 Y 代表个数不符")
    slots = [_delta(x)] * n + [_charge_name(x, q) for q in names]
    for t in insides:
        _need(t and bt_standard(t), "闭附高内部应为非空标准森林")
        slots.append(tuple(c or ((x, ()),) for c in _copy(t, 0, x + 1)))
    goal = b[:-1] + (tuple((path[-1], h) for h in slots + [()] * bare),)
    _need(bt_standard(goal), "本位不许可这串费用")
    if len(names) == 1 and not insides and not bare:
        return last_prices(b, n, names[0])
    bodies = tuple(_body(t, z) for t, z in zip(insides, words))
    raw = _raw(b, levels, n, names, bodies, bare)
    return goal, normalize(raw)


def inverse(t):
    """识别本篇范围内的末列，包括闭附高内部的递归形式。"""
    _need(bt_standard(t), "不是上界以下的标准 BT 式")
    if len(t) < 2 or not t[-1]:
        return closed_inverse(t)
    x = len(t) - 1
    c = t[-1]
    p = c[0][0]
    if any(q != p for q, _ in c):
        return closed_inverse(t)
    n = 0
    while n < len(c) and c[n][1] == _delta(x):
        n += 1
    names = []
    for _, h in c[n:]:
        if len(h) != 1 or len(h[0]) != 2 or h[0][0] != (x, ()) or h[0][1][1]:
            break
        names.append(h[0][1][0])
    if not names:
        return closed_inverse(t)
    end = len(c)
    while end > n + len(names) and not c[end - 1][1]:
        end -= 1
    inside = tuple(_inside(h, x) for _, h in c[n + len(names) : end])
    top = t[:-1] + (_charge(x, p),)
    return named_list(top, n, names, inside, len(c) - end)[1]
