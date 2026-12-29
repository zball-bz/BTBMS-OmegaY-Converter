"""固定 BT 连续级形状所需的最少共同代表。"""

from __future__ import annotations

import sys
from collections import Counter
from dataclasses import dataclass
from itertools import chain, combinations, pairwise

from full import grade_order_y as ry
from full import grades as gr

from . import grade_gap as gap
from . import grade_gap_paths as paths
from . import grade_gap_patterns as ypatterns
from . import graded_letters as g


@dataclass(frozen=True, slots=True)
class Shape:
    dense: tuple
    levels: tuple
    N: tuple

    def blocked(self):
        return tuple(self.levels[d] + 1 for d in self.N)

    def subsets(self):
        return chain.from_iterable(
            combinations(self.N, j) for j in range(len(self.N) + 1)
        )

    def member(self, chosen):
        chosen = tuple(sorted(set(chosen)))
        if not set(chosen) <= set(self.N):
            raise ValueError("所选位置超出 N")
        f = gap.expand(tuple((d + 1, 1) for d in chosen))
        rep = gap.move_bt(self.dense, f)
        return g.invert(gr.decode(rep)), rep

    def representative(self):
        active = []
        rest = []
        for d, (a, b) in enumerate(pairwise(self.levels)):
            v = b - a - 1
            if not v:
                continue
            if d in self.N:
                active.append(d)
                v -= 1
            if v:
                rest.append((d + 1 + len(active), v))
        y, b = self.member(active)
        return ypatterns.Representative(y, b, tuple(active), tuple(rest))


def shape(code):
    levels = tuple(sorted(gap.b_levels(code)))
    label = {p: j for j, p in enumerate(levels)}
    dense = gap.move_bt(code, label.__getitem__)
    b = gr.decode(dense, check=True)
    return Shape(dense, levels, tuple(k - 1 for k in paths.blocked(b, check=False)))


def run(d=6, n=100, width=7, seed=557, all_members=True):
    from .high_slice_checks import cases

    st = Counter()
    for y in cases(d, width, n, seed, False):
        b = g.predict(y, check=False)
        code = gr.encode(b, check=False)
        a = shape(code)
        assert a.blocked() == ypatterns.pattern(y).blocked()
        assert a.representative().recover() == (y, code)
        st["inputs"] += 1
        if not all_members:
            continue
        for J in a.subsets():
            u, v = a.member(J)
            R = set(ry.slots(ry.encode(u)))
            S = sorted(gap.b_levels(v))
            assert shape(v).N == a.N
            assert (
                tuple(
                    i
                    for i, (p, q) in enumerate(pairwise(S))
                    if any(p < x < q for x in R)
                )
                == J
            )
            assert ypatterns.pattern(u).blocked() == shape(v).blocked()
            st["representatives"] += 1
    return st


if __name__ == "__main__":
    print(run(*map(int, sys.argv[1:])))
