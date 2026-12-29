"""插档时低片高叶的顺序、压名和实际级别。"""

from __future__ import annotations

import sys
from collections import Counter

from full import template_self as s
from low.native_bt import _word, show_bt

from . import grade_gap as gap
from . import grade_gap_marks as m
from . import grade_gap_two as two
from . import graded_letters as g
from . import graded_static as ph
from . import graded_stretch as bt
from . import graded_support as su


def all_nodes(nodes, roots=None):
    for t in nodes:
        if t.tip.k % 2:
            r, _ = t.tip.core
            for _, v in r:
                yield from all_nodes(g.split(v)[1].kids, roots)
            yield from all_nodes(t.tip.core[1], roots)
        else:
            if len(t.tip.core) > 3:
                yield t.tip
            for w in g.yy.names(t.tip.core):
                yield from all_nodes(w.kids, roots)
        yield from all_nodes(t.low.kids, roots)


def names(h):
    n = len(s.leaves(False, h))
    out = []
    for d in all_nodes(g.yread(h)):
        f, labels = g.old.pack(False, d, n)
        lookup = {x: j for j, x in enumerate(labels)}
        signature = tuple(
            tuple(lookup[x] for x in g.old.heads(w)) for w in g.yy.names(d.core)
        )
        out.append((d.k, f, signature))
    return out


def check(h, level, st, full=False):
    T = g.translate(h, False, check=False)
    G = bt.profile(((),) + T)[0]
    A = m.Analyzer(st)
    A.head(h)
    M = set(A.where)
    R = m.rec.letter(h).visible
    st["heads"] += 1
    if not R:
        return
    originals = names(h)
    batches = [frozenset({k}) for k in R]
    batches.append(frozenset(R))
    batches.append(frozenset(R - M))
    for cuts in dict.fromkeys(batches):
        if not cuts:
            continue
        fn = gap.expand(tuple((k, level) for k in sorted(cuts)))
        H = two.letter_move(h, fn)
        p = names(H)
        q = [(j, two.letter_move(f, fn), sig) for j, f, sig in originals]
        assert p == q, ("packed", cuts, p, q)
        if full:
            B = g.translate(H, False, check=False)
            G1 = bt.profile(((),) + B)[0]
            assert (G1 - {fn(k) for k in G}) == {fn(k) - 1 for k in cuts & M}, (
                "support",
                G,
                G1,
                M,
                cuts,
            )
            assert (bt.rhead(T, {k: fn(k) for k in G}) == B) == (not cuts & M), (
                "pair",
                T,
                B,
                M,
                cuts,
            )
        A2 = m.Analyzer()
        A2.head(H)
        assert set(A2.where) == {fn(k) for k in M}, ("recurrence", h, H, M, A2.where)
        st["batches"] += 1
        for j, f, sig in p:
            st["tested"] += 1
            st["tagged"] += bool(any(sig))
            st["multiple"] += len({z for r in sig for z in r}) > 1
            st["marks_present"] += bool(cuts & M)


def suite(d=3, n=30, seed=720, mode=0, power=1, full=1, atoms=90, expanded=190):
    st = Counter()
    if mode == 0:
        stream = su.cases(d, n, seed)
    else:
        from .physical_dense import inputs

        stream = (t for _, __, t in inputs(n, d, seed, 2, mode - 1))
    for t in stream:
        if len(tuple(_word(t))) > atoms:
            continue
        h = su.canonical(True, g._encode(t))
        if not s.stable(True, h):
            continue
        if len(tuple(_word(ph.inflate(g._decode(h))))) > expanded:
            continue
        k = g.translate(h, True, check=False)
        try:
            check(k, power, st, full)
        except Exception:
            print("bad", show_bt(t), k, flush=True)
            raise
    return st


if __name__ == "__main__":
    print(suite(*map(int, sys.argv[1:])))
