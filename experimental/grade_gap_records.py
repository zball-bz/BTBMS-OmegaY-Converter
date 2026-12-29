"""用真地址、同父实串和两份独立的支撑检查四格界。"""

from __future__ import annotations

import sys
from collections import Counter
from dataclasses import dataclass
from functools import lru_cache

from full import double_code as dc
from full import strong
from full import template_self as sf
from full import weak_y as w

from . import graded_gate as gate
from . import graded_letters as g
from . import graded_stretch as bt
from . import high_slice_checks as source
from .graded_support import canonical, doubles


def records(col):
    last = ()
    for i in range(len(col) - 1, -1, -1):
        if col[i] > last:
            last = col[i]
            yield i, last


@dataclass(frozen=True)
class Support:
    all: frozenset = frozenset()
    visible: frozenset = frozenset()

    def __or__(self, other):
        return Support(self.all | other.all, self.visible | other.visible)


def total(xs):
    out = Support()
    for x in xs:
        out |= x
    return out


def levels(row):
    return frozenset(k for h in row for _, _, k in h if k >= 2)


def support(A):
    whole = levels(h for c in A for h in c)
    rec = tuple(h for c in A for _, h in records(c))
    visible = levels(rec)
    prefix = levels(h[:-2] for h in rec)
    assert whole <= visible | {d - 1 for d in prefix}, (A, whole, visible, prefix)
    return Support(whole, visible)


@lru_cache(maxsize=4096)
def ys(y):
    return support(w.encode(y, check=False))


def letter(h):
    return ys((1, 2) + h)


def level(f):
    d, v = g.split(f)
    return d + (v != g.EMPTY)


def first(A, st):
    seen = set()
    for z, c in enumerate(A):
        for i, H in enumerate(c):
            for j, (_, p, t) in enumerate(H):
                if t < 2 or t in seen:
                    continue
                X = H[: j + 1] + (w.END,)
                prev = H[:j] + ((0, p, t - 1), w.END)
                top = (
                    H[:j] + (w.END,)
                    if j and H[j - 1][2] == t + 1
                    else H[:j] + ((0, p, t + 1), w.END)
                )
                assert prev < H <= X < top and w.degree(top) == t + 1
                G = max(c[i:])
                assert G < top and (H == X or G < X), (z, i, H, X, G, top)
                if G > X:
                    assert G[: len(top) - 1] == top[:-1]
                    st["first_shadow"] += 1
                elif G > H:
                    st["first_repeat"] += 1
        seen.update(levels(c))


def actual(h, st):
    a = gate.Audit(h)
    first(a.a, st)
    for z, c in enumerate(a.a):
        if not a.public(z):
            continue
        fees = a.actual(z)
        E = {level(f) for _, f in fees}
        rows = dict(a.R[z])
        for i, H in records(c):
            assert rows[H] == i
            for j, (_, p, t) in enumerate(H):
                if t < 2:
                    continue
                X = H[: j + 1] + (w.END,)
                prev = H[:j] + ((0, p, t - 1), w.END)
                q = rows[prev]
                assert q >= i and prev <= c[q] <= H <= X
                assert {t, t - 1} & E, (h, z, i, H, t, E, fees)
                st["rows"] += 1
                if q > i:
                    st["later_payer"] += 1
                if X > H:
                    st["prefix"] += 1
                if t not in E:
                    st["previous"] += 1
                if z in a.a.omit:
                    st["omitted"] += 1


def tree_support(nodes, st):
    S = {0, 1}
    for t in nodes:
        q = t.tip
        if q.k % 2:
            r, high = q.core
            for _, f in r:
                S.add(level(f))
                S.update(tree_support(g.split(f)[1].kids, st))
            S.update(tree_support(high, st))
        else:
            for y in g.yy.names(q.core):
                S.update(tree_support(y.kids, st))
        S.update(tree_support(t.low.kids, st))
    return S


class Audit:
    def __init__(self, st):
        self.st = st
        self.seen = set()

    def letter(self, h):
        if ("head", h) in self.seen:
            return letter(h)
        self.seen.add(("head", h))
        leaves = sf.leaves(False, h)
        he = canonical(False, h)
        used = total(map(ys, leaves))
        assert letter(h) == letter(he) | used, ("leaf", h, he, leaves)
        for e in leaves:
            self.epsilon(e)
        self.head(he)
        return letter(h)

    def head(self, h):
        if ("head0", h) in self.seen:
            return
        self.seen.add(("head0", h))
        if sf.stable(False, h):
            self.st["stable"] += 1
            actual(h, self.st)
            nodes = g.yread(h)
            F = tree_support(nodes, self.st)
            m = len(sf.leaves(False, h))
            extra = set()
            for tip in doubles(False, nodes):
                f, names = g.old.pack(False, tip, m)
                self.st["pack"] += 1
                if names:
                    self.st["marked"] += 1
                extra.update(self.letter(f).visible)
            R = letter(h).visible
            assert R <= F | {d + 1 for d in F} | extra, ("surface", h, R, F, extra)
        else:
            a = sf.lift(False, h)
            self.st["lift"] += 1
            if a.high:
                self.st["high"] += 1
            assert letter(h) == total(map(letter, a.word + a.high)) | total(
                map(ys, a.old)
            ), ("lift", h, a)
            for k in a.high:
                self.letter(k)
            for d in a.word:
                self.block(d)

    def node(self, k):
        return (
            self.letter(k.head)
            | total(map(self.node, k.children))
            | self.cnf(k.exponent)
        )

    def block(self, d):
        if ("block", d) in self.seen:
            return letter(d)
        self.seen.add(("block", d))
        L = letter(d)
        assert L == self.node(dc.tree(False, d)), ("block", d)
        t = strong._demand(*w.packed((1, 2) + d, False), 2)
        assert letter(t) | L == L, ("demand", d, t)
        self.st["demand"] += 1
        least = dc.least(False, d)
        assert ys(least) | L == L, ("least", d, least)
        return L

    def epsilon(self, e):
        if ("eps", e) in self.seen:
            return ys(e)
        self.seen.add(("eps", e))
        t = sf.open_crown(e, check=False)
        d = dc.encode(False, t, check=False)
        u = total(map(self.block, d))
        assert ys(e) == ys(t) == u, ("crown", e, t, u, d)
        self.st["crown"] += 1
        return u

    def cnf(self, y):
        n = sf.ep.cnf(y, "y")
        s = total(map(self.epsilon, set(sf.ep.leaves(n))))
        assert s == ys(y), ("cnf", y, n, s, ys(y))
        return s

    def test(self, y, check):
        first(w.encode(y), self.st)
        a = self.cnf(y)
        if check:
            b = g.predict(y, check=False)
            G = bt.profile(b)[0] | {1}
            assert a.visible <= G | {i + 1 for i in G}, ("record", y, a, G)
            assert a.all <= G | {i + 1 for i in G} | {i - 1 for i in G}, (
                "all",
                y,
                a,
                G,
            )
            self.st["record_extra"] += len(a.visible - G)
            self.st["hidden"] += len(a.all - a.visible)


def run(mode=0, d=7, n=100, seed=782, width=7):
    st = Counter()
    cases = (
        gate.samples(d, n, seed)
        if mode == 2
        else source.cases(d, width, n, seed, False)
    )
    for y in cases:
        a = Audit(st)
        try:
            if mode == 2:
                a.letter(y)
            else:
                a.test(y, mode == 1)
        except Exception:
            print("bad", y, flush=True)
            raise
        st["tested"] += 1
    return st


if __name__ == "__main__":
    print(run(*map(int, sys.argv[1:])))
