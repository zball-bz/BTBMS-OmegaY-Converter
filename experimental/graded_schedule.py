"""检查动态重排中实际字母的有限条件。见 graded_schedule.md。"""

from __future__ import annotations

from collections import Counter
from functools import lru_cache

from low.native_bt import _word

from . import graded_coordinates as coords
from . import graded_letters_caps as g
from . import graded_letters_checks as src
from . import pulse_caps as pc


@lru_cache(maxsize=65536)
def band(h):
    d, a = g.split(h)
    if not a or len(a[0]) < 2:
        return d, -1
    u = a[0][1][0]
    if u[0] != 0:
        raise ValueError("最大早号被读成内部相对号")
    return d, u[1]


def heights(keys):
    """按末价取候选串中同末价的最大连续笔数。"""
    out = {}
    for key in keys:
        a, _, k = pc.key(key)
        out[a] = max(out.get(a, 0), -k)
    return out


def bounded(old, new, H):
    """充分条件的逐项检查，包括纯界。"""
    before, after = heights(old), heights(new)
    hazards = set(after) - set(before)
    affected = set(H)
    for u in affected:
        for v in hazards:
            if v <= u and band(v) == band(u):
                raise ArithmeticError(("区段中增加了较早费用", u, v))
    a = H[-1]
    if after.get(a, 0) > before.get(a, 0):
        raise ArithmeticError(
            ("增加了相同末价的最大重复数", H, after[a], before.get(a, 0))
        )
    return len(hazards)


@lru_cache(maxsize=65536)
def depth(h):
    """嵌套层数。适用于实高度和更名后的费用。"""
    if not h:
        return 0
    return 1 + max((depth(v) for c in h for _, v in c), default=0)


def census(t):
    """把尚未启用的费用和所有所需纯字一起收入。"""
    letters = set()
    width = 0
    limit = 0

    def visit(f, base, bases):
        nonlocal width, limit
        for z, c in enumerate(f, base):
            width = max(width, len(c))
            for _, v in c:
                if v:
                    u = coords.encode(pc.price(v, z), bases)
                    letters.add(u)
                    d, b = g.split(u)
                    limit = max(limit, d + bool(b))
                    visit(v, z + 1, bases + (z + 1,))

    visit(t, 0, (0,))
    letters.update(g.L(d) for d in range(limit + 1))
    return letters, width, limit, depth(t)


def stronger(a, b, H, back, st):
    before, w, m, h = a
    after, W, M, D = b
    if D > h or (back and W > w) or M > m:
        raise ArithmeticError(("嵌套深度、反向列宽或次数增加", h, D, w, W, m, M, H))
    for u in set(H):
        if u not in before:
            raise ArithmeticError(("扫描时未找到费用", u))
        for v in after - before:
            if band(u) != band(v):
                continue
            if depth(v) <= depth(u):
                raise ArithmeticError(("同档新字未增加嵌套深度", u, v, H))
            st["strict_depth"] += 1
    st["max_depth"] = max(st["max_depth"], h)
    st["max_degree"] = max(st["max_degree"], m)
    if W > w:
        st["wider"] += 1


def walk(t, back, st, *, legacy=False):
    """在实际重排上检查两套有限条件。旧版以单个实号排序。"""

    def data(t):
        ks = set(g.candidates(t, layered=not legacy))
        return ks, None if legacy else census(t)

    prev = None
    last = None
    turns = 0

    def check(old, H, new):
        nonlocal prev, last, turns
        if prev is None:
            prev = data(old)
        keys, inventory = prev
        later, items = prev = data(new)
        k = pc.key(H)
        if last is not None and (k <= last if back else k >= last):
            raise ArithmeticError("扫描顺序错误")
        last = k
        if H not in keys:
            raise ArithmeticError("起始态无这一档")
        if not legacy:
            stronger(inventory, items, H, back, st)
        fresh = bounded(later, keys, H) if back else bounded(keys, later, H)
        st["opened" if not back else "closed"] += 1
        st["new_letters"] += fresh
        turns += 1

    v = g.orders(t, back, layered=not legacy, trace=check)
    st["most_rounds"] = max(st["most_rounds"], turns)
    return v


def inspect(t, st, compare=False):
    b = g.outer(t, False)
    first = ((),) + g.top(b[1:], (g.ROOT,), False)
    z = walk(first, False, st)
    if walk(z, True, st) != first:
        raise ArithmeticError("扫描未复原")
    if compare:
        if (
            g.orders(first, False, layered=False) != z
            or g.orders(z, True, layered=False) != first
        ):
            raise ArithmeticError("两种扫描次序给出不同的表")
        st["agreed"] += 1
    st["all"] += 1


def audit(d=1, n=500, seed=48, size=85, small=0, compare=0):
    st = Counter()
    words = src.words(d, small, small) if small else src.corpus(d, n, seed)
    for t in words:
        if () in t[1:] or len(tuple(_word(t))) > size:
            continue
        try:
            inspect(t, st, compare)
        except Exception:
            from low.native_bt import show_bt

            print("FAIL", show_bt(t), flush=True)
            raise
    return st


if __name__ == "__main__":
    import sys

    print(audit(*map(int, sys.argv[1:])))
