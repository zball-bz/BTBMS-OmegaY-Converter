"""先前已实付而实地址尚未列齐的列。旧高重用的回归族。"""

from collections import Counter
from itertools import product

from full.embedding import bt_standard
from low.native_bt import _word, show_bt

from . import graded_letters as main
from . import graded_letters_caps as g
from . import pulse_caps as pc

FIRST = "(0)(1^(2,2)(2,2)(2,2)(2,2),1^(2,2)(2))(2^(3,3)(3,3)(3,3)(3,1),2^(3,2^(4,4)(4,1)),1^(3,3)(3,3)(3,3))(3^(4,1),3,2^(4,4)(4,4)(4,4),2,1^(4)(4)(4))"
LARGE = (
    FIRST
    + "(4^(5,5)(5,5)(5,5),4,4,4,4,4)(4^(6,6)(6,6)(6,6),4,4,1^(6)(6)(6))(6^(7,7)(7,7)(7,7),6,6,6,6,6)",
    FIRST
    + "(4^(5,5)(5,5)(5,5),4^(5,2))(4^(6,6)(6,6)(6,6),4^(6)(6),1^(6)(6)(6))(6^(7,7)(7,7)(7,7),6^(7,2))",
)


def pair(d=1, m=1, r=1, x=1, j=0, n=2):
    """相同的移入根，用非纯的开价或数枚裸收尾。全部下标从零计。"""
    if d < m or m < 1 or not (1 <= r and 0 <= j < r and 0 <= x <= 3 and n >= 2):
        raise ValueError

    def pure(z, b):
        return g.K(z, z) * b

    head = (
        (),
        ((0, pure(1, d + 1)),),
        ((1, pure(2, d) + g.K(2, 0)),),
        ((2, g.K(3, 0)), (2, ()), (1, pure(3, m)), (0, g.I(3) * r)),
    )
    lead = ((3, pure(5, m)), (3, g.I(5) * j), (0, g.I(5) * r))

    def suffix(q, z, kind):
        tail = ((q, g.K(z, x)),) if kind else ((q, ()),) * n
        return ((q, pure(z, m)),) + tail

    return tuple(head + (suffix(3, 4, k), lead, suffix(5, 6, k)) for k in (False, True))


def guard_example():
    # 在一次纯价移位以后，两份累计不再相同。
    t = pair()[0][:4]
    a = g.outer(t, False)
    z = ((),) + g.top(a[1:], (g.ROOT,), False)
    v = g.one_round(z, (g.L(1),), False)
    assert len(v) == 8
    rows = g.flags(v[1:], 1, (g.ROOT,))
    p = rows[7]
    assert p.nominal is None and not p.marks
    stored = pc.BASE
    for h, f in p.slots:
        stored = g.add(stored, f)
    assert stored == (g.ref(4, 0), ())
    actual = pc.grade(v[7][:-1], 7)
    assert actual == pc.raise_grade(stored, g.L(1)) == (g.L(1),)
    return v


def audit(d=1, stride=1, part=0):
    terms = set()
    stats = Counter()
    for m, r, x, n in product(range(1, d + 1), range(1, 4), range(4), range(2, 6)):
        for j in range(r):
            for a in pair(d, m, r, x, j, n):
                if bt_standard(a):
                    terms.add(a)
    previous = ()
    for i, t in enumerate(sorted(terms)):
        if i % stride != part:
            continue
        try:
            y = main.invert(t)
            assert main.predict(y) == t
            assert previous < y
        except Exception:
            print("failed", show_bt(t), flush=True)
            raise
        previous = y
        stats["terms"] += 1
        stats["max_y"] = max(stats["max_y"], len(y))
        if stats["terms"] % 20 == 0:
            print("P", stats, flush=True)
    return stats


def examples():
    guard_example()
    for t in (*pair(), *map(main.parse_bt, LARGE)):
        y = main.invert(t)
        assert main.predict(y) == t
        print(show_bt(t), len(tuple(_word(t))), len(y), max(y), y[-1], flush=True)


if __name__ == "__main__":
    import sys

    if len(sys.argv) == 1:
        examples()
    else:
        print(audit(*map(int, sys.argv[1:])))
