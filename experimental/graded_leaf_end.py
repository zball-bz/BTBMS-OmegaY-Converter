"""普通实头上首次 ε 叶的截点和改名判定。"""

from collections import Counter
from full import (
    template_self as ts,
    template_charge as ch,
    template_y_weak_epsilon as ep,
    template_y_weak as yy,
    template_weak as tw,
    double_code as dc,
)
from . import graded_gate as gate, graded_letters as g


def first_cnf(t, x):
    if isinstance(t, ep.Atom):
        return t if t.name == x else None
    for j, s in enumerate(t):
        a = first_cnf(s, x)
        if a is not None:
            return ch.number(t[:j] + (a,))
    return None


def cut(bt, h, x):
    def go(raw):
        for j, c in enumerate(raw):
            if isinstance(c, (tw.Weak, yy.Weak)):
                a = first_cnf(ep.cnf(c.name, ts.side(bt)), x)
                if a is not None:
                    name = ep.restore_cnf(a, ts.side(bt))
                    p = tw.Weak(c.parent, name) if bt else yy.Weak(c.owner, name)
                    return raw[:j] + (p,)
            elif bt:
                for k, (u, t) in enumerate(c):
                    v = go(t)
                    if v is not None:
                        return raw[:j] + (c[:k] + ((u, v),),)
        return None

    v = go(ts.raw(bt, h))
    if v is None:
        return None
    return (tw if bt else yy).build(v)[1 if bt else 2 :]


def renamed(bt, h, i):
    def f(k, n):
        return ts.epsilon(bt, k + int(k >= n))

    ordered = {q: ts.index(bt, q) for q in ts.leaves(bt, h)}
    return tuple(
        ts.rename(bt, h, {q: f(k, n) for q, k in ordered.items()}) for n in (i, i + 1)
    )


def one(bt, h, i):
    x = ts.epsilon(bt, i)
    r = cut(bt, h, x)
    assert r is not None and r <= h
    dc.least(bt, r)
    assert dc.tree(bt, r).head == r
    e, d = renamed(bt, h, i)
    assert d < e
    lower = renamed(bt, r, i)[0]
    assert d < lower
    return h == r


def tests(first=9, n=350, seed=779):
    c = Counter()
    lo, hi = ep.Atom(0), ep.Atom(1)
    for h in gate.samples(first, n, seed):
        if ts.leaves(False, h) or not isinstance(ts.raw(False, h)[-1], int):
            continue
        last = h[-1]
        for v in [lo, (lo, ()), (hi, lo), (hi, lo, lo), ((hi, lo),), ((hi, lo), ())]:
            name = ep.restore_cnf(v, "y", {i: ts.epsilon(False, i) for i in range(2)})
            y = yy.build(ts.raw(False, h) + (yy.Weak(last, name),))[2:]
            if not ts.py.internal((1, 2) + y) or dc.tree(False, y).head != y:
                continue
            b = g.translate(y)
            assert g.translate(b, True) == y
            for i in set(ep.leaves(v)):
                ty = one(False, y, i)
                assert ty == one(True, b, i)
                c["terminal" if ty else "earlier"] += 1
                for v0, w in zip(renamed(False, y, i), renamed(True, b, i)):
                    assert g.translate(v0) == w
                    c["rename"] += 1
            c["heads"] += 1
    return c


if __name__ == "__main__":
    import sys

    print(tests(*map(int, sys.argv[1:])))
