"""逐步核对 BT 的级重标，见 graded_stretch.md。"""

from __future__ import annotations

import sys
from collections import Counter
from itertools import pairwise

from full import double_code as dc
from full import grades as gr
from full import template_self as sf
from low.native_bt import _word, show_bt

from . import grade_gap
from . import graded_letters as g
from . import graded_preledger as source
from . import graded_static as ph
from .graded_bell import K
from .graded_support import canonical, doubles


def split_height(h, host):
    d = 0
    while d < len(h) and h[d] == g.bare(host, host):
        d += 1
    return d, h[d:]


def profile(t):
    """所用级、至少含一枚非纯件的级、违反绝对末槽条件 S_k 的级。"""
    levels = {0}
    mixed = set()
    danger = set()

    def rec(t, base):
        for z, c in enumerate(t, base):
            for i, (p, h) in enumerate(c):
                if not h:
                    continue
                d, v = split_height(h, z)
                k = d + bool(v)
                levels.add(k)
                if not v:
                    continue
                mixed.add(k)
                if i + 1 < len(c) and len(v[0]) >= 2 and v[0][1][0] >= p:
                    danger.add(k)
                rec(v, z + d + 1)

    rec(t, 0)
    return levels, mixed, danger


def ordered(D):
    return D.get(0) == 0 and all(D[b] > D[a] for a, b in pairwise(sorted(D)))


def safe(D, danger):
    return ordered(D) and all(
        b not in danger or ((D[b] == D[a] + 1) == (b == a + 1))
        for a, b in pairwise(sorted(D))
    )


def rerank(t, D, weak=None):
    """在原始实列上直接换号。遇到双裸片骨架时，弱位置不占保留号。"""
    if not ordered(D):
        raise ValueError("需要严格保序且保零的重标。")

    def rec(F, z, prior):
        out = []
        mapping = prior[:]
        for c in F:
            if isinstance(c, g.tw.Weak):
                out.append(g.tw.Weak(mapping[c.parent], weak(c.name)))
                continue
            host = len(mapping)
            mapping.append(z)
            row = []
            for p, h in c:
                if not 0 <= p < host or mapping[p] is None:
                    raise ValueError("用了已收起的初始双宿主列。")
                d, v = split_height(h, host)
                nd = D[d + bool(v)] - bool(v)
                H = (g.bare(z, z),) * nd
                if v:
                    H += rec(v, z + nd + 1, mapping + [None] * d)
                row.append((mapping[p], H))
            out.append(tuple(row))
            z += 1
        return tuple(out)

    return rec(t, 0, [])


def rhead(h, D):
    return rerank(((),) + h, D)[1:]


class Middle:
    """仅真槽费用解释开头无限顶，双裸片内的隐式费用则按实际骨架处理。"""

    def __init__(self, D):
        self.D = D

    def fee(self, f):
        d, v = g.split(f)
        return g.up(self.D[d + (v != g.EMPTY)] - (v != g.EMPTY), self.packet(v))

    def packet(self, p):
        return g.Packet(self.forest(p.kids), rerank(p.v, self.D))

    def tip(self, t):
        if t.k % 2:
            r, h = t.core
            core = (tuple((j, self.fee(m)) for j, m in r), self.forest(h))
        else:
            core = rerank(t.core, self.D, self.packet)
        return g.Tip(t.k, core)

    def forest(self, kids):
        return tuple(g.Tree(self.tip(t.tip), self.packet(t.low)) for t in kids)


def witness():
    t = ((), ((0, K(1, 0, 2)), (0, K(1, 1)), (0, ())), g.bare(1, 1))
    D = {0: 0, 1: 1, 2: 3}
    v = rerank(t, D)
    assert g.bt_standard(t) and g.bt_standard(v)
    assert ph.inflate(t) == t and ph.inflate(v) != v
    assert not safe(D, profile(t)[2])
    return show_bt(t), show_bt(v)


