"""同一附高里连续多枚外名。每个参数是一对（正重复数，同侧材料）。"""

from __future__ import annotations

from full import ordinal_y as oy
from full import weak_y as y
from full.embedding import bt_standard
from full.normal_y import normalize
from low.native_bt import _copy, bt_step

from . import multik as m
from .strong_anchors import I, K


def key(d, x, p, k, B):
    return (
        K(x, x) * d
        + K(x, p) * k
        + tuple(c or ((x, ()),) for c in _copy(B, 0, x + d + k + 1))
    )


def target(d, heads, ordinary=(), tail=None):
    from .ledge_v_port import D

    c = tuple((0, key(d, 1, 0, r, B)) for r, B in heads)
    c += tuple(D(d, b if any(b) else ((),) + b)[1][0] for b in ordinary)
    if tail is not None:
        c += tuple((0, K(1, 1) * k) for k in tuple(tail) + (0,))
    return (), c


def raw(d, heads, ordinary=(), tail=None, seal=False):
    w = m.basic(d, len(heads) + 1, ordinary, tail)
    v = list(w[:3])
    for j, (k, T) in enumerate(heads):
        i = 3 + 4 * j
        q, g, u, t = w[i : i + 4]
        assert k > 0 and oy.is_thin(T)
        v.extend((q, g))
        v.extend((u, t) * k)
        v.extend(z + u - 1 for z in T)
    v.extend(w[3 + 4 * len(heads) :])
    if seal:
        assert not ordinary and tail is None and not heads[-1][-1]
        v[-1] -= 1
    return tuple(v)


def anchor(bt, d, r):
    assert r >= 1
    if r == 1:
        return m.anchor(bt, d, 1)
    return target(d, ((r, ()),)) if bt else normalize(raw(d, ((r, ()),), seal=True))


def summit(bt, d):
    if bt:
        return ((), ((0, K(1, 1) * d + K(1, 0) + I(d + 2)),))
    w = m.basic(d, 2)
    return normalize(w + (w[-2] + 1,))


def test(d, r, n):
    b = anchor(True, d, r)
    assert bt_standard(b)
    assert bt_step(summit(True, d), r - 1) == b
    w = m.basic(d, 2)
    assert y.step(w + (w[-2] + 1,), r - 1, check=False) == raw(d, ((r, ()),))
    if r == 1:
        return
    v = raw(d, ((r, ()),), seal=True)
    for i in range(n):
        t = y.step(v, i, check=False)
        assert y.step(v, i + 1, check=False) == raw(d, ((r - 1, t),))
        assert bt_step(b, i + 1) == target(d, ((r - 1, bt_step(b, i)),))


def upper(bt, d, prior, r):
    if bt:
        return target(d, tuple(prior) + ((r, ()),))
    from full.closed_fees import canonical

    heads = tuple(
        (k, tuple(j for f in oy.components(t) for j in canonical(f))) for k, t in prior
    )
    return normalize(raw(d, heads + ((r, ()),), seal=True))


def build(bt, d, heads, ordinary=(), tail=None, *, verify=True):
    from full.closed_fees import canonical

    heads = tuple((k, tuple(t)) for k, t in heads)
    ordinary = tuple(map(tuple, ordinary))
    tail = None if tail is None else tuple(tail)
    m._valid(d, 2, tail)
    if (
        not heads
        or heads[0] == (1, ())
        or any(type(k) is not int or k < 1 for k, t in heads)
    ):
        raise ValueError("需要至少一枚超过 K 的同高字母，次数须为正")
    if any(x < z for x, z in zip(heads, heads[1:])) or any(
        x < z for x, z in zip(ordinary, ordinary[1:])
    ):
        raise ValueError("各同父价格须不增")
    for i, (k, t) in enumerate(heads):
        if (
            t
            and (i == 0 or heads[i - 1][0] > k)
            and t >= upper(bt, d, heads[:i], k + 1)
        ):
            raise ValueError("同高材料超出本段的完整回放界")
    if ordinary and ordinary[0] >= upper(bt, d, heads, 1):
        raise ValueError("普通材料超出本段的完整回放界")
    valid = bt_standard if bt else y.standard
    if verify and not all(valid(t) for t in tuple(t for k, t in heads) + ordinary):
        raise ValueError("需要标准材料")
    if bt:
        v = target(d, heads, ordinary, tail)
    else:
        thin = lambda t: tuple(k for z in oy.components(t) for k in canonical(z))
        z = raw(
            d,
            tuple((r, thin(t)) for r, t in heads),
            tuple(map(thin, ordinary)),
            tail,
            not heads[-1][1] and not ordinary and tail is None,
        )
        v = m.point(d, 2) + z[2:]
        if verify:
            assert v == normalize(z), (d, heads, ordinary, tail, z, normalize(z))
    if verify:
        assert valid(v)
    return v


