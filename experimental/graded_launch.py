"""正次行的第一实际后继、隐位判据和末位借用。"""

from __future__ import annotations

import itertools
from collections import Counter

from full import double_code as dc
from full import template_self as ts
from full import weak_y as w

from . import graded_letters as a
from .graded_allocate import fresh, path_of
from .graded_letters_checks import candidates


def launch(y, A, i, path):
    """只读第一真实孩子在 i 的费用界。"""
    h = A.orig[i]
    d = w.degree(h)
    if i + 1 >= len(y):
        return a.EMPTY
    b = A[i + 1][i]
    l = a.low_event(h, i)
    if b <= l:
        return a.EMPTY
    if b > h:
        return a.up(d)
    k = w.degree(b)
    assert b == a.high_event(l, k)
    if A.owner.get(i + 1) == i and i + 1 not in A.plus:
        v = a.price(y, A, i + 1, path + (i,))
        _, p = a.split(v)
        if a.packets(False, p, a.highest(len(path) + 1)) < 0:
            return v
    return a.up(k)


def hidden(y, A, i, path, R, d, g, st):
    q = len(path)
    _same, node = g.tip.core
    if i in A.transfer:
        st["transfer"] += 1
        return
    if d < w.degree(A.orig[i]) and (R[0][1] != a.EMPTY or len(R) > 1):
        assert A.stop[i] == i + 1
        st["lower"] += 1
        return
    if R[0][1] != a.EMPTY:
        _, offers, _, _ = fresh(y, A, i, st)
        H, P, V = offers[-1]
        assert H == A.orig[i]
        first = node[0] if node else None
        bound = tuple((q, z) for z in a.fee_add(P, (V,)))
        explicit = False
        pure = a.split(R[0][1])[1] == a.EMPTY
        if first and first.tip.k == a.sat(q):
            hr, hk = first.tip.core
            if pure:
                tag = a.old._lex(
                    hr,
                    bound,
                    lambda x, y: a.old._cmp(x[0], y[0]) or a.packets(False, x[1], y[1]),
                )
                explicit = tag > 0 or hr == bound and (bool(hk) or first.low != a.EMPTY)
            else:
                explicit = hr[: len(bound)] == bound and (
                    len(hr) > len(bound) or first.low != a.EMPTY
                )
        assert explicit != (i + 1 in A.omit)
        if not explicit:
            assert len(R) == 1
            assert a.price(y, A, i + 1, path + (i,)) == V
            st["hidden_pure" if pure else "hidden_mark"] += 1
        else:
            st["explicit_pure" if pure else "explicit_mark"] += 1
    elif i in A.owner:
        n = A.stop[i] - i - 1
        goal = 0
        first = g.low.kids[0] if g.low.kids else None
        more = first.low if first and first.tip == g.tip else a.EMPTY
        cmp = a.old.tips(False, first.tip, g.tip) if first else -1
        if not node and cmp <= 0:
            if d > 1:
                if cmp != 0 or more == a.EMPTY:
                    goal = 1
            elif a.packets(False, more, a.highest(len(path))) <= 0:
                goal = 2 + (more == a.EMPTY)
        assert n == goal, (i, n, goal, d)
        st["bare_" + str(goal)] += 1


def signal(y, A, i, path, profiles, st):
    flag = A.levels[i][-1][1]
    if flag is None:
        return
    h = A.rr[i][-1][0]
    assert w.degree(h) == 0
    q = w.root(h)
    if q == A.rr[i][0][1]:
        raise ValueError("活跃低末没有实际发出者")
    v = a.price(y, A, flag, path)
    d, tail = a.split(v)
    assert tail != a.EMPTY
    top = a.high_event(h, d + 1)
    start = tuple(min(old, profiles[p].floor(top)) for p, old in enumerate(A[q]))
    marker = w._save(profiles[: q + 1], start + (top,))
    j = i + 1
    while j in A.omit:
        assert A.stop[j] == A.end[j]
        j = A.stop[j]
    reuse = False
    if j < len(y):
        if y[j] > marker:
            reuse = True
            st["inside"] += 1
        elif y[j] == marker and A.owner.get(j) == q and A.low[j] == h:
            charge = a.price(y, A, j, path_of(A, j))
            reuse = charge == v and (j in A.plus or A.stop[j] < A.end[j])
            if reuse:
                st["tie"] += 1
    if j > i + 1:
        assert A.owner[i + 1] == q
        assert y[i + 1] == marker
        assert A.low[i + 1] == h
        assert a.price(y, A, i + 1, path_of(A, i + 1)) == v
    assert reuse == (j == i + 1), (i, j, marker, y[j : j + 1], q)
    st["reused" if reuse else "synth"] += 1


def audit(h, st):
    y = (1, 2) + h
    A = a.prepare(y)
    skip = {j for i, b in A.raw.items() if i not in A.plus for j, k in b} | A.omit
    for i in A.plus:
        skip.update(range(i + 1, A.stop[i]))
    tab = a.WriteTable(A)
    tab.flush()
    for i in A.levels:
        if i in skip:
            continue
        path = path_of(A, i)
        if i not in A.mark:
            signal(y, A, i, path, tab.profs, st)
            continue
        if i in A.owner and i not in A.plus:
            continue
        m = A.mark[i]
        D = w.degree(A.orig[i])
        d = A.effective.get(i, D)
        R = a.amount(y, A, i, path)
        assert R and R[0][0] == m
        first = tuple(p for u, p in R if u == m)
        assert all(a.packets(False, x, b) >= 0 for x, b in itertools.pairwise(first))
        st["long"] += int(len(first) > 1)
        if d == D:
            assert first[0] == launch(y, A, i, path)
            st["first"] += 1
        end = a._stop(y, i + 1, y[i])
        t = a.ychild(y, A, i, end, path)
        hidden(y, A, i, path, R, d, t, st)
    st["inputs"] += 1


def sweep(words):
    st = Counter()
    for h in words:
        if not ts.stable(False, h):
            continue
        try:
            dc.least(False, h)
        except ValueError:
            continue
        try:
            audit(h, st)
        except Exception:
            print("FAIL", h, st, flush=True)
            raise
    return dict(st)


def enum(first=10, depth=2):
    return sweep(candidates((4, first), depth))


if __name__ == "__main__":
    import sys

    print(enum(*map(int, sys.argv[1:])))
