"""末列每笔的旧名头可有任意多个弱降名字。见 j_open_heads.md。"""

from functools import lru_cache

from full import blocks
from full import weak_y as wy
from full.embedding import bt_standard
from full.normal_y import normalize
from full.ordinal_y import thin
from low.native_bt import _copy

from . import j_open_lists as lists
from . import j_open_trees as trees
from .chain_probe import _delta, _direct
from .j_exterior import _path
from .j_prices import _decode
from .reverse_all import successor
from .reverse_open import _need
from .shift_y import concatenate, simple_roots


def height(x, d, names, body=()):
    """以一个 [x,q₁,…,qᵣ] 收尾，各空根在高度内写作 [x]。"""
    names = tuple(names)
    _need(
        names
        and d >= 1
        and x > names[0]
        and names[-1] >= 0
        and all(i >= j for i, j in zip(names, names[1:])),
        "旧名应弱降且早于宿主",
    )
    column = tuple((p, ()) for p in (x,) + names)
    return (
        _delta(x) * (d - 1)
        + (column,)
        + tuple(c or ((x, ()),) for c in _copy(body, 0, x + d + 1))
    )


def _head(x, h):
    d = 1
    while d <= len(h) and h[d - 1] == _delta(x)[0]:
        d += 1
    if d > len(h) or len(h[d - 1]) < 3:
        return None
    c = h[d - 1]
    _need(c[0] == (x, ()) and all(not a for _, a in c), "头列中的所有父都应为裸")
    return d, tuple(p for p, _ in c[1:])


def _parse(t):
    if len(t) < 2:
        return None
    x = len(t) - 1
    p, h = t[-1][0]
    which = _head(x, h)
    if not which:
        return None
    d, names = which
    head = t[:-1] + (((p, trees.height(x, d, names[0])),),)
    path = _path(head)
    _need(all(i in path for i in names), "至少一枚早名不在首父路上")
    bodies = []
    for a, u in t[-1]:
        rest = tuple(() if c == ((x, ()),) else c for c in u[d:])
        inner = _copy(rest, x + d + 1, -x - d - 1)
        _need(
            a == p and bt_standard(inner) and height(x, d, names, inner) == u,
            "末列的父、头列或内部名字不符",
        )
        bodies.append(inner)
    _need(all(i >= j for i, j in zip(bodies, bodies[1:])), "末列各个内段应弱降")
    return head, names, tuple(bodies)


def _bump(state):
    W = state.W.copy()
    h = W[-1][-1][0]
    a = wy.root(h)
    width = len(W) - a
    size = len(W[-1])
    try:
        _direct(W, a, wy.extend((), a, 1))
        lifted = wy.step(_decode(W), 1, check=False)
        V = list(wy.rows(lifted, check=False))
        if len(V[-1]) < size:
            return False
        V[-1] = V[-1][:size]
        _decode(V)
    except (ValueError, IndexError):
        return False
    state.W = V
    old = state.operation
    state.operation = "initial"
    try:
        state._move(a, width)
    finally:
        state.operation = old
    state.base = a + width
    return True


def _row(state, r, final):
    W = state.W
    h = W[-1][-1][0]
    a = wy.root(h)
    u = state.live[r]
    if final:
        u = next((v for v in state.history[r] if a < v <= u), u)
    return (successor(W[u], u, h), u)


@lru_cache(maxsize=2048)
def _stage(head, names):
    body = max(trees.key(i, c[0][1])[2] for i, c in enumerate(head[1:], 1)) + ((),)
    state = trees._build(lists._term(head, (body,)), lists._Capture)
    path = _path(head)
    for j, q in enumerate(names[1:], 2):
        r = path.index(q)
        if j == len(names):
            short = state.W.copy()
            short[-1] += (_row(state, r, True),)
            terminal = _decode(short)
        state.W[-1] += (_row(state, r, False),)
        _bump(state)
    p = _decode(state.W)
    state.W[-1] = state.W[-1][:-1]
    state.W[-1] += (_row(state, r, True),)
    end = _decode(state.W)
    return terminal, p, end[-1] - end[-2]


