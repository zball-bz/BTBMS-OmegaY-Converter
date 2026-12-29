"""分别核验公用实列、临时列及各个独立递归调用的正级见证。"""

from __future__ import annotations
from collections import Counter
from functools import lru_cache
import sys

from low.native_bt import _word, show_bt
from full import weak_y as w, template_self as ts
from experimental import graded_letters as g, graded_gate as gate
from experimental import (
    grade_gap_two as two,
    grade_gap_marks as marks,
    grade_gap_records as rec,
)
from experimental.graded_support import canonical

if __package__:
    from .physical_branch_sets import facts, prior, paid, check, source
else:
    from physical_branch_sets import facts, prior, paid, check, source


def inspect(h, st):
    y = (1, 2) + h
    events = []
    whole = facts(y, events)
    a = gate.Audit(h)
    A = a.a
    shown = marks.exposed(A)
    fees = {
        z: {rec.level(f) for _, f in gate.settle(two.raw(a, z)) if f != g.EMPTY}
        for z in A.levels
    }
    real = set().union(*(fees[z] for z in shown))
    all0 = set().union(*fees.values())
    av = set()
    cv = set()
    for item in events:
        kind, d, z, j, m, pairs, *tail = item
        if z not in A.levels:
            continue
        if kind[0] == "A":
            av.add(d)
            if z not in shown:
                st["hidden"] += 1
            else:
                strict = True
                if kind == "A2":
                    b, v, F, late = tail
                    H = tuple((0, u, s) for u, s in pairs[: b + 1]) + (w.END,)
                    strict = A[F][v] > H
                    if late:
                        st["release"] += 1
                if strict:
                    assert d in fees[z], ("absent at original", item, fees[z], h)
                    st[kind] += 1
        else:
            cv.add(d)
    assert av <= real, ("unbilled", av - real, h, fees, events)
    assert all0 <= av | prior(cv), ("extra", all0 - av - prior(cv), h, fees, events)
    st["shown"] += len(shown)
    st["sites"] += len(fees)
    st["fees"] += len(real)
    st["direct"] += 1
    return av, cv


class Checker(g.Front):
    def __init__(self, st):
        super().__init__(False, check=False)
        self.st = st

    def resolve(self, bt, h):
        inspect(h, self.st)
        return super().resolve(bt, h)

    @lru_cache(maxsize=8192)
    def head(self, h):
        r = super().head(h)
        Q = facts((1, 2) + h)
        V = paid(((),) + r)
        assert check(Q, V), ("head", h, Q, show_bt(((),) + r), V)
        self.st["heads"] += 1
        return r

    @lru_cache(maxsize=8192)
    def value(self, y):
        t = super().value(y)
        Q = facts(y)
        V = paid(t)
        assert check(Q, V), ("word", y, Q, show_bt(t), V)
        self.st["words"] += 1
        return t


def audit(d, n, seed, mode, lim):
    st = Counter()
    run = Checker(st)
    if mode == 8:
        from experimental.bridge_audit import heads

        for h in heads(d, n, seed, lim):
            h = canonical(False, h)
            run.head(h)
        return dict(st)
    for y, b in source(d, n, seed, mode, lim):
        try:
            t = run.value(y)
            if b is not None:
                assert t == b
        except Exception:
            print("failure", y, flush=True)
            raise
    return dict(st)


if __name__ == "__main__":
    print(audit(*map(int, sys.argv[1:])))
