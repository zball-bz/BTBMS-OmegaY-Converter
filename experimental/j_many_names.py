"""一级宿主列中的每个旧名都允许付价。见 j_many_names.md。"""

from copy import deepcopy
from functools import lru_cache
from math import inf

from full import weak_y as wy
from full.embedding import bt_standard
from full.normal_y import normalize

from . import j_following_names as follow
from . import j_nested_names as nested
from . import j_open_heads as heads
from . import j_open_lists as lists
from . import j_open_trees as trees
from . import j_recursive_names as recursive
from . import j_unary as unary
from .chain_probe import _direct
from .j_exterior import _mixed, _path
from .j_grade_names import _crop
from .j_named_child import _role
from .j_named_forest import _transport
from .j_prices import _decode
from .reverse_all import successor
from .reverse_open import _need


def _read(t):
    x = len(t) - 1
    p, h = t[-1][0]
    _need(
        len(h) == 1 and len(h[0]) >= 2 and h[0][0] == (x, ()),
        "末列要求从一枚裸宿主开始",
    )
    q = h[0][1][0]
    head = t[:-1] + (((p, trees.height(x, 1, q)),),)
    ids = _path(head)
    fields = []
    for u, g in h[0][1:]:
        r = ids.index(u)
        _need(not fields or fields[-1][0] >= r, "旧名须在首父路上弱降")
        if not g:
            fields.append((r, None))
            continue
        d, s, b = trees.key(x + 1, g)
        _need(
            d == 1 and not b and (s == inf or s <= u),
            "每个旧名只可付单根、单名或双宿主",
        )
        fields.append((r, ids.index(s) if 0 <= s < inf else s))
    return head, fields


def _renew(state, a, g, v=None):
    W = state.W
    stop = len(W)
    f = unary._point(W, a, g)
    if v is not None:
        _mixed(W, v)
        base = wy.root(W[-1][1][0])
        delta = state._shift_first()
        a += delta
        stop += delta
        f += delta
        W = state.W
        if getattr(state, "pivot", -1) > base:
            state.pivot += delta
    y = _decode(W)
    m = len(W)
    z = 2 * y[f] - y[a] - 1
    W.append(wy.rows(y + (z,), check=False)[-1])
    if a + 1 < stop:
        state.W = list(_transport(W, a, m, stop))
    elif not hasattr(state, "pivot"):
        state.pivot = a
    state.W[-1] = state.W[-1][:-1]
    state._move(a, m - a)


def _choose(state, i, cost, first):
    W = state.W
    if first:
        a = recursive._select(state, i, cost)
        nested._lift(W, unary._at(a))
    else:
        h, j = W[-1][-1]
        a = wy.root(h)
        limits = state.masks[i]
        grant = limits.get(a, limits.get(h[0][1]))
        if not wy.degree(h) and grant is not None and grant < cost:
            while a != j:
                h = successor(W[j], j, h)
                W[-1] += ((h, j),)
                a = wy.root(h)
                if a >= j or limits.get(a, (-1, -1)) >= cost:
                    break
    return follow._payment(state)


def _continue(state, i, s, first):
    cost = 1, s
    a, g = _choose(state, i, cost, first)
    W = state.W
    h = W[-1][-1][0]
    if s == -1:
        if state.masks[i].get(a) != cost:
            _renew(state, a, g)
        return
    v = state.live[s] if s != inf else inf
    if v < a and state.masks[i].get(a) != cost:
        _renew(state, a, g, v)
    elif v >= a and g == unary._at(a, 1) and _role(W, len(W) - 1, a) > 1:
        u, m = nested._probe(W, a, 1)
        stop = g if v == inf else wy.extend(g, v + m - a, 0)
        state.W = _crop(u, stop, unary._at(m))
        follow._move(state, a, m - a, "turn", 1)
    elif v > a:
        target = g if v == inf else wy.extend(g, v, 0)
        if h < target:
            nested._lift(W, target)


def _append(state, i, prior, terminal):
    h = state.W[-1][-1][0]
    u = state.live[i]
    if terminal:
        if prior == (0, -1):
            _, u = heads._row(state, i, True)
        else:
            low = max(state.bases[i], h[0][1])
            u = next(
                (
                    v
                    for v in state.history[i]
                    if low <= v <= u and state.masks[i].get(v, (-1, -1)) > prior
                ),
                u,
            )
    state.W[-1] += ((successor(state.W[u], u, h), u),)


