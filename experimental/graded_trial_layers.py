"""构造同一枚保护上限嵌在多重私价和双裸头内的真实试件及其升一反例。"""

from collections import Counter
from full import weak_y as w
from . import graded_actual_local as gcl, graded_letters as g
from .graded_first_local import active, good, audit, Scope
from .graded_successor import moved_successor


def layers(seq, t=0, b=-1):
    D = len(seq) + 1
    q = 2
    y = (1, 2, 4, 8 + D)
    A, P = w._unpack(y + (1,), False)
    A = list(A[:-1])

    def emit(p, h, tail=()):
        nonlocal y
        c = (
            tuple(min(e, P[j].floor(h)) for j, e in enumerate(A[p]))
            + (h,)
            + tuple(tail)
        )
        n = w._save(P, c, True)
        y += (n,)
        A.append(c)
        P.append(w._profile(P, c, n))

    for k, ch in enumerate(seq):
        p = len(y) - 1
        if ch == "p":
            emit(p, w.extend((), p, D - k - 1))
            emit(p, w.extend((), p, 1), (g.L,))
        elif ch == "d":
            emit(p, g.B)
            emit(p + 1, w.extend((), p + 1, 0))
        else:
            raise ValueError
        emit(2, g.P, tuple((g.L if e else ()) for e in A[-1][3:]) + (g.L,))
    f = len(y)
    emit(2, w.extend((), 2, t), ((),) * (f - 3))
    if b >= 0:
        for j in range(b):
            emit(2, w.extend((), 2, 1), ((),) * (f - 3) + (g.L,) + ((),) * j)
        emit(2, g.P, ((),) * (f - 3) + (g.L,) + ((),) * b)
    z = len(y) - 1
    raised = moved_successor(y, q, z)
    return raised, q, z


def check(seq, t, b, ctr):
    y, q, z = layers(seq, t, b)
    X = len(y) - 1
    old = y[:-1] + (y[-1] - 1,)
    assert good(old, 2)
    assert min(v for v in active(y, X)[1] if v[2] < y[-1])[3:] == (q, z)
    bad = y[2:]
    a = g.yread(bad)
    Scope().apply(a)
    assert g.ywrite(a) == bad
    audit(bad, q, z, X, ctr)
    state = Counter()
    gcl.one(old[2:], state)
    for name in (
        "adjusted",
        "adjusted_fee",
        "adjusted_dual",
        "inside",
        "through_head",
        "through_fee",
    ):
        ctr["orig " + name] += state[name]


def tests(u=4, v=4):
    c = Counter()
    for a in range(u + 1):
        for b in range(v + 1):
            if not a + b:
                continue
            seq = "p" * a + "d" * b
            for t, m in ((0, -1), (1, -1), (1, 0), (1, 1)):
                try:
                    check(seq, t, m, c)
                except Exception:
                    print("failed", a, b, t, m, flush=True)
                    raise
    return c


if __name__ == "__main__":
    import sys

    print(tests(*map(int, sys.argv[1:])))
