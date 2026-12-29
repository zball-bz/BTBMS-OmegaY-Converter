"""在 K_q 的实点上直接读写多父的裸和 J_d 子树。见 j_relative_powers.md。"""

from full import weak_y as wy
from full.embedding import bt_standard
from full.normal_y import normalize
from low.native_bt import _copy

from . import j_mixed_names as names
from . import j_named_child as child
from . import j_named_forest as forest
from . import j_named_relative as earlier
from . import mixed_parents as mp
from .j_prices import _decode
from .j_trees import price
from .reverse_open import _need


def _cost(W, x, base, start, d):
    for h, p in W[x]:
        if len(h) > 2 or wy.degree(h) > 0:
            continue
        a = wy.root(h)
        if a <= start:
            continue
        if d and (a < base or child._role(W, x, a) < d):
            continue
        return a
    return x


def _mark(f, chosen, q, d):
    out = []
    for i, g, c in f:
        if i in chosen:
            j = chosen[i]
            p, _, word = g[j]
            if word[0] in (0, d):
                part = ()
                if j or len(word) == 1:
                    part += (mp.Fee(p, q, word[0]),)
                if len(word) > 1:
                    part += (mp.Fee(p, None, word[1:]),)
                g = g[:j] + part + g[j + 1 :]
        out.append(mp.Tree(i, g, _mark(c, chosen, q, d)))
    return tuple(out)


def _primed(W, x, a, d):
    u = x
    while W[u][0][1] > a:
        u = W[u][0][1]
    return (
        wy.degree(W[u][-1][0]) == d
        and u + 1 < len(W)
        and W[u + 1][0][1] == u
        and W[u + 1][1:] == W[u][1:-1]
    )


def _relative(
    wr,
    x,
    xb,
    r,
    f,
    start,
    base,
    pos,
):
    xs = x - wr.seat_gap
    if not f:
        return None

    pos = {**pos, r: x}
    if not any(any(t.anchor is None for t in u.groups) for u in f):
        j = next((i for i, z in enumerate(f) if z.groups[0].anchor == 0), len(f))
        due = wr.tokens(xs, r, f[:j], pos) if j else None
        if j < len(f):
            if due and due[0] >= x:
                wr.root(*due)
            due = wr.tokens(xb, r, f[j:], pos)
        return due
    chosen, (d, t, j) = mp._scan(r, f)
    if (
        d == 0
        and mp._last(f).x == t.x
        and j + 1 == len(t.groups)
        and len(t.groups[j].value) == 1
    ):
        u = next(u for u in mp._walk(f) if u.x in chosen)
        k = chosen[u.x]
        e = u.groups[k].value[0]
        if _cost(wr.W, x, base, start, 0) == _cost(wr.W, x, base, start, e):
            t, j, d = u, k, e
    W = wr.W
    a = _cost(W, x, base, start, d)
    if a == x:
        k = next(
            (j for j, t1 in enumerate(f) if t1.groups[0].anchor is not None), len(f)
        )
        _need(k > 0, "根部未定价的孩子没有连续出现")
        wr.alias[x] = (xs, mp._last(f[:k]).x)
        due = wr.run(x, r, f[:k], pos)
        if k < len(f):
            if due and due[0] >= xs:
                wr.root(*due)
            return _relative(wr, x, xb, r, f[k:], start, base, pos)
        return due
    ready = _primed(W, x, a, d) if d else a < base or not child._role(W, x, a)
    if not ready:
        stop = len(W)
        probe, last = mp._cut(f, t.x, j, a)
        active = wr.active
        tmp = pos.copy()
        following = next((u for u in mp._walk(f) if u.x == t.x + 1), None)
        if (
            d
            or j + 1 < len(t.groups)
            or len(t.groups[j].value) > 1
            or following
            and following.groups[0].parent > r
        ):
            wr.active = active | {t.x}
            tmp["active", t.x, a] = True
        due = _relative(wr, x, xb, r, probe, start, base, tmp)
        wr.active = active
        _need(not due, "较早的探测前缀仍然欠费")
        if last:
            return (a, d) if d else None
        m = wr.renew(a, d)
        wr.W = list(forest._transport(wr.W, a, m, stop))
        x += m - a
        xb += m - a
    marked = mp._mark(f, chosen, a, d) if not d else _mark(f, chosen, a, d)
    return _relative(wr, x, xb, r, marked, a, base, pos)


