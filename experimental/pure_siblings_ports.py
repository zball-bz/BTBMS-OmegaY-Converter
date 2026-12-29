"""提前登记以后重新取得一份较早的四点组。"""

from collections import Counter
from random import Random

from experimental import pure_siblings as p
from experimental.m_packets import cap
from full import weak_y as w


def verify(rows, s):
    y = p.raw(rows)
    u = 2
    S = w.extend((), 1, 0)
    for j in reversed(range(len(rows))):
        D, v = rows[j]
        if v:
            z = u + 1 + len(p.raw(rows[:j])) - 3 if j else u + 1
            y = y[: z + 4]
        q = len(y) - 4
        a = w.encode(y, check=False)
        H = w.extend((), u, D)
        assert a[q][u] == H
        assert a[-1][q] == S and a[-1][u] == S and w.bad_root(a[-1]) == q
        assert all(not h for h in a[q][u + 1 : q])
        t = w.step(y, 4, check=False)
        z = len(t) - 3
        t = t[: z + 1]
        A = w.encode(t, check=False)
        for k in range(q, z, 3):
            assert A[k][u] == A[k + 1][u] == A[k + 1][k] == H
            assert A[k + 2][k] == (w.extend(H, k, 1) if D > 1 else H)
            for i in (k, k + 1, k + 2):
                assert A[z][i] == w.extend((), 0, 0)
                s["later"] += 1
            s["sets"] += 1
        lifted = cap(t, q, H, 1, q + 1)
        v = len(t) - 1
        M = w.encode(lifted[: v + 1], check=False)
        assert M[v][:q] == A[q] and M[v][q] == w.extend(H, q, D - 1)
        s["added"] += 1
        if j:
            R = cap(lifted, u, H, 1, v)
            f = len(lifted) - 1
            L = q - u
            y = R[: f + L]
            B = w.encode(y, check=False)
            assert B[f][:u] == A[u] and B[f][1] == S
            assert B[f][q] == w.extend(H, q, D - 1)
            for i in range(1, L):
                assert B[f + i][f:] == tuple(w.moved(h, u, f - u) for h in A[u + i][u:])
                s["restored"] += 1
            u = f
            s["switched"] += int(rows[j - 1][0] > D)
            s["saved"] += 1
        s["steps"] += 1
    s["cases"] += 1


def test(count=70, d=4, seed=11875):
    r = Random(seed)
    s = Counter()
    for _ in range(count):
        rows = tuple(
            sorted(
                (
                    (r.randint(1, d), r.choice(((), (1,), (1, 1))))
                    for _ in range(r.randint(2, 3))
                ),
                reverse=True,
            )
        )
        rows = rows[:-1] + ((rows[-1][0], ()),)
        verify(rows, s)
    print(dict(s), flush=True)


if __name__ == "__main__":
    import sys

    test(*map(int, sys.argv[1:]))
