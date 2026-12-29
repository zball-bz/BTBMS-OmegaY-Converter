"""闭附高单列公式、低接链和原生支撑的独立交叉检查。"""

from __future__ import annotations

from collections import Counter
from itertools import combinations_with_replacement
from random import Random

from full import weak_y as w
from full.embedding import bt_standard
from low.native_bt import _copy, _word, show_bt

from . import closed_column as col
from . import graded_letters as g
from . import graded_static as ph


def link(rows):
    """公式直写的最终物理表，所有费用都重新装在它自己的真实宿主上。"""
    if all(not r and not u for r, u in rows):
        return col.build_bt(rows)
    b = [()]

    def column(p, n):
        t = col.build_bt(rows[:n], check=False)
        z = len(b)
        return tuple((p, _copy(h, 1, z - 1)) for _, h in t[1])

    for i, (r, u) in enumerate(rows, 1):
        p = len(b) - 1
        c = column(p, i)
        b.append(c)
        if u and i < len(rows):
            b.append(g.bare(p + 1) + column(p, i))
    return tuple(b)


def _visit(t, st):
    a = t
    b = col.transfer(a)
    x = col.build_y(a, check=False)
    v = col.build_bt(b, check=False)
    s1 = all(u < x for _, u in a)
    s2 = all(u < v for _, u in b)
    assert s1 == s2 == bt_standard(v) == w.standard(x), (t, x, show_bt(v))
    st["seen"] += 1
    if not s1:
        st["bad support"] += 1
        return
    assert a == col.read_y(x)
    assert b == col.read_bt(v)
    assert col.translate(v, True) == x
    assert col.translate(x) == v
    if any(r or u for r, u in b):
        raw = link(b)
        assert ph.inflate(v) == raw
        assert ph.deflate(raw) == v
    assert g.predict(x) == v and g.invert(v) == x
    st["valid"] += 1
    st["peak"] = max(st["peak"], max(x))
    st["width"] = max(st["width"], len(x))
    st["max atoms"] = max(st["max atoms"], sum(1 for a in _word(v)))
    st["with final pure"] += int(not t[-1][1] and bool(t[-1][0]))
    st["with names"] += int(any(any(n > 1 for n in a) for r, a in t))
    st["rising effective"] += int(
        any(x[1] and y[0] and not y[1] for x, y in zip(t, t[1:]))
    )
    return x, v


def values(full=True):
    f = [(), (1,), (1, 1), (1, 1, 1)]
    if full:
        f.extend(
            [
                (1, 2),
                (1, 2, 1),
                (1, 2, 2),
                (1, 2, 3),
                (1, 2, 4),
                (1, 2, 4, 1),
                (1, 3),
                (1, 3, 4),
                (1, 3, 4, 2, 5, 8, 9),
                (1, 4),
                (1, 5, 11, 9),
            ]
        )
    return f


def audit(max_degree=3, columns=3, full=1, begin=0, end=999):
    st = Counter()
    alphabet = [col.Fee(d, v) for d in range(max_degree + 1) for v in values(full)]
    out = []
    for j, first in enumerate(alphabet):
        if not begin <= j < end:
            continue
        for k in range(columns):
            for rest in combinations_with_replacement(alphabet[: j + 1], k):
                a = (first,) + rest[::-1]
                try:
                    pair = _visit(a, st)
                except Exception:
                    print("FAIL", a, flush=True)
                    raise
                if pair:
                    out.append(pair)
    out.sort()
    for (x, b), (y, c) in zip(out, out[1:]):
        assert x < y and b < c
    return st


def random(seed=11, tests=200, degree=6, length=7):
    r = Random(seed)
    st = Counter()
    vals = values(True)
    for i in range(tests):
        a = tuple(
            sorted(
                (
                    col.Fee(r.randint(0, degree), r.choice(vals + [(), (), ()]))
                    for j in range(r.randint(1, length))
                ),
                reverse=True,
            )
        )
        try:
            _visit(a, st)
        except Exception:
            print("FAIL", a, flush=True)
            raise
    return st


if __name__ == "__main__":
    import sys

    print((random if sys.argv[1] == "random" else audit)(*map(int, sys.argv[2:])))
