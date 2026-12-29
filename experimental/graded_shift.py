"""复制预报中已越过间隙的共同末高，在旧号处截止以后比较结余。"""

from collections import Counter
from full import weak_y as w
from . import graded_gate as gg, graded_letters as g


def clip(T, i):
    cut = g.highest(i - 2 + 1)
    for k, (u, fee) in enumerate(T):
        d, r = g.split(fee)
        if g.packets(False, r, cut) >= 0:
            return T[:k] + ((u, g.up(d + 1)),)
    return T


def experiment(h):
    a = gg.Audit(h)
    A = a.a
    c = Counter()

    def R(u):
        return tuple(g.amount(a.y, A, u, tuple(range(2, u))))

    for z in range(4, len(A) - 1):
        if not a.public(z) or A[z + 1][z] < g.B:
            continue
        for i in range(3, z):
            if not a.public(i) or A[z][:i] != A[i] or A[z][i] < g.P:
                continue
            c["contact"] += 1
            C = max(A[z][i:])
            for t in range(z, len(A)):
                r = t - z + i
                if t > z and A[t] != w._copy(a.pr, A, A[r], i, z - i):
                    break
                if (
                    t not in A.mark
                    or r not in A.mark
                    or not a.public(t)
                    or not a.public(r)
                ):
                    continue
                H = A.orig[r]
                if H <= C or A.mark[r] >= i or r > i and A[r][i] < g.P:
                    continue
                assert H == A.orig[t] and A.mark[t] == A.mark[r]
                first, second = R(r), R(t)
                early, late = clip(first, i), clip(second, i)
                assert gg.compare(late, early) <= 0, ("projection", i, z, r, t)
                c["projection"] += 1
                if r == i:
                    assert early == first and gg.compare(second, first) <= 0
                    c["initial"] += 1
                if len(first) > 1 or len(second) > 1:
                    c["long"] += 1
                if early != first or late != second:
                    c["clip"] += 1
                if first and not g.split(first[0][1])[1] == g.EMPTY:
                    c["private"] += 1
                if (
                    t + 1 < len(A)
                    and r + 1 in A.owner
                    and r + 1 not in A.plus
                    and A.owner[r + 1] == r
                ):
                    q = A.orig[r + 1]
                    if q < g.low_event(H, r) or q > H:
                        continue
                    f = r + 1
                    F = t + 1
                    v = g.price(a.y, A, f, a.names)
                    if g.packets(False, g.split(v)[1], g.highest(i - 1)) >= 0:
                        continue
                    assert (
                        F not in A.owner
                        or A.owner[F] != t
                        or A.orig[F] != w.moved(q, i, z - i)
                        or F not in A.plus
                    )
                    assert A.stop[f] <= t
                    c["oldonly"] += 1
                    if A.stop[f] > f + 1:
                        c["privbody"] += 1
                    for m, end in A.raw[f]:
                        for u in range(m + 1, end):
                            assert max(A[u][i : m + 1]) <= g.L
                    if (
                        F in A.owner
                        and A.owner[F] == t
                        and A.orig[F] == w.moved(q, i, z - i)
                    ):
                        V = g.price(a.y, A, F, a.names)
                        assert g.packets(False, V, v) <= 0
                        for m, end in A.raw[F]:
                            for u in range(m + 1, end):
                                assert max(A[u][i : m + 1]) <= g.L
                        c["pair"] += 1
                        if V == v:
                            assert A.stop[F] - F == A.stop[f] - f
                            for b in range(f + 1, A.stop[f]):
                                assert A[b + z - i] == w._copy(a.pr, A, A[b], i, z - i)
                            c["same"] += 1
    return c


def tests(first=10, n=1000, seed=111):
    c = Counter()
    for h in gg.samples(first, n, seed):
        try:
            c += experiment(h)
        except Exception:
            print("failure", h, flush=True)
            raise
        c["samples"] += 1
    return c


if __name__ == "__main__":
    import sys

    print(tests(*map(int, sys.argv[1:])))
