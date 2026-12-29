"""真 Y 表中未开口的相同出口。含 g_{≥Q} 上被实付正好扣掉的位置。"""

from collections import Counter
from full import weak_y as w, template_self as ts
from . import graded_gate as gg, graded_letters as g, graded_static as static
from . import graded_copycut as cc, graded_letters_caps as cap
from .graded_origin import Trace, paid
from .graded_frontier import divide, rest
from .graded_successor import good


def first_at_least(r, Q):
    return next((p for p, b, D in paid(r) if not g.fee_less(D, Q)), -1)


def stop(t, q):
    A = t.A
    if q not in A.mark:
        return None
    R = g.amount(t.a.y, A, q, tuple(range(2, q)))
    if R[0][1] == g.up(w.degree(A.orig[q])):
        return None
    return g.fee_add(t.events[q, A.orig[q]][0], (R[0][1],))


def last_period(t, q, z):
    d = z - q
    last = z
    for j in range(z + 1, len(t.A)):
        if t.A[j] != w._copy(t.a.pr, t.A, t.A[j - d], q, d):
            break
        last = j
    return z + (last - z) // d * d


def upper(t, q, z, c, late):
    y = t.a.y
    u = last_period(t, q, z)
    d = z - q
    old = y[: u + 1]
    if u == z:
        # 在 z 处仍有一位活孩子，试写只保留最低的次行孩子。
        old += (y[z] + t.a.pr[z].mass(g.L) + 1,)
    short = Trace(old[2:])
    rows = list(t.A[: z + 1])
    new = y[: z + 1]
    pr = w._unpack(new + (1,), False)[1]
    for r in range(q + 1, len(old)):
        p = w._copy(pr, rows, short.A[r], q, d)
        n = w._save(pr, p, True)
        new += (n,)
        rows.append(p)
        pr.append(w._profile(pr, p, n))
    moved = Trace(new[2:])
    assert good(new, z)
    assert t.T.get(q, ()) == short.T.get(q, ())
    assert t.T[z] == moved.T[z]
    A = cc.interval(t, q, g._stop(y, q + 1, y[q]))
    V = cc.interval(t, z, g._stop(y, z + 1, y[z]))
    A0 = cc.interval(short, q, len(old))
    E = cc.interval(moved, z, len(new))
    assert A0 <= A and V < E == g._copy(A0, q, d)
    c["compare"] += 1
    if late:
        c["late"] += 1
    if q == 2:
        c["root"] += 1
    if gg.largest(t.A, z) != q:
        c["nonmax"] += 1
    if u > z:
        c["period"] += 1
    if u > z + d:
        c["repeated"] += 1


def queries(t, z, c):
    A, r = t.A, t.T[z]
    S = stop(t, z)
    for j, (p, b, Q) in enumerate(paid(r)):
        if not g.fee_less((g.EMPTY, g.EMPTY), Q) or j + 1 < len(r) and r[j + 1][0] == p:
            continue
        U = r[j + 1 :]
        q = p
        skipped = False
        while q >= 2 and (not U or q > U[0][0]):
            if q > 2:
                assert q in t.T and A[q + 1][q] >= g.B
            source = t.T.get(q, ())
            D = rest(source, Q)
            if D == U:
                s = cc.price(Q, z)
                late = not all(cap.earlier(h, q) for h in s)
                col = tuple((m, cc.block(h, q)) for m, h in source)
                if late or (static.port(col, q, s) is None and Q != stop(t, q)):
                    c["eligible"] += 1
                    if skipped:
                        c["at_equal"] += 1
                    if S is not None and not g.fee_less(Q, S):
                        assert late or g.fee_less(S, Q)
                        c["immediate"] += 1
                    else:
                        G = divide(gg.gate_charge(t.a.R[z], t.a.rate), q)[0]
                        assert G == r[: j + 1]
                        assert A[z][:q] == A[q]
                        C = max(A[z][q:])
                        a0 = A[z][q]
                        assert C < t.a.pr[q].take(t.a.pr[q].mass(a0) + 1)[0]
                        assert late == (w.root(a0) == q)
                        upper(t, q, z, c, late)
            if q == 2:
                break
            k = first_at_least(source, Q)
            if k != (D[0][0] if D else -1):
                skipped = True
            q = k


def experiment(h):
    t = Trace(h)
    c = Counter()
    for z in t.T:
        if z + 1 < len(t.A) and t.A[z + 1][z] >= g.P:
            queries(t, z, c)
    return c


def tests(first=10, n=600, seed=639):
    c = Counter()
    for h in gg.samples(first, n, seed):
        if ts.leaves(False, h):
            continue
        try:
            c += experiment(h)
        except Exception:
            print("failure", h, flush=True)
            raise
        c["input"] += 1
    return c


if __name__ == "__main__":
    import sys

    print(tests(*map(int, sys.argv[1:])))
