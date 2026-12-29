"""由紧后真实孩子的同父首词求末高的整张结余表。"""

from __future__ import annotations

from collections import Counter

from full import double_code as dc
from full import template_self as ts
from full import weak_y as w

from . import graded_letters as a
from .graded_allocate import fresh, path_of
from .graded_letters_checks import candidates


def upper_cut(T, n):
    """相对第 n 枚旧名，上取第一件达到本名的开价，然后结束。"""
    out = []
    key = a.highest(n + 1)
    for q, u in T:
        d, b = a.split(u)
        if a.packets(False, b, key) >= 0:
            out.append((q, a.up(d + 1)))
            break
        out.append((q, u))
    return tuple(out)


def leading(r, p):
    j = 0
    while j < len(r) and r[j][0] == p:
        j += 1
    return tuple(v for q, v in r[:j]), r[j:]


def project(P, r, n, m, d):
    """普通末高。n 是本次新增的名次，m 是该行的原付款父。"""
    Q, T = leading(r, n)
    if not a.fee_less(P, Q):
        return ((m, a.EMPTY),)
    cap = a.fee_add(P, (a.up(d),))
    if a.fee_less(cap, Q):
        return ((m, a.up(d)),)
    V = a.fee_minus(P, Q)
    h = V[0]
    k, u = a.split(h)
    assert k <= d
    if u == a.EMPTY:
        assert len(V) == 1
    if len(V) == 1 and a.packets(False, u, a.highest(n + 1)) < 0:
        return ((m, h),) + upper_cut(T, n)
    return ((m, a.up(k + int(u != a.EMPTY))),)


def audit(y, A, i, tables, st):
    path = path_of(A, i)
    _, marks, r, T = tables[i]
    owner = i in A.owner
    plus = i in A.plus
    if owner and plus and A.effective[i] < A.ownD[i]:
        if i + 1 in tables:
            assert tables[i + 1][2] == r
            st["shadow"] += 1
        return
    if i not in A.mark:
        return
    j = path.index(A.mark[i])
    D = w.degree(A.orig[i])
    if owner and not plus:
        x = A.stop[i]
        f = tables[x][2] if x in tables and x < A.end[i] else ()
        q, _ = leading(r, j)
        b, s = leading(f, j)
        assert not a.fee_less(q, b)
        expected = s if q == b else ()
        assert expected == T
        st["private_carry" if T else "private"] += 1
        return
    k = i + 1
    H, P, _ = marks[-1]
    assert H == A.orig[i]
    n = len(path)
    f = tables[k][2] if k in tables and A[k][i] >= a.P else ()
    if f:
        assert path_of(A, k) == path + (i,)
    assert project(P, f, n, j, D) == T
    st["ordinary"] += 1
    st["multi"] += int(len(T) > 1)


def check(h, st):
    y = (1, 2) + h
    A = a.prepare(y)
    skip = {j for i, b in A.raw.items() if i not in A.plus for j, k in b}
    for i in A.plus:
        skip.update(range(i + 1, A.stop[i]))
    tables = {i: fresh(y, A, i, st) for i in A.levels if i not in skip}
    for i in tables:
        try:
            audit(y, A, i, tables, st)
        except Exception:
            print("FAIL", h, i, A.rr[i], flush=True)
            raise
    st["terms"] += 1


def scan(words):
    st = Counter()
    for h in words:
        if not ts.stable(False, h):
            continue
        try:
            dc.least(False, h)
        except ValueError:
            continue
        check(h, st)
    return dict(st)


def enum(first=10, depth=2):
    return scan(candidates((4, first), depth))


if __name__ == "__main__":
    import sys

    print(enum(*map(int, sys.argv[1:])))
