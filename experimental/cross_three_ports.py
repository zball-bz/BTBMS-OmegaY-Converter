"""第一套保护四点还未打开时取得早块，保留先前点再开出指定多套。"""

from collections import Counter

from experimental.cross_three import raw
from experimental.m_packets import cap
from full import weak_y as w


def check(D, j, r, s):
    y = w.step(raw(D), r + 3, check=False)
    p = 2
    q = 3
    L = w.extend((), 0, 0)
    S = w.extend((), 1, 0)
    tail = list(range(7, len(y), 5))
    y = y[: tail[-1] + 1]
    prior = []

    def test():
        a = w.encode(y, check=False)
        assert a[q][p] == a[q + 1][p] == a[q + 1][q] == w.extend((), p, D)
        assert a[q + 3][q] == S
        assert all(a[t][q] == L for t in tail)
        for u in prior:
            assert a[p][u] == a[q][u] == w.extend((), u, D - 1)
            s["early"] += 1
        return a

    for _ in range(r):
        a = test()
        n = len(y) - 1
        d = n - p
        v = cap(y, p, w.extend((), p, D), 1, q)
        prior.append(p)
        p = n
        q += d
        tail = [i + d for i in tail[:-1]]
        y = v[: tail[-1] + 1]
        assert w.encode(y, check=False)[:n] == a[:n]
        s["shift"] += 1
    a = test()
    assert all(a[t][x] == S for t in tail for x in tail if x < t)
    u = tail[-2]
    n = len(y)-1
    height = j + 2
    stack = cap(y, u, S, height)
    T = w.encode(stack, check=False)
    seams = [n+i*(n-u) for i in range(height)]
    assert T[:n] == a[:n]
    for i, h in enumerate(seams):
        assert T[h][tail[0]] >= L and T[h][u] >= L
        assert all(T[h][v] >= L for v in seams[:i])
        s["chain"] += 1
    v = cap(y, q, L, 1)
    t = len(y) - 1
    f = v[: t + 4]
    c = w.encode(f, check=False)
    assert c[:t] == a[:t] and c[t][p] == w.extend((), p, D)
    assert c[t + 3][t] == S and c[t + 3][p] == S
    assert all(not h for h in c[t][q:])
    X = w.step(f, j + 2, check=False)
    m = w.encode(X, check=False)
    for x in range(t, len(X), 3):
        H = w.extend((), p, D)
        assert m[x][p] == m[x + 1][p] == m[x + 1][x] == H
        assert m[x + 2][x] == (w.extend(H, x, 1) if D > 1 else H)
        assert all(m[x][i] == L for i in range(t, x))
        for u in prior:
            assert m[x][u] == w.extend((), u, D - 1)
        s["opened"] += 1
    s["count"] += 1
    s["maximum"] = max(s["maximum"], len(X))


def run(d=5, h=3, width=3):
    s = Counter()
    for D in range(1, d + 1):
        for i in range(1, h + 1):
            for r in range(1, width + 1):
                check(D, i, r, s)
    print(dict(s), flush=True)


if __name__ == "__main__":
    import sys

    run(*map(int, sys.argv[1:]))
