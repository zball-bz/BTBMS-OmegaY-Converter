"""纯 Y 截点、移位和末个整期的试算。只在本侧的临时片上比较。"""

from collections import Counter
from full import weak_y as w
from . import graded_gate as gg, graded_letters as g
from .graded_copycut import entries, supplied
from .graded_first_local import interval, high, move, sign, port, Cut
from .graded_old_limit import stop, first_at_least, last_period
from .graded_frontier import rest, divide
from .graded_origin import Trace, paid
from .graded_trial_cut import PaidCut
from .graded_successor import good


def le(x, y):
    return g.packets(False, x, y) <= 0


def cut(x, i, s, c):
    p, b = Cut(False, i - 2, s, c)(x.kids)
    return g.Packet(p)


def progress(t, c):
    for q, F, z, s, bound in entries(t):
        A = interval(t, q, F)
        V = high(interval(t, z), z - 2, s)
        B = cut(A, q, s, c)
        D = cut(V, z, s, c)
        for orig, pos, res in ((A, q, B), (V, z, D)):
            plain, _ = PaidCut(False, pos - 2, s, Counter())(orig.kids)
            assert res == g.Packet(plain)
        assert le(D, move(B, q - 2, z - q)), ("bound", q, F, z)
        assert le(D, move(A, q - 2, z - q)), ("weak", q, F, z)
        assert cut(B, q, s, Counter()) == B and cut(D, z, s, Counter()) == D
        c["direct"] += 1
        c["through"] += int(z > F)
        c["bounded"] += int(bound is not None)
        if not A.kids:
            assert D == g.EMPTY
            continue
        h = supplied(t, q, z)
        star = Trace(h)
        assert good(star.a.y, z)
        S = interval(star, z, F + z - q)
        mask = Counter()
        assert cut(S, z, s, mask) == move(B, q - 2, z - q), ("copy", q, F, z)
        c["copy"] += 1
        if S != move(A, q - 2, z - q):
            c["adjusted"] += 1
            c["adjusted_fee"] += int(mask["through_fee"] > 0)
            c["adjusted_dual"] += int(mask["through_head"] > 0)
        if not good(star.a.y, 2):
            c["local"] += 1


def last(t, q, z, c):
    y = t.a.y
    u = last_period(t, q, z)
    d = z - q
    old = y[: u + 1]
    if u == z:
        old += (y[z] + t.a.pr[z].mass(g.L) + 1,)
    short = Trace(old[2:])
    rows = list(t.A[: z + 1])
    new = y[: z + 1]
    pr = w._unpack(new + (1,), False)[1]
    for r in range(q + 1, len(old)):
        p = w._copy(pr, rows, short.A[r], q, d)
        v = w._save(pr, p, True)
        new += (v,)
        rows.append(p)
        pr.append(w._profile(pr, p, v))
    star = Trace(new[2:])
    assert good(new, z)
    assert t.T.get(q, ()) == short.T.get(q, ()) and t.T[z] == star.T[z]
    A, V = interval(t, q), interval(t, z)
    A0 = interval(short, q)
    W = interval(star, z)
    assert W == move(A0, q - 2, d), ("exact", q, z)
    assert le(A0, A) and not le(W, V) and not le(move(A, q - 2, d), V), ("strict", q, z)
    c["whole"] += 1
    c["whole_short"] += int(A0 != A)
    c["periods"] = max(c["periods"], (u - z) // d)
    c["interior"] += int(not good(new, 2))


def one(h, c):
    t = Trace(h)
    progress(t, c)
    for z, V in t.T.items():
        if z + 1 == len(t.A) or t.A[z + 1][z] < g.P:
            continue
        top = stop(t, z)
        for j, (p, f, s) in enumerate(paid(V)):
            if (
                not g.fee_less((g.EMPTY, g.EMPTY), s)
                or j + 1 < len(V)
                and V[j + 1][0] == p
            ):
                continue
            if top is not None and not g.fee_less(s, top):
                continue
            U = V[j + 1 :]
            q = p
            while q >= 2 and (not U or q > U[0][0]):
                raw = t.T.get(q, ())
                if U == rest(raw, s) and (
                    any(sign(b, q) >= 0 for b in s)
                    or not port(raw, s)
                    and s != stop(t, q)
                ):
                    assert (
                        divide(gg.gate_charge(t.a.R[z], t.a.rate), q)[0] == V[: j + 1]
                    )
                    last(t, q, z, c)
                q = first_at_least(raw, s)
    c["heads"] += 1


def tests(first=12, n=500, seed=658, depth=24):
    from .bridge_audit import heads

    c = Counter()
    for h in heads(first, n, seed, depth):
        try:
            one(h, c)
        except Exception:
            print("failed", h, c, flush=True)
            raise
    return c


if __name__ == "__main__":
    import sys

    print(tests(*map(int, sys.argv[1:])))
