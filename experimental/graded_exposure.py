"""原收费表上每个保护开口的高段、有效性与触点。"""

from collections import Counter
from . import graded_letters as g, graded_gate as gg
from .graded_frontier import width, divide
from .graded_origin import Trace, paid, ge
from full import weak_y as w


def doors(trace, q):
    A = trace.A
    if q == 2:
        yield g.P, (g.EMPTY, g.EMPTY), None
        return
    for h, p in trace.a.R[q]:
        if not w.degree(h):
            continue
        gamma = g.up(w.degree(h))
        if h == max(A[q]):
            Rq = g.amount(trace.a.y, A, q, tuple(range(2, q)))
            gamma = Rq[0][1]
        yield g.low_event(h, q), trace.events[q, h][0], gamma
    if trace.T[q] == gg.gate_charge(trace.a.R[q], trace.a.rate):
        yield w.extend((), q, 0), trace.full[q], None


def borders(p, a, q):
    d, r = g.split(a)
    s = g.fee_add(p, (a,))
    if r == g.EMPTY and d:
        return s, s[:-1] + (g.up(d - 1, g.highest(q - 1)),)
    return s, s


def experiment(h):
    trace = Trace(h)
    a, A, T = trace.a, trace.A, trace.T
    c = Counter()
    whole = {j: tuple(paid(r)) for j, r in T.items()}
    cand = {g.EMPTY, g.up(1)}
    for r in whole.values():
        for q, v, f in r:
            cand.add(v)
            d, t = g.split(v)
            if t != g.EMPTY:
                cand.add(g.up(d + 1))
    for q in range(2, len(A) - 1):
        if (
            q + 1 not in T
            or a.R[q + 1][0][1] != q
            or A[q + 1][q] < g.P
            or q > 2
            and q not in T
        ):
            continue
        for l, P, top in doors(trace, q):
            for b in cand:
                if (
                    top is not None
                    and g.packets(False, b, top) >= 0
                    or g.packets(False, g.split(b)[1], g.highest(q - 1)) >= 0
                ):
                    continue
                s, s0 = borders(P, b, q)
                types = {q}
                touched = False
                for x in range(q + 1, len(A)):
                    if not A[x][q]:
                        break
                    if a.R[x][0][1] == q:
                        if x not in T:
                            break
                        alpha = a.rate(l, x)
                        u = divide(T[x], q)[0]
                        high = g.fee_less(s, width(u))
                        assert high == (g.packets(False, b, alpha) < 0), (
                            "direct",
                            q,
                            x,
                            l,
                            b,
                        )
                        c["direct"] += 1
                        if not high:
                            break
                        assert tuple(j for _, j in u[: len(s)]) != s
                        F = x
                    if x not in T:
                        continue
                    for k, (v, d, W) in enumerate(whole[x]):
                        if v not in types:
                            continue
                        if ge(s, W):
                            if not ge(W, s0):
                                continue
                            assert k == len(T[x]) - 1
                            assert d == s0[-1]
                            y, h0 = trace.source(x, v, d, W)
                            assert (
                                h0 == l
                                and y
                                == next(
                                    (
                                        j
                                        for j in range(x + 1, len(A))
                                        if a.y[j] <= a.y[F]
                                    ),
                                    len(A),
                                )
                                - 1
                            )
                            assert A[y][q] == l and max(A[y]) == l
                            assert A[y][v] >= l and (v == q or A[v][q] >= l)
                            assert (
                                y + 1 >= len(A)
                                or not A[y + 1][q]
                                or g.packets(False, a.rate(l, y + 1), b) <= 0
                            )
                            touched = True
                            c["touch"] += 1
                            if y > x:
                                c["earlier"] += 1
                            if b != g.EMPTY:
                                c["positive"] += 1
                            break
                        types.add(x)
                        c["high"] += 1
                        if A[x][q] < l and x + 1 < len(A) and A[x + 1][x] >= g.B:
                            H = max(A[x])
                            assert H < l and w.degree(H) > 0
                            assert ge(P, trace.full[x])
                            c["silent"] += 1
                    if touched:
                        break
                c["tested"] += 1
    return c


def tests(first=10, n=1000, seed=273):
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
