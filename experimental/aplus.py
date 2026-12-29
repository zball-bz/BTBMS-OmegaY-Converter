"""同一高度内的第一枚 K 和它以后的独立材料。"""

from __future__ import annotations

from full import ordinal_y as oy
from full import weak_y as y
from full.embedding import bt_standard
from full.normal_y import normalize
from low.native_bt import _copy, bt_step

from . import multik as mk
from .strong_anchors import I, K


def price(d, x, p, B):
    return (
        K(x, x) * d + K(x, p) + tuple(c or ((x, ()),) for c in _copy(B, 0, x + d + 2))
    )


def U(d, B):
    return ((), ((0, price(d, 1, 0, B)),))


def A(d):
    return ((), ((0, K(1, 1) * d + K(1, 0) * 2),))


def raw(d, extra, count=0, ordinary=(), tail=None):
    c = count + len(extra) + 1
    y0 = mk.basic(d, c, ordinary, tail)
    out = list(y0[:3])
    for j, T in enumerate(extra):
        i = 3 + 4 * j
        out.extend(y0[i : i + 4])
        assert T and oy.is_thin(T)
        out.extend(k + y0[i + 2] - 1 for k in T)
    return tuple(out) + y0[3 + len(extra) * 4 :]


def target(d, extra, count=0, ordinary=(), tail=None):
    from .ledge_v_port import D

    c = tuple((0, price(d, 1, 0, B)) for B in extra)
    c += mk.target(d, count)[1]
    c += tuple(D(d, b if any(b) else ((),) + b)[1][0] for b in ordinary)
    if tail is not None:
        c += tuple((0, K(1, 1) * k) for k in tuple(tail) + (0,))
    return (), c


def Z(d):
    q = raw(d, ((1,),))
    return q + (q[-1] + 2,)


def check(d, N=6):
    assert bt_standard(A(d))
    for i in range(N):
        b = A(d)
        assert bt_step(b, i + 1) == U(d, bt_step(b, i))
        x = Z(d)
        assert y.step(x, i + 1, check=False) == raw(d, (y.step(x, i, check=False),))


def top(bt, d):
    return A(d) if bt else normalize(Z(d))


def chamber(bt, d, extra, count):
    if count < 1:
        raise ValueError("末 K 至少一次")
    if bt:
        return target(d, extra, count)
    from full.closed_fees import canonical

    thin = tuple(
        tuple(k for a in oy.components(t) for k in canonical(a)) for t in extra
    )
    w = raw(d, thin, count)
    return normalize(w[:-1] + (w[-1] - 1,))


def build(bt, d, extra, count=0, ordinary=(), tail=None, *, verify=True):
    from full.closed_fees import canonical

    extra = tuple(tuple(t) for t in extra)
    ordinary = tuple(tuple(t) for t in ordinary)
    tail = None if tail is None else tuple(tail)
    if type(count) is not int or count < 0:
        raise ValueError("完整 K 次数应非负")
    mk._valid(d, 2, tail)
    if (
        not extra
        or not extra[-1]
        or any(a < b for a, b in zip(extra, extra[1:]))
        or extra[0] >= top(bt, d)
    ):
        raise ValueError("首批需要非空的正材料不增串，各片应低于同高双外名")
    if ordinary:
        if any(a < b for a, b in zip(ordinary, ordinary[1:])) or ordinary[0] >= chamber(
            bt, d, extra, count + 1
        ):
            raise ValueError("第二批材料顺序错误或超界")
    valid = bt_standard if bt else y.standard
    if verify and not all(map(valid, extra + ordinary)):
        raise ValueError("请使用标准材料")
    if bt:
        v = target(d, extra, count, ordinary, tail)
    else:
        thin = lambda data: tuple(
            tuple(k for a in oy.components(t) for k in canonical(a)) for t in data
        )
        w = raw(d, thin(extra), count, thin(ordinary), tail)
        if count and not ordinary and tail is None:
            w = w[:-1] + (w[-1] - 1,)
        v = mk.point(d, 2) + w[2:]
        if verify:
            assert v == normalize(w), (v, normalize(w), w)
    if verify:
        assert valid(v)
    return v


