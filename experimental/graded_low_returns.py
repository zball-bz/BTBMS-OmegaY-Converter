"""对真实表中最大返回强度为底、最低行或次行的入口作独立检查。"""

from collections import Counter

from full import double_code as dc
from full import template_self as ts
from full import weak_y as w

from . import graded_gate
from . import graded_letters as g
from . import graded_letters_checks as src
from .graded_allocate import path_of
from .graded_ledger import rowcmp


def ins(t, q, count):
    if not count or t.tip.k < 2 * q:
        return t

    def change(k):
        return k + count if k >= q else k

    def item(r):
        return ins(r, q, count)

    def packet(p):
        return g.Packet(tuple(map(item, p.kids)), p.v)

    k = t.tip.k
    if k % 2:
        r, H = t.tip.core
        core = tuple((change(p), packet(a)) for p, a in r), tuple(map(item, H))
    else:
        z = t.tip.core
        core = g.yy.relabel(z, {r: packet(r) for r in set(g.yy.names(z))})
    return g.Tree(g.Tip(k + 2 * count, core), packet(t.low))


def role(a, i):
    A = a.a
    if i == 2:
        return "P"
    if A[i][2] < g.P:
        return "D" if A[i][2] == g.B else "W"
    if i in a.excluded:
        return "m"
    if i in A.owner:
        if i not in A.plus:
            return "p"
        if A.effective[i] < A.ownD[i]:
            return "e"
    return "S"


def tree(a, i):
    end = g._stop(a.y, i + 1, a.y[i])
    return g.ychild(a.y, a.a, i, end, path_of(a.a, i))


def lead(a, i, z):
    A = a.a
    for x in range(z + 1, len(A)):
        source = x + i - z
        forecast = w._copy(a.pr, A, A[source], i, z - i)
        if A[x] != forecast:
            assert A[x][::-1] < forecast[::-1]
            return x - z
    return 0


def disclosed(a, i, H):
    if i + 1 in a.a.omit and a.a[i + 1][i] >= g.B:
        return (tree(a, i + 1),) + H
    return H


def physical(a, i, z, st):
    A = a.a
    u, v = tree(a, i), tree(a, z)
    before = path_of(A, i)
    after = path_of(A, z)
    assert after[: len(before)] == before
    k = len(after) - len(before)
    assert all(j >= i for j in after[len(before) :])
    r, H = u.tip.core
    s, G = v.tip.core
    assert len(before) * 2 - 1 == u.tip.k
    assert rowcmp(s, r) <= 0, ("row", i, z, r, s)
    lift = tuple(ins(t, len(before), k) for t in H)
    HI = tuple(ins(t, len(before), k) for t in disclosed(a, i, H))
    HZ = disclosed(a, z, G)
    v0 = g.old.packets(False, g.Packet(HZ), g.Packet(HI))
    if v0 > 0 or v0 == 0 and k > 0:
        raise ValueError(("disclosed", i, z, r, s, H, G, HI, HZ, v0))
    st["disclosed_equal"] += int(v0 == 0)
    st["disclosed_strict"] += int(v0 < 0)
    if r == s:
        d = g.old.packets(False, g.Packet(G), g.Packet(lift))
        if d > 0:
            raise AssertionError(("high", i, z, H, G, lift))
        st["same"] += 1
        st["insert"] += int(k > 0)
        if not d:
            st["equal_H"] += 1
            st["equal_H_insert"] += int(k > 0)
            assert k == 0, ("equal shift", i, z, v, u)
            assert g.old.packets(False, v.low, u.low) < 0, ("low", i, z, v, u)
    else:
        st["lower_row"] += 1
        if g.old.packets(False, g.Packet(G), g.Packet(lift)) >= 0:
            st["lower_but_high"] += 1


def check(h, st, details=None, strict=True):
    a = graded_gate.Audit(h)
    A = a.a
    for z in range(3, len(A) - 1):
        i = graded_gate.largest(A, z)
        if i is None or A[z][i] > g.B:
            continue
        b = A[z][i]
        assert max(A[z][i:]) == b
        f = role(a, i)
        t = role(a, z)
        key = {(): "0", g.L: "L", g.B: "B"}[b]
        start = A[i + 1][i]
        finish = A[z + 1][z]
        m = {0: "empty", 1: "low", 2: "direct"}[
            0 if not finish else (1 if finish == g.L else 2)
        ]
        n = lead(a, i, z)
        st[key] += 1
        if details is not None:
            typ = (key, f, t, m, n if n in (0, 1, 2) else 3)
            details.setdefault(typ, (h, i, z, n))
        if not b:
            assert g._stop(a.y, i + 1, a.y[i]) == z, ("not sibling", i, z)
        if b == g.L and f in ("m", "p", "e"):
            st["L_first"] += 1
            assert z == i + 1
            assert n in (0, 1), ("next", i, z, n)
        if b and finish >= g.B and f in ("S", "p", "e", "m"):
            if strict:
                assert f == t == "S", ("kind", i, z, f, t)
            if f == t == "S":
                st[key + "_high"] += 1
                physical(a, i, z, st)
        if b == g.L and finish == g.L and start == g.L and f == t == "S":
            st["low_continue"] += 1
            assert z == i + 1
            physical(a, i, z, st)
    st["terms"] += 1


def audit(first=10, n=2, seed=0, verbose=0, strict=1):
    st = Counter()
    rows = {}
    gen = graded_gate.samples(first, n, seed) if seed else src.candidates((4, first), n)
    for h in gen:
        if not ts.stable(False, h):
            continue
        try:
            dc.least(False, h)
        except ValueError:
            continue
        try:
            check(h, st, rows, strict)
        except Exception:
            print("FAIL", h, flush=True)
            raise
    if verbose:
        for u, ex in sorted(rows.items()):
            print(u, ex)
    return dict(st)


if __name__ == "__main__":
    import sys

    print(audit(*map(int, sys.argv[1:])))
