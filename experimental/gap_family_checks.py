"""按地址的单位三角矩阵独立核算各实数字，复核多项式族与 BT 区间。"""

from __future__ import annotations

from collections import Counter
from itertools import product

from full import grade_order_y as yr
from full import grades as gr
from full import weak_y as w

from . import gap_family as fam
from . import grade_gap as gp
from . import graded_letters as g
from .high_slice_checks import limit


def count_rows(table):
    """式 (1) 的直接展开。只用于实际地址数不大的表，不读取既有的数字和质量。"""
    maximum = max(gp.y_levels(table))
    available = []
    owners = {}
    for z, c in enumerate(table):
        rows = set()
        for j, v in enumerate(c):
            for h in available[j]:
                if h <= v:
                    owners.setdefault(h, []).append((z, j))
                    rows.add(h)
        avail = set(rows)
        for h in rows:
            for a in range(w.degree(h)):
                avail.add(w.extend(h, z, a))
        for a in range(maximum + 1):
            avail.add(w.extend((), z, a))
        available.append(avail)
    vec = [1] * len(table)
    for h in sorted(owners, reverse=True):
        prev = vec[:]
        for i, j in owners[h]:
            vec[i] += prev[j]
    return tuple(vec)


def records(y, code):
    tb = w.encode(y)
    A = gp.y_levels(tb)
    R = {0, 1} | set(yr.slots(tuple(map(yr.records, tb))))
    B = gp.b_levels(code)
    assert A <= R | {a - 1 for a in R if a}
    assert A <= B | {a - 1 for a in B if a} | {a + 1 for a in B}
    assert B <= A | {a - 1 for a in A if a}
    for k in range(2, max(B) + 1):
        if k not in B and k - 1 not in B and k + 1 not in B:
            assert k not in A


def sample(s, x, st, full=True, matrix=True):
    y = s.y(x)
    c = s.bt(x)
    assert s.locate(s.widths(x)) == x and s.matches(c) == x
    assert fam.Scheme.from_y(y) == (s, x)
    assert gp.predict(y) == c == gp.parse_bt(gp.format_bt(c)) and gp.invert(c) == y
    if full:
        assert gr.encode(g.predict(y)) == c and g.invert(gr.decode(c)) == y
    if matrix:
        assert count_rows(w.encode(y)) == y
    records(y, c)
    st["sample"] += 1


def three():
    """n≤3 的每个原生形状都出现。任何一族有参数时额外试点。"""
    seen = {}
    st = Counter()
    words = [(), (1,)]
    for a in range(1, 12):
        words.append((1, a))
        words.extend((1, a, t) for t in range(1, limit((1, a)) + 1))
    for y in words:
        assert count_rows(w.encode(y)) == y
        s, x = fam.Scheme.from_y(y)
        t = s.bt(x)
        assert gr.encode(g.predict(y)) == t
        if s not in seen:
            seen[s] = s.polynomial()
            st[f"length {len(y)}"] += 1
            st[f"parameters {len(x)}"] += 1
            for v in dict.fromkeys(
                [(0,) * len(x), tuple(1 + i % 2 for i in range(len(x)))]
            ):
                sample(s, v, st)
            u = tuple(10**15 + j for j in range(len(x)))
            assert seen[s](u) == s.y(u)
        assert seen[s](x) == y
        records(y, t)
        st["raw"] += 1
    by_shape = {}
    for s in seen:
        by_shape.setdefault(s.shape, []).append(s)
    for group in by_shape.values():
        for i, s in enumerate(group):
            assert all(not fam._meet(s, t) for t in group[:i])
    st["Y representatives"] = len(seen)
    st["BT shapes"] = len(by_shape)
    return st


def chart(example, n=3, poly=False):
    t = gp.parse_bt(example)
    c = fam.Chart.build(t)
    st = Counter()
    for f in c.families:
        st["branch"] += 1
        assert f.shape == c.shape
        xs = [(0,) * f.dimension, (2,) * f.dimension]
        if f.dimension:
            xs.append(tuple(10**8 + i for i in range(f.dimension)))
        p = f.polynomial() if poly else None
        for x in xs:
            y = f.y(x)
            assert c.invert(f.bt(x)) == y
            if poly:
                assert p(x) == y
            assert gp.invert(f.bt(x)) == y
            st["large"] += 1
    for v in product(range(n), repeat=len(fam.split(t)[1])):
        b = fam.join(c.shape, v)
        s = g.invert(gr.decode(b))
        assert c.invert(b) == s and b == gp.predict(s)
        records(s, b)
        st["points"] += 1
    return st


def examples():
    out = Counter()
    for term in [
        "∅",
        "(0)",
        "(0)(1,1,1)",
        "(0)(1^(2,2){9})",
        "(0)(1^(2,2){9},1^(2),1)",
        "(0)(1^(2,2){7},1^(2,2){3})",
        "(0)(1^(2,2){7}(2,1),1^(2))(2^(3,2))",
        "(0)(1^(2,2){4})(0)(3^(4,4){3}(4,3),3^(4,4),3)",
    ]:
        s = chart(term, 5, True)
        print(term, s, flush=True)
        out.update(s)
    return out


if __name__ == "__main__":
    import sys

    mode = sys.argv[1] if len(sys.argv) > 1 else "three"
    print((examples if mode == "chart" else three)())