def _read_bt(d, t):
    from full.closed_fees import from_bt

    if len(t) != 2 or t[0] or any(p for p, h in t[1]):
        return None
    extra = []
    ordinary = []
    count = 0
    tail = None
    stem = K(1, 1) * d + K(1, 0)
    for i, (p, h) in enumerate(t[1]):
        if h == stem:
            if ordinary:
                return None
            count += 1
        elif h[: d + 2] == stem + I(1):
            if count or ordinary:
                return None
            x = _copy(
                tuple(() if c == I(1)[0] else c for c in h[d + 1 :]), d + 3, -(d + 3)
            )
            extra.append(x)
        elif h[: d + 1] == K(1, 1) * d + I(1):
            ordinary.append(from_bt(d, ((), ((0, h),))))
        else:
            if t[1][-1] != (0, ()) or any(T != K(1, 1) * len(T) for _, T in t[1][i:]):
                return None
            tail = tuple(len(T) for _, T in t[1][i:-1])
            break
    return tuple(extra), count, tuple(ordinary), tail


def _read_y(d, t):
    stem = mk.point(d, 2)
    if t[: len(stem)] != stem:
        return None
    p = len(stem)
    H = mk.Q(p, d + 1)
    rows = y.encode(t, check=False)
    extra = []
    ordinary = []
    count = 0
    tail = None
    j = p + 1
    seal = False
    while j < len(t):
        if rows[j][p] != H:
            return None
        if j + 1 == len(t) or rows[j + 1][j] != H:
            seq = rows[-1][j:]
            if any(
                len(k) != 3 or k[0] != H[0] or k[1][1] != i
                for i, k in enumerate(seq, j)
            ):
                return None
            tail = tuple(y.degree(k) for k in seq)
            break
        u = 2 * t[j + 1] - t[j] - 2 * d
        if u <= t[j + 1]:
            return None
        j += 2
        if t[j:] == (u, u + 2):
            if ordinary:
                return None
            count += 1
            seal = True
            break
        strong = t[j : j + 2] == (u, u + 3)
        if strong:
            if ordinary:
                return None
            j += 2
        end = next((k for k in range(j, len(t)) if t[k] < u), len(t))
        T = tuple(k - u + 1 for k in t[j:end])
        if not oy.is_thin(T):
            return None
        if not strong:
            ordinary.append(normalize(T))
        elif T:
            if count:
                return None
            extra.append(normalize(T))
        else:
            count += 1
        j = end
    if count and not ordinary and tail is None and not seal:
        return None
    return tuple(extra), count, tuple(ordinary), tail


def read(bt, d, t):
    t = tuple(t)
    if not mk.top(bt, d) <= t < top(bt, d):
        return None
    data = (_read_bt if bt else _read_y)(d, t)
    if not data:
        return None
    try:
        replay = build(bt, d, *data, verify=False)
    except (ValueError, ArithmeticError):
        return None
    return data if replay == t else None


def floor(bt, d, t, *, verify=True):
    """在同高 K 后至少一枚闭根的整段，取第一片材料及是否恰好位于左端。"""
    t = tuple(t)
    if not mk.top(bt, d) <= t < top(bt, d):
        raise ValueError("需要同高第一片闭材料范围内的标准项")
    if bt:
        h = t[1][0][1]
        assert h[: d + 2] == K(1, 1) * d + K(1, 0) + I(1)
        b = _copy(tuple(() if c == I(1)[0] else c for c in h[d + 1 :]), d + 3, -(d + 3))
    else:
        prefix = mk.top(False, d)
        pos = len(prefix) - 1
        u = prefix[pos]
        right = next((i for i in range(pos, len(t)) if t[i] < u), len(t))
        z = tuple(a - u + 1 for a in t[pos:right])
        assert oy.is_thin(z)
        b = normalize(z)
    if not b or not b < t:
        raise ArithmeticError("独立材料没有严格降低")
    a = build(bt, d, (b,), verify=False)
    if verify:
        unit = () if bt else 1
        assert (bt_standard if bt else y.standard)(b)
        assert a <= t < build(bt, d, (b + (unit,),), verify=False)
    return b, a == t
