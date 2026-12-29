"""用严格记录把代表的级别差压至正向 2、逆向 3，见同名证明。"""

from __future__ import annotations

import sys
from collections import Counter

from full import grades as gr
from full import weak_y as w

from . import grade_gap as gap
from . import grade_gap_records as rec
from . import graded_letters as g
from .high_slice_checks import cases


def record_levels(a):
    return rec.support(a).visible | {0, 1}


def to_code(y):
    a = w.encode(y)
    R = record_levels(a)
    m, cuts = gap.pack(R, lambda _: 2)
    if cuts:
        for k in gap.y_levels(a) - R:
            m[k] = m[k + 1] - 1
        y = gap._decode(gap.move_y(a, m.__getitem__))
    b = gr.encode(g.predict(y), check=False)
    return (
        gap.move_bt(b, gap.expand(tuple((c.after - 1, c.size) for c in cuts)))
        if cuts
        else b
    )


def to_y(code):
    d, cuts = gap.pack(gap.b_levels(code), lambda _: 3)
    b = gr.decode(gap.move_bt(code, d.__getitem__), check=True)
    y = g.invert(b)
    if not cuts:
        return y
    a = w.encode(y)
    R = record_levels(a)
    extras = tuple((c.after - 1, c.size) for c in cuts)
    assert all(k not in R for k, n in extras)
    return gap._decode(gap.shift_table(a, extras))


def check(y, st, expand=1):
    b = gr.encode(g.predict(y, check=False), check=False)
    assert to_y(b) == y
    assert to_code(y) == b
    a = w.encode(y)
    D, R, S = gap.y_levels(a), record_levels(a), gap.b_levels(b)
    assert S <= R | {j - 1 for j in R} and R <= S | {j + 1 for j in S}
    st["cases"] += 1
    if not expand:
        return
    for k in D - R:
        r = lambda j, gate=k: j + expand * (j >= gate)
        Y = gap._decode(gap.move_y(a, r))
        T = gap.move_bt(b, r)
        assert gr.encode(g.predict(Y), check=False) == T
        assert to_y(T) == Y and to_code(Y) == T
        st["hidden"] += 1


def run(d=7, width=7, n=50, seed=184, expand=1):
    st = Counter()
    check((1, 7, 8, 2, 9, 13, 8, 59, 104, 111), st, expand)
    for y in cases(d, width, n, seed, False):
        try:
            check(y, st, expand)
        except Exception:
            print("bad", y, flush=True)
            raise
    return st


if __name__ == "__main__":
    print(run(*map(int, sys.argv[1:])))