def _write(head, fields):
    if fields[0][1] is None:
        body = max(trees.key(i, c[0][1])[2] for i, c in enumerate(head[1:], 1)) + ((),)
        state = trees._build(lists._term(head, (body,)), lists._Capture)
    else:
        state = deepcopy(nested._start(head))
    previous = (0, -1)
    for k, (i, s) in enumerate(fields):
        if not k and s is None:
            continue
        last = k + 1 == len(fields)
        if k:
            _append(state, i, previous, last and s is None)
        if last:
            if s is None:
                return _decode(state.W)
            if s == inf and hasattr(state, "pivot") and wy.degree(state.W[-1][-1][0]):
                _direct(state.W, len(state.W) - 1, state.W[-1][-1][0])
                return _mixed(state.W, state.pivot)
            return follow._last(state, s, i)
        if s is None:
            if wy.degree(state.W[-1][-1][0]) and not hasattr(state, "pivot"):
                state.pivot = len(state.W) - 1
            follow._next(state)
        else:
            _continue(state, i, s, k == 0)
            previous = 1, s
    raise ArithmeticError("未收到终结槽")


@lru_cache(maxsize=8192)
def invert(t):
    """生成单根表的候选 Y。要求末列上的附高仅有一个头列。"""
    _need(
        len(t) > 1 and all(len(c) == 1 for c in t[1:]) and bt_standard(t),
        "需给单根单槽真标准表",
    )
    head, fields = _read(t)
    if all(k is None for _, k in fields):
        return heads.invert(t)
    if len(fields) == 1:
        return nested.invert(t)
    y = normalize(_write(head, fields))
    _need(wy.standard(y), "输出 Y 不标准")
    return y


def _options(x, ids):
    yield trees.height(x, 1, inf)
    for q in reversed(ids):
        yield trees.height(x, 1, q)
    yield trees.height(x, 1, -1)
    yield ()


def _try(t, y):
    try:
        v = invert(t)
    except (ValueError, ArithmeticError, IndexError, KeyError):
        return None
    return v if v <= y else None


def _grow(head, q, y, bound):
    x = len(head) - 1
    ids = [s for s in _path(head) if s <= q]
    for h in _options(x + 1, ids):
        p = nested.set_price(head, h)
        v = _try(p, y)
        if v:
            break
    else:
        return None
    if v == y:
        return p
    for _ in range(bound):
        found = None
        for k in range(len(ids) - 1, -1, -1):
            u = follow.append(p, ids[k])
            trial = _try(u, y)
            if not trial:
                continue
            ids = ids[: k + 1]
            if trial == y:
                return u
            for h in _options(x + 1, ids):
                g = follow.append(p, ids[k], h)
                v = _try(g, y)
                if v:
                    if v == y:
                        return g
                    found = g
                    break
            break
        if found is None:
            return None
        p = found
    return None


def predict(y, *, max_nodes=None):
    """先读首父路，再在末层对每一槽依次确定旧名和费用。"""
    y = tuple(y)
    _need(len(y) > 1 and wy.standard(y) and 1 not in y[1:], "需要单根的标准 Y")
    pool = trees._bodies(y, max_nodes)
    D = y[1] - 2
    bound = sum(y) if max_nodes is None else max_nodes
    t = ((),)
    for _ in range(bound):
        for z in trees._choices(t, pool, D):
            try:
                v = trees._encode(z)
            except (ValueError, ArithmeticError, IndexError, KeyError):
                continue
            if v <= y:
                t = z
                break
        else:
            raise ValueError("找不到合法的下一列")
        x = len(t) - 1
        d, q, _ = trees.key(x, t[-1][0][1])
        if d != 1 or not 0 <= q < inf:
            continue
        head = t[:-1] + (((t[-1][0][0], trees.height(x, 1, q)),),)
        target = _grow(head, q, y, bound)
        if target:
            _need(invert(target) == y and bt_standard(target), "整表复写失败")
            return target
    raise ValueError("超过尝试范围")
