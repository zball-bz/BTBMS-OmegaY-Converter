"""K_q 后接单槽的 J₁ 和裸组成的整棵子树。见 j_named_forest.md。"""

from functools import lru_cache

from full import weak_y as wy
from full.embedding import bt_standard
from full.normal_y import normalize
from low.native_bt import _copy

from . import j_mixed_names as names
from . import j_named_child as child
from . import mixed_parents as mp
from .j_prices import _decode
from .j_trees import price
from .reverse_open import _need


def _transport(W, a, m, stop):
    """已写出新锚 m，把 a+1 到 stop 之前的实列搬到 m 之后。"""
    v = _decode(W)
    table, profiles = wy._unpack(v, False)
    table = list(table)
    profiles = list(profiles)
    profiles.append(wy._profile(profiles, table[-1], v[-1]))
    vals = list(v)
    for i in range(a + 1, stop):
        c = wy._copy(profiles, table, table[i], a, m - a)
        u = wy._save(profiles, c)
        table.append(c)
        vals.append(u)
        profiles.append(wy._profile(profiles, c, u))
    return wy.rows(tuple(vals), check=False)


@lru_cache(maxsize=512)
def _prefix(b, levels, q, positive, more):
    W, x, a = child._seat(b, levels, q, int(positive))
    xb = child._seat(b, levels, q, 0)[1] if positive else x
    if not positive or not more:
        return tuple(W), x, xb, a
    r = x
    while W[r][0][1] > a:
        r = W[r][0][1]
    ready = (
        wy.degree(W[r][-1][0]) == 1
        and r + 1 < len(W)
        and W[r + 1][0][1] == r
        and W[r + 1][1:] == W[r][1:-1]
    )
    if ready:
        return tuple(W), x, xb, a
    stop = len(W)
    wr = mp._Writer(False, None)
    wr.W = W
    wr.to(x, wy.extend((), a, 0))
    m = wr.renew(a, 1)
    moved = _transport(wr.W, a, m, stop)
    return moved, x + m - a, xb + m - a, a


def _inside(t):
    _need(
        len(t) > 1
        and not t[0]
        and all(
            len(c) == 1 and c[0][1] in ((), price(1, i)) for i, c in enumerate(t[1:], 1)
        )
        and bt_standard(t),
        "内部的非根列应当都是单笔裸或 J₁",
    )


def _encode(b, levels, q, t):
    positive = bool(t[1][0][1])
    W, x, xb, a = _prefix(b, levels, q, positive, len(t) > 2)
    wr = mp._Writer(False, None)
    wr.W = list(W)
    f = mp._forest(t)
    if positive:
        chosen, _ = mp._scan(0, f)
        f = mp._mark(f, chosen, a, 1)
    j = next((i for i, z in enumerate(f) if z.groups[0].anchor == 0), len(f))
    due = wr.tokens(x, 0, f[:j], {}) if j else None
    if j < len(f):
        if due and due[0] >= x:
            wr.root(*due)
        due = wr.tokens(xb, 0, f[j:], {})
    if due:
        wr.root(*due)
    return normalize(_decode(wr.W))


def _pack(parent, tree):
    return parent + _copy(tree, 0, len(parent) - 1)[1:]


@lru_cache(maxsize=512)
def _parent(b, levels, q):
    return names.pair(b, levels, q)[0]


def pair(b, n, q, t):
    """把单根树 t 的根放到 K_q 所在的末列。返回完整父表和 Y 候选。"""
    _need(
        type(n) is int and n >= 0 and type(q) is int and q > 0, "要求非负笔数和正旧名"
    )
    b = tuple(b)
    _inside(t)
    levels = (1,) * (n + 1)
    parent = _parent(b, levels, q)
    goal = _pack(parent, t)
    _need(bt_standard(goal), "拼接结果不在原生 BT 标准域")
    y = _encode(b, levels, q, t)
    _need(wy.standard(y), "所得 Y 不在标准域")
    return goal, y


def invert(goal):
    """从完整表找最后一笔正早名并恢复其右侧子树。"""
    goal = tuple(goal)
    _need(len(goal) > 2 and bt_standard(goal), "需要非平凡的单根 BT")
    x = len(goal) - 1
    while x and len(goal[x]) == 1 and goal[x][0][1] in ((), price(1, x)):
        x -= 1
    _need(0 < x < len(goal) - 1 and goal[x], "没有找到正早名所在列")
    h = goal[x][-1][1]
    _need(len(h) == 1 and len(h[0]) == 2, "高度不是一次早名")
    q = h[0][1][0]
    b, levels = names._upper(goal[: x + 1], 1)
    _need(
        levels[0] == 1 and all(c[0][0] >= x for c in goal[x + 1 :]),
        "早名的前档过高或子树含外名",
    )
    t = ((),) + _copy(goal[x + 1 :], x, -x)
    upper, y = pair(b, len(levels) - 1, q, t)
    _need(upper == goal, "恢复出的父表不符")
    return y


@lru_cache(maxsize=512)
def _header(b, levels, q, positive, more):
    W, x, xb, a = _prefix(b, levels, q, positive, more)
    header = normalize(_decode(W))
    end = len(header)
    shift = end - len(W)
    x += shift
    xb += shift
    a += shift
    _need(min(x, xb, a) > 0, "入口平移越界")
    return header, x, xb, a


def _read_local(y, b, levels, q, positive, more):
    header, x, xb, a = _header(b, levels, q, positive, more)
    end = len(header)
    _need(y[:end] == header, "上盖与实点不符")
    rd = mp._Reader(y, None)
    _need(rd.y == y, "多父读法要求重新展开较早的次列")
    f = []
    for i in dict.fromkeys((x, xb)):
        j = next((j for j, u in enumerate(rd.ch[i]) if u >= end), None)
        if j is not None:
            part, _ = rd.run(i, {0: 0, a: 1}, {x: 0, xb: 0}, j)
            f += part
    _need(f, "没有内层子树")
    raw = mp._plain(mp._restore(f, a, 1))
    return mp._canonical(raw)


@lru_cache(maxsize=512)
def _restore_headers(h, i):
    try:
        return tuple(names._decode_heads(h, wy.rows(h, check=False), i))
    except (ValueError, ArithmeticError, IndexError, KeyError):
        return ()


def _possible(y):
    seen = set()
    for v in names._forms(y):
        for h, i, dest in child._heads(v):
            try:
                for b, levels, coords in _restore_headers(h, i):
                    if levels[0] != 1:
                        continue
                    p = b[-1][-1][0]
                    for q, r in coords.items():
                        if q and (r == dest or q == p):
                            key = b, levels, q
                            if key not in seen:
                                seen.add(key)
                                yield key
            except (ValueError, ArithmeticError, IndexError, KeyError):
                continue


def predict(y):
    """找 K_q 的两种物理入口，识别实点和未结的 λ，再按多父树码反读。"""
    y = tuple(y)
    _need(len(y) > 4 and wy.standard(y), "需要含有完整末段的标准 Y")
    for b, levels, q in _possible(y):
        for positive, more in ((False, False), (True, True), (True, False)):
            try:
                t = _read_local(y, b, levels, q, positive, more)
                _inside(t)
                if bool(t[1][0][1]) != positive:
                    continue
                term = _pack(names._make(b, levels, q), t)
                if bt_standard(term) and invert(term) == y:
                    return term
            except (ValueError, ArithmeticError, IndexError, KeyError):
                continue
    raise ValueError("没有按正早名下的单槽子树读回")
