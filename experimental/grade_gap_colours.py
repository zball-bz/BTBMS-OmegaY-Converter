"""直接从 BT 读严格记录次数。A 记同级，N 记下一次。"""

from __future__ import annotations

import sys
from collections import Counter
from dataclasses import dataclass

from full import grade_order_y as ry
from full import grades as gr
from full import template_self as sf
from low.native_bt import _word

from . import grade_gap as gap
from . import grade_gap_paths as path
from . import graded_letters as g
from . import graded_preledger as src
from . import graded_static as ph
from .high_slice_checks import cases


@dataclass(frozen=True, slots=True)
class Colours:
    A: frozenset
    N: frozenset

    @property
    def marks(self):
        return {x + 1 for x in self.N}

    @property
    def bt(self):
        return self.A | self.N

    @property
    def records(self):
        return self.A | self.marks | {0, 1}

    def by_bt(self, r):
        return Colours(frozenset(map(r, self.A)), frozenset(map(r, self.N)))

    def by_y(self, r):
        return Colours(
            frozenset(map(r, self.A)), frozenset(r(x + 1) - 1 for x in self.N)
        )

    def regrade(self, r):
        """两端可用不同的严增换名时，给 BT 的最小正级表。"""
        if any(r(d + 1) != r(d) + 1 for d in self.A & self.N):
            return None
        t = {d: r(d) for d in self.A}
        t.update({d: r(d + 1) - 1 for d in self.N})
        t[0] = 0
        return t


def surface(t):
    marked = {(v.column, v.slot): v.path[0] for v in path.events(t)}
    A = set()
    N = set()

    def visit(t, active, here):
        for i, c in enumerate(t):
            z = len(active)
            ok = z == 0 or path.pc.active(c, active)
            active += (True if ok else None,)
            for j, (p, h) in enumerate(c):
                if not h:
                    continue
                if ok:
                    d, v = path.cap.split(path.pc.price(h, z))
                    q = marked.get((here + (i,), j))
                    if q is not None:
                        N.add(d)
                    if p != q:
                        A.add(d + bool(v))
                visit(h, active, here + (i, j))

    visit(t, (), ())
    return Colours(frozenset(A), frozenset(N))


class Reader(path.Analyzer):
    def __init__(self, verify=False):
        super().__init__(verify)
        self.A = set()
        self.N = set()

    def head(self, h):
        if h in self.seen:
            return
        super().head(h)
        if sf.stable(True, h):
            u = ph.upper(g._decode(h))
            a = surface(u)
            if self.verify:
                assert a == surface(((),) + ph.low(u[1:]))
            self.A.update(a.A)
            self.N.update(a.N)

    def read(self):
        return Colours(frozenset(self.A), frozenset(self.N))


def colours(b, *, check=True, verify=False):
    if check and (b >= g.B_TOP or not g.bt_standard(b)):
        raise ValueError("需要界内原生标准项。")
    a = Reader(verify)
    a.cnf(b)
    return a.read()


def compressed(code):
    levels = sorted(gap.b_levels(code))
    rank = dict(zip(levels, range(len(levels))))
    b = gr.decode(gap.move_bt(code, rank.__getitem__))
    return colours(b, check=False).by_bt(levels.__getitem__)


def check(y, b, v, st, moves):
    R = set(ry.slots(ry.encode(y))) | {0, 1}
    S = set(gap.active(b)) - {0}
    assert v.records == R and v.bt == S, ("identity", v, R, S, y)
    st["same_or_both"] += len(v.A)
    st["open"] += len(v.N)
    st["overlap_B"] += len(v.A & v.N)
    st["overlap_Y"] += len(v.A & v.marks)
    st["actual"] += 1
    if not moves:
        return
    for seq in moves:
        gaps = tuple(sorted(set(seq)))
        if not gaps:
            continue
        r = gap.expand(tuple((k, 1) for k in gaps))
        raised = ry.rename(y, r)
        B = gr.encode(g.predict(raised, check=False), check=False)
        V = compressed(B)
        assert V == v.by_y(r), ("moved", y, raised, v, V, gaps)
        d = v.regrade(r)
        if d is not None:
            assert gap.move_bt(b, d.__getitem__) == B, (
                "skew",
                y,
                raised,
                v,
                V,
                gaps,
                gap.format_bt(b),
                gap.format_bt(B),
            )
            st["skew"] += int(any(d[x] != r(x) for x in d))
            st["free"] += 1
        else:
            assert len(V.bt) > len(v.bt)
            st["split"] += 1


def words(d=5, n=150, width=7, seed=489, strict=1):
    st = Counter()
    for y in cases(d, width, n, seed, False):
        t = g.predict(y, check=False)
        b = gr.encode(t, check=False)
        v = colours(t, check=False, verify=True)
        assert compressed(b) == v
        moves = list(
            dict.fromkeys(
                [(k,) for k in sorted(v.marks)] + [tuple(sorted(v.records - {0, 1}))]
            )
        )
        check(y, b, v, st, moves if strict else [])
    return st


def headers(d=3, n=30, seed=227, mode=0, limit=72, after=155):
    st = Counter()
    for t in src.cases(d, n, seed, mode):
        if len(tuple(_word(t))) > limit or not g.bt_standard(t):
            continue
        if any(c in [g.bare(0), g.bare(0, 0), ()] for c in t[1:]):
            continue
        if len(tuple(_word(ph.upper(t)))) > after:
            continue
        v = colours(t, check=False, verify=True)
        y = g.invert(t, check=False)
        check(y, gr.encode(t, check=False), v, st, [])
    return st


if __name__ == "__main__":
    mode, *args = sys.argv[1:]
    print({"words": words, "headers": headers}[mode](*map(int, args)))
