"""分层收费的统一上界。序数小于 ω^ω，按不增指数串储存。见 cnf_upper.md。"""

from __future__ import annotations

from itertools import combinations_with_replacement

from full import weak_y as wy
from full.embedding import bt_standard
from low.native_bt import bt_step, show_bt
from .strong_anchors import K, I


def summary(c):
    """只读首根正好是所在坐标的分量，在 Cantor 正规和中抹去较小旧尾。"""
    h = []
    for i, z in enumerate(c):
        if z and z[0][1] == i:
            k = z[0][2]
            while h and h[-1] < k:
                h.pop()
            h.append(k)
    return tuple(h)


def profiles(w):
    return tuple(summary(c) for c in wy.encode(w))


def height(w):
    return max(profiles(w), default=())


def _valid(l):
    if any(type(k) is not int or k < 0 for k in l) or any(a < b for a, b in zip(l, l[1:])):
        raise ValueError("指数必须为弱降的非负整数")


def y_diagonal(l):
    """在上界公式中使用完整对角点，空指数串给单根。"""
    _valid(l)
    from full.chain_mass import direct
    return direct(l)


def interval(w):
    """非空标准词所在高度区间的两个 Y 端点及已证 BT 开上界。"""
    w = tuple(w)
    if not w:
        raise ValueError("空词在首个单根以前")
    l = height(w)
    return y_diagonal(l), y_diagonal(l + (0,)), left(l + (0,))


def bt_height(b, *, check=True):
    """真标准 BT 表属于哪一对角区间。空表同单根一样记为零。"""
    b = tuple(b)
    if check and not bt_standard(b):
        raise ValueError("输入不是题设初段中的标准 BT 项")
    if len(b) < 2 or not b[1]:
        return ()
    ret = []
    double = K(1, 1)[0]
    for p, h in b[1]:
        d = 0
        while d < len(h) and h[d] == double:
            d += 1
        if d == len(h):
            ret.append(d)
        else:
            if h[d] < I(1)[0] or h[d] >= double:
                raise ValueError("第一非纯高度越过双裸层边界")
            ret.append(d + 1)
            break
    _valid(ret)
    return tuple(ret)


def bt_interval(b):
    """非空标准 BT 词所在的半开区间。"""
    if not b:
        raise ValueError("空表在首个单根以前")
    l = bt_height(b)
    return left(l), left(l + (0,))


def _letters(x, l):
    return tuple((x - 1, K(x, x) * k) for k in l)


def bt_diagonal(l, width):
    _valid(l)
    return tuple(() if not x else _letters(x, l) for x in range(width))


def bound(w):
    w = tuple(w)
    return bt_diagonal(height(w), len(w))


def left(l):
    """完整 Y 对角点的更强界。"""
    _valid(l)
    if not l:
        return ((),)
    if not l[-1]:
        return ((), _letters(1, l))
    return ((), _letters(1, l[:-1]) + ((0, K(1, 1) * (l[-1] - 1) + I(1)),))


def seed_bound(d):
    if type(d) is not int or d < 0:
        raise ValueError("最高次数不能为负")
    return ((), ((0, K(1, 1) * d + I(1)),))


def word(l):
    """L_d 存作 (2d,0)，B^d[x,q] 存作 (2d+1,q)。裸槽是 (0,0)。"""
    return tuple((2 * k, 0) for k in l)


def first_gap(p, l):
    if not p < l:
        raise ValueError("该位置没有剩余的可用层")
    return next(i for i, k in enumerate(l) if i == len(p) or p[i] != k)


def price(h, ps, l):
    if not h:
        return ()
    root = h[0][1]
    j = first_gap(ps[root], l)
    k = l[j]
    assert h[0][2] <= k
    prefix = word(l[:j])
    if len(h) == 2 and h[0][2] == k:
        return prefix + ((2 * k, 0),)
    assert k > 0
    v = []
    for d in range(k - 1, -1, -1):
        q = next((a for _, a, e in h[:-1] if e <= d), None)
        v.append((2 * d + 2, 0) if q is None else (2 * d + 1, q))
    return prefix + tuple(v)


def _shift(p, a, d):
    return tuple((s, q + d if s % 2 and q >= a else q) for s, q in p)


def check_prices(w, n, l=None):
    w = tuple(w)
    if l is None:
        l = height(w)
    a, head, r = wy.cut(w)
    ps = profiles(w)
    assert max(ps, default=()) <= l
    for row in wy.rows(w):
        v = [price(h, ps, l) for h, p in row]
        assert all(p < q for p, q in zip(v, v[1:]))
        assert not v or v[-1] <= word(l)
    z = wy.step(w, n)
    b, qs = wy.encode(z), profiles(z)
    assert max(qs, default=()) <= l
    if r < 0 or not n:
        return z
    width = len(w) - 1 - r
    for i in range(n):
        delta = (i + 1) * width
        for j in range(r, len(w) - 1):
            y = j + delta
            assert (ps[j] == l) == (qs[y] == l)
            if ps[j] < l:
                assert first_gap(ps[j], l) == first_gap(qs[y], l)
            for k, h in enumerate(a[j]):
                m = k if k < r else k + delta
                assert wy.moved(h, r, delta) == b[y][m]
                assert _shift(price(h, ps, l), r, delta) == price(b[y][m], qs, l)
    return z


def check_diagonal(l, branches=3):
    if not l:
        return
    y = y_diagonal(l)
    b = left(l)
    assert height(y) == tuple(l) and bt_standard(b) and bt_height(b) == tuple(l)
    m = len(l)
    for n in range(branches + 1):
        z = check_prices(y, n)
        smaller = tuple(l[:-1]) + ((l[-1] - 1,) * n if l[-1] else ())
        assert height(z) == smaller
        if l[-1]:
            assert z == y_diagonal(smaller)
            slots = _letters(1, smaller) + ((0, ()),)
            top = bt_step(b, n + int(m > 1))
            assert top[1][:-1] == slots[:-1] and top[1][-1][0] == 0
            s = ((), slots)
        else:
            s = b
        assert bt_step(s, len(z) - 1) == bound(z)


def main(degree=4, length=4, branches=3):
    count = 0
    for d in range(degree + 1):
        seed = seed_bound(d)
        assert bt_standard(seed)
        for n in range(branches + 1):
            assert y_diagonal((d,) * n) == wy.step((1, d + 3), n)
    for m in range(1, length + 1):
        for up in combinations_with_replacement(range(degree + 1), m):
            check_diagonal(tuple(reversed(up)), branches)
            count += 1
    print("已检查", count, "个分层对角点。")
    for d in range(degree + 1):
        print((1, d + 3), "上界为", show_bt(seed_bound(d)))


if __name__ == "__main__":
    import sys
    main(*(int(x) for x in sys.argv[1:]))
