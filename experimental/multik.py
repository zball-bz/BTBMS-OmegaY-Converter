"""带多个同一外名的高位候选。"""

from __future__ import annotations

from full import ordinal_y as oy
from full import weak_y as y
from full.embedding import bt_standard
from full.normal_y import normalize
from low.native_bt import bt_step

from .strong_anchors import I, K


def Q(i, k=0):
    return y.extend((), i, k)


def price(p, j, d, k):
    H = Q(p, d + 1)
    return H if k > d else y.extend(H, j, k)


def skeleton(d, count):
    c = [(), (Q(0),), (Q(0), Q(1))]
    p = 2
    H = Q(p, d + 1)
    row = c[p] + (H,)
    for _ in range(count):
        q = len(c)
        c.extend([row, row + (H,)])
        row = row + (price(p, q, d, 0), Q(0))
    return tuple(c), row


def basic(d, copies, material=(), tail=None, seal=False):
    # copies 是前置的 K 笔数，首 K 由 p 给出，余下各占一枚弱对。
    if type(copies) is not int or copies < 1:
        raise ValueError("K 的笔数须为正")
    if type(d) is not int or d < 0:
        raise ValueError("次数须非负")
    s = copies - 1 + len(material)
    if not s:
        raise ValueError("需要一枚标点")
    c, nextrow = skeleton(d, s)
    vis = list(c)
    if tail is not None:
        vis.append(nextrow)
        for k in tail:
            z = len(vis) - 1
            vis.append(vis[-1] + (price(2, z, d, k),))
    w = y.decode(tuple(vis), check=True)
    v = list(w[:3])
    for i in range(s):
        q, g = w[3 + 2 * i : 5 + 2 * i]
        u = 2 * g - q - 2 * d
        v.extend((q, g))
        if i < copies - 1:
            v.extend((u, u + 3))
        else:
            T = material[i - copies + 1]
            assert oy.is_thin(T)
            v.extend(m + u - 1 for m in T)
    if tail is not None:
        v.extend(w[len(c) :])
    if seal:
        assert not material and tail is None
        v[-1] -= 1
    return tuple(v)


def target(d, copies):
    return ((), ((0, K(1, 1) * d + K(1, 0)),) * copies)


def cap(d):
    return ((), ((0, K(1, 1) * d + K(1, 0) + I(1)),))


def point(d, copies):
    if copies == 1:
        return (1, d + 3, d + 4, 2, d + 5, d + 8, d + 10)
    return normalize(basic(d, copies, seal=True))


def infinity(d):
    w = basic(d, 2)
    return w + (w[-2],)


def check(d, copies, N):
    assert copies >= 2
    z = basic(d, copies, seal=True)
    b = target(d, copies)
    assert bt_standard(b)
    assert bt_step(cap(d), copies - 1) == b
    if copies >= 3:
        assert y.step(infinity(d), copies - 2, check=False) == basic(d, copies)
    T = (1,)
    for n in range(N):
        zstep = y.step(z, n, check=False)
        if copies >= 3:
            assert zstep == basic(d, copies - 1, (T,))
        else:
            # 首次闭合只保留短冠，仍按同一份原始重放式检查。
            assert zstep == z[:-2] + tuple(j + z[-2] - 1 for j in T)
        T = zstep
    return len(T)


def top(bt, d):
    return cap(d) if bt else normalize(infinity(d))


def anchor(bt, d, copies):
    return target(d, copies) if bt else point(d, copies)


def _valid(d, copies, tail):
    if type(d) is not int or d < 0 or type(copies) is not int or copies < 2:
        raise ValueError("需非负次数和至少两枚完整外名")
    if tail is not None and (
        any(type(i) is not int or i < 0 or i > d for i in tail)
        or tuple(sorted(tail, reverse=True)) != tail
    ):
        raise ValueError("末尾次数应不增且不超过 d")


def build(bt, d, copies, materials=(), tail=None, *, verify=True):
    """同侧装入。tail=None 没有末裸，tail=() 有一枚额外末裸。"""
    from full.closed_fees import canonical

    from .ledge_v_port import D

    materials = tuple(map(tuple, materials))
    tail = None if tail is None else tuple(tail)
    _valid(d, copies, tail)
    if not materials and tail is None:
        return anchor(bt, d, copies)
    if any(a < b for a, b in zip(materials, materials[1:])):
        raise ValueError("各片必须不增")
    if materials and materials[0] >= anchor(bt, d, copies + 1):
        raise ValueError("首片达到下一个完整外名")
    valid = bt_standard if bt else y.standard
    if verify and not all(map(valid, materials)):
        raise ValueError("需要标准材料")
    if bt:
        c = target(d, copies)[1]
        c += tuple(D(d, t if any(t) else ((),) + t)[1][0] for t in materials)
        if tail is not None:
            c += tuple((0, K(1, 1) * k) for k in tail + (0,))
        t = ((), c)
    else:
        thin = tuple(
            tuple(v for a in oy.components(t) for v in canonical(a)) for t in materials
        )
        w = basic(d, copies, thin, tail)
        t = point(d, 2) + w[2:]
        if verify:
            assert t == normalize(w), (d, copies, materials, tail, t, normalize(w))
    if verify:
        assert valid(t)
    return t


