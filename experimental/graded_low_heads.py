"""对被当成 ε 叶表的低片逐项核对。没有给所有末低片强加同一条件。"""

from collections import Counter

from full import template_self as ts
from low.native_bt import _word, show_bt

from . import graded_gate
from . import graded_letters as g
from . import graded_letters_caps as caps
from . import graded_letters_checks as samples
from . import graded_support as support


def inspect(w, bt, st, previous=None):
    last = None
    for t in w.kids:
        if last is not None and g.old.trees(bt, t, last) > 0:
            raise ArithmeticError(("siblings", bt, t, last))
        if previous:
            z = g.old.tips(bt, t.tip, previous)
            st["edges"] += 1
            if z > 0:
                raise ArithmeticError(("raise", bt, t.tip, previous))
            if z == 0:
                st["equal_head"] += 1
        st["trees"] += 1
        inspect(t.low, bt, st, t.tip)
        last = t


def atoms(bt, nodes, st):
    for t in support.doubles(bt, nodes):
        for w in g.old.ops(bt).names(t.core):
            if w.kids:
                inspect(w, bt, st)
                st["zones"] += 1


def paths(d=1, K=3):
    """主动在内层的非公用挂点开公用子树并重复低接。"""
    for k in range(1, d + 1):
        for b in range(4):
            for mark in range(5):
                for n in range(K + 1):
                    for m in (0, 1, 2):
                        for head in (0, 1, 2):
                            f = caps.K(2, 1) + (((3, ()),) * (2 + b),)
                            for i in range(5, 6 + n):
                                p = i - 1
                                h = caps.K(i, i) * (k - 1)
                                if mark == 1:
                                    h += caps.I(i)
                                if mark == 2:
                                    h += caps.K(i, 0)
                                if mark == 3:
                                    h += caps.I(i) * 2
                                if mark == 4:
                                    h += caps.K(i, 0)
                                if not h and not m:
                                    break
                                f += (((p, ()), (0, h)) + ((0, ()),) * m,)
                            else:
                                if head:
                                    f += (((5 + n, ()),) * (1 + head),)
                                t = ((), ((0, caps.K(1, 1) * d),), ((1, f),))
                                if g.bt_standard(t):
                                    yield t


def audit(mode=0, d=1, n=2, seed=100, limit=80, both=0):
    st = Counter()
    if mode == 3:
        for h in graded_gate.samples(d, n, seed):
            atoms(False, g.yread(h), st)
            st["terms"] += 1
        return st
    seq = (
        paths(d, n)
        if mode == 0
        else (support.cases if mode == 1 else samples.corpus)(d, n, seed)
    )
    seen = set()
    for x in seq:
        if x in seen or len(tuple(_word(x))) > limit or not all(x[1:]):
            continue
        seen.add(x)
        if any(c == ((0, ()),) or c == ((0, ()), (0, ())) for c in x):
            continue
        h = support.canonical(True, g._encode(x))
        t = g._decode(h)
        try:

            def check(v):
                atoms(True, g.bread(g._encode(v)), st)
                st["phases"] += 1

            check(t)
            t = caps.outer(t, False)
            check(t)
            t = ((),) + caps.top(t[1:], (caps.ROOT,), False)
            check(t)
            t = caps.orders(t, False, branches=True, trace=lambda a, H, v: check(v))
            t = ((),) + caps.low(t[1:], (caps.ROOT,), False)
            check(t)
            if both and ts.stable(True, h):
                u = g.get(True).head(h)
                atoms(False, g.yread(u), st)
                assert g.get(False).head(u) == h
                st["both"] += 1
            st["terms"] += 1
        except Exception:
            print("FAIL", show_bt(x), flush=True)
            raise
    return st


if __name__ == "__main__":
    import sys

    print(audit(*map(int, sys.argv[1:])))
