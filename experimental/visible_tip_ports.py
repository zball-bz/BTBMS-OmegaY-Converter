"""有私段的每一位仍能作实际工作位置。覆盖、换端及地位降低后的升支。"""

from collections import Counter
from random import Random

from experimental import visible_tip_checks as checks
from experimental.m_packets import cap
from full import weak_y as w


def verify(z, m, s):
    c, U, h = z._lay()
    b = U[-1].y
    gap = len(c) - 1 - b
    heads = [item.y for item in U[:-1] if c[-1][item.y] == w.peak(c[-1])]
    assert heads[0] == h
    sites = [b + i * gap for i in range(m + 1)]
    y = w.step(z.raw(), m, check=False)
    a = w.encode(y, check=False)
    assert len(y) == b + (m + 1) * gap
    H = w.peak(c[-1])
    d = w.degree(H) - 1
    for i, t in enumerate(sites):
        assert a[t][:b] == c[b]
        for v in sites[:i]:
            assert a[t][v] == w.extend(H, v, d)
        for k in range(1, gap):
            assert a[t + k][:t] == a[t]
            assert a[t + k][t:] == tuple(w.moved(q, b, t - b) for q in a[b + k][b:])
            s["private"] += 1
        z0 = w.step(y[: t + gap], 2, check=False)
        c0 = w.encode(z0, check=False)
        assert c0[: t + 1] == a[: t + 1]
        for q in c0[t + 1 :]:
            assert q[:t] == a[t] and q[t] >= H
            s["release"] += 1
        s["sites"] += 1
    for i, u in enumerate(heads):
        t = sites[-1]
        q = cap(y[: t + 1], u, H, 1)
        c1 = w.encode(q, check=False)
        assert c1[:t] == a[:t] and c1[t][:u] == a[u]
        for v in sites[:-1]:
            assert c1[t][v] == a[t][v]
            s["kept"] += 1
        for v in heads[:i]:
            assert c1[t][v] == H
            s["held"] += 1
        s["top"] += 1
    s["terms"] += 1


def test(count=28, d=3, m=4, seed=7733):
    s = Counter()
    for z in checks.inputs(Random(seed), count, d):
        verify(z, m, s)
    print(dict(s), flush=True)


if __name__ == "__main__":
    import sys

    test(*map(int, sys.argv[1:]))