def _from_bt(d, t):
    from full.closed_fees import from_bt

    if len(t) != 2 or t[0] or any(p for p, h in t[1]):
        return None
    row = t[1]
    K0 = target(d, 1)[1][0]
    m = next((i for i, a in enumerate(row) if a != K0), len(row))
    if m < 2:
        return None
    take = m
    stem = K(1, 1) * d + I(1)
    materials = []
    while take < len(row) and row[take][1][: d + 1] == stem:
        materials.append(from_bt(d, ((), (row[take],))))
        take += 1
    tail = None
    if take < len(row):
        if row[-1] != (0, ()) or any(h != K(1, 1) * len(h) for p, h in row[take:]):
            return None
        tail = tuple(len(h) for p, h in row[take:-1])
    return m, tuple(materials), tail


def _from_y(d, t):
    stem = point(d, 2)
    if t == stem:
        return 2, (), None
    p = len(stem)
    if t[:p] != stem or len(t) < p + 2 or t[p] != 4:
        return None
    a = y.encode(t, check=False)
    h = Q(p, d + 1)
    current = p + 1
    m = 1
    materials = []
    tail = None
    while current < len(t):
        if a[current][p] != h:
            return None
        g = current + 1
        if g >= len(t) or a[g][current] != h:
            seq = a[-1][current:]
            if any(
                len(row) != 3 or row[0] != h[0] or row[1][1] != i
                for i, row in enumerate(seq, current)
            ):
                return None
            tail = tuple(y.degree(row) for row in seq)
            break
        u = 2 * t[g] - t[current] - 2 * d
        if u <= t[g]:
            return None
        r = g + 1
        if t[r : r + 2] == (u, u + 3) and not materials:
            m += 1
            current = r + 2
            continue
        if t[r:] == (u, u + 2) and not materials:
            return m + 1, (), None
        j = next((i for i in range(r, len(t)) if t[i] < u), len(t))
        z = tuple(k - u + 1 for k in t[r:j])
        if not oy.is_thin(z):
            return None
        materials.append(normalize(z))
        current = j
    if m < 2 or not materials and tail is None:
        return None
    return m, tuple(materials), tail


def read(bt, d, t):
    """识别恰好属于本模板的标准项。返回 K 的笔数、闭材料元组与可选末次串。"""
    t = tuple(t)
    if t < anchor(bt, d, 2) or t >= top(bt, d):
        return None
    found = (_from_bt if bt else _from_y)(d, t)
    if found is None:
        return None
    try:
        replay = build(bt, d, *found, verify=False)
    except (ValueError, ArithmeticError):
        return None
    return found if replay == t else None


def branch_index(bt, d, x):
    """取最大的 m 使 R_m 不超过 x。要求 x 在两枚完整外名至单裸宿主列之前。"""
    x = tuple(x)
    if x < anchor(bt, d, 2) or x >= top(bt, d):
        return None
    if bt:
        v = target(d, 1)[1][0]
        return next((i for i, a in enumerate(x[1]) if a != v), len(x[1]))
    count = 2
    while anchor(False, d, count + 1) <= x:
        count += 1
    return count


def before(bt, d, copies, materials, tail, verify=True):
    """末次 e>0 的下侧版本。BT 末尾 L_e,裸 改成一笔 L_{e-1} I。"""
    tail = tuple(tail)
    if not tail or tail[-1] <= 0:
        raise ValueError("下侧版本只用于正末次")
    v = build(bt, d, copies, materials, tail, verify=verify)
    if bt:
        v = ((), v[1][:-2] + ((0, K(1, 1) * (tail[-1] - 1) + I(1)),))
        if verify:
            assert bt_standard(v)
    else:
        v = v[:-1] + (v[-1] - 1,)
        if verify:
            assert y.standard(v)
    return v


def read_before(bt, d, t):
    """识别正末次下侧版本。"""
    if type(d) is not int or d < 1:
        return None
    t = tuple(t)
    if not anchor(bt, d, 2) <= t < top(bt, d):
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
    if ans is None or not ans[2] or not ans[2][-1]:
        return None
    return ans if before(bt, d, *ans, verify=False) == t else None
