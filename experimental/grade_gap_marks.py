"""判定哪些相邻次数能在两端同时拉开。只查原 Y 的真记录与原实付来源。"""

from __future__ import annotations

import sys
from collections import Counter
from dataclasses import dataclass

from full import double_code as dc
from full import grade_order_y as ry
from full import grades as gr
from full import template_self as sf
from full import weak_y as w

from . import grade_gap as gap
from . import grade_gap_records as rec
from . import grade_gap_two as two
from . import graded_gate as gate
from . import graded_letters as g
from .graded_support import canonical, doubles
from .high_slice_checks import cases


@dataclass(frozen=True, slots=True)
class Mark:
    column: int
    offset: int
    payer: int
    next_payer: int
    level: int

    @property
    def switch(self):
        return self.payer != self.next_payer


def present(A, p, q, X):
    """从 q 递归检验 p 从前在 X 处是否向右开放。"""
    while q > p:
        q = next((u for u in range(q - 1, p - 1, -1) if A[q][u] > X), -1)
    return q == p


def own_marks(A, z):
    r = A.rr[z]
    slot = 0
    for j, (X, x) in enumerate(r[:-1]):
        t = w.degree(X)
        if (
            t
            and z in A.owner
            and j > A.lowindex[z]
            and (z not in A.plus or t >= A.effective[z])
        ):
            continue
        slot += 1
        if not t:
            continue
        p = w.root(X)
        q = r[j + 1][1]
        if not present(A, p, q, X):
            continue
        assert A.levels[z][slot - 1] == (x, ("high", t))
        yield slot, Mark(z, j, x, q, t + 1)


def exposed(A):
    hidden = set(A.omit)
    for z, m in A.stop.items():
        if m > z + 1:
            hidden.add(z + 1)
        for v, _ in A.raw[z]:
            if v < m:
                hidden.add(v)
    return set(A.levels) - hidden


class Trace:
    """将标记附在原来付了 L_{k−1} 的槽上。slot 为此前已读的原槽数。"""

    def __init__(self, h, st=None):
        audit = gate.Audit(h)
        self.h = h
        self.st = st if st is not None else Counter()
        self.A = A = audit.a
        self.shown = exposed(A)
        self.words = {z: two.raw(audit, z) for z in A.levels}
        self.local = {z: tuple(own_marks(A, z)) for z in A.levels}
        self.tail = {}
        self.all = {}
        for z in reversed(tuple(A.levels)):
            n = len(A.levels[z])
            self.tail[z] = tuple(self.follow(z, len(self.words[z]) - n))
            self.all[z] = self.local[z] + tuple((n + i, e) for i, e in self.tail[z])
        self.survive = {z: tuple(self.survivors(z)) for z in self.shown}

    def follow(self, z, n):
        """对照 amount，追踪实际转交的后缀。"""
        A = self.A
        if not n or z not in A.mark:
            return
        if z in A.transfer:
            v, t = A.transfer[z]
            seq = self.all[v]
            lead = 0
        elif (
            z in A.owner
            and z in A.plus
            and A.effective[z] < A.ownD[z]
            and A.stop[z] == z + 1
        ):
            v = z + 1
            if A.mark.get(v) == A.mark[z] and A.low[v] == A.low[z] and A[v][z] == g.L:
                yield from self.tail[v]
                return
            raise AssertionError(("unexpected effective endpoint", z, self.h))
        elif z in A.link:
            v, full, t, f = A.link[z]
            owns = A.rr[v][t][1] == z
            post = t + 1 < len(A.rr[v])
            if post and owns:
                return
            source = A.cover[z].get(A.low[z])
            lead = int(
                owns
                or (full and f + 1 < t)
                or type(source) is tuple
                or source in A.plus
                or (source is not None and A.ownD[source] > w.degree(A.orig[z]))
            )
            if post:
                seq = self.all[v]
            else:
                t, seq = 0, self.tail[v]
        else:
            return
        for i, m in seq:
            if i > t and i - t + lead <= n:
                yield i - t + lead, m

    def survivors(self, z):
        raw = self.words[z]
        peak = [0] * (len(raw) + 1)
        for i in range(len(raw) - 1, -1, -1):
            p, f = raw[i]
            peak[i] = rec.level(f)
            if i + 1 < len(raw) and raw[i + 1][0] == p:
                peak[i] = max(peak[i], peak[i + 1])
        for i, m in self.all[z]:
            self.st["tested_marks"] += 1
            if m.column != z:
                self.st["passed_on"] += 1
            if m.switch:
                self.st["switch"] += 1
            assert raw[i - 1] == (m.payer, g.up(m.level - 1)), (
                "marker",
                z,
                i,
                m,
                self.h,
            )
            if i < len(raw) and raw[i][0] == m.next_payer and peak[i] >= m.level:
                continue
            self.st["kept"] += 1
            if m.column != z:
                self.st["kept_passed_on"] += 1
            if m.switch:
                self.st["kept_switch"] += 1
            yield m

    def blocked(self):
        return {m.level for x in self.survive.values() for m in x}


