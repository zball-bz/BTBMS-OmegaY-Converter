"""核对同一早表上，按末费比较一棵或一组与按整份收费比较等价。"""

from collections import Counter, defaultdict
from functools import cmp_to_key

from full import double_code as dc
from full import template_self as ts
from full import weak_y as wy

from . import graded_gate
from . import graded_letters as g
from . import graded_letters_checks as src
from .graded_allocate import path_of


def tail(y, A, v, q, path):
    """一棵或一组在 v 以前结束，q 仍为外号。"""
    j = v - 1
    if j not in A.levels:
        return g.EMPTY
    h, _ = A.rr[j][-1]
    if wy.degree(h) or wy.root(h) > q:
        return g.EMPTY
    flag = A.levels[j][-1][1]
    if flag is None:
        return g.EMPTY
    return g.price(y, A, flag, path)


def sign(a, b):
    return (a > b) - (a < b)


def cmp(a, b):
    return sign(a[0], b[0]) or g.packets(False, a[1], b[1])


def collect(h, groups, st):
    a = graded_gate.Audit(h)
    A = a.a
    y = a.y
    for q in range(2, len(y) - 1):
        if q != 2 and not a.public(q):
            continue
        if A[q + 1][q] < g.P:
            continue
        path = (2,) if q == 2 else path_of(A, q) + (q,)
        assert path[-1] == q
        # 同一个旧表，公用活动价也相同。下一子在 q 上的首额另读。
        early = () if q == 2 else tuple((h, a.rate(h, q)) for h in A.cover[q])
        label = (y[: q + 1], early)
        data = []
        i = q + 1
        while i < len(y) and A[i][q] >= g.P:
            assert a.R[i][0][1] == q
            end = g._stop(y, i + 1, y[i])
            F = g.ychild(y, A, i, end, path)
            assert F.tip.k == g.sat(len(path) - 1)
            mark = tail(y, A, end, q, path)
            entry = (y[i:end], mark)
            groups[1, label].setdefault(entry, set()).add(g.Packet((F,)))
            st["single"] += 1
            if mark != g.EMPTY:
                st["marked"] += 1
            C = tuple(f for p, f in F.tip.core[0] if p == len(path) - 1)
            U = g.fee_add((g.EMPTY, g.EMPTY), C)
            hidden = i in A.omit and i != q + 1
            st["swallowed"] += int(hidden)
            data.append((end, F, U, hidden, mark))
            i = end
        if not data:
            continue
        cuts = {(g.EMPTY, g.EMPTY), (g.EMPTY,) * 3}
        for t in range(1, 4):
            cuts.add((g.up(t),))
            cuts.add((g.up(t, g.Packet((), (1,))),))
        for s in cuts:
            out = []
            end = q + 1
            mark = g.EMPTY
            for j, F, U, hidden, f in data:
                if not g.fee_less(s, U):
                    break
                if not hidden:
                    out.append(F)
                end = j
                mark = f
            if not out:
                continue
            entry = (y[q + 1 : end], mark)
            groups[2, label, s].setdefault(entry, set()).add(g.Packet(tuple(out)))
            st["groups"] += 1
    st["heads"] += 1


def validate(samples):
    st = Counter()
    groups = defaultdict(dict)
    for h in samples:
        if not ts.stable(False, h):
            continue
        try:
            dc.least(False, h)
        except ValueError:
            continue
        try:
            collect(h, groups, st)
        except Exception:
            print("case", h, flush=True)
            raise
    for level, group in groups.items():
        prev = None
        for term in sorted(group, key=cmp_to_key(cmp)):
            assert len(group[term]) == 1, ("tie", level, term, group[term])
            y = next(iter(group[term]))
            if prev is not None:
                x = next(iter(group[prev]))
                if g.packets(False, x, y) >= 0:
                    raise ValueError(("order", level, prev, term, x, y))
                st["pairs" + str(level[0])] += 1
                if prev[0] == term[0]:
                    st["endpairs" + str(level[0])] += 1
            prev = term
    return dict(st)


def audit(first=10, depth=2, seed=0):
    samples = (
        graded_gate.samples(first, depth, seed)
        if seed
        else src.candidates((4, first), depth)
    )
    return validate(samples)


if __name__ == "__main__":
    import sys

    print(audit(*map(int, sys.argv[1:])))
