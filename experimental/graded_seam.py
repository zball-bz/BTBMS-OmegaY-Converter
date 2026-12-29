"""有界开口和普通开口中，按首段找到真正的 Y 返回点。"""

from collections import Counter
from . import graded_gate as gg, graded_letters as g
from .graded_origin import Trace
from .graded_frontier import divide, width, rest
from .graded_exposure import doors


def matching(trace, q, F):
    A, T = trace.A, trace.T
    head, U = divide(T[F], q)
    W = width(head)
    if not W:
        return
    a = W[-1]
    if g.packets(False, g.split(a)[1], g.highest(q - 1)) >= 0:
        return
    for l, P, top in doors(trace, q):
        if top is not None and g.packets(False, a, top) >= 0 or W != g.fee_add(P, (a,)):
            continue
        d, v = g.split(a)
        D = d + int(v != g.EMPTY)
        assert A[F][q] == g.high_event(l, D), ("direct", q, F, A[F][q], l, D, W)
        B = rest(T.get(q, ()), W)
        assert bool(B) == (top is not None)
        if v == g.EMPTY:
            z = F
        else:
            assert F in A.owner and F not in A.plus
            assert trace.a.rate(l, F) == a
            z = A.stop[F]
            if z == A.end[F] or A[z][q] != l:
                assert not U
                z = None
            else:
                assert A[z][F] == g.L and z in T
                assert divide(T[z], q)[1] == U
                if z + 1 < len(A) and A[z + 1][z] >= g.B:
                    assert T[z] == ((F, g.EMPTY),) + T[F]
        yield l, P, top, W, a, U, B, z


def experiment(h):
    trace = Trace(h)
    a, A, T = trace.a, trace.A, trace.T
    c = Counter()
    for F in T:
        q = a.R[F][0][1]
        if q < 2 or q > 2 and q not in T or A[F][q] < g.P:
            continue
        first = not any(
            a.R[j][0][1] == q
            and j in T
            and not g.fee_less(width(divide(T[F], q)[0]), width(divide(T[j], q)[0]))
            for j in range(q + 1, F)
        )
        for l, P, top, W, b, U, B, z in matching(trace, q, F):
            c["door"] += 1
            if top is not None:
                c["bounded"] += 1
            if g.split(b)[1] != g.EMPTY:
                c["nonpure"] += 1
            assert gg.compare(U, B) <= 0, ("upper", q, F)
            if U == B:
                c["same"] += 1
                if z is None:
                    assert top is None
                    c["leaf"] += 1
                    continue
                assert A[z][:q] == A[q], ("contact", q, F, z)
                if first:
                    assert gg.largest(A, z) == q, ("max", q, F, z, gg.largest(A, z))
                    c["max"] += 1
                    if z > F:
                        c["through"] += 1
                if B:
                    c["same_tail"] += 1
            elif z is not None and A[z][:q] == A[q]:
                c["cut"] += 1
    return c


def tests(first=10, n=1000, seed=987):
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
