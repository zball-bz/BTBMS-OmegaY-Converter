"""末槽的最后一枚旧名允许递归付款，也允许在同层有更早的裸旧名。"""

from copy import deepcopy
from functools import lru_cache
from math import inf

from full import weak_y as wy
from full.embedding import bt_standard
from full.normal_y import normalize
from full.ordinal_y import thin
from low.native_bt import _copy

from . import j_nested_names as nested
from . import j_open_heads as heads
from . import j_open_lists as lists
from . import j_open_trees as trees
from . import j_unary as unary
from .chain_probe import _delta, _direct
from .j_exterior import _mixed, _path
from .j_grade_names import _crop
from .j_named_child import _role
from .j_prices import _decode
from .reverse_open import _need
from .shift_y import shift


def price(x, d, fields, inner=(), body=()):
    """写 Δ^(d−1)[x,q₁,…,qᵣ^inner]。有 inner 时不再加 body。"""
    _need(fields and not (inner and body), "要求有名且只在一个方向延伸")
    if not inner:
        return heads.height(x, d, tuple(fields), body)
    c = tuple((k, ()) for k in (x,) + tuple(fields[:-1])) + ((fields[-1], inner),)
    return _delta(x) * (d - 1) + (c,)


def _key(x, h):
    d = 1
    while d <= len(h) and h[d - 1] == _delta(x)[0]:
        d += 1
    if d > len(h) or len(h[d - 1]) < 2:
        return None
    c = h[d - 1]
    names = tuple(q for q, _ in c[1:])
    inner = c[-1][1]
    rest = tuple(() if col == ((x, ()),) else col for col in h[d:])
    b = _copy(rest, x + d + 1, -x - d - 1)
    _need(
        all(p >= q for p, q in zip(names, names[1:]))
        and 0 <= names[-1]
        and names[0] < x,
        "名字没有沿首父路递减",
    )
    _need(
        bt_standard(b) and price(x, d, names, inner, b) == h, "旧名或内部费用不合形状"
    )
    return d, names, inner, b


def _select(state, q, k):
    W = state.W
    j = W[-1][-1][1]
    return next(
        (
            a
            for h, _ in W[j]
            for a in (wy.root(h),)
            if len(h) == 2
            and not wy.degree(h)
            and a >= state.bases[q]
            and state.masks[q].get(a, (-1, -1)) >= k
        ),
        j,
    )


def _advance(state, a, d, k):
    W = state.W
    g = unary._at(a, d)
    jumped = 0
    if k < a or k == a:
        nested._lift(W, unary._at(a))
        _direct(W, a, g)
        return jumped
    if _role(W, len(W) - 1, a) > d:
        u, m = nested._probe(W, a, d)
        jumped = m - a
        k += jumped
        stop = g if k == inf else wy.extend(g, k, 0)
        W = _crop(u, stop, unary._at(m))
        old = state.operation
        state.operation = "turn"
        state.probe = d
        try:
            state._move(a, jumped)
        finally:
            state.operation = old
    else:
        nested._lift(W, g if k == inf else wy.extend(g, k, 0))
    _direct(W, len(W) - 1 if k == inf else k, g)
    state.W = W
    return jumped


def _last(state, ids, q, key):
    d, s, b = key
    W = state.W
    if s == -1:
        k = nested._body_code(state.book, b)
        a = _select(state, q, (d, k))
        nested._lift(W, unary._at(a))
        _direct(W, a, unary._at(a, d))
        u = _decode(W)
        if b:
            z = thin(trees.invert(b)) if any(b) else (1,) * (len(b) - 1)
            return shift(u, 2 * u[-1] - u[a], z)
        return u
    if s == inf:
        a = _select(state, q, (d, inf))
        _advance(state, a, d, inf)
        return _mixed(state.W, len(state.W) - 2)
    r = ids.index(s)
    _need(r <= q, "内名越过旧父")
    a = _select(state, q, (d, r))
    k = final = state.original[r]
    if k > a:
        k = max(k, state._root(r, (d, r)))
    changed = _advance(state, a, d, k)
    return _mixed(state.W, final + changed)


def _open(state, q, d, r, b):
    cost = r + 1 + nested._body_code(state.book, b)
    a = _select(state, q, (d, cost))
    k = inf if r == q else state.original[r + 1]
    if a < k < inf:
        k = max(k, state._root(r + 1, (d, cost)))
    _advance(state, a, d, k)
    _mixed(state.W, state.live[r])


def _continue(state, ids, fields, inner, b):
    if len(fields) > 1 or not inner:
        heads._bump(state)
    for i, q in enumerate(fields[1:], 2):
        last = i == len(fields)
        terminal = last and not inner and not b
        state.W[-1] += (heads._row(state, ids.index(q), terminal),)
        if not last or b:
            heads._bump(state)


