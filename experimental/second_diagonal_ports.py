"""在第二层真支同时核对正次数整段及其后的静态付款。"""

from collections import Counter

from experimental.m_packets import cap
from experimental.old_root_lower import one
from experimental.second_diagonal import cases
from full import weak_y as w


def check(item, h, c):
    d = item.d
    n = h + d + 10
    k = item.row[-1]
    r = item.row[:-1] + ((k - 1,) * h if k else ())
    y = w.step(item.raw(), n, check=False)
    p, q, g = 1, 2, 3
    tpoints = list(range(5, len(y)))

    def test():
        c["states"] += 1
        c["max"] = max(c["max"], len(y))
        a, ps = w.packed(y, check=False)
        fees = [one(p, item.first)] + [one(tpoints[i], x) for i, x in enumerate(r)]
        if k:
            fees.extend(one(i, k - 1) for i in tpoints[len(r) : len(r) + 2])
        assert all(u < v for u, v in zip(fees, fees[1:]))
        for z in tpoints[len(r) + 3 : -1]:
            for price in fees:
                assert ps[z].floor(price) == price and a[-1][z] >= price
                c["fees"] += 1
        for i, x in enumerate((item.first,) + r):
            b = fees[i]
            for j in reversed(range(x)):
                z = tpoints[len(r) + 3 + (x - 1 - j)]
                b = w.extend(b, z, j)
                assert ps[z].floor(b) == b and a[-1][z] >= b
                c["vector"] += 1

    test()
    for root in (2, 1):
        b = q if root == 2 else p
        delta = len(y) - 1 - b
        u = g if root == 2 else q
        y = cap(y, b, one(p, d + 1), 1, u)
        if root == 1:
            p += delta
        q += delta
        g += delta
        tpoints = [x + delta for x in tpoints[:-1]]
        y = y[: tpoints[-1] + 1]
        test()
    c["cases"] += 1


def test(dmax=3, width=3):
    c = Counter()
    for item in cases(dmax, width):
        for h in (1, 3):
            check(item, h, c)
    print(dict(c))


if __name__ == "__main__":
    import sys

    test(*map(int, sys.argv[1:]))
