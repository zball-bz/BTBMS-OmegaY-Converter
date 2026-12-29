"""在 Y 最大返回的一期末位加一，核查局部许可、真移位和实付比较。"""

from collections import Counter
from full import template_self as ts, weak_y as w
from . import (
    graded_first_failure as first,
    graded_copycut as cc,
    graded_static as static,
)
from . import (
    graded_gate as gg,
    graded_letters as g,
    graded_letters_caps as cap,
    pulse_caps as pc,
)
from .graded_frontier import divide, width, rest
from .graded_origin import Trace


def good(y, q):
    A, P = w._unpack(y, False)
    for z in range(q + 1, len(y) - 1):
        for p in range(q, z):
            if A[z][:p] != A[p]:
                continue
            for k in range(z + 1, len(y)):
                bound = w._copy(P, A, A[k - z + p], p, z - p)
                if A[k][::-1] > bound[::-1]:
                    return False
                if A[k] != bound:
                    break
    return True


def moved_successor(y, q, z):
    """同时核增一和一次完全预报交换。"""
    sup = y[:z] + (y[z] + 1,)
    rows = w.encode(sup, check=False)
    A, P = w._unpack(y[: z + 1] + (1,), False)
    B = list(A[: z + 1])
    out = y[: z + 1]
    for j in range(q + 1, z + 1):
        c = w._copy(P, B, rows[j], q, z - q)
        n = w._save(P, c, True)
        if j == z:
            expected = w._save(P, w._copy(P, B, A[z], q, z - q), True)
            assert n == expected + 1
        B.append(c)
        P.append(w._profile(P, c, n))
        out += (n,)
    return out


def check(h, q, z, c):
    y = (1, 2) + h
    org = Trace(h)
    A = org.A
    if q > 2 and q not in org.T or z not in org.T:
        return
    Q0, _ = divide(gg.gate_charge(org.a.R[z], org.a.rate), q)
    actual, U = divide(org.T[z], q)
    Q = width(Q0)
    assert Q0 == actual
    if U != rest(org.T.get(q, ()), Q):
        c["not_equal"] += 1
        return
    if q in A.mark:
        R = g.amount(y, A, q, tuple(range(2, q)))
        if gg.settle(R) != R:
            c["unpaid"] += 1
            return
    sup = y[:z] + (y[z] + 1,)
    d = z - q
    assert good(sup, q)
    if ts.leaves(False, sup[2:]):
        c["external"] += 1
        return
    su = Trace(sup[2:])
    if q > 2:
        assert org.T[q] == su.T[q]
    moved = moved_successor(y, q, z)
    assert good(moved, z)
    if ts.leaves(False, moved[2:]):
        c["external"] += 1
        return
    mu = Trace(moved[2:])
    assert mu.T[z] == org.T[z]
    old = cc.interval(org, q, g._stop(y, q + 1, y[q]))
    sh = cc.interval(su, q, len(sup))
    V = cc.interval(org, z, g._stop(y, z + 1, y[z]))
    mx = cc.interval(mu, z, len(moved))
    assert mx == g._copy(sh, q, d) and V >= mx and sh > old
    cq = tuple((p, cc.block(b, q)) for p, b in org.T.get(q, ()))
    s = cc.price(Q, z)
    if all(cap.earlier(k, q) for k in s) and static.port(cq, q, s) is not None:
        assert cap.cutthrough(sh, q, s) == sh
        assert pc._high(sh, 0, q, s, q + 1) == len(sh)
        c["protected"] += 1
    if not ts.py.internal(sup):
        c["foreign"] += 1
    c["checked"] += 1


def tests(first_digit=10, n=500, seed=928):
    c = Counter()
    for h in gg.samples(first_digit, n, seed):
        if ts.leaves(False, h):
            continue
        for q, z, hbad in first.trial(h):
            if first.short_control(hbad, q, z) or ts.leaves(False, hbad):
                continue
            try:
                check(hbad, q, z, c)
            except Exception:
                print("failure", hbad, q, z, flush=True)
                raise
        c["inputs"] += 1
    return c


if __name__ == "__main__":
    import sys

    print(tests(*map(int, sys.argv[1:])))
