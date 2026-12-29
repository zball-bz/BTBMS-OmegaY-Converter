"""(1,3,10) 的保序编码与 (1,4) 以前的分层上界。见 upper_levels.md。"""

from __future__ import annotations

from full import weak_y as wy
from full.embedding import bt_standard
from low.native_bt import bt_step, parse_bt, show_bt
from .strong_anchors import I, K

TOP = (1, 3, 10)
END = (1, 4)
BOUND = parse_bt("(0)(1^(2,2),1^(2,1),1)")
LIMIT = parse_bt("(0)(1^(2,2)(2))")
DELTA = (2,)
BARE = ()


def level(h, ds):
    return ds[h[0][1]] + wy.degree(h)


def heights(table):
    return tuple(
        sum(h == wy.extend((), i, 1) for i, h in enumerate(c)) for c in table
    )


def price(h, ds):
    """有名字的版本，在 (1,3,10) 以下生成真正标准的 BT 表。"""
    if not h:
        return ()
    return (DELTA,) * level(h, ds) + ((1, wy.root(h)),)


def column(c, ds):
    x, last, earlier = len(c), (), ()
    slots = []
    for p in range(x - 1, -1, -1):
        if c[p] <= last:
            continue
        last = c[p]
        h = price(last, ds)
        j = 0
        while j < min(len(earlier), len(h)) and earlier[j] == h[j]:
            j += 1
        for letter in h[j:]:
            slots.append((p, K(x, x if letter == DELTA else letter[1])))
        earlier = h
    return tuple(slots)


def _raw(w):
    table = wy.encode(w)
    ds = heights(table)
    return tuple(column(c, ds) for c in table)


def embed(w):
    w = tuple(w)
    if w >= TOP:
        raise ValueError("只保证 (1,3,10) 严格以前是标准嵌入")
    return _raw(w)


def _control(w):
    a, lower, p = wy.cut(w)
    ds = heights(a)
    g = tuple(column(c, ds) for c in a[:-1])
    if p < 0:
        return g
    return g + (column(((),) * p + lower[p:], ds) + ((p, ()),),)


def cap(w):
    w = tuple(w)
    if w == TOP:
        return BOUND
    if not w or w > TOP:
        raise ValueError("只处理不超过 (1,3,10) 的非空标准词")
    return _control(w)


def inverse(b):
    """有限语法逆。每条记录的第一个末根字母结束该条记录。"""
    profiles, table, ds, marks, words = [], [], [], [], []
    for x, col in enumerate(b):
        direct = {}
        last = x
        grade = 0
        current = -1
        for p, h in col:
            if not 0 <= p < last or current not in (-1, p):
                raise ValueError("记录父号没有严格下降")
            current = p
            if h == K(x, x):
                grade += 1
                continue
            if len(h) != 1 or len(h[0]) != 2:
                raise ValueError("每个高字必须是双裸列")
            q = h[0][1][0]
            if not 0 <= q <= p or h != K(x, q):
                raise ValueError("非法末根")
            if grade == ds[q] + 1:
                label = wy.extend((), q, 1)
            elif grade == ds[q]:
                label = wy.extend((), q, 0)
            elif 0 <= grade < ds[q]:
                r = marks[q][grade]
                label = wy.extend(wy.extend((), r, 1), q, 0)
            else:
                raise ValueError("地址所在层不符")
            direct[p] = label
            last, current = p, -1
        if current != -1:
            raise ValueError("最后一枚记录尚无末根")
        c = [()] * x
        r = None
        for i in range(x - 1, -1, -1):
            if i in direct:
                c[i] = direct[i]
                r = i
            elif r is not None:
                c[i] = min(table[r][i], profiles[i].floor(c[r]))
        c = tuple(c)
        m = tuple(i for i, h in enumerate(c) if h == wy.extend((), i, 1))
        z = wy._save(profiles, c, check=True)
        words.append(z)
        table.append(c)
        profiles.append(wy._profile(profiles, c, z))
        ds.append(len(m))
        marks.append(m)
    w = tuple(words)
    if embed(w) != tuple(b):
        raise ValueError("此表不在像内")
    return w


def tier(m):
    return wy.step(END, m)


def ceiling(m):
    """(1,4)[m] 的较强秩上界。m=1 时是闭高 I。"""
    if m < 1:
        raise ValueError("需要正层号")
    return ((), ((0, K(1, 1)),) * (m - 1) + ((0, I(1)),))


def finite_cap(d, k):
    return ((), ((0, K(1, 1)),) * d + ((0, ()),) * (k + 1))


def counts(w, d):
    a = wy.encode(w)
    ds = heights(a)
    if any(i > d for i in ds):
        raise ValueError("有列超过层数限制")
    top = []
    for j, c in enumerate(a):
        top.append(sum(ds[i] == d and h >= wy.extend((), i, 0) for i, h in enumerate(c)))
    return ds, tuple(top)


def compact(h, ds, top, d):
    if not h:
        return ()
    g = level(h, ds)
    prefix = (DELTA,) * g
    if wy.degree(h):
        return prefix
    q = wy.root(h)
    if g == d:
        return prefix + (BARE,) * (top[q] + 1)
    return prefix + ((1, q),)


def check_step(w, n, d):
    """核对行序和复制下的不变量，非标准的中间表不作秩同一性假设。"""
    ds, top = counts(w, d)
    rows = wy.rows(w)
    for j, row in enumerate(rows):
        hx = tuple(h for h, p in row)
        for order in (tuple(price(h, ds) for h in hx), tuple(compact(h, ds, top, d) for h in hx)):
            assert all(s < t for s, t in zip(order, order[1:]))
        assert tuple(top[wy.root(h)] + 1 for h in hx if not wy.degree(h) and level(h, ds) == d) == tuple(range(1, top[j] + 1))
    z = wy.step(w, n)
    zs, zt = counts(z, d)
    a = wy.bad_root(wy.encode(w)[-1])
    for p, q in ((ds, zs), (top, zt)):
        assert q == p[:-1] + (p[a:-1] * n if a >= 0 else ())
    b = _control(w)
    assert _raw(z) == (bt_step(b, n) if a >= 0 else b)


def _words(prefix, depth, digit):
    yield prefix
    if len(prefix) >= depth:
        return
    for i in range(1, digit + 1):
        x = prefix + (i,)
        if x >= TOP or not wy.standard(x):
            break
        yield from _words(x, depth, digit)


def main(depth=5, digit=40, branches=2):
    assert bt_standard(BOUND) and bt_standard(LIMIT)
    for n in range(9):
        assert embed(wy.step(TOP, n)) == bt_step(BOUND, n + 1)
    for m in range(2, 7):
        y = tier(m)
        t = ceiling(m)
        assert bt_standard(t) and t < bt_step(LIMIT, m)
        for n in range(branches + 1):
            z = wy.step(y, n)
            assert max(counts(z, m - 1)[1]) == n
            assert finite_cap(m - 1, n) == bt_step(t, n + 1)
            for k in range(branches + 1):
                check_step(z, k, m - 1)
    previous = None
    count = 0
    for w in _words((1, 3, 9), depth, digit):
        t = embed(w)
        assert inverse(t) == w and bt_standard(t) and bt_standard(cap(w))
        assert previous is None or previous < t
        for n in range(branches + 1):
            check_step(w, n, 1)
        previous = t
        count += 1
    print("已核对从 (1,3,9) 开始的", count, "个不同标准词。")
    for n in range(1, 6):
        print(tier(n), "上界为", show_bt(ceiling(n)))


if __name__ == "__main__":
    import sys
    main(*(int(x) for x in sys.argv[1:]))
