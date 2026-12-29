"""正末次复制的早位表控制与真实的低价见证移入。"""

from collections import Counter
from random import Random

from experimental import charged_tip_checks as checks
from experimental.m_packets import cap
from full import weak_y as w


def check(z, m, s):
    y = w.step(z.raw(), m, check=False)
    a = w.encode(y, check=False)
    H = w.peak(a[-1])
    p = w.root(H)
    d = w.degree(H) - 1
    heads = [i for i, t in enumerate(a[-1]) if t == H]
    lows = tuple(range(len(y) - m - 1, len(y)))
    assert len(heads) + 1 == sum(T[-1][0] == z.W for T in z_path(z))
    assert heads[0] == p and heads[-1] < lows[0]
    for j, c in enumerate(heads):
        assert all(a[q][c] == H for q in heads[j + 1 :] + list(lows))
        shifted = cap(y, c, H, 1)
        b = w.encode(shifted[: len(y)], check=False)
        assert b[:-1] == a[:-1] and b[-1][:c] == a[c]
        for v in lows[:-1]:
            h = w.extend(H, v, d)
            assert b[-1][v] == a[-1][v] == h
            s["kept"] += 1
        if j:
            assert b[-1][p] == H
            s["held"] += 1
        else:
            assert b[-1][p] == w.extend((), p, d)
            s["moved"] += 1
        if j + 1 < len(heads):
            width = heads[j + 1] - c
        else:
            width = lows[0] - c
        F = w.encode(shifted[: len(y) - 1 + width], check=False)
        t = len(y) - 1
        for i in range(1, width):
            assert F[t + i][:t] == F[t]
            assert F[t + i][t:] == tuple(w.moved(h, c, t - c) for h in a[c + i][c:])
            s["restored"] += 1
        s["high"] += 1
    s["terms"] += 1


def z_path(z):
    X = z.rows
    while X:
        yield X
        X = X[-1][1]


def test(count=80, d=3, m=6, seed=732):
    s = Counter()
    for z in checks.inputs(Random(seed), count, d):
        check(z, m, s)
    print(dict(s), flush=True)


if __name__ == "__main__":
    import sys

    test(*map(int, sys.argv[1:]))
