"""给定真实有序的逐档事件，以实际同父价反算可见地址、末次数和付款父。"""

from __future__ import annotations

from collections import Counter

from full import double_code as dc
from full import template_self as ts
from full import weak_y as w
from low.native_bt import parse_bt

from . import graded_letters as a
from .graded_letters_checks import candidates


def push(row, j, h):
    while row and row[-1][0] == j and a.packets(False, row[-1][1], h) < 0:
        row.pop()
    row.append((j, h))


def close(row, path):
    box = []
    for p, h in row:
        push(box, path.index(p), h)
    return tuple(box)


def path_of(A, i):
    return (2,) + tuple(j for j in range(3, i) if A[j][2] >= a.P and A[i][j] >= a.B)


def fresh(Y, A, i, st):
    path = path_of(A, i)
    F = {}
    offers = []
    old = (a.EMPTY, a.EMPTY)
    row = []
    for k, (q, flag) in enumerate(A.levels[i][2:], 2):
        h, u = A.rr[i][k]
        assert q == u
        charge = a.EMPTY if flag is None else a.price(Y, A, flag, path)
        if w.degree(h):
            offers.append((h, old, a.up(w.degree(h) - 1, a.highest(len(path) + 1))))
        else:
            F[h] = charge
        old = a.fee_add(old, (charge,))
        row.append((q, charge))
    receipt = ()
    if i in A.mark:
        x = a.amount(Y, A, i, path)
        row.extend(x)
        receipt = close(x, path)
        if x:
            p = A.mark[i]
            same = tuple(h for q, h in receipt if q == path.index(p))
            if same:
                d, u = a.split(same[0])
                top = (
                    a.up(d - 1, a.highest(len(path) + 1))
                    if d > 0 and u == a.EMPTY
                    else same[0]
                )
                offers.append((A.orig[i], old, top))
            if i not in A.owner or i in A.plus and A.ownD[i] == A.effective[i]:
                assert same and same[0] == receipt[0][1]
                hmax = a.up(w.degree(A.orig[i]))
                assert a.packets(False, same[0], hmax) <= 0
                if same[0] == hmax:
                    assert len(receipt) == 1
                    st["ceiling"] += 1
    return F, offers, close(row, path), receipt


def take(Y, A, i, tables, st):
    path = path_of(A, i)
    _price, offers, row, _due = tables[i]
    u = A.rr[i][0][1]
    j = len(path) - 1
    priv = i in A.owner and i not in A.plus
    share = priv and len(A.low[i]) > 2
    W = tuple(x for k, x in row if k == j)
    accepted = []
    if u == path[-1] and u != 2 and W:
        D, T = a.split(W[-1])
        if T != a.EMPTY:
            for h, P, H in tables[u][1]:
                if W != a.fee_add(P, W[-1:]) or a.packets(False, W[-1], H) > 0:
                    continue
                if a.packets(False, T, a.highest(j + 1)) > 0:
                    st["excess"] += 1
                    continue
                accepted.append(h)
    assert len(accepted) == int(share)
    if share:
        h = accepted[0]
        assert h == a.high_event(A.low[i], w.degree(h))
        assert W[-1] == a.price(Y, A, i, path)
        assert A.orig[i] == a.high_event(A.low[i], D + 1)
        st["shared"] += 1
        return
    tab = a.WriteTable(A[:i])
    tab.axes = {2: (a.L, a.B)}
    tab.fees = {2: (a.UNIT, a.UNIT)}
    tab.holders = {}
    for z in path[1:]:
        tab.axes[z] = tuple(h for h, v in A.rr[z])
        F = tables[z][0]
        tab.fees[z] = tuple((F.get(h, a.EMPTY),) for h in tab.axes[z])
    c = list(a._yprefix(tab, u))
    c[1] = a.B
    for z in path:
        c[z] = a.B
    ax, fees, result, nom, bridge = a.allocate(tab, i, u, path, row, c)
    shadow = i in A.owner and A.effective[i] < A.ownD[i]
    t = i + int(shadow)
    expected = tuple(h for h, q in A.rr[t])
    if priv:
        expected = expected[: A.lowindex[i] + 1]
    assert tuple(ax) == expected
    for n, (q, flag) in enumerate(A.levels[t][2:], 2):
        if w.degree(ax[n]):
            continue
        v = a.EMPTY if flag is None else a.price(Y, A, flag, path)
        assert fees[n] == (v,)
        st["low"] += 1
    if shadow:
        assert A[i + 1][i] == a.L
        a.grant(tab, c, u, A.orig[i])
        st["lower"] += 1
    elif priv:
        assert not result
        a.grant(tab, c, u, A.orig[i])
        st["private"] += 1
    assert tuple(c) == A[i]
    assert bool(bridge) == (i in A.transfer)
    if bridge:
        st["bridge"] += 1
    if t in A.mark and not priv:
        m = A.mark[t]
        d = w.degree(A.orig[t])
        loc = A.low[t]
        source = A.cover[t][loc]
        D = source[3] if isinstance(source, tuple) else A.ownD[source]
        assert nom == (loc, D, d, m)
        if m != u:
            assert isinstance(source, tuple) or source in A.plus
        if t in tables:
            assert result == tables[t][3]
        st["tail"] += 1
    else:
        assert not nom
    if not shadow and not priv:
        assert tab.holders[i] == offers
        st["used"] += 1
    st["allocated"] += 1


def audit(h, st):
    y = (1, 2) + h
    A = a.prepare(y)
    sk = {j for i, body in A.raw.items() if i not in A.plus for j, t in body} | A.omit
    for i in A.plus:
        sk.update(range(i + 1, A.stop[i]))
    rows = {i: fresh(y, A, i, st) for i in A.levels if i not in sk}
    for i in rows:
        try:
            take(y, A, i, rows, st)
        except Exception:
            print("FAIL", h, i, A.rr[i], flush=True)
            raise
    st["total"] += 1


def sweep(words):
    st = Counter()
    for h in words:
        if not ts.stable(False, h):
            continue
        try:
            dc.least(False, h)
        except ValueError:
            continue
        audit(h, st)
    return dict(st)


def enum(first=10, depth=2):
    return sweep(candidates((4, first), depth))


def regression():
    h = (4, 10, 33, 31, 106, 181, 192)
    st = Counter()
    audit(h, st)
    assert st["excess"]
    y = (1, 4, 17, 15, 54, 55, 2, 6, 23, 21, 75, 129, 134, 4, 10, 33, 31, 106, 181, 192)
    b = parse_bt("(0)(1^(2,2)(2,1),1^(2,2)(2))(2^(3,3)(3,1),2^(3,3),2^(3,2,2))")
    assert a.invert(b) == y and a.predict(y) == b
    return dict(st)


if __name__ == "__main__":
    import sys

    mode, *args = sys.argv[1:]
    print({"enum": enum, "regression": regression}[mode](*map(int, args)))
