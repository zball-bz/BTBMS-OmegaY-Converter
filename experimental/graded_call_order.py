"""按调用当时的真实 ε 下标核对下降，不预压子调用。"""

from collections import Counter
from random import Random

from full import double_code as dc
from full import template_self as s

from . import graded_last_atom as atoms
from . import graded_letters as g
from . import graded_support as support


def labels(bt, h):
    return tuple(s.index(bt, x) for x in s.leaves(bt, h))


def shifted(bt, h):
    return s.rename(
        bt, h, {v: s.epsilon(bt, 2 * s.index(bt, v) + 3) for v in s.leaves(bt, h)}
    )


def pair(bt, h):
    return s.count(bt, h), int(s.last_bare(bt, h))


class Trace(g.Front):
    def __init__(self, bt, st):
        super().__init__(bt)
        self.parent = None
        self.bound = None
        self.stats = st

    def head(self, h):
        p, r = self.parent, self.bound
        bt = self.bt
        stable = s.stable(bt, h)
        if p is not None and p != r:
            assert pair(bt, h) < pair(bt, p), (p, h)
            self.stats["promote"] += 1
        if r is not None:
            assert h < r, (r, h)
            self.stats["inside"] += 1
        if stable:
            if r is not None:
                self.stats["next stable"] += 1
                assert support.canonical(bt, h) < support.canonical(bt, r)
            ids = labels(bt, h)
            if ids and ids != tuple(range(len(ids))):
                self.stats["gapped" if r is None else "inner gapped"] += 1
            self.bound = h
        self.parent = h
        try:
            return super().head(h)
        finally:
            self.parent = p
            self.bound = r


def witness():
    h = (4, 9, 15, 23, 27, 9, 14, 15, 17)
    c = (4, 8, 9, 11, 11)
    count = Counter()
    table = Trace(False, count)
    b = table.head(h)
    assert table.requests == [h, c]
    assert labels(False, h) == (0,) and labels(False, c) == (1,)
    assert Trace(True, count).head(b) == h
    print("example", dict(count), flush=True)
    y = (1, 4, 5, 2, 6, 11, 4, 10, 17, 27, 30, 26, 36, 49, 52, 8, 9, 11)
    trace = Trace(False, Counter())
    actual = trace.value(y)
    top, outer, child = trace.requests
    assert top == y[6:]
    assert labels(False, outer) == (1,)
    assert child < outer and child > support.canonical(False, outer)
    assert Trace(True, Counter()).value(actual) == y
    print("nested", trace.requests, flush=True)


def audit(d=2, n=12, seed=451):
    witness()
    st = Counter()
    seen = set()
    trials = (Trace(False, st), Trace(True, st))
    rng = Random(seed)
    for bt, h in atoms.cases(d, n, seed):
        if (bt, h) in seen:
            continue
        seen.add((bt, h))
        try:
            dc.least(bt, h)
            if dc.tree(bt, h).head != h:
                continue
        except ValueError:
            continue
        for q in atoms.variants(bt, h, rng):
            try:
                h0 = support.canonical(bt, q)
                h1 = shifted(bt, h0)
                v0 = trials[bt].head(h0)
                v1 = trials[bt].head(h1)
                assert v1 == shifted(not bt, v0)
                assert trials[not bt].head(v1) == h1
                st["BT" if bt else "Y"] += 1
            except Exception:
                print("FAIL", bt, h, q, flush=True)
                raise
    print(dict(st), flush=True)


if __name__ == "__main__":
    import sys

    audit(*map(int, sys.argv[1:]))
