"""按次行链重新编号。逐个真实门区间检验带末费片序，另检验不同门的内部首差。"""

from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass
from functools import cmp_to_key
from itertools import pairwise

from full import double_code as dc
from full import template_self as ts
from full import weak_y as w

from . import graded_gate as gate
from . import graded_letters as g
from . import graded_transfer_seams as family
from .graded_allocate import path_of
from .graded_tag_order import tail

B = (g.EMPTY, g.EMPTY)


def num(x, y):
    return (x > y) - (x < y)


def cmpfee(a, b):
    return g.old._lex(a, b, lambda r, s: g.packets(False, r, s))


def cmpvalue(a, b):
    return num(a.word, b.word) or g.packets(False, a.mark, b.mark)


@dataclass(frozen=True)
class Slice:
    word: tuple
    mark: object
    packed: object
    origin: tuple
    lower: tuple = ()
    upper: tuple = ()


def key(t, Y, P):
    """只对齐供给链。它以前用 L 的父不在此后的旧名表内。"""
    A = t.a
    ids = {x: j for j, x in enumerate((0, 1) + P)}

    def addr(h):
        return tuple((x, ids[s], k) for x, s, k in h)

    raw = tuple(tuple((addr(h), ids[v]) for h, v in A.rr[p][1:]) for p in P)
    fees = tuple(
        sorted(
            (addr(h), g.price(Y, A, u, P))
            for h, u in A.cover[P[-1]].items()
            if w.root(h) in ids
        )
    )
    return raw, fees


def word(A, P, start, end):
    ids = {x: j for j, x in enumerate((0, 1) + P + tuple(range(start, end)))}
    return tuple(tuple(ids[v] for h, v in A.rr[z]) for z in range(start, end))


def forms(h, pool, st):
    t = gate.Audit(h)
    y = t.y
    A = t.a
    for p in range(2, len(y) - 1):
        if p != 2 and not t.public(p):
            continue
        if A[p + 1][p] < g.P:
            continue
        path = (2,) if p == 2 else path_of(A, p) + (p,)
        one, group = pool[key(t, y, path)]
        i = p + 1
        seq = []
        while i < len(y) and A[i][p] >= g.P:
            end = g._stop(y, i + 1, y[i])
            F = g.ychild(y, A, i, end, path)
            assert F.tip.k == g.sat(len(path) - 1)
            amount = g.fee_add(
                B, tuple(v for q, v in F.tip.core[0] if q == len(path) - 1)
            )
            mark = tail(y, A, end, p, path)
            hidden = i in A.omit and i != p + 1
            st["trees"] += 1
            if hidden:
                st["swallowed"] += 1
            if mark != g.EMPTY:
                st["tails"] += 1
            if any(j in A.transfer for j in range(i, end)):
                st["transfer_trees"] += 1
                if mark != g.EMPTY:
                    st["transfer_tail"] += 1
            one.append(
                Slice(word(A, path, i, end), mark, g.Packet((F,)), (h, p, i, end))
            )
            if seq:
                assert cmpfee(seq[-1][2], amount) >= 0
            seq.append((end, F, amount, hidden, mark))
            i = end
        emitted = []
        for k, (end, F, amount, hidden, mark) in enumerate(seq):
            if not hidden:
                emitted.append(F)
            lower = seq[k + 1][2] if k + 1 < len(seq) else B
            if cmpfee(lower, amount) >= 0:
                continue
            group.append(
                Slice(
                    word(A, path, p + 1, end),
                    mark,
                    g.Packet(tuple(emitted)),
                    (h, p, p + 1, end),
                    lower,
                    amount,
                )
            )
            st["ranges"] += 1


def check(x, y, st, label):
    a = cmpvalue(x, y)
    b = g.packets(False, x.packed, y.packed)
    assert num(a, 0) == num(b, 0), (label, x, y)
    st[label] += 1
    if x.word == y.word and a != 0:
        st[label + "_signed"] += 1
    if x.origin[0][: x.origin[1] - 1] != y.origin[0][: y.origin[1] - 1]:
        st[label + "_different"] += 1


def adjacent(rows, st, label):
    vals = sorted(rows, key=cmp_to_key(cmpvalue))
    for x, y in pairwise(vals):
        check(x, y, st, label)


def sweep(group, st):
    """左闭右开区间的扫描。每次比较当前在同一门上有效的两个相邻元素。"""
    changes = []
    for i, r in enumerate(group):
        changes.append((r.lower, 1, i))
        changes.append((r.upper, 0, i))
    changes.sort(key=cmp_to_key(lambda x, y: cmpfee(x[0], y[0]) or num(x[1:], y[1:])))
    active = []
    for _, op, i in changes:
        lo = 0
        hi = len(active)
        while lo < hi:
            m = (lo + hi) // 2
            j = active[m]
            if (cmpvalue(group[j], group[i]) or num(j, i)) < 0:
                lo = m + 1
            else:
                hi = m
        if op:
            if lo:
                check(group[active[lo - 1]], group[i], st, "common")
            if lo < len(active):
                check(group[i], group[active[lo]], st, "common")
            active.insert(lo, i)
        else:
            assert active.pop(lo) == i
    assert not active


def divergent(group, st):
    """所有共前缀后两侧都未结束的首差，无需末端门一致。"""
    root = {}
    for r in group:
        q = root
        for row in r.word:
            q = q.setdefault(row, {})
        q.setdefault((), []).append(r)

    def walk(q):
        low = high = None
        for a in sorted(q):
            if a == ():
                continue
            left, right = walk(q[a])
            if low is None:
                low = left
            if high is not None:
                assert cmpvalue(high, left) < 0
                check(high, left, st, "divergent")
            high = right
        for v in q.get((), ()):
            if low is None or g.packets(False, v.packed, low.packed) < 0:
                low = v
            if high is None or g.packets(False, v.packed, high.packed) > 0:
                high = v
        return low, high

    walk(root)


def samples(first=11, n=3000, seed=7401, extra=4):
    yield from gate.samples(first, n, seed)
    for d in range(3, 6):
        for e in range(2, d):
            for j in range(1, e):
                for k in range(1, e + 2):
                    for depth in range(1, extra + 1):
                        h = family.source(depth, d, e, j, k)
                        yield h
                        # 保持先前所有转父和末低。最后一个实际发出属于不同门。
                        pref = h[:-1]
                        for m in (h[-1], h[5], h[1]):
                            for i in [-1, 0, 1, 2, 3]:
                                yield pref + (m + i,)
                                yield h + (m + i,)


def audit(inputs):
    pool = defaultdict(lambda: ([], []))
    st = Counter()
    seen = set()
    for h in inputs:
        if h in seen:
            continue
        seen.add(h)
        if not ts.stable(False, h):
            continue
        try:
            dc.least(False, h)
        except ValueError:
            continue
        try:
            forms(h, pool, st)
        except Exception:
            print("case", h, flush=True)
            raise
        st["heads"] += 1
    for one, groups in pool.values():
        adjacent(one, st, "single")
        sweep(groups, st)
        divergent(groups, st)
    st["entry"] = len(pool)
    return st


if __name__ == "__main__":
    import sys

    print(audit(samples(*map(int, sys.argv[1:]))))
