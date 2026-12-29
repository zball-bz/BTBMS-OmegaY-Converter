"""在首支保留外号时，用一个不带旧末外号的辅助下支夹住全部后续。"""

from __future__ import annotations

from dataclasses import dataclass

from full import embedding as emb
from full import weak_y as wy
from low.native_bt import bt_step, show_bt

from . import query_price as qp
from .alias_check import ensure
from .deep_alias import bottom, chain, compatible, expose, guards, opening, path, peel
from .ladder import Y_TOP


@dataclass(frozen=True)
class Bracket:
    source: tuple
    upper: tuple
    seed: tuple
    first: tuple
    rewrites: tuple


def check(y):
    """只采用普通外名支付，检验首支位置和逐层双表搬移。"""
    y = tuple(y)
    ensure(len(y) >= 4 and y < Y_TOP and wy.standard(y), "source")
    P, L = peel(y)
    depth = len(L) - 1
    ensure(depth and P.mark[-1] < 0, "ordinary exterior payment")
    _, A = peel(wy.step(y, 1, check=False), limit=depth)
    ensure(len(A) == len(L), "depth")
    root_level = guards(P, L, A)
    T = expose(L, depth - 1)
    C = expose(A, depth - 1)
    ensure(path(T)[3] == root_level, "root scope")
    history = []
    # 在根层以下，参数仍取第一支，根层的后体已经先作好各个子高度。
    for i in reversed(range(root_level + 1, depth)):
        ensure(T == expose(L, i) and C == expose(A, i), "lower frames")
        T, C = chain(T, C, i, history)
    ensure(T == expose(L, root_level) and C == expose(A, root_level), "root frame")
    D = bottom(T)
    nxt = opening(T, D, True)
    ensure(compatible(T, C) and D <= C <= nxt and compatible(T, nxt), "initial bracket")
    # 从根层起改用共同下界。它的最后一个原子是内号。
    for i in reversed(range(root_level + 1)):
        ensure(T == expose(L, i) and D == bottom(T), "upper frames")
        T, D = chain(T, D, i, history)
    ensure(T == qp.normalize(L[0].pre, True), "upper normal form")
    ensure(D == bottom(T) and bt_step(T, 0) <= D < opening(T, D) < T, "window")
    first = qp.normalize(A[0].pre, True)
    ensure(D <= first <= opening(T, D), "first arm")
    ensure(emb.bt_standard(T) and emb.bt_standard(first), "native endpoint")
    return Bracket(y, T, D, first, tuple(history))


if __name__ == "__main__":
    import sys

    for term in sys.argv[1:]:
        source = tuple(int(x) for x in term.replace("，", ",").split(","))
        try:
            result = check(source)
        except ValueError as err:
            print(term, "未通过局部条件", err)
        else:
            print(
                term,
                "→",
                show_bt(result.upper),
                "经",
                len(result.rewrites),
                "步得到夹逼",
            )
