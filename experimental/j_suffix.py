"""给已有树码追加一段 L、J 或裸的终端词。入口见 j_suffix.md。"""

from full import weak_y as wy
from full.embedding import bt_standard

from . import graded_trees as default
from .chain_probe import _delta
from .j_grade_caps import _cap
from .j_grade_words import _cover, _jump
from .j_mixed_rows import _write
from .j_prices import _decode
from .j_trees import price
from .reverse_open import _need


def _mode(top, u):
    p, h = top[-1][-1]
    d = len(h)
    _need(d >= 2 and h == price(d, len(top) - 1), "上盖末笔不是至少二次的 J")
    rows = wy.rows(u)
    h0, a = rows[-1][-1]
    _need(
        h0 == wy.extend((), a, d) and all(q == a for _, q in rows[-1]),
        "上盖没有相应的自由直付终点",
    )
    low = wy.extend((), a, 0)
    root = (
        top[-1][0][0] == 0
        or a + 2 == len(u)
        or not rows[-2]
        or rows[-2][0][1] <= a
        or not any(g == low for g, _ in rows[-2])
    )
    return root, not root and rows[-2][-1][0] != low


def _attach(top, levels, mode):
    x = len(top) - 1
    p = top[-1][-1][0]
    slots = tuple((p, _delta(x) * d) for d in levels)
    if mode == "J":
        slots = slots[:-1] + ((p, price(levels[-1], x)),)
    return top[:-1] + (top[-1][:-1] + slots,)


def _pay(top, y, root):
    # 换父到空根以后，最后一个裸的实父回到 λ 本身，和末笔有价时不同。
    if not root and top[-1][-1][0] == 0:
        W = list(wy.rows(y))
        h, _ = W[-1][-1]
        W[-1] = W[-1][:-1] + ((h, wy.root(h)),)
        return _decode(W)
    return y


def _generate(top, u, levels, mode):
    root, _ = _mode(top, u)
    bare = levels.count(0)
    ready = levels[: len(levels) - bare] + (1,) if bare else levels
    i = 0
    while i < len(ready):
        j = i + 1
        while j < len(ready) and ready[j] == ready[i]:
            j += 1
        if j == len(ready):
            if mode == "L" and not bare:
                return _cap(u, root, j - i)
            u = _write(u, j - i - 1, root, ready[i]) if j > i + 1 else None
            _need(u is not None, "末组不应为空")
            break
        target = ready[j] + int(j + 1 < len(ready) or mode == "L" and not bare)
        u = _write(u, j - i, root, target)
        if target == ready[j]:
            break
        i = j
    if not bare:
        return u
    width = len(u) - 1 - wy.cut(u)[-1]
    length = len(u) - 1 + (bare - 1) * width + int(root)
    return _pay(top, wy.step(u, bare - 1 + int(root))[:length], root)


def _read(top, u, y):
    root, guard = _mode(top, u)
    d = len(top[-1][-1][1]) - 1
    out = ()
    while d:
        h = _cover(u, y)
        w = len(u) - 1 - wy.cut(u)[-1]
        m = h - int(root and w == 1)
        if m > 0 and _cap(u, root, m) == y:
            return out + (d,) * m, "L"
        if not root and not guard and _pay(top, wy.step(u, h), root) == y:
            return out + (d,) * h + (0,), "L"
        n = h - int(not guard)
        _need(n > 0, "批长不足")
        out += (d,) * n
        q = _write(u, n, root, d)
        j = len(q) - 1
        if not root and _pay(top, q[:j], root) == y:
            return out + (0,), "L"
        _need(y[:j] == q[:j], "批首不匹配")
        low = q[:j] + (q[j] - d + 1,)
        if y < low:
            k, r = divmod(len(y) - j - int(root), j - wy.cut(low)[-1])
            _need(k >= 0 and not r, "末尾不是整数份")
            return out + (0,) * (k + 1), "L"
        f = y[j] + d - q[j]
        _need(1 <= f <= d, "费用次数不在此层")
        if j + 1 == len(y):
            return out + (f,), "J"
        _need(f < d, "次数没有下降")
        u = y[:j] + (y[j] + 1,)
        d = f
        guard = False
    raise ValueError("未读到末列")


def invert(t, *, base=default.invert):
    """base 是树码的 BT 到 Y 函数。"""
    _need(bt_standard(t), "输入不在真正标准域")
    if not t or not t[-1]:
        return base(t)
    x = len(t) - 1
    c = t[-1]
    start = next(
        (j for j, (_, h) in enumerate(c) if h and h == _delta(x) * len(h)), len(c)
    )
    if start == len(c):
        return base(t)
    p = c[start][0]
    _need(all(a == p for a, h in c[start:]), "新增费用须同父")
    suffix = c[start:]
    levels = tuple(len(h) for a, h in suffix)
    _need(all(k >= r for k, r in zip(levels, levels[1:])), "末列剩余次数不降")
    mode = "J" if suffix[-1][1] and suffix[-1][1] == price(levels[-1], x) else "L"
    top = t[:-1] + (c[:start] + ((p, price(levels[0] + 1, x)),),)
    _need(_attach(top, levels, mode) == t and bt_standard(top), "末列字形或上盖不合法")
    y = _generate(top, base(top), levels, mode)
    _need(wy.standard(y), "生成词不是原生标准词")
    return y


def predict(y, *, base=default.predict):
    """base 是树码的 Y 到 BT 函数，须与 invert 使用的底层算法相配。"""
    y = tuple(y)
    _need(wy.standard(y), "输入不是标准 Y 词")
    i = _jump(y)
    if i is None:
        return base(y)
    u = y[:i] + (y[i] + 1,)
    t = base(u)
    levels, mode = _read(t, u, y)
    result = _attach(t, levels, mode)
    _need(_generate(t, u, levels, mode) == y and bt_standard(result), "反读校验失败")
    return result
