"""把单根词升两行所得的共尾族，直接在原词上计算。费用只用整数对。"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass

from full import weak_y as w
from full.embedding import bt_standard
from low.native_bt import show_bt

from . import flat_shift as flat

# (d, -2) 是 L_d，(d, -1) 是 J_{d+1}，(d, q) 是 K_d(q)。
BARE = flat.BARE


def floor_event(h, q):
    if w.root(h) < q:
        return w.extend(h, q, 0)
    return h[:-2] + ((0, q, 0), w.END)


def forest_end(y):
    """底树的右开端点。"""
    out = [len(y)] * len(y)
    stack = []
    for j, a in enumerate(y):
        while stack and y[stack[-1]] >= a:
            out[stack.pop()] = j
        stack.append(j)
    return out


@dataclass(frozen=True)
class Offer:
    source: int
    payer: int
    degree: int
    last: int
    private: bool

    def fee(self):
        return self.degree - 1, (-1 if self.private else self.payer)


def normalize(g):
    v = []
    for p, h in g:
        while v and v[-1][0] == p and v[-1][1] < h:
            v.pop()
        v.append((p, h))
    return tuple(v)


def read(y, *, check=True, stats=None, terminal=False):
    """直接在原始 Y 位置上生成未低接表的简写。树号尚未压去被吸收的叶。"""
    y = tuple(y)
    if len(y) < 2 or y[0] != 1 or 1 in y[1:]:
        raise ValueError("需要非平凡单根 Y 词")
    R = w.rows(y, check=check)
    end = forest_end(y)
    n = len(y)
    weak = bool(terminal and len(R[-1]) == 1)
    stop = n - int(weak)

    def alone(i):
        # 末弱孩子不使一枚未满主点饱和，但会使这个主点不再是空叶。
        return min(end[i], stop) == i + 1

    offers = {}
    current = {}
    for i, r in enumerate(R[1:stop], 1):
        u = r[0][1]
        for j, (h, q) in enumerate(r):
            if q != u:
                break
            if w.degree(h):
                a = floor_event(h, q)
                offers[i, a] = Offer(i, q, w.degree(h), j, j + 1 == len(r) and alone(i))
    st = stats if stats is not None else Counter()
    hidden = set()
    visible = [()] * n
    down = [()] * n
    for i, r in enumerate(R[1:stop], 1):
        u = r[0][1]
        last, m = r[-1]
        at = floor_event(last, m) if w.degree(last) else None
        slots = []
        for j, (h, q) in enumerate(r):
            if w.degree(h):
                if j + 1 < len(r) and not (
                    m == u and at == floor_event(h, m) and alone(i)
                ):
                    slots.append((q, (w.degree(h), -2)))
                continue
            fresh = offers.get((i, h))
            if fresh:
                current[h] = fresh
            tag = current.get(h)
            if tag is not None and end[tag.source] <= i:
                tag = None
            if tag and tag.source < i and j + 1 == len(r) and end[tag.source] == i + 1:
                tag = offers.get((i + 1, h))
                if tag:
                    if tag.private and end[i + 1] == i + 2:
                        hidden.add(i + 1)
                    st["borrow"] += 1
            slots.append((q, tag.fee() if tag else BARE))
        visible[i] = tuple(slots)
        if at:
            src = current.get(at)
            if not src or end[src.source] <= i:
                raise ArithmeticError(("source", y, i))
            if not src.private or src.degree > w.degree(last):
                down[i] = ((m, BARE),)
    for i in reversed(range(1, stop)):
        H, m = R[i][-1]
        if not w.degree(H) or alone(i):
            continue
        j = i + 1
        r = R[j]
        low = w.extend(H, i, 0)
        f = next((k for k, (h, q) in enumerate(r) if h == low and q == i), None)
        if f is None:
            continue
        t = next((k for k, (h, q) in enumerate(r) if h >= H), None)
        if t is None:
            nxt = offers.get((j, low))
            if not nxt:
                continue
            t = nxt.last
        if r[t - 1][1] != i:
            continue
        if r[t][1] == i:
            # j 在 i 继续向上。完整发出会立刻在本名处封口。
            if t + 1 == len(r) and alone(j):
                down[i] = ((m, (w.degree(r[t][0]) - 1, -1)),)
                if end[j] == j + 1:
                    hidden.add(j)
                st["attached leaf"] += 1
            else:
                down[i] = ((m, (w.degree(r[t][0]), -2)),)
                st["pure"] += 1
        else:
            seed = down[i] if t == f + 1 else ((m, (w.degree(r[t - 1][0]), -2)),)
            a = seed + visible[j][t:] + down[j]
            for k, (q, (d, z)) in enumerate(a):
                if z >= i:
                    a = a[:k] + ((q, (d + 1, -2)),)
                    break
            down[i] = a
            st["relay"] += 1
    book = {0: ()}
    for i, r in enumerate(R[1:stop], 1):
        if i in hidden:
            assert end[i] == i + 1
            continue
        p = r[0][1]
        book[i] = normalize(((p, BARE),) * 2 + visible[i] + down[i])
    if weak:
        book[n - 1] = ((R[-1][0][1], BARE),)
        st["terminal"] += 1
    st["hidden"] += len(hidden)
    return book


def compact(book):
    """只给留下的实位置编号。"""
    ren = {k: i for i, k in enumerate(book)}
    return tuple(
        tuple((ren[q], (d, ren[p] if p >= 0 else p)) for q, (d, p) in row)
        for row in book.values()
    )


def mount(book):
    return flat.expand(compact(book))


def up_word(y):
    """Y 侧的实际标准词。"""
    from full import double_code as dc
    from full import template_self as ts

    h = ts.witness(False, tuple(y))
    return ts.crown(dc.decode(False, (h,)))


def down_bt(y, *, check=True, stats=None, terminal=False):
    """BT 侧只撤保护档和最高档。"""
    u = compact(read(y, check=check, stats=stats, terminal=terminal))
    b = flat.apply(u, True)
    if check and flat.apply(b) != u:
        raise ArithmeticError("整数对移位没有复原")
    t = flat.expand(b)
    if check and not bt_standard(t):
        raise ArithmeticError("BT 标准性不通过")
    return t


def compare(y, st=None, *, deep=True):
    """和升两行后的通用算法对照，包括全部中间实列。"""
    from full import template_self as ts

    from . import graded_letters as g
    from . import graded_static as ph

    st = Counter() if st is None else st
    h = ts.witness(False, y)
    assert ts.stable(False, h)
    source = g.yread(h)
    f = g.get(False)
    v = g._decode(g.bwrite(tuple(f.tree(a, 0) for a in source)))
    book = read(y, stats=st)
    u = mount(book)
    if v != u:
        raise ArithmeticError(("different tables", y, h, show_bt(v), show_bt(u)))
    t = down_bt(y)
    assert g._decode(f.head(h)) == t
    assert ph.upper(t) == u and ph.upper(u, True) == t
    assert ((),) + ph.low(u[1:]) == u and ((),) + ph.low(u[1:], True) == u
    if deep:
        z = up_word(y)
        assert g.invert(t) == z and g.predict(z) == t
        fixed = 2 not in y and w.peak(w.encode(y)[-1]) > w.extend((), 0, 0)
        if fixed:
            assert z == y, (y, z)
        st["fixed"] += int(fixed)
        st["same"] += int(z == y)
        st["total"] += 1
    st["terms"] += 1
    return st


def no_two(y, *, check=True, stats=None):
    from full import blocks

    y = tuple(y)
    if 2 in y:
        raise ValueError("这条路径只接受不含 2 的普通标准词")
    t = blocks.pack_bt(
        ((),) if len(c) == 1 else down_bt(c, check=check, stats=stats, terminal=True)
        for c in blocks.split_y(y, check=check)
    )
    if check:
        if not bt_standard(t):
            raise ArithmeticError("输出不是标准 BT")
    return t
