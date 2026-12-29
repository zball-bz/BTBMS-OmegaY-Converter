"""对统一算法做独立的语法枚举和多路线比对。结果只针对指定有限集合。"""

from __future__ import annotations

import sys
from collections import Counter
from itertools import pairwise
from random import Random

from full import grades as gr
from full import raw_steps as raw
from full import weak_y as w
from full.embedding import bt_standard
from full.return_cover import example
from full.return_rows import Relay
from low.native_bt import _word, parse_bt, show_bt

from . import branch_letters, branching
from . import graded_letters as g
from . import graded_letters_caps as caps
from .indexed_tip import sample
from .positive_branches import offset
from .positive_triangle import maximum


def extend(f, base=0):
    """按紧凑词的下一个原子枚举，主表只保留一个根。"""
    x = base + len(f)
    for p in range(max(0, base - 1), x):
        yield f + (((p, ()),),)
    if not f or not f[-1]:
        return
    c = f[-1]
    p, h = c[-1]
    for v in range(p + 1):
        yield f[:-1] + (c + ((v, ()),),)
    for v in extend(h, x):
        yield f[:-1] + (c[:-1] + ((p, v),),)


def extensions(f, k):
    yield f
    if k <= 0:
        return
    for v in extend(f):
        if bt_standard(v):
            yield from extensions(v, k - 1)


def bt(d=1, extra=4, single=1, full=1, part=-1):
    """以 Δ^d 或 Δ^d I 为第一笔，追加至多 extra 个原子。"""
    if d < 1 or extra < 0 or single not in (0, 1):
        raise ValueError
    a = parse_bt("(0)(1^" + "(2,2)" * d + "(2)" * single + ")")
    if part>=0:
        if not extra:raise ValueError("须有扩展空间")
        a=[v for v in extend(a) if bt_standard(v)][part]
        extra-=1
    previous = y = ()
    st = Counter()
    ib = g.get(True, bool(full))
    iy = g.get(False, bool(full))
    for b in extensions(a, extra):
        try:x = ib.value(b)
        except Exception:
            print('FAIL',show_bt(b),flush=True)
            raise
        if not (previous < b and y < x and w.standard(x) and iy.value(x) == b):
            raise ArithmeticError((show_bt(b), x, show_bt(previous), y))
        previous, y = b, x
        st["terms"] += 1
        st["longest"] = max(st["longest"], len(x))
        if part>=0 and st["terms"]==1:print("first",y,flush=True)
        if st["terms"]%5000==0:print("progress",st,flush=True)
    if part>=0:print("last",y,flush=True)
    return st


def clash(n=5):
    """曾经同像的两个表，并沿同一实子列继续重复。"""
    p = parse_bt("(0)(1^(2,2))(2,2,2)(1^(4,1),1,1)")
    prev = ()
    checked = Counter()
    for i in range(n + 1):
        b = p + tuple(
            ((3, (((j, ()), (0, ())),)), (3, ()), (0, ())) for j in range(4, 4 + i)
        )
        assert bt_standard(b)
        q = caps.inflate(b)
        assert caps.deflate(q) == b
        y = g.invert(b)
        assert prev < y and g.predict(y) == b
        prev = y
        checked["terms"] += 1
    return checked


def cross(n=120, seed=186, d=6, width=4, atoms=115, full=1):
    """取变行词及多父组。外侧参数决定输入大小，逐字要求两个方向命中。"""
    rng = Random(seed)
    f = g.get(False, bool(full))
    b = g.get(True, bool(full))
    st = Counter()
    for i in range(n):
        if i % 4 == 1:
            v = sample(rng, d + 1, width + 3)
            y, t = v.terms()
        else:
            v = example(rng, d, 4, width)
            last, G = v.groups[-1]
            k = v.d + 1 if last > v.stop else G[-1]
            if k and rng.randrange(2):
                v = Relay(v.levels, v.groups, v.stop, rng.randrange(k))
            y, t = v.y(), v.bt()
        if len(tuple(_word(t))) > atoms:
            st["over_size"] += 1
            continue
        if f.value(y) != t or b.value(t) != y:
            raise ArithmeticError((v, y, show_bt(t)))
        st["terms"] += 1
        st["indexed" if i % 4 == 1 else "return"] += 1
    return st


def words(y, n):
    if n == 0:
        yield y
        return
    for i in range(3, maximum(y) + 1):
        yield from words(y + (i,), n - 1)


def forest(a=4, n=5, check=0, inverse=0, compare=0, seed=264):
    rng = Random(seed)
    st = Counter()
    old = ()
    for y in words((1, a), n - 2):
        st["terms"] += 1
        f = branching.form(w.encode(y))
        assert old < f, y
        old = f
        if any(a >= b for a, b in pairwise(y)):
            st["forks"] += 1
        if check and not rng.randrange(check):
            assert bt_standard(gr.decode(f)), y
            st["standard"] += 1
        if inverse and not rng.randrange(inverse):
            assert branching.from_form(f) == y, y
            st["inverse"] += 1
        if compare and not rng.randrange(compare):
            assert g.predict(y) == gr.decode(f), y
            st["graded"] += 1
        if y[-1] == 3:
            continue
        u, v = (branching.form(raw.step(w.encode(y), j)) for j in (2, 3))
        assert u < v < f and offset(f, u, 2) == offset(f, v, 3), y
        st["steps"] += 1
    return st


def public(first=10, depth=2):
    """无需扫遍所有不合格数字。按底父给出下一位的闭区间。"""

    def descendants(h, n):
        yield h
        if n:
            for a, b in branch_letters.intervals(h):
                for i in range(a, b + 1):
                    yield from descendants(h + (i,), n - 1)

    st = Counter()
    prev = ()
    for h in descendants((4, first), depth):
        f = branch_letters.stripped(h)
        assert f > prev and branch_letters.from_form(f) == h, h
        prev = f
        b = g.get(False).head(h)
        assert g.get(True).head(b) == h and g._decode(b) == gr.decode(f), h
        st["terms"] += 1
    return st


if __name__ == "__main__":
    op, *args = sys.argv[1:]
    print(
        dict(bt=bt, cross=cross, clash=clash, forest=forest, public=public)[op](
            *map(int, args)
        )
    )
