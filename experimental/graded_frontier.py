"""全额路径换作实付路径，查末高的唯一触界点与回复。"""

from collections import Counter
from .graded_shift import clip
from full import weak_y as w
from . import graded_gate as gg, graded_letters as g


def width(r):
    a = ()
    for _, p in r:
        a = g.fee_add(a, (p,))
    return a


def rest(r, Q):
    a = ()
    for j, (_, p) in enumerate(r):
        a = g.fee_add(a, (p,))
        if g.fee_less(Q, a):
            return r[j:]
    return ()


def head(r):
    return r[0][0] if r else -1


def divide(r, i):
    k = next((k for k, (q, a) in enumerate(r) if q < i), len(r))
    return r[:k], r[k:]


def checked(a, z, i, c):
    A, R = a.a, a.R
    C = max(A[z][i:])
    raw = lambda u: tuple(
        (p, g.up(w.degree(h)) if w.degree(h) else a.rate(h, u)) for h, p in R[u]
    )
    G = lambda u: gg.settle(raw(u))
    T = a.actual
    word, post = divide(G(z), i)
    Q = width(word)
    v = word[-1][0]
    assert A[z][v] == C
    c["return"] += 1
    current, Tz = divide(T(z), i)
    if C >= max(A[i]) and T(z) != G(z):
        first = w.moved(A[i + 1][i], i, z - i)
        if A[z + 1][z] < first:
            c["first_lower"] += 1
        else:
            assert first == C == max(A[i]) and z == i + 1
            assert A[z + 1] == w._copy(a.pr, A, A[i + 1], i, z - i)
            assert z + 1 in A.owner and z + 1 not in A.plus
            assert z + 2 >= len(A) or A[z + 2][z + 1] < w.moved(
                A[i + 2][i + 1], i, z - i
            )
            c["next_lower"] += 1
        return
    assert width(current) == Q and current[-1][0] == v
    assert gg.compare(Tz, rest(T(i), Q)) <= 0, ("suffix", i, z)
    c["old_remainder" if post else "spent"] += 1
    u = v
    cut = None
    while u >= i:
        assert a.public(u), ("public", i, u, z)
        dut = rest(T(u), Q)
        dug = rest(G(u), Q)
        if u == i and C >= max(A[u]):
            assert not dut and not dug
            break
        assert max(A[u]) > C
        c["step"] += 1
        if not w.degree(max(A[u])):
            assert T(u) == G(u)
        else:
            P = width(raw(u)[:-1])
            R_u = g.amount(a.y, A, u, tuple(range(2, u)))
            assert R_u and head(R_u) == w.bad_root(A[u])
            S = g.fee_add(P, (R_u[0][1],))
            assert not g.fee_less(S, Q), ("upper", i, z, u)
            if S == Q:
                assert u == v == w.root(C), ("first", i, u, v, z, w.root(C))
                c["touch"] += 1
                f = u + 1
                F = next(
                    x
                    for x in range(f, z + 1)
                    if (x == z or A[z][x]) and R[x][0][1] == u
                )
                if A[F][u] == C:
                    assert A[f][u] == C
                    y = f
                    Y = F
                    assert R_u[0][1] == g.up(w.degree(C))
                    c["direct"] += 1
                    assert A[y][:u][::-1] >= A[z][:u][::-1]
                else:
                    assert (
                        f in A.owner
                        and F in A.owner
                        and f not in A.plus
                        and F not in A.plus
                    )
                    y = A.stop[f]
                    Y = A.stop[F]
                    assert y < A.end[f] and Y < A.end[F] and Y <= z
                    assert A[y][u] == A[Y][u] == C and w.degree(C) == 0
                    assert A[y][:u][::-1] >= A[Y][:u][::-1] >= A[z][:u][::-1]
                    c["weak"] += 1
                assert width(divide(G(y), u)[0]) == Q, ("Qsource", i, u, z, y)
                headfee = tuple((u, j) for j in Q)
                U = divide(T(y), u)[1]
                assert T(f) == headfee + U, ("front", i, u, z, f, y)
                assert dut == clip(U, u), ("clip", i, u, z, f, y)
                low = dut
                if low:
                    d, b = g.split(low[-1][1])
                    if d and b == g.EMPTY:
                        low = dut[:-1] + ((dut[-1][0], g.up(d - 1, g.highest(u - 1))),)
                assert gg.compare(low, U) <= 0 and gg.compare(U, dut) <= 0
                if U != dut:
                    c["clip"] += 1
                if A[y][:u] == A[z][:u]:
                    assert Y == z and (y == z if A[F][u] == C else True), (
                        "place",
                        i,
                        u,
                        z,
                        F,
                        f,
                        y,
                        Y,
                    )
                    assert gg.compare(divide(T(z), u)[1], dut) <= 0, ("cap", i, u, z)
                    if A[F][u] != C:
                        assert T(z) == ((F, g.EMPTY),) + T(F), ("wrap", i, u, z, F)
                        assert gg.compare(T(F), T(f)) <= 0
                        c["wrap"] += 1
                    cut = True
                    c["cap"] += 1
                else:
                    assert head(dut) >= i, ("crossing", i, u, z, F, f, y, Y)
                    cut = False
                    c["bypass"] += 1
            elif head(dut) != head(dug):
                raise AssertionError(("mismatch", i, u, z))
        if u == i:
            break
        u = head(dug)
    assert u == i
    u = v
    while u > i:
        u = head(rest(T(u), Q))
    if u != i:
        assert cut and v > i, ("route", i, v, z)
        c["skip"] += 1
    else:
        assert not cut or v == i
        c["reach"] += 1


def experiment(h):
    c = Counter()
    a = gg.Audit(h)
    A = a.a
    for z in range(3, len(A) - 1):
        if not a.public(z) or A[z + 1][z] < g.B:
            continue
        i = gg.largest(A, z)
        if i is None or i < 3 or not a.public(i) or A[z][i] < g.P:
            continue
        checked(a, z, i, c)
    return c


def tests(first=10, n=1000, seed=35):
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