class _Active(mp._Writer):
    def vector(self, t, positions, *, low=False):
        out = []
        prev = ()
        for j, (p, a, d) in enumerate(t.groups):
            _need(p in positions and a is not None, "没有该笔的父或实锚")
            b = positions[p]
            if j and j + 1 == len(t.groups) and not d:
                b = positions.get(("keep", t.x, p, a), b)
            if (
                p == 0
                and not d
                and b in self.alias
                and a < self.alias[b][0]
                and t.x == self.alias[b][1]
                and t.x not in self.active
            ):
                b = self.alias[b][0]
            target = wy.extend(
                (), a, 0 if low and j + 1 == len(t.groups) else max(0, d - 1)
            )
            _need(target > prev, "换父后的收费没有严格上升")
            while prev < target:
                h = mp.successor(self.W[b], b, prev)
                _need(h <= target, "缺少当前档的实地址")
                out.append((h, b))
                prev = h
        return tuple(out)


def _encode(b, ls, q, t):
    k = len(t[1][0][1])
    if not k and len(t[1]) > 1:
        k = 1
    W, x, a = child._seat(b, ls, q, k)
    xb = child._seat(b, ls, q, 0)[1] if k else x
    wr = _Active(False, None)
    wr.W = W
    wr.alias = {}
    wr.active = set()
    wr.seat_gap = x - child._seat(b, ls, q, 1)[1] if k > 1 else 0
    f = mp._forest(t)
    due = _relative(wr, x, xb, 0, f, 0, a, {})
    if due:
        wr.root(*due)
    return normalize(_decode(wr.W))


def _simple(x, h):
    return not h or h == price(len(h), x)


def _inside(t):
    _need(
        len(t) > 1
        and not t[0]
        and all(c and all(_simple(i, h) for _, h in c) for i, c in enumerate(t[1:], 1))
        and bt_standard(t),
        "子树内只允许裸和 J_d",
    )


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
    while x and goal[x] and all(_simple(x, h) for _, h in goal[x]):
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
    _need(rd.y == y and rd.rows[-1], "实列入口不匹配")
    xs0 = child._seat(b, levels, q, 1)[1]
    xb0 = child._seat(b, levels, q, 0)[1]
    R = rd.rows
    for grade in (2, 1):
        W, x0, a = child._seat(b, levels, q, grade)
        head = normalize(_decode(W))
        base = a + len(head) - len(W)
        if grade == 2 and xs0 == x0:
            continue
        for end in range(len(y) - 1, len(head) - 1, -1):
            x = end - len(W) + x0
            xb = end - len(W) + xb0
            xs = end - len(W) + xs0
            if not R[end] or R[end][0][1] != x or min(x, xb, xs, base) <= 0:
                continue
            anchors = {0: 0}
            for h, _ in R[x]:
                r = wy.root(h)
                if not r or len(h) > 2 or wy.degree(h):
                    continue
                d = child._role(R, x, r)
                paid = R[-1][-1][1] == r and wy.root(R[-1][-1][0]) == r
                anchors[r] = (
                    0
                    if r < base
                    else wy.degree(R[-1][-1][0])
                    if paid
                    else d
                    if d and _primed(R, x, r, d)
                    else 0
                )
            try:
                parts = []
                due = None
                for p in dict.fromkeys((x, xs, xb)):
                    i = next((j for j, u in enumerate(rd.ch[p]) if u >= end), None)
                    if i is not None:
                        piece, due = rd.run(p, anchors, {x: 0, xs: 0, xb: 0}, i)
                        parts += piece
                if due and R[-1][-1] != (wy.extend((), due[0], due[1]), due[0]):
                    mp._release(parts, due, 0)
                for r, level in reversed(anchors.items()):
                    if r:
                        parts = mp._restore(parts, r, level)
                t = mp._canonical(mp._plain(parts))
                if len(t) > 1:
                    yield t
            except (ValueError, ArithmeticError, IndexError, KeyError):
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
    return earlier.predict(y)