def _read_bt(d, t):
    from full.closed_fees import from_bt

    if len(t) != 2 or t[0] or any(p for p, h in t[1]):
        return None
    row = t[1]
    heads = []
    ordinary = []
    tail = None
    for i, (_, h) in enumerate(row):
        if not h or h[:d] != K(1, 1) * d or len(h) == d:
            if row[-1] != (0, ()) or any(a != K(1, 1) * len(a) for p, a in row[i:]):
                return None
            tail = tuple(len(a) for p, a in row[i:-1])
            break
        count = 0
        while h[d + count : d + count + 1] == K(1, 0):
            count += 1
        if count:
            if ordinary:
                return None
            g = h[d + count :]
            if g and g[:1] != I(1):
                return None
            H = _copy(
                tuple(() if c == I(1)[0] else c for c in g),
                d + count + 2,
                -d - count - 2,
            )
            heads.append((count, H))
        else:
            if h[d : d + 1] != I(1):
                return None
            ordinary.append(from_bt(d, ((), ((0, h),))))
    return tuple(heads), tuple(ordinary), tail


def _read_y(d, t):
    v = m.point(d, 2)
    if t[: len(v)] != v:
        return None
    p = len(v)
    H = m.Q(p, d + 1)
    table = y.encode(t, check=False)
    heads = []
    ordinary = []
    tail = None
    pos = p + 1
    seal = False
    while pos < len(t):
        if table[pos][p] != H:
            return None
        if pos + 1 == len(t) or table[pos + 1][pos] != H:
            seq = table[-1][pos:]
            if any(
                len(h) != 3 or h[0] != H[0] or h[1][1] != i
                for i, h in enumerate(seq, pos)
            ):
                return None
            tail = tuple(y.degree(h) for h in seq)
            break
        u = 2 * t[pos + 1] - t[pos] - 2 * d
        if u <= t[pos + 1]:
            return None
        pos += 2
        count = 0
        while t[pos : pos + 2] == (u, u + 3):
            count += 1
            pos += 2
        if t[pos:] == (u, u + 2):
            if ordinary:
                return None
            heads.append((count + 1, ()))
            seal = True
            break
        end = next((i for i in range(pos, len(t)) if t[i] < u), len(t))
        z = tuple(k - u + 1 for k in t[pos:end])
        if not oy.is_thin(z):
            return None
        if count:
            if ordinary:
                return None
            heads.append((count, normalize(z)))
        else:
            ordinary.append(normalize(z))
        pos = end
    if not heads or not heads[-1][1] and not ordinary and tail is None and not seal:
        return None
    return tuple(heads), tuple(ordinary), tail


def read(bt, d, t):
    t = tuple(t)
    if not m.top(bt, d) <= t < summit(bt, d):
        return None
    data = (_read_bt if bt else _read_y)(d, t)
    if not data:
        return None
    try:
        v = build(bt, d, *data, verify=False)
    except (ValueError, ArithmeticError):
        return None
    return data if v == t else None


def floor(bt, d, t, verify=True):
    """在 K 同高重复的整个严格初段内，读出首重复数、独立材料、是否恰为单槽。"""
    t = tuple(t)
    if not m.top(bt, d) <= t < summit(bt, d):
        raise ValueError("不在首个单裸宿主列与首个内部裸孩子之间")
    if bt:
        h = t[1][0][1]
        count = 0
        while h[d + count : d + count + 1] == K(1, 0):
            count += 1
        if not count:
            raise ValueError("没有外名头")
        g = h[d + count :]
        if g[:1] == I(1):
            x = _copy(
                tuple(() if c == I(1)[0] else c for c in g),
                d + count + 2,
                -d - count - 2,
            )
        elif not g:
            x = ()
        else:
            return None
    else:
        count = 1
        while anchor(bt, d, count + 1) <= t:
            count += 1
        if t < build(False, d, ((count, (1,)),), verify=False):
            x = ()
        else:
            p = len(m.point(d, 2))
            idx = p + 3 + 2 * count
            u = t[idx]
            j = next((j for j in range(idx, len(t)) if t[j] < u), len(t))
            data = tuple(a - u + 1 for a in t[idx:j])
            if not oy.is_thin(data):
                return None
            x = normalize(data)
    if not x and count == 1:
        return None
    if x >= anchor(bt, d, count + 1):
        return None
    base = build(bt, d, ((count, x),), verify=False)
    if verify:
        assert x < t
        unit = () if bt else 1
        assert base <= t < build(bt, d, ((count, x + (unit,)),), verify=False)
    return count, x, base == t


def before(bt, d, heads, ordinary, tail, *, verify=True):
    tail = tuple(tail)
    if not tail or tail[-1] <= 0:
        raise ValueError("仅有正末次可以取下侧")
    u = build(bt, d, heads, ordinary, tail, verify=verify)
    if bt:
        v = ((), u[1][:-2] + ((0, K(1, 1) * (tail[-1] - 1) + I(1)),))
        if verify:
            assert bt_standard(v)
    else:
        v = u[:-1] + (u[-1] - 1,)
        if verify:
            assert y.standard(v)
    return v


def read_before(bt, d, t):
    t = tuple(t)
    if not m.top(bt, d) <= t < summit(bt, d):
        return None
    if bt:
        if len(t) != 2 or not t[1]:
            return None
        p, h = t[1][-1]
        e = len(h)
        if p or not 1 <= e <= d or h != K(1, 1) * (e - 1) + I(1):
            return None
        v = ((), t[1][:-1] + ((0, K(1, 1) * e), (0, ())))
    else:
        v = t[:-1] + (t[-1] + 1,)
    ans = read(bt, d, v)
    if not ans or not ans[-1] or not ans[-1][-1]:
        return None
    return ans if before(bt, d, *ans, verify=False) == t else None
