"""只在上端作最短周期检查。归纳仍需源侧的回填公式和较小项的严格单调性。"""

from __future__ import annotations

from dataclasses import dataclass

from low.native_bt import _word, parse_bt, show_bt

from . import dynamic_norm as d
from . import query_price as qp
from .affine_caps import infinite_word, legal
from .alias_check import bottom, ensure, fields, native, rows, view


@dataclass(frozen=True)
class Sweep:
    upper: tuple
    rewrites: int
    junctions: int


def less_than_limit(G, S):
    """比较有限词 G 和整个 S 的展开极限；真前缀一律为小。"""
    w = infinite_word(S, check=False)
    for k, v in enumerate(_word(G)):
        if v != w.at(k):
            return v < w.at(k)
    return True


def initial(S):
    x, _t, r, Q, W, _B = view(S)
    A = rows(S)
    ensure(all(q < r or q >= x + 1 for _p, H in Q for q in fields(H)), "query name")
    ensure(all(A[b][r] for b in range(r + 1, x + 1)), "not rooted")
    ensure(
        all(qp.raw(A[b][r]) > W for b in range(r + 1, x + 1) if not any(A[b][r + 1 :])),
        "weak direct child",
    )
    p = S[-1][0][0]
    lo = rows(bottom(S))[-1][p]
    hi = A[-1][p]
    ensure(all(not (lo <= A[i][p] < hi) for i in range(p + 1, x) if A[i + 1][i]), "R1")
    return A


def check(S):
    """S 是最外层尚未水平处理的一列末别名，原生父号从零计。"""
    A = initial(S)
    steps = 0
    hits = 0
    while True:
        S = native(A)
        ensure(legal(S), "illegal upper")
        g = d.shortest(A)
        if g is None:
            return Sweep(S, steps, hits)
        a, _w, _h, z, v, f = g
        if z + 1 == len(A):
            G = native(A[:-1] + (d.copy(A, a, v, A[f]),))
            ensure(less_than_limit(G, S), "R2")
            hits += 1
        A = d.change(A, g, None, qp.allow_gap)
        steps += 1


if __name__ == "__main__":
    import sys

    for token in sys.argv[1:]:
        try:
            witness = check(parse_bt(token))
        except ValueError as err:
            print("未通过", err)
        else:
            print(
                show_bt(witness.upper),
                "水平步数",
                witness.rewrites,
                "末列触发",
                witness.junctions,
            )
