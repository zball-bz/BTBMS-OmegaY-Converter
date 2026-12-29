"""三类高度的反读。直接恢复未升两行的弱 ω-Y 词。"""

from __future__ import annotations

from collections import Counter

from full import blocks
from full import weak_y as w
from low.native_bt import show_bt

from . import flat_shift as flat
from .flat_shift import add, diff
from .high_slice import BARE, down_bt, no_two


class NotHere(ValueError):
    pass


def need(test, *args):
    if not test:
        raise NotHere(*args)


def high(h, j):
    if len(h) > 2 and j == w.degree(h[:-2] + (w.END,)):
        return h[:-2] + (w.END,)
    return h[:-2] + ((0, w.root(h), j), w.END)


def groups(a, q):
    for h, alpha in a:
        if w.degree(h):
            yield True, w.extend(h, q, 0), w.degree(h)
        else:
            yield False, h, alpha
    yield True, w.extend((), q, 0), None


def column(z, C, states):
    """恢复每一实父组的最终地址，另留其可能代收的无子树发出点。"""
    u = C[0][0]
    if C[0][1] == BARE:
        need(len(C) >= 3 and C[1] == (u, BARE) and C[2][0] == u, "not full", z, C)
        C = C[2:]
    rows = C
    final = {}
    state = []
    low_fee = {}
    extra = None
    i = 0
    paid = (BARE, BARE)
    prev = ()

    def emit(h, q, a):
        nonlocal prev, paid
        need(prev < h, "event", prev, h)
        prev = h
        final[q] = h
        state.append((h, a))
        paid = add(paid, a)
        if not w.degree(h):
            low_fee[h] = a

    while i < len(rows):
        q = rows[i][0]
        start = i
        target = paid
        while i < len(rows) and rows[i][0] == q:
            target = add(target, rows[i][1])
            i += 1
        for fresh, l, cap in groups(states[q], q):
            if target == paid:
                break
            if not fresh:
                if l <= prev:
                    continue
                a = cap if add(paid, cap) <= target else diff(paid, target)[0]
                emit(l, q, a)
                if a[1] == -1 and paid == target and i == len(rows):
                    extra = (w.root(l), high(l, a[0] + 1), "borrow")
                continue
            if cap is not None and high(l, cap) <= prev:
                continue
            if l > prev:
                head = diff(paid, target)[0]
                degree = head[0] + int(head[1] != -2)
                if cap is not None:
                    degree = min(degree, cap)
                if degree == 0:
                    emit(l, q, BARE)
                    continue
                K = degree - 1, q
                alpha = head if target < add(paid, K) else K
                emit(l, q, alpha)
                if paid == target:
                    if q != u:
                        if i == len(rows) and alpha[1] == -1:
                            extra = (q, high(l, alpha[0] + 1), "borrow")
                        break
                    need(
                        alpha[1] == -1 and i == len(rows),
                        "new free",
                        z,
                        u,
                        rows,
                        l,
                        alpha,
                    )
                    final[q] = high(l, degree)
                    # 这位以下没有公用实子，报价中仍保存真实的末行。
                    state.append((final[q], None))
                    break
            elif l in low_fee:
                degree = low_fee[l][0] + 1
                if cap is not None:
                    degree = min(degree, cap)
            else:
                if cap is None:
                    continue
                degree = cap
            for j in range(1, degree + 1):
                h = high(l, j)
                if h <= prev:
                    continue
                charge = (j, -2)
                if (
                    add(paid, charge) < target
                    or add(paid, charge) == target
                    and i < len(rows)
                ):
                    emit(h, q, charge)
                    if paid == target:
                        break
                else:
                    a = diff(paid, target)[0]
                    emit(h, q, a)
                    if a[1] == -1:
                        extra = (z, high(w.extend(h, z, 0), a[0] + 1), "attached")
                    return final, tuple(state), extra
            if paid == target:
                break
        need(
            target == paid and q in final, "uncovered", z, rows, start, q, paid, target
        )
    return final, tuple(state), extra


def short(U, st=None, *, lifted=False):
    st = Counter() if st is None else st
    if len(U) == 1:
        return (1,)
    payments = [{}]
    states = [()]
    hidden = {}
    weak = None
    for z, c in enumerate(U[1:], 1):
        if z + 1 == len(U) and len(c) == 1 and c[0][1] == BARE:
            weak = c[0][0]
            payments.append({weak: w.extend((), 0, 0)})
            break
        f, S, tmp = column(z, c, states)
        payments.append(f)
        states.append(S)
        if tmp:
            hidden[z] = tmp
    # 一枚 J 可能来自现存的显式叶，此叶后面必有唯一的末弱点。
    for z, (q, h, why) in tuple(hidden.items()):
        if z + 3 == len(U) and weak == z + 1 and payments[z + 1] == {q: h}:
            del hidden[z]
            st["explicit"] += 1
        else:
            st[why] += 1
    old = {}
    table = []
    profile = []
    Y = []

    def entry(order):
        c = [()] * len(table)
        for r, h in order.items():
            q = old[r]
            key = tuple((0, old[i], d) for i, d in w.pairs(h)) + (w.END,)
            c[q] = key
            for k, v in enumerate(table[q]):
                c[k] = min(v, profile[k].floor(key))
        c = tuple(c)
        val = w._save(profile, c, True)
        table.append(c)
        profile.append(w._profile(profile, c, val))
        Y.append(val)

    for i, f in enumerate(payments):
        old[i] = len(table)
        entry(f)
        if i in hidden:
            q, h, reason = hidden[i]
            entry({q: h})
    res = tuple(Y)
    need(
        (weak is None if lifted else 2 not in res)
        and 1 not in res[1:]
        and w.standard(res),
        "not in the selected domain",
        res,
    )
    return res


def simple(U, st=None):
    return short(flat.compress(U), st)


def invert(b, *, check=True, stats=None):
    """按单根读，需在不含 2 的词的候选像内。"""
    b = tuple(b)
    chunks = blocks.split_bt(b, check=check)

    def one(t):
        if len(t) == 1:
            return (1,)
        u = flat.apply(flat.compress(t))
        return short(u, stats)

    try:
        y = blocks.pack_y(one(t) for t in chunks)
    except (IndexError, KeyError, TypeError, ValueError) as exc:
        raise NotHere("该表未被还原成不含 2 的单根分量") from exc
    if check:
        need(no_two(y) == b, "mismatch", y, show_bt(b))
    return y


def cofinal_source(b, *, check=True):
    """反读未修正的升两行族。结果为族参数 y，不一定等于对应的普通项 Y_+(y)。"""
    b = tuple(b)
    need(len(b) > 1 and b[0] == () and all(b[1:]), "需要非平凡单根表")
    if check:
        need(len(blocks.split_bt(b)) == 1, "需要一棵树")
    try:
        raw = flat.apply(flat.compress(b))
        y = short(raw, lifted=True)
    except (IndexError, KeyError, TypeError, ValueError) as exc:
        raise NotHere("不在升两行族中") from exc
    if check:
        need(down_bt(y) == b, "重新升两行族没有复原")
    return y
