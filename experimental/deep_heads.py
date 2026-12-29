"""旧号一列后在该根接独立弱区。W 给各根的指数，U 是外层独立尾。"""

from __future__ import annotations

from functools import lru_cache
from experimental import multik as mk
from experimental.strong_anchors import I, K
from full import ordinal_y as oy
from full import weak_y as y
from full.closed_fees import canonical
from full.embedding import bt_standard
from full.graft_y import thin_power, thin_standard
from full.normal_y import normalize
from low.native_bt import _copy, bt_step


def base_y(d):
    return mk.basic(d, 2)


def root_raw(d):
    a = base_y(d)
    return a + (a[-2] + 2,)


@lru_cache(maxsize=256)
def root(bt, d):
    if bt:
        return ((), ((0, K(1, 1) * d + K(1, 0) + K(d + 2, 0)),))
    return crown(d,root_raw(d))


def weak(x, B, offset):
    return tuple(c or ((x, ()),) for c in _copy(B, 0, offset))


def fee(d, x, p, W, U=()):
    result = K(x, x) * d
    for alpha in W:
        z = x + 1 + len(result)
        result += K(x, p) + weak(z, alpha, z + 1)
    return result + weak(x, U, x + 1 + len(result))


def target(d, W, U=()):
    return ((), ((0, fee(d, 1, 0, W, U)),))


def packet(T, u):
    return tuple(
        z
        for t in oy.components(T)
        for z in ((u, u + 3) + tuple(i + u - 1 for i in t[1:]))
    )


def material(W):
    return tuple(k for A in W for k in thin_power(A))


def raw(d, W, U=(), seal=False):
    a = base_y(d)
    u = a[-2]
    z = a[:-2] + packet(material(W), u) + tuple(i + u - 1 for i in U)
    if seal:
        assert not W[-1] and not U
        return z[:-1] + (z[-1] - 1,)
    return z


def crown(d, w):
    return mk.point(d, 2) + w[2:]


def limit(bt, d, W):
    return target(d, W + ((),)) if bt else crown(d, raw(d, W + ((),), seal=True))


def build(bt, d, W, U=(), *, verify=True):
    W = tuple(map(tuple, W))
    U = tuple(U)
    if type(d) != int or d < 0 or not W or any(a < b for a, b in zip(W, W[1:])):
        raise ValueError("次数非负，根上的指数按非增排列")
    valid = bt_standard if bt else y.standard
    if verify and not all(map(valid, W + (U,))):
        raise ValueError("各指数和独立尾用本侧标准项")
    if W[0] >= root(bt, d):
        raise ValueError("最大指数超出本段")
    if U and U >= limit(bt, d, W):
        raise ValueError("末尾材料超出回放界")
    if W == ((),) and not U:
        return mk.anchor(bt, d, 1)
    if bt:
        v = target(d, W, U)
    else:
        u = tuple(k for t in oy.components(U) for k in canonical(t))
        x = raw(d, W, u, seal=not U and not W[-1])
        v = crown(d, x)
        if verify:
            assert normalize(x) == v, (d, W, U, v, normalize(x))
    if verify:
        assert valid(v), (bt, d, W, U, v)
    return v


def _read_bt(d, t):
    if len(t) != 2 or t[0] or len(t[1]) != 1 or t[1][0][0]:
        return None
    h = t[1][0][1]
    if h[:d] != K(1, 1) * d:
        return None
    i = d
    W = []
    while h[i : i + 1] == K(1, 0):
        z = i + 2
        i += 1
        j = i
        while j < len(h) and h[j][0][0] >= z:
            j += 1
        if i < j and h[i : i + 1] != I(z):
            return None
        W.append(_copy(tuple(() if c == I(z)[0] else c for c in h[i:j]), i + 2, -i - 2))
        i = j
    U = _copy(tuple(() if c == I(1)[0] else c for c in h[i:]), i + 2, -i - 2)
    return tuple(W), U


def _read_y(d, t):
    a = base_y(d)
    u = a[-2]
    pre = crown(d, a[:-2])
    if t[: len(pre)] != pre:
        return None
    i = len(pre)
    W = []
    while t[i : i + 2] == (u, u + 3):
        i += 2
        j = i
        while j < len(t) and t[j] > u:
            j += 1
        b = (1,) + tuple(x - u + 1 for x in t[i:j])
        if not thin_standard(b):
            return None
        W.append(oy.log_omega(b))
        i = j
    if t[i:] == (u, u + 2):
        return tuple(W) + ((),), ()
    b = tuple(x - u + 1 for x in t[i:])
    if not oy.is_thin(b):
        return None
    return tuple(W), normalize(b)


def read(bt, d, t, *, verify=False):
    t = tuple(t)
    if t == mk.anchor(bt, d, 1):
        return ((),), ()
    if t >= root(bt, d):
        return None
    try:
        data = (_read_bt if bt else _read_y)(d, t)
        if data and build(bt, d, *data, verify=verify) == t:
            return data
    except (IndexError, ValueError, ArithmeticError):
        pass
    return None


def check(dmax=3):
    count = 0
    for d in range(dmax + 1):
        b = root(True, d)
        x = root_raw(d)
        assert bt_standard(b)
        assert normalize(x) == crown(d, x)
        for n in range(5):
            u = y.step(x, n, check=False)
            assert y.step(x, n + 1, check=False) == base_y(d) + tuple(
                i + base_y(d)[-2] - 1 for i in u[1:]
            )
            assert bt_step(b, n + 1) == target(d, (bt_step(b, n),))
            count += 1
    return count


if __name__ == "__main__":
    print(check())


def first(bt, d):
    return build(bt, d, ((((),) if bt else (1,)),), verify=False)


def floor(bt, d, t, *, verify=True):
    """在 [首个内根裸孩子,首个内根旧号) 上取第一指数。"""
    t = tuple(t)
    if t < first(bt, d) or t >= root(bt, d):
        raise ValueError("超出根上的第一个弱区")
    if verify and not (bt_standard if bt else y.standard)(t):
        raise ValueError("需标准项")
    if bt:
        h = t[1][0][1]
        z = d + 2
        offset = z + 1
        end = d + 1
        while end < len(h) and h[end][0][0] >= z:
            end += 1
        v = _copy(
            tuple(() if c == I(z)[0] else c for c in h[d + 1 : end]), offset, -offset
        )
    else:
        k = len(crown(d, base_y(d)))
        u = t[k - 2]
        end = next((i for i in range(k, len(t)) if t[i] <= u), len(t))
        r = (1,) + tuple(a - u + 1 for a in t[k:end])
        v = oy.log_omega(r)
    a = build(bt, d, (v,), verify=verify)
    if verify:
        s = v + (((),) if bt else (1,))
        assert v < a <= t < build(bt, d, (s,), verify=False), (bt, d, t, v)
    return v, a == t
