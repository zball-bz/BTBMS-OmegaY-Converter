"""混合正次数树上，允许任意弱降正次词以双宿主列或若干裸结束。见 j_grade_caps.md。"""

from full import weak_y as wy
from full.embedding import bt_standard

from . import graded_trees as graded
from . import j_grade_words as ordinary
from .chain_probe import _delta, _direct
from .j_exterior import _mixed
from .j_mixed_rows import _write
from .j_prices import _decode
from .j_trees import price
from .reverse_open import _need


def _cap(y, root, m):
    """以 m 笔本档双宿主收费结束。"""
    h, a = wy.rows(y)[-1][-1]
    w = len(y) - 1 - a
    d = wy.degree(h) - 1
    u = a + (m - 1) * w
    g = wy.extend((), u, d)
    if root:
        W = list(wy.rows(wy.step(y, m - 1)))
        _direct(W, u, g)
    else:
        v = wy.step(y, m)
        W = list(wy.rows(v))
        lev = wy.extend((), u + w, 0)
        j = next((j for j, (b, p) in enumerate(W[-1]) if b == g), None)
        k = next((k for k, (b, p) in enumerate(W[-1]) if b == lev), None)
        _need(j is not None and k is not None and j < k, "末列缺少先高后低的两枚实标")
        row = W[-1][: j + 1]
        if k + 1 < len(W[-1]):
            W[-1] = wy.rows(v[:-1] + (v[-1] - 1,))[-1]
            W.append(row)
        else:
            W[-1] = row
    x = len(W) - 1
    _direct(W, x, g)
    if 2 not in y[1:]:
        # 空根上没有分列的 2。先写一裸孩子，再从空根复制到新锚 2。
        p = _decode(W)
        width = len(p) + 1
        lifted = wy.step(p + (p[-1] + 1, 3), 1, check=False)
        W = list(wy.rows(lifted[:-1]))
        x += width
    return _mixed(W, x)


def _assemble(top, levels):
    x = len(top) - 1
    p = top[x][0][0]
    return top[:-1] + (tuple((p, _delta(x) * i) for i in levels),)


def _make(top, levels):
    root = top[-1][0][0] == 0
    if not levels[-1]:
        n = levels.index(0)
        bare = len(levels) - n
        v = ordinary._generate(top, tuple(levels[:n]) + (1,))
        w = len(v) - 1 - wy.cut(v)[-1]
        end = len(v) - 1 + (bare - 1) * w + int(root)
        return wy.step(v, bare - 1 + int(root))[:end]
    y = graded.invert(top)
    j = 0
    while True:
        k = j + 1
        while k < len(levels) and levels[k] == levels[j]:
            k += 1
        if k == len(levels):
            return _cap(y, root, k - j)
        y = _write(y, k - j, root, levels[k] + 1)
        j = k


def invert(t, *, check=True):
    """直接读同父末列。以 J 收尾或只有一笔 J 时取正次数树码。"""
    if check:
        _need(bt_standard(t), "要求原生标准 BT 输入")
    if len(t) < 2 or not t[-1]:
        return ordinary.invert(t, check=check)
    x = len(t) - 1
    p, h = t[-1][-1]
    if (h and h[-1:] != _delta(x)) or not t[-1][0][1]:
        return ordinary.invert(t, check=check)
    levels = []
    for q, g in t[-1]:
        _need(q == p and g == _delta(x) * len(g), "末列不是同父的纯双宿主串")
        _need(not levels or levels[-1] >= len(g), "费用次数应当弱降")
        levels.append(len(g))
    top = t[:-1] + (((p, price(levels[0] + 1, x)),),)
    ordinary._positive(top)
    y = _make(top, levels)
    if check:
        _need(wy.standard(y), "结果未通过 Y 标准性")
    return y


def predict(y, *, check=True, max_nodes=None):
    """在首个过高孩子处恢复上盖。每组多验一个可能的全双宿主终点。"""
    y = tuple(y)
    if check:
        _need(wy.standard(y), "要求原生标准 Y 输入")
    cut = ordinary._jump(y)
    if cut is None:
        return ordinary.predict(y, check=check, max_nodes=max_nodes)
    u = y[:cut] + (y[cut] + 1,)
    top = graded.predict(u, max_nodes=max_nodes)
    ordinary._positive(top)
    root = top[-1][0][0] == 0
    d = len(top[-1][0][1]) - 1
    guard = not root and wy.rows(u)[-2][-1][0] != wy.extend((), wy.cut(u)[-1], 0)
    levels = []
    while d > 0:
        h = ordinary._cover(u, y)
        w = len(u) - 1 - wy.cut(u)[-1]
        m = h - int(root and w == 1)
        if m >= 1 and _cap(u, root, m) == y:
            levels.extend([d] * m)
            t = _assemble(top, levels)
            if check:
                _need(bt_standard(t), "回读结果未通过 BT 标准性")
                _need(_make(top, levels) == y, "末列字面回读不符")
            return t
        if not root and not guard and y == wy.step(u, h):
            levels.extend([d] * h + [0])
            t = _assemble(top, levels)
            if check:
                _need(bt_standard(t) and _make(top, levels) == y, "末裸的原生回读失败")
            return t
        n = h - int(not guard)
        _need(n >= 1, "还原的批长不足")
        v = _write(u, n, root, d)
        j = len(v) - 1
        _need(j <= len(y) and v[:j] == y[:j], "前段与原生支不一致")
        low = v[:j] + (v[j] + 1 - d,)
        if y < low:
            period = j - wy.cut(low)[-1]
            q, r = divmod(len(y) - j - int(root), period)
            _need(r == 0 and q >= 0, "裸槽数量与末周期不符")
            levels.extend([d] * n + [0] * (q + 1))
            t = _assemble(top, levels)
            _need(_make(top, levels) == y, "末裸的原生回读失败")
            if check:
                _need(bt_standard(t), "末裸的父表不标准")
            return t
        if j + 1 == len(y):
            return ordinary.predict(y, check=check, max_nodes=max_nodes)
        e = d + y[j] - v[j]
        _need(1 <= e < d, "下一组的次数不合法")
        levels.extend([d] * n)
        u = v[:j] + (y[j] + 1,)
        d = e
        guard = False
    raise ValueError("没有识别出合法的末列")
