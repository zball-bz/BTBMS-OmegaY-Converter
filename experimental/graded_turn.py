"""区分真实的提前换父和只在结余里看见相同末两笔的情形。"""

from collections import Counter

from full.embedding import bt_standard
from low.native_bt import show_bt

from . import graded_letters as g
from . import graded_letters_caps as c


def term(d=2, k=2, e=1, n=1):
    """d≥2，1≤e<d，本名 K 的重数 k≥1，最后退到旧根 n 裸。"""
    if d < 2 or k < 1 or n < 1 or e < 1 or e >= d:
        raise ValueError
    a = c.K(2, 2) * (d - 1) + c.K(2, 1)
    return (
        (),
        ((0, c.K(1, 1) * d),),
        ((1, a),) * k + ((1, c.K(2, 2) * e),) + ((0, ()),) * n,
    )


def verify(d=2, k=2, e=1, n=1):
    b = term(d, k, e, n)
    if not bt_standard(b):
        raise ArithmeticError(("nonstandard", show_bt(b)))
    r = c.flags(b[1:], 1, (c.ROOT,))[-1]
    if k == 1:
        assert r.turn and r.turn.q == 1 and r.turn.e == e and r.turn.D == d
    else:
        assert not r.turn and r.nominal and r.nominal.e == d
    y = g.invert(b)
    assert g.predict(y) == b
    return y


def audit(top=4, repeats=4, trailing=3):
    st = Counter()
    prev = ()
    for d in range(2, top + 1):
        for k in range(1, repeats + 1):
            for e in range(1, d):
                for n in range(1, trailing + 1):
                    y = verify(d, k, e, n)
                    if y <= prev:
                        raise ArithmeticError((d, k, e, n, y, prev))
                    prev = y
                    st["turn" if k == 1 else "not_turn"] += 1
                    st["digits"] = max(st["digits"], len(y))
                    st["largest"] = max(st["largest"], max(y))
    return st


if __name__ == "__main__":
    import sys

    print(audit(*map(int, sys.argv[1:])))