@lru_cache(maxsize=4096)
def _encode(t):
    _need(
        t and not t[0] and all(len(c) == 1 for c in t[1:-1]) and bt_standard(t),
        "需要此前为单槽的标准单根表",
    )
    fields = _parse(t)
    if fields is None:
        return lists._encode(t)
    head, names, bodies = fields
    terminal, p, delta = _stage(head, names)
    if bodies == ((),):
        raw = terminal
    else:
        body = tuple(thin(trees.invert(b)) for b in bodies)
        raw = concatenate(p, p[-2], body)
        if not bodies[-1]:
            _need(0 < delta <= raw[-1] - raw[-2], "末混合点的差超界")
            raw = raw[:-1] + (raw[-2] + delta,)
    y = normalize(raw)
    _need(wy.standard(y), "所得 Y 不在原生标准域内")
    return y


def invert(t):
    """每个独立分量的末列都可以有共同的多名头。"""
    y = blocks.pack_y(_encode(z) for z in blocks.split_bt(tuple(t)))
    _need(wy.standard(y), "合并后未通过原生标准性")
    return y


def _book(y, max_nodes):
    pool = set(trees._bodies(y, max_nodes))
    for v in dict.fromkeys((y, thin(y))):
        R = wy.rows(v, check=False)
        for m in range(2, len(v) - 2):
            if (
                not R[m - 1]
                or len(R[m + 1]) < 3
                or R[m + 1][0][1] != m
                or R[m + 2] != R[m]
            ):
                continue
            d = wy.degree(R[m - 1][-1][0])
            if not d:
                continue
            j = m + 3
            while j < len(v) and v[j] >= v[m]:
                j += 1
            payload = tuple(u + 1 - v[m] for u in v[m + 2 : j])
            if not simple_roots(payload):
                continue
            try:
                reduced = normalize(payload)
                if reduced >= y:
                    continue
                inner = trees.predict(reduced, max_nodes=max_nodes)
                pool.add((d, True, inner))
            except (ValueError, ArithmeticError, IndexError, KeyError):
                continue
    return sorted(pool, reverse=True)


def _fits(t, y):
    try:
        u = _encode(t)
    except (ValueError, ArithmeticError, IndexError, KeyError):
        return None
    return u if u <= y else None


def _finish(t, u, y, book, bound):
    x = len(t) - 1
    p, h = t[-1][0]
    d, q, _ = trees.key(x, h)
    if not 0 <= q < float("inf") or u == y:
        return t, u
    path = _path(t)
    names = (q,)

    def make(R, b=()):
        return t[:-1] + (((p, height(x, d, R, b)),),)

    while len(names) < bound:
        for z in reversed(path):
            if z > names[-1]:
                continue
            extra = names + (z,)
            v = _fits(make(extra), y)
            if v:
                names = extra
                u = v
                break
        else:
            break
        if u == y:
            return make(names), u
    for e, named, b in book:
        if e != d or not named:
            continue
        goal = make(names, b)
        v = _fits(goal, y)
        if v:
            return goal, v
    return make(names), u


def _slots(t, book):
    if len(t) == 1:
        return
    info = _parse(t)
    if info is None:
        yield from lists._more(t, book)
        return
    x = len(t) - 1
    _, names, bodies = info
    p, h = t[-1][0]
    d, _ = _head(x, h)
    inner = [b for e, named, b in book if named and d == e and b <= bodies[-1]]
    for b in inner + [()]:
        yield t[:-1] + (t[-1] + ((p, height(x, d, names, b)),),)


@lru_cache(maxsize=2048)
def _read(y, max_nodes):
    if len(y) == 1:
        return ((),)
    t = ((),)
    book = _book(y, max_nodes)
    closed = [z for z in book if not z[1]]
    D = y[1] - 2
    bound = sum(y) if max_nodes is None else max_nodes
    for _ in range(1, bound):
        for g in _slots(t, book):
            u = _fits(g, y)
            if u:
                t = g
                break
        else:
            _need(len(t[-1]) <= 1 and _parse(t) is None, "只能在最末列使用多笔或多名")
            for g in trees._choices(t, closed, D):
                u = _fits(g, y)
                if u:
                    t, u = _finish(g, u, y, book, bound)
                    break
            else:
                raise ValueError("没有合法的下一列")
        if u == y:
            return t
    raise ValueError("超过尝试范围")


def predict(y, *, max_nodes=None):
    """按整列、列内旧名、独立段和同列新槽依次确定字典序位置。"""
    y = tuple(y)
    t = blocks.pack_bt(_read(z, max_nodes) for z in blocks.split_y(y))
    _need(bt_standard(t) and invert(t) == y, "未通过完整复写")
    return t
