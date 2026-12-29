"""对整根闭区间作相同下标的物理检查，核对指数切口。"""

from collections import Counter
from itertools import combinations_with_replacement
from random import Random

from experimental import deep_heads as h
from full import weak_y as y
from low import bridge
from low.native_bt import bt_step


def rounds(dmax=3):
    a = [
        (),
        (1,),
        (1, 1),
        (1, 1, 1),
        (1, 2),
        (1, 2, 1),
        (1, 2, 2),
        (1, 2, 4),
        (1, 3),
        (1, 3, 4),
    ]
    cache = {v: bridge.to_BT(v) for v in a}
    count = 0
    for d in range(dmax + 1):
        points = []
        for k in (1, 2, 3):
            for W0 in combinations_with_replacement(a, k):
                W = tuple(reversed(W0))
                for u in [(), (1,), (1, 2), (1, 2, 4)]:
                    Q = tuple(cache[x] for x in W)
                    B = cache[u]
                    x = h.build(False, d, W, u)
                    b = h.build(True, d, Q, B)
                    assert h.read(False, d, x) == (W, u)
                    assert h.read(True, d, b) == (Q, B)
                    points.append((x, b))
        z = sorted(points)
        assert all(a < b and c < e for (a, c), (b, e) in zip(z, z[1:]))
        count += len(z)
    return count


def intervals(n=72):
    rng = Random(170)
    score = Counter()
    for d in range(3):
        for side in (True, False):
            top = h.root(side, d)
            start = h.first(side, d)
            for i in range(n):
                z = top
                for k in range(18):
                    m = rng.randint(0, 3)
                    z = (bt_step if side else y.step)(z, m)
                    if z < start:
                        break
                    if len(z) > 48:
                        break
                    if not side and max(z) > 10**7:
                        break
                    if side and len(tuple(bridge.native_bt._word(z))) > 170:
                        break
                    v, exact = h.floor(side, d, z)
                    score[("BT" if side else "Y", "hit" if exact else "inside")] += 1
    return score


if __name__ == "__main__":
    print(h.check())
    print(rounds())
    print(intervals())
