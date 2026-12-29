"""把一个已经相等的弱 Y 预报强制改大，检查实付表的拒绝位置。
仅用于测量候选入口，不用它代替正确性证明。
"""

from collections import Counter
from full import weak_y as w, template_self as ts
from . import graded_gate as gg, graded_letters as g, graded_static as static
from . import graded_copycut as cc, graded_letters_caps as cap, pulse_caps as pc
from .graded_frontier import width, divide, rest
from .graded_origin import Trace
from .graded_seam import matching


def trial(h):
    y = (1, 2) + h
    A, P = w._unpack(y + (1,), False)
    for z in range(3, len(y)):
        q = gg.largest(A, z)
        if q is None or A[z][q] < g.P or A[z][2] < g.P:
            continue
        D = A[: z + 1]
        B = list(D)
        pr = list(P[: z + 1])
        word = h[: z - 1]
        for r in range(q + 1, z + 1):
            a = w._copy(pr, B, A[r], q, z - q)
            v = w._save(pr, a, True)
            yield q, z, word + (v + 1,)
            word += (v,)
            if not ts.py.internal((1, 2) + word):
                break
            B.append(a)
            pr.append(w._profile(pr, a, v))


def short_control(h, q, z):
    """若有更短周期在同一时刻先失败，或者同周期已在更晚处，优先取那一处。"""
    A, P = w._unpack((1, 2) + h, False)
    X = len(A) - 1
    for v in range(3, X):
        i = gg.largest(A, v)
        if i is None or (v - i, -v) >= (z - q, -z):
            continue
        for k in range(v + 1, X + 1):
            b = w._copy(P, A, A[k - v + i], i, v - i)
            if b != A[k]:
                if k == X and A[k][::-1] > b[::-1]:
                    return True
                break
    return False


def phase(t, q, z, c):
    A, a, T = t.A, t.a, t.T
    G = gg.gate_charge(a.R[z], a.rate)
    pre, _ = divide(G, q)
    Q = width(pre)
    actual, U = divide(T[z], q)
    assert pre == actual
    D = rest(T.get(q, ()), Q)
    order = gg.compare(U, D)
    if order:
        assert order > 0
        c["head"] += 1
        return
    if q in A.mark:
        R = g.amount(a.y, A, q, tuple(range(2, q)))
        if R and gg.settle(R) != R:
            c["unpaid"] += 1
            return
    F = next(
        k for k in range(q + 1, z + 1) if (k == z or A[z][k]) and a.R[k][0][1] == q
    )
    logical = next((v for v in matching(t, q, F) if v[3] == Q and v[-1] == z), None)
    cq = tuple((p, cc.block(f, q)) for p, f in T.get(q, ()))
    s = cc.price(Q, z)
    late = not all(cap.earlier(h, q) for h in s)
    permitted = not late and static.port(cq, q, s) is not None
    assert permitted == (logical is not None), ("static", t.a.h, q, z)
    stop = g._stop(a.y, z + 1, a.y[z])
    body = cc.interval(t, z, stop)
    if logical is not None:
        l, P, top, W, b, tail, B, r = logical
        assert tail == B
        assert any(q1 == q and z1 == z for q1, F1, z1, W1, top1 in cc.entries(t))
        src = cc.interval(t, q, F)
        V = body[: pc._high(body, 0, z, s, z + 1)]
        beta = cap.cutthrough(src, q, s)
        V0 = cap.cutthrough(V, z, s)
        v, hit = cc.earliest(V, q, z)
        projected = cap.cutthrough(v, q, s)
        assert V0 > g._copy(beta, q, z - q) and projected > beta, (
            "cut",
            t.a.h,
            q,
            F,
            z,
        )
        c["direct"] += 1
        if F < z:
            c["private"] += 1
        if top is not None:
            c["bounded"] += 1
        if hit:
            c["old_hit"] += 1
    else:
        src = cc.interval(t, q, g._stop(a.y, q + 1, a.y[q]))
        assert body > g._copy(src, q, z - q), ("whole", t.a.h, q, F, z)
        if late:
            assert w.root(A[z][q]) == q
            c["late"] += 1
        else:
            assert w.root(A[z][q]) < q
            c["inherited"] += 1


def tests(first=10, n=800, seed=527):
    c = Counter()
    for h in gg.samples(first, n, seed):
        if ts.leaves(False, h):
            continue
        c["source"] += 1
        for q, z, hbad in trial(h):
            c["trials"] += 1
            if short_control(hbad, q, z):
                c["other"] += 1
                continue
            if ts.leaves(False, hbad):
                c["alphabet"] += 1
                continue
            t = Trace(hbad)
            if z not in t.T or q > 2 and q not in t.T:
                c["hidden"] += 1
                continue
            try:
                phase(t, q, z, c)
            except Exception:
                print("failure", hbad, q, z, flush=True)
                raise
            c["checked"] += 1
    return c


if __name__ == "__main__":
    import sys

    print(tests(*map(int, sys.argv[1:])))
