"""K(0) 为首高的同根重复，任意弱尾与第一次在新增列转回首根。"""

from __future__ import annotations

from functools import lru_cache

from full import ordinal_y as oy
from full import weak_y as w
from full.embedding import bt_standard
from full.graft_y import thin_power, thin_standard
from full.normal_y import normalize
from low.native_bt import _copy

from .root_material import thin
from .root_packets import Packet, crown, triplet
from .strong_anchors import K


def attach(x, v):
    return tuple(c or ((x, ()),) for c in _copy(v, 0, x + 1))


def inside(x, t):
    return _copy(tuple(() if c == ((x, ()),) else c for c in t), x + 1, -x - 1)


def mark(d, t):
    """每分量的首个 1 换成一个三点组，其后内容接回到组三点中的第一位。"""
    f = d + 9
    return tuple(
        v
        for a in oy.components(t)
        for v in triplet(d) + tuple(j + f - 1 for j in a[1:])
    )


def raw(d, t, kind="plain", extra=()):
    a = (1, 2, 4) + mark(d, t)
    f = d + 9
    if kind == "closed":
        return a + (f,) + tuple(v + f + 4 for v in extra)
    if kind == "limit":
        return a + (f + 2,)
    if kind == "direct":
        return a + (f,) * extra
    if t and t[-1] == 1:
        return a[:-1] + (a[-1] - 1,)
    return a


def power(d, W):
    b = [()]
    for v in W:
        x = len(b)
        b.append(((0, K(x, x) * d + K(x, 0)),))
        b.extend(attach(x, v))
    return tuple(b)


def add_closed(d, B, u):
    x = len(B)
    v = u if any(u) else ((),) + u
    tail = tuple(c or ((x, ()),) for c in _copy(v, 0, x + d + 1))
    return B + (((0, K(x, x) * d + tail),),)


@lru_cache(maxsize=512)
def limit(bt, d):
    if bt:
        return Packet(d).bt() + (((1, ()), (0, ())),)
    return crown(d) + (4,) + triplet(d) + (d + 11,)


def exponents(bt, word):
    return tuple(k for t in word for k in thin_power(t)) if not bt else tuple(word)


def normal(d, r):
    # 完整首组及其后继不受末尾封口影响。核对生成的整词。
    if len(r) == 6 and r[-1] == d + 16:
        return crown(d)
    z = crown(d) + r[2:]
    if w.standard(z):
        return z
    return normalize(r)


def cutoff(bt, d, W):
    if bt:
        return power(d, W + ((),))
    return normal(d, raw(d, exponents(False, W) + (1,)))


def build(bt, d, W, end=None, *, check=True):
    W = tuple(W)
    if (
        type(d) is not int
        or d < 0
        or not W
        or W[0] >= limit(bt, d)
        or any(u < v for u, v in zip(W, W[1:]))
    ):
        raise ValueError("参数需在跨回点以前并严格按非增序给出")
    leaves = isinstance(end, int)
    if leaves and end < 2:
        raise ValueError("多枚直叶取至少两枚")
    if end and not leaves and end >= cutoff(bt, d, W):
        raise ValueError("材料达到下一个无尾幂")
    valid = bt_standard if bt else w.standard
    if check and not all(map(valid, W + ((end,) if end and not leaves else ()))):
        raise ValueError("用本侧标准参数")
    if bt:
        out = power(d, W)
        if leaves:
            x = len(out)
            out += tuple(((0, K(i, i) * d + (((i, ()),),)),) for i in range(x, x + end))
        elif end is not None:
            out = add_closed(d, out, end)
    else:
        t = exponents(False, W)
        r = (
            raw(d, t, "direct", end)
            if leaves
            else raw(d, t, "closed", thin(end))
            if end is not None
            else raw(d, t)
        )
        out = normal(d, r)
    if check and not valid(out):
        raise ArithmeticError("构造结果不在标准域")
    return out


def from_bt(d, t):
    i = 1
    W = []
    while i < len(t) and t[i] == ((0, K(i, i) * d + K(i, 0)),):
        j = next(
            (x for x in range(i + 1, len(t)) if not t[x] or t[x][0][0] < i), len(t)
        )
        v = inside(i, t[i + 1 : j])
        if not bt_standard(v):
            return None
        W.append(v)
        i = j
    if not W:
        return None
    if i == len(t):
        return tuple(W), None
    if i + 1 < len(t):
        return tuple(W), len(t) - i
    if not t[i] or t[i][0][0] != 0:
        return None
    a = t[i][0][1][d:]
    if not a or a[0] != ((i, ()),):
        return None
    b = _copy(tuple(() if c == ((i, ()),) else c for c in a), i + d + 1, -i - d - 1)
    if not any(b):
        b = b[:-1]
    return tuple(W), b


def from_y(d, t):
    if t == crown(d):
        return ((),), None
    if t[:8] != crown(d) + (4,):
        return None
    k = 8
    W = []
    f = d + 9
    while t[k : k + 3] == triplet(d):
        k += 3
        z = next((j for j in range(k, len(t)) if t[j] <= f), len(t))
        a = (1,) + tuple(n + 1 - f for n in t[k:z])
        if not thin_standard(a):
            return None
        W.append(oy.log_omega(a))
        k = z
    x = t[k:]
    if x == (f, d + 14, d + 16):
        return tuple(W) + ((),), None
    if not W:
        return None
    if not x:
        return tuple(W), None
    if x[0] != f:
        return None
    if len(x) > 1 and x[1] == f:
        return tuple(W), len(x)
    a = tuple(n - d - 13 for n in x[1:])
    if a and (min(a) < 1 or a[0] != 1 or not oy.is_thin(a)):
        return None
    return tuple(W), normalize(a)


def read(bt, d, t):
    if d < 0 or not t or t >= limit(bt, d):
        return None
    try:
        q = (from_bt if bt else from_y)(d, t)
        if not q:
            return None
        W, u = q
        if W[0] >= t or isinstance(u, tuple) and u >= t:
            return None
        if build(bt, d, W, u, check=False) == t:
            return q
    except (ValueError, IndexError, ArithmeticError):
        pass
    return None
