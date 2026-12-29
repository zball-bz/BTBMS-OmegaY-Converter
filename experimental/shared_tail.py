"""一枚 K，任意不增闭串，任意不增的纯次数串，再一裸。"""

from __future__ import annotations

from full import ordinal_y as oy
from full import weak_y as y
from full.closed_fees import Shared as F
from full.closed_fees import canonical
from full.embedding import bt_standard
from full.normal_y import normalize

from . import shared_words as sw
from .strong_anchors import K


def _valid(d, count, seq):
    seq = tuple(seq)
    if (
        type(d) is not int
        or d < 0
        or any(type(k) is not int or k < 0 or k > d for k in seq)
        or tuple(sorted(seq, reverse=True)) != seq
    ):
        raise ValueError("次数串必须不增且各项在 0 到 d 之间")
    if type(count) is not int or count < 1:
        raise ValueError("至少需要一枚闭材料")


def high(d, count, seq):
    seq = tuple(seq)
    _valid(d, count, seq)
    pure = sw.skeleton(d, count + 1)[:-1]
    cols = list(y.encode(pure, check=False))
    H = y.extend((), 1, d + 1)
    for k in seq:
        cols.append(cols[-1] + (y.extend(H, len(cols) - 1, k),))
    return y.decode(cols, check=True)


def raw(d, materials, seq):
    materials = tuple(map(tuple, materials))
    v = high(d, len(materials), seq)
    return sw.raw(d, materials) + v[2 + 2 * len(materials) :]


def build(bt, d, materials, seq, check=True):
    materials = tuple(map(tuple, materials))
    seq = tuple(seq)
    top = sw.build(bt, d, materials, check=check)
    _valid(d, len(materials), seq)
    if bt:
        t = ((), top[1] + tuple((0, K(1, 1) * k) for k in seq + (0,)))
        if check:
            assert bt_standard(t)
        return t
    m = tuple(
        tuple(k for z in oy.components(t) for k in canonical(z)) for t in materials
    )
    stem = F.origin(d)[0]
    z = raw(d, m, seq)
    T = stem + (stem[-1] + 1,) + z[1:]
    if check:
        assert y.standard(T) and T == normalize(z), (d, m, seq, T, normalize(z))
    return T


def read(bt, d, t, check=True):
    t = tuple(t)
    if bt:
        if len(t) != 2 or len(t[1]) < 3 or t[1][-1] != (0, ()):
            return None
        last = len(t[1]) - 1
        while last > 1:
            a, h = t[1][last - 1]
            if a or h != K(1, 1) * len(h):
                break
            last -= 1
        if last == 1:
            return None
        seq = tuple(len(h) for a, h in t[1][last:-1])
        if tuple(sorted(seq, reverse=True)) != seq or any(k > d for k in seq):
            return None
        m = sw.read(True, d, ((), t[1][:last]), check=check)
    else:
        a, b = F.origin(d)
        pref = a + (a[-1] + 1,) + b[:-1]
        if t[: len(pref)] != pref or len(t) == len(pref):
            return None
        # 从末列在实际锚 p 的满价延伸反查所有未带标点的第二号。
        x = len(t) - 1
        row = y.encode(t, check=False)[x]
        H = y.extend((), 4, d + 1)
        if row[4] != H:
            return None
        cut = x
        while (
            cut > 5
            and row[cut - 1]
            and len(row[cut - 1]) == 3
            and row[cut - 1][0] == H[0]
            and row[cut - 1][1][1] == cut - 1
        ):
            cut -= 1
        if cut < 7:
            return None
        seq = tuple(y.degree(h) for h in row[cut:])
        if tuple(sorted(seq, reverse=True)) != seq or any(k > d for k in seq):
            return None
        z = t[:cut]
        m = sw.read(False, d, a if z == pref else z, check=check)
    if m is None:
        return None
    if check and build(bt, d, m, seq) != t:
        return None
    return m, seq
