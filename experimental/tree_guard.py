"""检验原工作层和各个中间表的整棵底树。见 tree_guard.md。"""

from __future__ import annotations

from collections import Counter

from . import deep_alias as da
from . import dynamic_norm as d
from . import query_price as qp
from .alias_check import ensure
from .arm_guard import _local
from .ladder import Projection
from .whole_guard import positions, private


def tree_tests(visible, path, G):
    s = len(visible)
    for mark, D in positions(visible, path, G):
        t = mark[2]
        k = t - s
        end = k + 1
        while end < len(G) and G[end] and G[end][0][0] >= t:
            end += 1
        tree = G[k:end]
        rhs = D[k:]
        yield mark, tree, rhs, end < len(G)


def check(y, *, steps=True, strict=False, verify_input=True):
    P = Projection(tuple(y), check=verify_input)
    U = P.raw()
    c = Counter()
    for visible, path, G, K in private(P, U, da.positions(P, 0, P.N)):
        s = len(visible)
        c["frames"] += 1
        while True:
            for mark, tree, rhs, outside in tree_tests(visible, path, G):
                _, _b, t, _ = mark
                R = _local(tree, t)
                V = _local(rhs, t)
                if outside:
                    c["outside"] += 1
                if R == V:
                    c["equal"] += 1
                    if outside:
                        c["equal_outside"] += 1
                if R > rhs:
                    c["needed_normalization"] += 1
                c["comparisons"] += 1
                ensure(R <= V, f"底树超过局部上界 {mark}")
                if strict and outside:
                    ensure(R < V, f"整树以外有后文而取等 {mark}")
            if G == K:
                break
            if not steps:
                G = K
                continue
            A = da.synthetic(G, s)
            g = d.shortest(A)
            ensure(g, "尚有差异但没有水平回投")
            G = da.native(d.change(A, g, allow_gap=qp.allow_gap), s)
            c["edits"] += 1
    return c


if __name__ == "__main__":
    import sys

    from low import parse_y

    for text in sys.argv[1:]:
        print(text, dict(check(parse_y(text))))
