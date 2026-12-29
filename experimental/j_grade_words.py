"""混合正次数树的末列可换成任意一串弱降正次费用。见 j_grade_words.md。"""

from full import weak_y as wy
from full.embedding import bt_standard

from . import graded_trees as graded
from .chain_probe import _delta
from .j_mixed_rows import _write
from .j_trees import price
from .reverse_open import _need


def _positive(b):
    _need(
        b and b[0] == () and all(len(c) == 1 and c[0][1] for c in b[1:]),
        "需要单根、各笔正次的树",
    )
    graded.shape(b)


def _parse(t):
    _need(len(t) >= 2 and t[-1], "要求非空末列")
    x = len(t) - 1
    p = t[-1][0][0]
    levels = []
    for k, (q, h) in enumerate(t[-1], 1):
        d = len(h)
        _need(p == q and d >= 1, "末列须向同父付正次费用")
        _need(not levels or levels[-1] >= d, "次数不应增加")
        _need(
            h == (price(d, x) if k == len(t[-1]) else _delta(x) * d),
            "末列应先付若干笔双宿主串，再付一个 J 高度",
        )
        levels.append(d)
    b = t[:-1] + (((p, price(levels[0] + 1, x)),),)
    _positive(b)
    return b, tuple(levels)


def _assemble(b, levels):
    x = len(b) - 1
    p = b[-1][0][0]
    c = tuple((p, _delta(x) * k) for k in levels[:-1]) + ((p, price(levels[-1], x)),)
    return b[:-1] + (c,)


def _generate(b, levels):
    y = graded.invert(b)
    root = b[-1][0][0] == 0
    i = 0
    while i + 1 < len(levels):
        k = i + 1
        while k + 1 < len(levels) and levels[k] == levels[i]:
            k += 1
        e = levels[k] + int(k + 1 < len(levels))
        y = _write(y, k - i, root, e)
        i = k
    return y


def _jump(y):
    rows = wy.rows(y)
    for i in range(1, len(y) - 1):
        if not rows[i]:
            continue
        h, a = rows[i][-1]
        if y[i + 1] <= 2 * y[i] - y[a] - 1 or wy.root(h) != a or wy.degree(h) < 1:
            continue
        if all(p == a for g, p in rows[i]):
            return i
    return None


def _cover(t, y):
    """第一条不小于 y 的原生支，利用每一份的准确宽度定上界。"""
    a = wy.cut(t)[-1]
    w = len(t) - 1 - a
    lo = 0
    hi = max(1, (len(y) - len(t) + 1) // w + 1)
    _need(wy.step(t, 0) < y <= wy.step(t, hi), "不在预期的上盖区间")
    while lo + 1 < hi:
        m = (lo + hi) // 2
        if wy.step(t, m) < y:
            lo = m
        else:
            hi = m
    return hi


def _read(b, t, y):
    d = len(b[-1][0][1]) - 1
    root = not b[-1][0][0]
    a = wy.cut(t)[-1]
    guard = not root and wy.rows(t)[-2][-1][0] != wy.extend((), a, 0)
    out = []
    while d:
        n = _cover(t, y) - int(not guard)
        _need(n >= 1, "缺少双宿主费用")
        out.extend([d] * n)
        probe = _write(t, n, root, d)
        i = len(probe) - 1
        _need(len(y) > i and probe[:i] == y[:i], "首段与原生支不同")
        e = d + y[i] - probe[i]
        _need(1 <= e <= d, "读得的剩余次数越界")
        if i + 1 == len(y):
            return tuple(out) + (e,)
        _need(e < d, "次数没有严格下降")
        t = probe[:i] + (y[i] + 1,)
        d = e
        guard = False
    raise ValueError("末段没有正次数")


def invert(t, *, check=True):
    """由 BT 式直接编写 Y 词。"""
    if check:
        _need(bt_standard(t), "需要上界以内的标准 BT 项")
    if len(t) < 2 or len(t[-1]) == 1:
        _positive(t)
        return graded.invert(t, check=check)
    b, levels = _parse(t)
    y = _generate(b, levels)
    if check:
        _need(wy.standard(y), "Y 结果未通过标准性")
    return y


def predict(y, *, check=True, max_nodes=None):
    """在子语言内由第一个过高孩子定位末列，逐批重建次数。"""
    y = tuple(y)
    if check:
        _need(wy.standard(y), "需要标准 Y 词")
    i = _jump(y)
    if i is None:
        t = graded.predict(y, check=check, max_nodes=max_nodes)
        _positive(t)
        return t
    u = y[:i] + (y[i] + 1,)
    b = graded.predict(u, check=check, max_nodes=max_nodes)
    _positive(b)
    top = len(b[-1][0][1])
    _need(top >= 2, "末次数过低")
    levels = _read(b, u, y)
    t = _assemble(b, levels)
    _need(_generate(b, levels) == y, "按读到的次数重新编码不一致")
    if check:
        _need(bt_standard(t), "BT 结果未通过标准性")
    return t