def _write(t):
    x = len(t) - 1
    p, h = t[-1][0]
    z = _key(x, h)
    if z is None or not z[2]:
        return heads._encode(t)
    d, names, inner, _ = z
    head = t[:-1] + (((p, trees.height(x, d, names[0])),),)
    ids = _path(head)
    _need(all(q in ids for q in names), "第一层旧名不在首父路上")
    top = max(trees.key(i, c[0][1])[2] for i, c in enumerate(head[1:], 1)) + ((),)
    if len(names) == 1:
        state = deepcopy(nested._start(head))
    else:
        state = trees._build(lists._term(head, (top,)), lists._Capture)
        for j, q in enumerate(names[1:], 2):
            state.W[-1] += (heads._row(state, ids.index(q), False),)
            if j < len(names):
                heads._bump(state)
    while inner:
        x += d
        q = ids.index(names[-1])
        z = _key(x, inner)
        if z is None or len(z[1]) == 1 and not (z[2] or z[3]):
            return normalize(_last(state, ids, q, trees.key(x, inner)))
        d, names, inner, b = z
        _need(all(j in ids[: q + 1] for j in names), "内层旧名不在本层准许范围")
        _open(state, q, d, ids.index(names[0]), b if b and len(names) == 1 else top)
        _continue(state, ids, names, inner, b)
        if not inner:
            u = _decode(state.W)
            return normalize(shift(u, u[-2], thin(trees.invert(b))) if b else u)
    raise ArithmeticError("未读到结尾")


@lru_cache(maxsize=8192)
def invert(t):
    _need(
        len(t) >= 2 and all(len(c) == 1 for c in t[1:]) and bt_standard(t),
        "需要真标准单根单槽树",
    )
    y = _write(t)
    _need(wy.standard(y), "写出结果未通过原生标准性")
    return y


def _fits(t, y):
    try:
        v = invert(t)
    except (ValueError, ArithmeticError, IndexError, KeyError):
        return None
    return v if v <= y else None


def _inner(x, ids, book, D):
    for d in range(D, 0, -1):
        yield trees.height(x, d, inf)
        for q in reversed(ids):
            yield trees.height(x, d, q)
        for e, named, b in book:
            if d == e and not named:
                yield trees.height(x, d, -1, b)
        yield trees.height(x, d, -1)


def _close(t, u, y, book, D, bound):
    x = len(t) - 1
    p, h = t[-1][0]
    z = _key(x, h)
    if z is None or u == y:
        return t, u
    d, names, _, _ = z
    ids = _path(t)

    def base(v):
        return t[:-1] + (((p, v),),)

    wrap = base
    for _ in range(bound):
        ids = ids[: ids.index(names[-1]) + 1]

        def charge(v, prior=wrap, root=x, rank=d, fields=names):
            return prior(price(root, rank, fields, v))

        x1 = x + d
        marker = trees.height(x1, 1, -1)
        if _fits(charge(marker), y):
            for v in _inner(x1, ids, book, D):
                a = charge(v)
                w = _fits(a, y)
                if not w:
                    continue
                if w == y:
                    return a, w
                k = _key(x1, v)
                _need(k is not None, "已到内层的闭费用")
                d, names, _, _ = k
                x = x1
                wrap = charge
                u = w
                break
            else:
                raise ValueError("未找到能写入的实际内名")
            continue
        for r in reversed(ids):
            a = wrap(price(x, d, names + (r,)))
            w = _fits(a, y)
            if w:
                if w == y:
                    return a, w
                names = names + (r,)
                u = w
                break
        else:
            for e, named, b in book:
                if d != e or not named:
                    continue
                a = wrap(price(x, d, names, body=b))
                w = _fits(a, y)
                if w:
                    return a, w
            return wrap(price(x, d, names)), u
    raise ValueError("超过嵌套尝试范围")


def predict(y, *, max_nodes=None):
    y = tuple(y)
    _need(len(y) >= 2 and wy.standard(y) and 1 not in y[1:], "需要标准单根 Y")
    D = y[1] - 2
    book = heads._book(y, max_nodes)
    closed = [k for k in book if not k[1]]
    bound = sum(y) if max_nodes is None else max_nodes
    t = ((),)
    for _ in range(1, bound):
        for z in trees._choices(t, closed, D):
            u = _fits(z, y)
            if u:
                t, u = _close(z, u, y, book, D, bound)
                break
        else:
            raise ValueError("未读到合法的下一列")
        if u == y:
            _need(invert(t) == y and bt_standard(t), "完整回写失败")
            return t
        k = _key(len(t) - 1, t[-1][0][1])
        _need(k is None or len(k[1]) == 1 and not k[2], "只有最末列允许多名或递归")
    raise ValueError("超过外列尝试范围")
