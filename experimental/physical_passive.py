"""在实际先序、后序和低接的每个完成点检查保留区、压名、出口和低孩子。"""

from collections import Counter

from full import template_self as s
from full import template_weak as tw
from low.native_bt import _word, show_bt

from . import graded_gate
from . import graded_letters as g
from . import graded_preledger as pl
from . import graded_static as ph
from . import graded_support as sup


def scan(bt, trees, st, m, h, *, bound=None, paid=False):
    last = None
    for v in trees:
        tip = v.tip
        if last is not None:
            assert g.old.trees(bt, last, v) >= 0, ("order", bt, last, v)
        last = v
        if tip == g.DELTA.kids[0].tip:
            continue
        if bound:
            assert tip.k <= bound.k, ("class", bt, tip, bound)
            k = g.old.tips(bt, tip, bound)
            if paid or bound.k % 2 == 0:
                assert k <= 0, ("low", bt, tip, bound)
                if tip.k == bound.k:
                    st["same D" if bound.k % 2 == 0 else "same S inside"] += 1
                    if k == 0:
                        st["equal"] += 1
            elif k > 0:
                st["larger S outside"] += 1
        if tip.k % 2:
            raw, high = tip.core
            for _, a in raw:
                scan(bt, a.kids, st, m, h)
            scan(bt, high, st, m, h)
        else:
            st["D"] += 1
            if not bound and v.low.kids:
                st["D outside with low"] += 1
            if tip.k:
                st["D later"] += 1
            for name in g.old.ops(bt).names(tip.core):
                if name.kids:
                    st["named"] += 1
                scan(bt, name.kids, st, m, h, paid=True)
            f, calls = sup.check_tip(bt, tip, m)
            assert f < h, ("against head", bt, f, h)
            for u in calls:
                assert sup.canonical(bt, u) <= u < h
                st["calls"] += 1
        scan(bt, v.low.kids, st, m, h, bound=tip, paid=paid)


def visit(t, h, st):
    m = len(s.leaves(True, h))
    old = sup.collect(t)
    names = set(tw.names(s.raw(True, h)))
    A = ph.wave(t, None, False)
    U = ph.post(A)
    W = ((),) + ph.low(U[1:])
    assert (
        ((),) + ph.low(W[1:], True) == U
        and ph.post(U, True) == A
        and ph.wave(A, None, True) == t
    )
    for stage, f in zip(("native", "top", "prelow", "low"), (t, A, U, W)):
        newer = sup.collect(f)
        sup.cover(old, newer, st)
        assert names == set(tw.names(s.raw(True, g._encode(f))))
        nodes = g.bread(g._encode(f))
        scan(True, nodes, st, m, h)
        st[stage] += 1
    st["terms"] += 1


def bt_cases(d, n, seed, mode, lim):
    st = Counter()
    if mode == 7:
        from .graded_low_heads import paths

        seq = paths(d, n)
    else:
        seq = pl.cases(d, n, seed, mode)
    for t in seq:
        if (
            not all(t[1:])
            or any(c in (g.bare(0), g.bare(0, 0)) for c in t[1:])
            or len(tuple(_word(t))) > lim
        ):
            continue
        try:
            h = sup.canonical(True, g._encode(t))
            if not s.stable(True, h):
                continue
            visit(g._decode(h), h, st)
        except Exception:
            print("failed", show_bt(t), flush=True)
            raise
    return st


def y_cases(d, n, seed):
    st = Counter()
    for item in graded_gate.samples(d, n, seed):
        try:
            h = sup.canonical(False, item)
            nodes = g.yread(h)
            m = len(s.leaves(False, h))
            scan(False, nodes, st, m, h)
            a = tuple(g.get(False).tree(v, m) for v in nodes)
            w = g._decode(g.bwrite(a))
            t = ph.deflate(w)
            assert ph.inflate(t) == w
            visit(t, g._encode(t), st)
        except Exception:
            print("failed", item, flush=True)
            raise
    return st


if __name__ == "__main__":
    import sys

    fn = y_cases if sys.argv[1] == "y" else bt_cases
    print(fn(*map(int, sys.argv[2:])))
