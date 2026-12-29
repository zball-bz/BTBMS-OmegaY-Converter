"""在 K_q 的实点上直接读写多父的裸和 J₁ 子树。见 j_named_relative.md。"""

from full import weak_y as wy
from full.embedding import bt_standard
from full.normal_y import normalize
from low.native_bt import _copy

from . import j_mixed_names as names
from . import j_named_child as child
from . import j_named_forest as forest
from . import mixed_parents as mp
from .j_named_column import _primed
from .j_prices import _decode
from .j_trees import price
from .reverse_open import _need


def _cost(W, x, base, start, d):
    for h, _ in W[x]:
        if len(h) > 2 or wy.degree(h):
            continue
        a = wy.root(h)
        if a <= start:
            continue
        if d and (a < base or child._role(W, x, a) < d):
            continue
        return a
    return x


def _mark(f, chosen, a, d):
    """在要写的最后一笔允许以零结束，仍保留该笔本身所选的次数。"""
    out = []
    for i, g, c in f:
        if i in chosen:
            j = chosen[i]
            p, _, word = g[j]
            if word[0] <= d:
                part = ()
                if j or len(word) == 1:
                    part += (mp.Fee(p, a, word[0]),)
                if len(word) > 1:
                    part += (mp.Fee(p, None, word[1:]),)
                g = g[:j] + part + g[j + 1 :]
        out.append(mp.Tree(i, g, _mark(c, chosen, a, d)))
    return tuple(out)


def _write(wr, x, xb, f, start, base):
    if not f:
        return None
    if not any(any(entry.anchor is None for entry in u.groups) for u in f):
        j = next((i for i, t in enumerate(f) if t.groups[0].anchor == 0), len(f))
        due = wr.tokens(x, 0, f[:j], {}) if j else None
        if j < len(f):
            if due and due[0] >= x:
                wr.root(*due)
            due = wr.tokens(xb, 0, f[j:], {})
        return due
    chosen, (d, t, j) = mp._scan(0, f)
    W = wr.W
    if (
        not d
        and mp._last(f).x == t.x
        and j + 1 == len(t.groups)
        and len(t.groups[j].value) == 1
        and _cost(W, x, base, start, 0) == _cost(W, x, base, start, 1)
    ):
        t = next(u for u in mp._walk(f) if u.x in chosen)
        j = chosen[t.x]
        d = t.groups[j].value[0]
    a = _cost(W, x, base, start, d)
    if a == x:
        return wr.run(x, 0, f, {0: x})
    ready = _primed(W, x, a) if d else a < base or not child._role(W, x, a)
    if not ready:
        stop = len(W)
        probe, last = mp._cut(f, t.x, j, a)
        due = _write(wr, x, xb, probe, start, base)
        _need(due is None, "探测处还有未结项")
        if last:
            return (a, d) if d else None
        m = wr.renew(a, d)
        wr.W = list(forest._transport(wr.W, a, m, stop))
        x += m - a
        xb += m - a
    marked = _mark(f, chosen, a, d)
    return _write(wr, x, xb, marked, a, base)


def _inside(t):
    _need(
        len(t) > 1
        and not t[0]
        and all(
            c and all(h in ((), price(1, i)) for _, h in c)
            for i, c in enumerate(t[1:], 1)
        )
        and bt_standard(t),
        "需要只有裸和 J₁ 的单根标准子树",
    )


def _encode(b, levels, q, t):
    higher = t[1] != ((0, ()),)
    W, x, a = child._seat(b, levels, q, int(higher))
    xb = child._seat(b, levels, q, 0)[1] if higher else x
    wr = mp._Writer(False, None)
    wr.W = W
    due = _write(wr, x, xb, mp._forest(t), 0, a)
    if due:
        wr.root(*due)
    return normalize(_decode(wr.W))


def pair(b, n, q, t):
    """将 t 的逻辑根放在 K_q 的宿主列上。"""
    _need(
        type(n) is int and n >= 0 and type(q) is int and q > 0, "要求非负笔数及正旧名"
    )
    _inside(t)
    levels = (1,) * (n + 1)
    parent = forest._parent(tuple(b), levels, q)
    goal = forest._pack(parent, t)
    _need(bt_standard(goal), "拼接后的 BT 式不标准")
    y = _encode(b, levels, q, t)
    _need(wy.standard(y), "所得 Y 不标准")
    return goal, y


def invert(goal):
    goal = tuple(goal)
    _need(len(goal) > 2 and bt_standard(goal), "需要标准的非平凡 BT 表")
    x = len(goal) - 1
    while x and goal[x] and all(h in ((), price(1, x)) for _, h in goal[x]):
        x -= 1
    _need(0 < x < len(goal) - 1 and goal[x], "没有正早名后的子树")
    h = goal[x][-1][1]
    _need(len(h) == 1 and len(h[0]) == 2, "没有找到早名")
    q = h[0][1][0]
    b, levels = names._upper(goal[: x + 1], 1)
    _need(
        levels[0] == 1 and all(p >= x for c in goal[x + 1 :] for p, _ in c),
        "有外名或次数过高",
    )
    t = ((),) + _copy(goal[x + 1 :], x, -x)
    result, y = pair(b, len(levels) - 1, q, t)
    _need(result == goal, "父表复写不合")
    return y


def _reconstruct(y, b, levels, q):
    rd = mp._Reader(y, None)
    _need(rd.y == y, "上盖此前有要重新展开的合并列")
    R = rd.rows
    _need(R[-1], "末列不能为空根")
    W, x0, a = child._seat(b, levels, q, 1)
    _, xb0, _ = child._seat(b, levels, q, 0)
    header = normalize(_decode(W))
    first = a + len(header) - len(W)
    for end in range(len(y) - 1, len(header) - 1, -1):
        x = end - len(W) + x0
        xb = end - len(W) + xb0
        if not R[end] or R[end][0][1] != x or min(x, xb, first) <= 0:
            continue
        anchors = {0: 0}
        for h, _ in R[x]:
            r = wy.root(h)
            if not r or len(h) > 2 or wy.degree(h):
                continue
            on = r >= first and (
                _primed(R, x, r) or R[-1][-1] == (wy.extend((), r, 1), r)
            )
            anchors[r] = int(on)
        try:
            part = []
            due = None
            for p in dict.fromkeys((x, xb)):
                i = next((j for j, u in enumerate(rd.ch[p]) if u >= end), None)
                if i is not None:
                    group, due = rd.run(p, anchors, {x: 0, xb: 0}, i)
                    part += group
            if due and R[-1][-1] != (wy.extend((), due[0], 1), due[0]):
                mp._release(part, due, 0)
            for r, level in reversed(anchors.items()):
                if r:
                    part = mp._restore(part, r, level)
            t = mp._canonical(mp._plain(part))
            if len(t) > 1:
                yield t
        except (ValueError, IndexError, ArithmeticError, KeyError):
            continue


def predict(y):
    """从 Y 的实际行父找子树入口，逆序撤掉早先的收费层并复写。"""
    y = tuple(y)
    _need(len(y) > 4 and wy.standard(y), "需要带有完整末段的标准 Y")
    for b, levels, q in forest._possible(y):
        try:
            for t in _reconstruct(y, b, levels, q):
                result = forest._pack(names._make(b, levels, q), t)
                if bt_standard(result) and invert(result) == y:
                    return result
        except (ValueError, ArithmeticError, IndexError, KeyError):
            continue
    return forest.predict(y)