class Audit:
    def __init__(self, D, st):
        self.D = D
        self.seen = set()
        self.st = st
        self.read = Middle(D)

    def physical(self, h):
        D = self.D
        T = g._decode(h)
        V = rerank(T, D)
        us = profile(T)[2]
        assert us <= self.original_danger, (
            "子入口额外违反末槽条件",
            us,
            self.original_danger,
            show_bt(T),
        )
        allow = safe(D, us)
        if allow:
            self.st["low_safe"] += 1

        def stage(key, fn):
            nonlocal T, V
            x, y = fn(T), fn(V)
            if x != T:
                self.st[key] += 1
            assert rerank(x, D) == y, (
                key,
                "noncommuting",
                D,
                show_bt(T),
                show_bt(x),
                show_bt(y),
            )
            assert profile(x)[2] <= us, (
                key,
                "new S_k violation",
                D,
                us,
                profile(x),
                show_bt(T),
                show_bt(x),
            )
            T, V = x, y

        stage("top", lambda t: ph.wave(t, None, False))
        stage("post", lambda t: ph.post(t))
        if allow:
            stage("low", lambda t: ((),) + ph.low(t[1:]))
            a, b = g.bread(g._encode(T)), g.bread(g._encode(V))
            assert self.read.forest(a) == b
            assert g._decode(g.bwrite(a)) == T and g._decode(g.bwrite(b)) == V
            m = len(sf.leaves(True, h))
            for t, v in zip(doubles(True, a), doubles(True, b), strict=True):
                f, r = g.old.pack(True, t, m)
                F, R = g.old.pack(True, v, m)
                self.st["packed"] += 1
                if r:
                    self.st["marked"] += 1
                assert rhead(f, D) == F and tuple(map(self.read.tip, r)) == R
                assert g.old.unroll(True, F, v.k, R, m) == v
                self.head(f)
            stage("unlow", lambda t: ((),) + ph.low(t[1:], True))
        stage("unpost", lambda t: ph.post(t, True))
        stage("untop", lambda t: ph.wave(t, None, True))
        assert T == g._decode(h)

    def head(self, h):
        if h in self.seen:
            return
        self.seen.add(h)
        D = self.D
        v = rhead(h, D)
        assert sf.stable(True, h) == sf.stable(True, v)
        original = sf.leaves(True, h)
        assert tuple(rerank(j, D) for j in original) == sf.leaves(True, v)
        for e in original:
            self.epsilon(e)
        self.st["heads"] += 1
        h = canonical(True, h)
        assert rhead(h, D) == canonical(True, v)
        v = rhead(h, D)
        if sf.stable(True, h):
            self.st["self"] += 1
            self.physical(h)
            return
        a, b = sf.lift(True, h), sf.lift(True, v)
        self.st["lift"] += 1
        if a.high:
            self.st["high_names"] += 1
        assert (
            sf.Lift(
                tuple(rhead(j, D) for j in a.word),
                tuple(rerank(j, D) for j in a.old),
                tuple(rhead(j, D) for j in a.high),
            )
            == b
        )
        assert sf.unpack(True, b) == v
        for k in a.high:
            self.head(k)
        for d in a.word:
            self.block(d)

    def block(self, d):
        D = self.D
        u = rhead(d, D)
        self.st["blocks"] += 1
        B = dc.least(True, d)
        if len(B) > 1:
            self.st["supported"] += 1
        assert rerank(B, D) == dc.least(True, u)
        assert tuple(rhead(v, D) for v in dc.support(True, d)) == dc.support(True, u)

        def node(x):
            self.head(x.head)
            self.cnf(x.exponent)
            return dc.Node(
                rhead(x.head, D), tuple(map(node, x.children)), rerank(x.exponent, D)
            )

        assert node(dc.tree(True, d)) == dc.tree(True, u)

    def epsilon(self, t):
        if (None, t) in self.seen:
            return
        self.seen.add((None, t))
        a = dc.encode(True, t)
        b = dc.encode(True, rerank(t, self.D))
        self.st["epsilon"] += 1
        assert tuple(rhead(h, self.D) for h in a) == b
        assert dc.decode(True, b) == rerank(t, self.D)
        for d in a:
            self.block(d)

    def cnf(self, t):
        x = sf.ep.cnf(t, "bt")
        names = set(sf.ep.leaves(x))
        y = sf.ep.cnf(rerank(t, self.D), "bt")
        assert sf.ep.rename_cnf(x, {a: rerank(a, self.D) for a in names}) == y
        for a in names:
            self.epsilon(a)

    def check(self, t):
        D = self.D
        assert g.bt_standard(t)
        self.original_danger = profile(t)[2]
        v = rerank(t, D)
        assert g.bt_standard(v)
        assert g.B_TOP > v
        assert rerank(v, {b: a for a, b in D.items()}) == t
        assert (
            gr.decode(
                grade_gap.move_bt(gr.encode(t, check=False), D.__getitem__), check=False
            )
            == v
        )
        self.cnf(t)
        self.st["tests"] += 1


def probes(t):
    G, mix, danger = profile(t)
    if len(G) <= 1:
        return
    yield "all", {k: 2 * k for k in G}
    if len(mix) < len(G) - 1:
        k = max(G - mix)
        yield "pure", {u: u + int(u >= k) for u in G}
    if mix - danger:
        k = min(mix - danger)
        yield "end", {u: u + int(u >= k) for u in G}
    if max(G) >= len(G):
        yield "tight", {u: i for i, u in enumerate(sorted(G))}


def run(d=4, n=30, seed=211, mode=0, limit=100):
    st = Counter()
    seen = set()
    for t in source.cases(d, n, seed, mode):
        if t in seen or len(tuple(_word(t))) > limit:
            continue
        if not g.bt_standard(t):
            st["outside"] += 1
            continue
        seen.add(t)
        tables = set()
        for tag, D in probes(t):
            key = tuple(sorted(D.items()))
            if key in tables:
                continue
            st[tag] += 1
            tables.add(key)
            try:
                Audit(D, st).check(t)
            except Exception:
                print("BAD", tag, D, show_bt(t), flush=True)
                raise
    st["distinct"] = len(seen)
    return st


if __name__ == "__main__":
    print(*witness())
    print(run(*map(int, sys.argv[1:])))
