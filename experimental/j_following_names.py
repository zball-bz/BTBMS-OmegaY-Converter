"""旧名付过一次附高，头内还能继续写裸名或另一枚有价名。"""

from copy import deepcopy
from functools import lru_cache
from math import inf

from full import weak_y as wy
from full.embedding import bt_standard
from full.normal_y import normalize
from full.ordinal_y import thin

from . import j_nested_names as nested
from . import j_open_heads as heads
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
from .shift_y import shift


def append(t, r, h=()):
    p, H = t[-1][0]
    height = H[:-1] + (H[-1] + ((r, h),),)
    return t[:-1] + (((p, height),),)


def _parts(t):
    x = len(t) - 1
    p, H = t[-1][0]
    _need(
        len(H) == 1 and len(H[0]) >= 3 and H[0][0] == (x, ()), "只处理有一层多名的末列"
    )
    q, h = H[0][1]
    _need(h and all(not z for _, z in H[0][2:-1]), "第一旧名须付价，中间旧名须裸")
    head = t[:-1] + (((p, trees.height(x, 1, q)),),)
    path = _path(head)
    ids = tuple(path.index(i) for i, _ in H[0][1:])
    _need(all(i >= j for i, j in zip(ids, ids[1:])), "旧名应沿首父路递减")
    d, s, b = trees.key(x + 1, h)
    _need(
        d == 1 and (s == -1 or not b) and (s == inf or s <= q),
        "首价只允许一次闭段、一次单名或双宿主",
    )
    key = d, path.index(s) if 0 <= s < inf else s, b
    last = H[0][-1][1]
    if not last:
        return head, ids, key, None
    d, s, b = trees.key(x + 1, last)
    _need(d == 1 and not b and (s == inf or s <= path[ids[-1]]), "末价不在许可范围")
    return head, ids, key, path.index(s) if 0 <= s < inf else s


def _move(state, a, width, action, level=None):
    old = state.operation
    state.operation = action
    state.probe = level
    try:
        state._move(a, width)
    finally:
        state.operation = old


def _renew(state, a, g, v=None, inner=()):
    W = state.W
    stop = len(W)
    nested._lift(W, unary._at(a))
    f = unary._point(W, a, g)
    row = W[f]
    if v is None:
        if inner:
            u = _decode(W)
            z = thin(trees.invert(inner)) if any(inner) else (1,) * (len(inner) - 1)
            W = list(wy.rows(shift(u, 2 * u[f] - u[a], z), check=False))
        W.append(((row[0][0], f),) + row[1:-1])
    else:
        _mixed(W, v)
        delta = state._shift_first()
        a += delta
        stop += delta
        W = state.W
        W.append(W[-2][:-1])
    m = len(W) - 1
    state.W = list(_transport(W, a, m, stop))
    state._move(a, m - a)
    state.W[-1] = state.W[-1][:-1]


def _prepare(t, q, key):
    _, s, b = key
    state = deepcopy(nested._start(t))
    cost = 1, nested._body_code(state.book, b) if s == -1 else s
    W = state.W
    a = recursive._select(state, q, cost)
    g = unary._at(a, 1)
    if s == -1:
        if state.masks[q].get(a) == cost:
            nested._lift(W, unary._at(a))
        else:
            _renew(state, a, g, inner=b)
        return state, cost
    v = state.live[s] if s != inf else inf
    if v < a and state.masks[q].get(a) != cost:
        _renew(state, a, g, v)
    elif v >= a and _role(W, len(W) - 1, a) > 1:
        u, m = nested._probe(W, a, 1)
        stop = g if s == inf else wy.extend(g, v + m - a, 0)
        state.W = _crop(u, stop, unary._at(m))
        _move(state, a, m - a, "turn", 1)
    else:
        h = g if s == inf else wy.extend(g, v, 0) if v > a else unary._at(a)
        nested._lift(W, h)
    return state, cost


def _payment(state):
    W = state.W
    h = W[-1][-1][0]
    a = wy.root(h)
    if not wy.degree(h):
        return a, successor(W[a], a, h)
    if _role(W, len(W) - 1, a) > wy.degree(h):
        V = W.copy()
        m = unary._point(V, a, unary._at(a, wy.degree(h) + 1))
        Z = list(wy.rows(wy.step(_decode(V), 1, check=False), check=False))
        Z[-1] = tuple((g, q) for g, q in Z[-1] if g <= h)
        _decode(Z)
        state.W = Z
        _move(state, a, m - a, "turn", wy.degree(h))
    return len(state.W) - 1, h


def _next(state):
    a, g = _payment(state)
    W = state.W.copy()
    width = len(W) - a
    try:
        _direct(W, a, g)
        z = wy.step(_decode(W), 1, check=False)
        Q = list(wy.rows(z, check=False))
        Q[-1] = Q[-1][:-1]
        _decode(Q)
    except ValueError:
        return
    state.W = Q
    _move(state, a, width, "initial")


