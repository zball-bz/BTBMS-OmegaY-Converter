"""用连续编号读取所有不能同时升档的位置，并为固定记录形求最少的共同代表。"""

from __future__ import annotations

import sys
from collections import Counter
from dataclasses import dataclass
from itertools import chain, combinations, pairwise

from full import grade_order_y as ry
from full import grades as gr

from . import grade_gap as gap
from . import grade_gap_marks as marks
from . import grade_pair
from . import graded_letters as g
from .high_slice_checks import cases


@dataclass(frozen=True, slots=True)
class Representative:
    y: tuple
    b: tuple
    active: tuple
    increments: tuple

    def recover(self):
        """从共同代表同时读回原词和紧凑 BT。"""
        f = gap.expand(self.increments)
        y = grade_pair.fill(ry.move(ry.encode(self.y), f))
        return y, gap.move_bt(self.b, f)


@dataclass(frozen=True, slots=True)
class Pattern:
    dense: tuple
    levels: tuple
    closed: tuple

    def blocked(self):
        """原次数坐标下的全部禁止分界。"""
        return tuple(self.levels[k] for k in self.closed)

    def subsets(self):
        return chain.from_iterable(
            combinations(self.closed, j) for j in range(len(self.closed) + 1)
        )

    def member(self, selected):
        """给指定的一组拉开位置，每处先插一格。"""
        selected = tuple(sorted(set(selected)))
        if not set(selected) <= set(self.closed):
            raise ValueError("超出允许选择的下标")
        f = gap.expand(tuple((k, 1) for k in selected))
        y = grade_pair.fill(ry.move(self.dense, f))
        return y, gr.encode(g.predict(y), check=False)

    def representative(self):
        chosen = []
        extra = []
        for i, (x, z) in enumerate(pairwise(self.levels), 1):
            d = z - x - 1
            if not d:
                continue
            at = i + len(chosen)
            if i in self.closed:
                chosen.append(i)
                d -= 1
            if d:
                extra.append((at, d))
        y, b = self.member(chosen)
        return Representative(y, b, tuple(chosen), tuple(extra))


def pattern(y):
    r = ry.encode(tuple(y))
    levels = tuple(sorted(grade_pair.levels(r)))
    rank = {k: i for i, k in enumerate(levels)}
    dense = ry.move(r, rank)
    u = grade_pair.fill(dense)
    return Pattern(dense, levels, tuple(marks.blocked(u)))


def from_bt(b):
    """BT 原生表先收起双宿主。每个真正级作一次独立插档，在原像看该级后面的记录。"""
    code = gr.encode(b)
    return blocked_bt(code)


def blocked_bt(code):
    out = []
    for j in sorted(set(gap.active(code)) - {0}):
        f = gap.expand(((j + 1, 1),))
        nxt = grade_pair.invert(gap.move_bt(code, f), check=False)
        if j + 1 in ry.slots(ry.encode(nxt)):
            out.append(j + 1)
    return tuple(out)


def test(y, st, all_cases=False):
    a = pattern(y)
    raw = g.predict(y, check=False)
    original = gr.encode(raw, check=False)
    R = a.representative()
    assert R.recover() == (y, original)
    m = a.blocked()
    assert m == tuple(marks.blocked(y))
    if all_cases:
        assert m == blocked_bt(original)
        for J in a.subsets():
            u, b = a.member(J)
            R = sorted(grade_pair.levels(ry.encode(u)))
            G = gap.b_levels(b)
            K = tuple(
                i for i in range(2, len(R)) if any(R[i - 1] < x < R[i] for x in G)
            )
            assert K == J
            assert pattern(u).closed == a.closed
            st["members"] += 1
    st["input"] += 1
    st["blocked"] += len(m)
    st["fewer"] += int(len(a.closed) < len(a.levels) - 2)
    st["max_markers"] = max(st["max_markers"], len(m))


def run(d=7, width=7, n=100, seed=911, all_cases=1):
    st = Counter()
    for y in cases(d, width, n, seed, False):
        try:
            test(y, st, all_cases)
        except Exception:
            print("BAD", y, flush=True)
            raise
    return st


if __name__ == "__main__":
    print(run(*map(int, sys.argv[1:])))
