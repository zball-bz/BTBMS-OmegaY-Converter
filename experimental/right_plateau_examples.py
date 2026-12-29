"""额外检查前价为多步扩展中的中间位和一号根的纯低段重合。"""

from collections import Counter
from random import Random

from experimental import right_plateau as rp
from experimental import right_plateau_checks as ck
from experimental.diagonal import Point
from low.bridge import to_BT


def test(length=4, kmax=4):
    rng = Random(153)
    s = Counter()
    for n in range(1, length + 1):
        for x in ((1,), (2, 1), (2,) * n, (1,) + (0,) * n, (0,) * (n + 2)):
            C = x
            U = C + (0,)
            for k in range(1, kmax + 1):
                T = rp.path([((), U)] * (k + 1))
                z = rp.Right(T)
                q = Point(U, k)
                assert z.y() == q.y() and z.bt() == q.bt()
                assert (
                    rp.translate(z.y()) == z.bt()
                    and rp.translate(z.bt(), True) == z.y()
                )
                s["diag"] += 1
                if not C[0]:
                    assert to_BT(z.y()) == z.bt()
                    s["low"] += 1
                for last in (True, False):
                    W = [U] * (k + 1)
                    if last:
                        W.append(U + (0,))
                    T = ck.make(W, rng, False)
                    for d in (None, T[0][0][0] - 1):
                        o = rp.Right(T, d)
                        assert (
                            rp.translate(o.y()) == o.bt()
                            and rp.translate(o.bt(), True) == o.y()
                        )
                        for j in (0, 1):
                            v = o.branch(j, check=False)
                            v.check()
                            if o.inner:
                                assert v.real() == rp.w.step(o.raw(), j, check=False)
                            s["branches"] += 1
                        s["terms"] += 1
    print(dict(s), flush=True)


if __name__ == "__main__":
    import sys

    test(*map(int, sys.argv[1:]))