def _last(state, s, r):
    W = state.W
    h, j = W[-1][-1]
    a = wy.root(h)
    k = (1, s)
    seen = state.masks[r]
    grant = seen.get(a, seen.get(h[0][1]))
    if not wy.degree(h) and grant is not None and grant < k:
        while a != j:
            h = successor(W[j], j, h)
            W[-1] += ((h, j),)
            a = wy.root(h)
            if a >= j or state.masks[r].get(a, (-1, -1)) >= k:
                break
    a, g = _payment(state)
    W = state.W
    if s == -1:
        _direct(W, a, g)
    elif s == inf:
        if W[-1][-1][0] != g:
            if g == unary._at(a, 1) and _role(W, len(W) - 1, a) > 1:
                z, m = nested._probe(W, a, 1)
                W = _crop(z, g, unary._at(m))
            else:
                nested._lift(W, g)
        unary._complete(W)
    else:
        dest = final = state.original[s]
        if dest > a:
            dest = max(dest, state._root(s, (1, s)))
            if g == unary._at(a, 1) and _role(W, len(W) - 1, a) > 1:
                z, m = nested._probe(W, a, 1)
                dest += m - a
                final += m - a
                W = _crop(z, wy.extend(g, dest, 0), unary._at(m))
            else:
                nested._lift(W, wy.extend(g, dest, 0))
            a = dest
        _direct(W, a, g)
        _mixed(W, final)
    return _decode(W)


@lru_cache(maxsize=4096)
def invert(t):
    _need(
        len(t) >= 2 and all(len(c) == 1 for c in t[1:]) and bt_standard(t),
        "需要真标准单根单槽树",
    )
    head, ids, key, paid = _parts(t)
    state, cost = _prepare(head, ids[0], key)
    for i, r in enumerate(ids[1:], 2):
        closing = i == len(ids)
        terminal = closing and paid is None
        W = state.W
        if key[1] == -1:
            W[-1] += (heads._row(state, r, terminal),)
        else:
            v = state.live[r]
            if terminal:
                v = next(
                    (
                        u
                        for u in state.history[r]
                        if state.bases[r] <= u <= v
                        and state.masks[r].get(u, (-1, -1)) > cost
                    ),
                    v,
                )
            W[-1] += ((successor(W[v], v, W[-1][-1][0]), v),)
        if not closing:
            if key[1] == -1:
                heads._bump(state)
            else:
                _next(state)
    raw = _decode(state.W) if paid is None else _last(state, paid, ids[-1])
    y = normalize(raw)
    _need(wy.standard(y), "写出的 Y 不标准")
    return y


def _fees(x, ids, book, closed):
    yield trees.height(x, 1, inf)
    for i in reversed(ids):
        yield trees.height(x, 1, i)
    if closed:
        for d, named, b in book:
            if d == 1 and not named:
                yield trees.height(x, 1, -1, b)
    yield trees.height(x, 1, -1)


def _post(head, q, y, book, bound):
    x = len(head) - 1
    ids = [p for p in _path(head) if p <= q]
    for h in _fees(x + 1, ids, book, True):
        g = nested.set_price(head, h)
        try:
            z = nested.invert(g)
        except (ValueError, ArithmeticError, KeyError, IndexError):
            continue
        if z < y:
            break
        if z == y:
            return None
    else:
        return None
    for _ in range(bound):
        for r in reversed(ids):
            t = append(g, r)
            try:
                z = invert(t)
            except (ValueError, ArithmeticError, KeyError, IndexError):
                continue
            if z <= y:
                break
        else:
            return None
        if z == y:
            return t
        ids = ids[: ids.index(r) + 1]
        for k in _fees(x + 1, ids, book, False):
            v = append(g, r, k)
            try:
                w = invert(v)
            except (ValueError, ArithmeticError, KeyError, IndexError):
                continue
            if w == y:
                return v
            if w < y:
                return None
        g = t
    return None


def predict(y, *, max_nodes=None):
    y = tuple(y)
    _need(wy.standard(y) and len(y) >= 3 and 1 not in y[1:], "需要非平凡的标准单根 Y")
    D = y[1] - 2
    bound = sum(y) if max_nodes is None else max_nodes
    book = trees._bodies(y, max_nodes)
    t = ((),)
    for _ in range(bound):
        for z in trees._choices(t, book, D):
            try:
                w = trees._encode(z)
            except (ValueError, ArithmeticError, IndexError, KeyError):
                continue
            if w < y:
                t = z
                break
        else:
            raise ValueError("没有符合的下一列")
        x = len(t) - 1
        d, q, _ = trees.key(x, t[-1][0][1])
        if d != 1 or not 0 <= q < inf:
            continue
        head = t[:-1] + (((t[-1][0][0], trees.height(x, 1, q)),),)
        v = _post(head, q, y, book, bound)
        if v is not None:
            _need(bt_standard(v) and invert(v) == y, "整表回写不一致")
            return v
    raise ValueError("已达尝试范围")
