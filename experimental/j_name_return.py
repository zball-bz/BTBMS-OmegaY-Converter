"""纯 J₂ 树的最后一笔降成早名，随后可退回祖先，再写一条费用链。"""

from functools import lru_cache
from math import inf

from full import weak_y as wy
from full.embedding import bt_standard
from full.normal_y import normalize

from . import j_mixed_names as names
from . import j_unary as path
from . import mixed_parents as mp
from .j_exterior import _copy_once, _mixed, _path
from .j_grade_names import _crop
from .j_prices import _decode
from .j_trees import price
from .reverse_open import _need


def _route(t, r):
    return _path(t[: r + 1]) + [r] if r else [0]


def _opening(b, q, r, k):
    """取退回后实点。特别地，不能把第一枚 K₀ 末叶的探测列先压缩。"""
    x = len(b) - 1
    p = b[x][0][0]
    u, loc = names._locate(b)
    W, dest = names._open(b, (1,), q)
    a = 1
    width = len(u) - 2
    pos = {i: v + width for i, v in loc.items()}
    top = width + 1
    d, _ = k
    exposed = q < p and (
        r > q or r == q and q > 0 and k >= (1, inf) or r == q == 0 and d == 2
    )
    if exposed:
        if q:
            W.pop()
        else:
            probe = _decode(W)
            upper = probe[:-1] + (probe[-1] + 1,)
            width = len(upper) - 2
            top = width + 1
            pos = {i: v + width for i, v in loc.items()}
            g = wy.extend((), a, 1)
            W = _crop(
                wy.step(upper, 1, check=False),
                wy.extend(g, top, 0),
                wy.extend((), top, 0),
            )
    else:
        _mixed(W, dest)
        if r or d:
            v, delta = _copy_once(W, a)
            W = list(wy.rows(v, check=False))
            a += delta
            top += delta
            pos = {i: j + delta for i, j in pos.items()}
    if not p:
        pos[0] = a
    state = path._State()
    state.base = a
    state.W = W
    ids = _route(b, r)
    if r == x:
        if exposed:
            bare = len(W) - 1
        else:
            bare = len(W) - 3
        state.bare = (tuple(W), bare)
        if not exposed:
            W.append(W[-2][:-1])
        state.x = pos[x] = len(W) - 1
        state.cost = {a: (1, ids.index(q))}
    elif r:
        state.x = pos[r]
        state.bare = (tuple(W), state.x - int(b[r][0][0] == 0))
        state.cost = {a: (1, inf), top: (2, -1)}
    else:
        state.x = a if d <= 1 else top
        state.bare = (tuple(W), 0)
        state.cost = {a: (1, inf)} if d > 1 else {}
    state.live = {j: pos[h] for j, h in enumerate(ids)}
    state.original = {**state.live, 0: 1}
    if not r:
        state.live[0] = state.x
    return state, ids


def _local(ids, k):
    d, s = k
    return d, ids.index(s) if 0 <= s < inf else s


def _encode(b, q, r, fees):
    state, ids = _opening(b, q, r, fees[0])
    for j, k in enumerate(fees):
        state.write(len(ids), _local(ids, k), j + 1 == len(fees))
        ids.append(len(b) + j)
    y = normalize(_decode(state.W))
    _need(wy.standard(y), "转入右链后的 Y 不标准")
    return y


def _split(t):
    for i, c in enumerate(t[1:], 1):
        if len(c) != 1:
            raise ValueError("每个非根列恰好一槽")
        p, h = c[0]
        if h == price(2, i):
            continue
        d, q = path._key(i, h)
        _need(d == 1 and 0 <= q < i, "偏离纯 J₂ 树的第一笔应为单独早名")
        b = t[:i] + (((p, price(2, i)),),)
        _need(bt_standard(b) and q in _path(b), "上盖或第一旧名不正确")
        return b, q
    raise ValueError("缺少第一次早名")


def invert(t):
    """读 BT。右链第一笔可付给第一早名的宿主或此前任一首父。"""
    t = tuple(t)
    _need(len(t) > 1 and bt_standard(t), "需要标准非平凡 BT 表")
    b, q = _split(t)
    start = len(b)
    if start == len(t):
        return names.invert(t)
    _need(t[start], "右链入口不能空")
    r = t[start][0][0]
    _need(r in _route(b, start - 1), "没有退到第一笔的祖先")
    fees = []
    for i, c in enumerate(t[start:], start):
        _need(len(c) == 1 and (i == start or c[0][0] == i - 1), "退回之后不是单链")
        k = path._key(i, c[0][1])
        _need(k <= (2, -1), "当前费用高于 J₂")
        fees.append(k)
    return _encode(b, q, r, fees)


@lru_cache(maxsize=512)
def _tops(t):
    x = len(t)
    out = []
    for r in reversed(_route(t, x - 1)):
        b = t + (((r, price(2, x)),),)
        if not bt_standard(b):
            continue
        out.append((b, None, mp.invert(b)))
        for q in reversed(_path(b)):
            z = names._make(b, (1,), q)
            if bt_standard(z):
                out.append((b, q, names.invert(z)))
    return tuple(out)


def _head(y):
    t = ((),)
    for _ in range(len(y)):
        choice = next((v for v in _tops(t) if v[2] <= y), None)
        _need(choice is not None, "找不到适用的纯树入口")
        t, q, _ = choice
        if q is not None:
            return t, q
    raise ValueError("纯树部分超过输入长度界")


def _choices(t, r):
    ks = (
        [(2, -1), (1, inf)]
        + [(1, q) for q in reversed(_route(t, r))]
        + [(1, -1), (0, inf)]
    )
    for k in ks:
        z = t + (((r, path._price(len(t), *k)),),)
        if bt_standard(z):
            yield k, z


@lru_cache(maxsize=512)
def _turns(b, q):
    out = []
    t = names._make(b, (1,), q)
    for r in reversed(_route(b, len(b) - 1)):
        for k, z in _choices(t, r):
            try:
                out.append((r, k, z, _encode(b, q, r, (k,))))
            except (ValueError, IndexError, ArithmeticError, KeyError):
                continue
    return tuple(out)


def predict(y):
    """不预给退回点。按物理词的终结码定位纯树、第一旧名和右链。"""
    y = tuple(y)
    _need(len(y) > 3 and wy.standard(y), "需要带有完整早名的标准 Y")
    b, q = _head(y)
    t = names._make(b, (1,), q)
    if invert(t) == y:
        return t
    choice = next((c for c in _turns(b, q) if c[-1] <= y), None)
    _need(choice is not None, "找不到右链第一笔")
    r, k, t, w = choice
    state, ids = _opening(b, q, r, k)
    for _ in range(len(y)):
        if y == w:
            _need(invert(t) == y, "右链复写不符")
            return t
        state.write(len(ids), _local(ids, k), False)
        ids.append(len(t) - 1)
        for k, z in _choices(t, len(t) - 1):
            try:
                v = state.close(len(ids), _local(ids, k))
            except (ValueError, IndexError, ArithmeticError, KeyError):
                continue
            if v <= y:
                t, w = z, v
                break
        else:
            raise ValueError("没有可继续的费用")
    raise ValueError("未在长度范围内结束")
