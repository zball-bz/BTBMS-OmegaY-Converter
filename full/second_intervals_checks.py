"""在两方向检查第二层各对角点和原生下降经过的邻近区间。"""

from __future__ import annotations

from collections import Counter
from random import Random

from convert import pair
from experimental.second_diagonal import cases
from full import weak_y as w
from full.second_intervals import locate, match
from low.native_bt import _word, bt_step


def verify(d=3, r=3, rounds=9, seed=526):
    st = Counter()
    rng = Random(seed)
    points = sorted(cases(d, r), key=lambda p: p.bt())
    assert [p.y() for p in points] == sorted(set(p.y() for p in points))
    for p in points:
        assert pair("bt", p.bt(), roundtrip=True)[0] == p.y()
        assert pair("y", p.y(), roundtrip=True)[1] == p.bt()
        for active in (False, True):
            t = p.at(active)
            assert match(active, p.d, t) == p and locate(active, p.d, t) == (p, None)
            st["direct"] += 1
            for _ in range(rounds):
                n = rng.choice((0, 0, 1, 2, 3))
                t = bt_step(t, n) if active else w.step(t, n)
                if not t:
                    break
                if active and len(tuple(_word(t))) > 1400 or not active and len(t) > 72:
                    break
                a, b = locate(active, p.d, t)
                assert not a or a.at(active) <= t
                assert not b or b.at(active) > t
                if a and b:
                    assert a.at(active) < t < b.at(active)
                    if a.first == b.first:
                        assert b.row == a.row + (0,)
                    else:
                        assert b.first == a.first + 1 and b.row == (0,)
                        assert a.row == ((a.first or p.d) + 1,)
                    st["brackets"] += 1
                st["steps"] += 1
    print(st)


if __name__ == "__main__":
    import sys

    verify(*map(int, sys.argv[1:]))
