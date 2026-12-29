"""(1,3,9) 以前的末根编码。严格保序并有真正的下降恒等式，不是等秩映射。"""

from __future__ import annotations

from full import weak_y as wy
from full.embedding import bt_standard
from low.native_bt import bt_step, parse_bt, show_bt

TOP = (1, 3, 9)
BOUND = parse_bt("(0)(1^(2,2),1)")


def key(x, a):
    return (((x, ()), (a, ())),)


def column(c):
    x = len(c)
    h = ()
    slots = []
    for a in range(x - 1, -1, -1):
        if c[a] > h:
            h = c[a]
            s = x if wy.degree(h) else wy.root(h)
            slots.append((a, key(x, s)))
    return tuple(slots)


def embed(y):
    y = tuple(y)
    if y >= TOP:
        raise ValueError("只编码严格小于 (1,3,9) 的标准词")
    return tuple(column(c) for c in wy.encode(y))


def cap(y):
    """非空末列给出同分支的实际 BT 控制式，空末列直接返回前驱的像。"""
    y = tuple(y)
    if y == TOP:
        return BOUND
    if not y or y > TOP:
        raise ValueError("需要 0 与上界之间的非空标准词")
    t, lower, a = wy.cut(y)
    prefix = tuple(column(c) for c in t[:-1])
    if a < 0:
        return prefix
    return prefix + (column(((),) * a + lower[a:]) + ((a, ()),),)


def inverse(g):
    """在像上取逆。父号从零起，非法形状或超出像时抛出 ValueError。"""
    g = tuple(g)
    words, table, profiles, high = [], [], [], []
    for x, slots in enumerate(g):
        direct = {}
        bound = x
        peak = None
        for p, height in slots:
            if not 0 <= p < bound:
                raise ValueError("父号必须严格下降")
            bound = p
            if len(height) != 1 or len(height[0]) != 2:
                raise ValueError("每条记录的高度应为双裸列")
            a = height[0][1][0]
            if not 0 <= a <= p and a != x or height != key(x, a):
                raise ValueError("末根或双裸槽不合规")
            if a == x:
                if peak is not None:
                    raise ValueError("每列至多一个高标")
                peak = high[p] if high[p] is not None else p
                h = wy.extend((), peak, 1)
            elif high[a] is None:
                h = wy.extend((), a, 0)
            else:
                h = wy.extend(wy.extend((), high[a], 1), a, 0)
            direct[p] = h
        c = [()] * x
        r = None
        for i in range(x - 1, -1, -1):
            if i in direct:
                c[i] = direct[i]
                r = i
            elif r is not None:
                c[i] = min(table[r][i], profiles[i].floor(c[r]))
        c = tuple(c)
        w = wy._save(profiles, c, check=True)
        words.append(w)
        table.append(c)
        profiles.append(wy._profile(profiles, c, w))
        high.append(peak)
    result = tuple(words)
    if embed(result) != g:
        raise ValueError("不在末根映射的像内")
    return result


def check(y, n=2):
    y = tuple(y)
    z = embed(y)
    assert inverse(z) == y and bt_standard(z)
    if not y:
        return z
    w = cap(y)
    assert w < z and bt_standard(w)
    for j in range(n + 1):
        assert embed(wy.step(y, j)) == (bt_step(w, j) if y[-1] > 1 else w)
    return z


def _terms(prefix, depth, digits):
    yield prefix
    if len(prefix) == depth:
        return
    for x in range(1, digits + 1):
        y = prefix + (x,)
        if y >= TOP or not wy.standard(y):
            break
        yield from _terms(y, depth, digits)


def main(depth=5, digits=24, branches=2):
    assert bt_standard(BOUND)
    for n in range(13):
        assert embed(wy.step(TOP, n)) == bt_step(BOUND, n + 1)
    previous = None
    count = 0
    for y in _terms((), depth, digits):
        z = check(y, branches)
        assert previous is None or previous < z
        previous = z
        count += 1
    print("已核对", count, "个词，含空词。")
    for i in range(9, 18):
        print((1, 3, 8, i), show_bt(cap((1, 3, 8, i))))


if __name__ == "__main__":
    import sys
    main(*(int(x) for x in sys.argv[1:]))
