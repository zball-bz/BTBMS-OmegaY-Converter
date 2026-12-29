"""核对同额循环的 t 控制与晚于它的 S 位表可在同一端点工作。"""

from collections import Counter

from experimental import lifted_loop as ll
from experimental.m_packets import A, cap
from full import weak_y as w


def one(z, a=0):
    return w.extend((), z, a)


def run(obj, s, n):
    d, a = obj.d, obj.first
    y = w.step(obj.raw(), n, check=False)
    p, q, g, u, t = 1, 2, 3, 4, 5
    right = tuple(range(len(y) - n - 1, len(y)))
    blocks = []

    def verify():
        table, profiles = w.packed(y, check=False)
        S = one(p, a)
        assert table[q][p] >= one(p, d + 1)
        assert table[g][q] >= one(p, d + 1)
        assert table[t][p] == S
        for j, x in enumerate(right):
            assert table[x][p] == S and table[x][t] == one(t)
            assert all(table[x][z] for z in (q, g, u))
            for i in right[:j]:
                assert table[x][i] >= S and profiles[i].floor(S) == S
                for k in range(a):
                    h = w.extend(S, i, k)
                    assert profiles[i].floor(h) == h
                    s["boundary"] += 1
            for r, b in blocks:
                assert r < b < p
                assert table[b][r] >= one(r, d + 1)
                assert table[x][b] >= A(r, b, d, d)
        # t 上方的统一存在式否定门。每个旧定义址和其价 S 均留在首缝以前。
        w1 = cap(y, t, one(t), 1)[: len(y)]
        fresh = w.encode(w1, check=False)
        assert fresh[:-1] == table[:-1]
        for z in right[:-1]:
            assert fresh[-1][z] >= S
            s["carried"] += 1
        assert fresh[-1][p] >= S
        s["states"] += 1
        return table

    def push(c, via):
        nonlocal y, p, q, g, u, t, right, blocks
        delta = len(y) - 1 - c

        def f(i):
            return i if i < c else i + delta

        T = verify()
        y = cap(y, c, one(p, d + 1), 1, via)
        p, q, g, u, t = map(f, (p, q, g, u, t))
        blocks = [(f(i), f(j)) for i, j in blocks]
        right = tuple(map(f, right[:-1]))
        y = y[: right[-1] + 1]
        F = verify()
        for i in range(len(T) - 1):
            assert all(
                F[f(i)][f(j)] == w.moved(h, c, delta) for j, h in enumerate(T[i])
            )
            s["shifted"] += i

    verify()
    b = q
    push(q, g)
    r = p
    push(p, q)
    blocks.append((r, b))
    verify()


def test(maxd=3):
    s = Counter()
    for d in range(maxd + 1):
        for a in range(d + 1):
            for H in ((), (((1,), ()), ((0,), (((0, 0), ()),)))):
                for n in (5, 8):
                    run(ll.Loop(d, a, H), s, n)
                    s["cases"] += 1
    print(dict(s))


if __name__ == "__main__":
    import sys

    test(*map(int, sys.argv[1:]))