def disclosed(f):
    result = set()
    for t in f:
        if t.tip.k % 2:
            r, h = t.tip.core
            for _, v in r:
                result.add(rec.level(v))
                result.update(disclosed(g.split(v)[1].kids))
            result.update(disclosed(h))
        else:
            for a in g.yy.names(t.tip.core):
                result.update(disclosed(a.kids))
        result.update(disclosed(t.low.kids))
    return result


def test_header(h, st, c=1):
    r = rec.letter(h).visible
    t = Trace(h, st)
    K = t.blocked()
    assert K <= r, (h, K, r)
    for k in r:
        move = lambda x, j=k: x + c * (x >= j)
        y = two.letter_move(h, move)
        a = g.yread(y)
        D = disclosed(a)
        assert (k in K) == (k + c - 1 in D), (h, k, t.survive, D, K, y)
        if k not in K:
            assert two.Transfer(move).forest(g.yread(h)) == a, ("silent", h, k, y)
            st["allowed"] += 1
        else:
            st["open_gap"] += 1


def heads(d=10, n=1000, seed=813, c=1):
    st = Counter()
    for h in gate.samples(d, n, seed):
        try:
            test_header(canonical(False, h), st, c)
        except Exception:
            print("bad", h, flush=True)
            raise
        st["heads"] += 1
    return st


class Analyzer:
    """在 Y 一侧遍历真实升层、普通叶和压缩双裸片。"""

    def __init__(self, st=None):
        self.st = st if st is not None else Counter()
        self.seen = set()
        self.where = {}

    def head(self, h):
        if h in self.seen:
            return
        self.seen.add(h)
        for e in sf.leaves(False, h):
            self.epsilon(e)
        h = canonical(False, h)
        if sf.stable(False, h):
            self.st["self"] += 1
            t = Trace(h, self.st)
            for z, markers in t.survive.items():
                for m in markers:
                    self.where.setdefault(m.level, (h, z, m))
            m = len(sf.leaves(False, h))
            for tip in doubles(False, g.yread(h)):
                f, _ = g.old.pack(False, tip, m)
                self.head(f)
            return
        lift = sf.lift(False, h)
        for f in lift.high:
            self.head(f)
        for d in lift.word:
            self.node(dc.tree(False, d))

    def node(self, n):
        self.head(n.head)
        self.cnf(n.exponent)
        for u in n.children:
            self.node(u)

    def epsilon(self, e):
        if (None, e) in self.seen:
            return
        self.seen.add((None, e))
        high = sf.open_crown(e, check=False)
        for d in dc.encode(False, high, check=False):
            self.node(dc.tree(False, d))

    def cnf(self, y):
        for e in set(sf.ep.leaves(sf.ep.cnf(y, "y"))):
            self.epsilon(e)


def blocked(y, st=None):
    y = tuple(y)
    if not w.standard(y):
        raise ValueError("需要原生标准的 Y 词。")
    a = Analyzer(st)
    a.cnf(y)
    return dict(sorted(a.where.items()))


def test(y, st, c=1, sweep=True):
    y = tuple(y)
    b = gr.encode(g.predict(y, check=False), check=False)
    S = set(gap.active(b))
    R = rec.ys(y).visible
    markers = blocked(y, st)
    K = set(markers)
    assert K <= R and {k - 1 for k in K} <= S, (y, K, R, S)
    batches = [{k} for k in R]
    if sweep:
        batches.extend((set(R), R - K))
    for cuts in dict.fromkeys(map(frozenset, batches)):
        if not cuts:
            continue
        f = gap.expand(tuple((k, c) for k in sorted(cuts)))
        Y = ry.rename(y, f)
        B = gr.encode(g.predict(Y, check=False), check=False)
        raw = set(gap.active(B))
        markers1 = raw - {f(x) for x in S}
        assert markers1 == {f(k) - 1 for k in K & cuts}, (
            "marker mismatch",
            y,
            Y,
            S,
            R,
            raw,
            K,
            cuts,
            markers,
        )
        T = gap.move_bt(b, f)
        assert (T == B) == (not K & cuts), (
            "shift failed",
            y,
            Y,
            S,
            R,
            raw,
            K,
            cuts,
            markers,
            gap.format_bt(T),
            gap.format_bt(B),
        )
        if len(cuts) == 1:
            k = next(iter(cuts))
            if k - 1 in S:
                st["internal_blocked" if k in K else "internal_allowed"] += 1
        st["batches"] += 1
        st["multi"] += len(cuts) > 1
    st["words"] += 1


def words(d=6, width=8, n=1000, seed=1817, c=1):
    st = Counter()
    for y in cases(d, width, n, seed, False):
        try:
            test(y, st, c)
        except Exception:
            print("bad", y, flush=True)
            raise
    return st


if __name__ == "__main__":
    mode, *args = sys.argv[1:]
    print({"heads": heads, "words": words}[mode](*map(int, args)))
