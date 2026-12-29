"""带有非空后体的复制目标。较早根的上界不能以最后的整棵代替。"""

from collections import Counter

from full.embedding import bt_standard
from low.native_bt import show_bt

from . import graded_static as g
from . import physical_cut_history as cut
from . import pulse_caps as pay


def high(z, n):
    return (((z, ()), (z, ())),) * n


def fee(z, x):
    return (((z, ()), (x, ())),)


def example(a=1, m=2):
    if a < 1 or not 1 <= m <= a + 1:
        raise ValueError("要求 a 正且 1 ≤ m ≤ a+1")
    j = a + 3
    first = high(2, a) + (((2, ()), (1, fee(j, 1)), (1, (((j, ()),),)), (1, ())),)
    k = a + 6
    second = high(5, a) + (((5, ()), (4, fee(k, 4))), ((k, high(k + 1, m)),))
    return (
        (),
        ((0, high(1, a + 1) + fee(1, 0)), (0, ())),
        ((1, first), (0, ())),
        ((0, high(3, 1)),),
        ((3, high(4, a + 1) + fee(4, 3)), (3, ())),
        ((4, second), (3, ())),
    )


def check(a=1, m=2):
    b = example(a, m)
    assert bt_standard(b)
    matches = []

    def event(addr, src, x, z, u, s, Q, T, hx):
        if src.copies and z.body and src.kind == "kept" and x.x < u:
            assert x.x == 0 and u == 4 and z.x == a + 8
            assert addr == (2, 0, a) and src.raw == (1, 0, a)
            assert z.mark is None and T < hx.body[-1]
            assert s == (pay.price(high(u + 1, a + 1), u + 1),)
            assert Q == (pay.price(fee(z.x, 5), z.x),)
            matches.append((addr, src.raw, z.x, show_bt(z.body)))

    t = g.upper(b)
    w = cut.inspect(t, Counter(), event)
    assert g.wave(w, None, True) == b
    assert len(matches) == 1
    return matches[0]


def audit(top=8):
    count = 0
    for a in range(1, top + 1):
        for m in range(1, a + 2):
            check(a, m)
            count += 1
    return count


if __name__ == "__main__":
    import sys

    print(show_bt(example()))
    print(check())
    print(audit(*map(int, sys.argv[1:])))
