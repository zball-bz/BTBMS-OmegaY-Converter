"""冻结早层与当前层，检查跨层恢复相等和整层比较。见 whole_guard.md。"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass

from low.static_norm import check as ordered
from low.static_norm import rise

from . import deep_alias as da
from . import dynamic_norm as d
from . import open_price as op
from . import query_price as qp
from .activate import translate
from .alias_check import ensure
from .arm_guard import _local, _remaining
from .canonical_scope import remap, scope
from .ladder import Projection


def providers(P, source, owner):
    z = source
    out = []
    start = 0
    if (
        owner >= 0
        and P.mark[z] == P.mark[owner]
        and P.parents[z]
        and P.parents[z][0] == owner
    ):
        out.append((P.N, (), None))
        if P.end[z] <= z + 1 or len(P.parents[z + 1]) <= 1:
            return out
        z += 1
        start = 1
    for j, p in enumerate(P.parents[z][start:], start):
        h = P.price(z, j)
        i = None
        if h:
            q = P.names[z][j]
            if (
                j + 1 == len(P.parents[z])
                and P.mark[z] < 0
                and z + 1 in P.main
                and P.mark[z + 1] == q
            ):
                i = z + 1
            else:
                i = P.cover[z][q]
        while out and out[-1][0] == p and out[-1][1] < h:
            out.pop()
        out.append((p, h, i))
    a = P.mark[z]
    if a >= 0 and P.rate(P.cover[z][a])[1]:
        out += [(a, (), None)] * P.width[z]
    return out


@dataclass
class Container:
    start: int
    last: int
    parent: int
    item: int


def private(P, G, pos, owner=-1, visible=(), mapping=None, chain=()):
    """沿实际持价路径下潜，每一层保留其未处理的同层列。"""
    s = len(visible)
    mp = dict(mapping or {})
    mp.update((z, s + j) for j, z in enumerate(pos))
    ensure(len(G) == len(pos), "可见号不连续")
    for x, (z, col) in enumerate(zip(pos, G, strict=True), s):
        if not any(len(H) > 1 for p, H in col):
            continue
        slots = providers(P, z, owner)
        ensure(len(slots) == len(col), "名义槽与实际槽不符")
        for k, ((p, H), (_u, _h, i)) in enumerate(zip(col, slots, strict=True)):
            if len(H) < 2:
                continue
            ensure(i is not None, "缺少主价来源")
            sub, coords = da.body(P, i)
            if not sub or all(len(c) == 1 and c[0] == (P.N, ()) for c in sub):
                continue
            V = remap(sub, lambda v: x + v - P.N if v >= P.N else mp[v])
            ensure(scope(V, x) == H, "局部高度和保留值不同")
            prior = visible + G[: x - s] + (col[: k + 1],)
            path = chain + (Container(s, x, p, i),)
            yield prior, path, V, H
            yield from private(P, V, coords, i, prior, mp, path)


def positions(visible, path, G):
    s = len(visible)
    A = d.rows(op.encode(visible + G))
    for j, c in enumerate(G):
        t = s + j
        W = ()
        for k, (prior, H) in enumerate(c, 1):
            W = rise(W, tuple(op.atoms(H, t)))
            cut = c[k][0] + 1 if k < len(c) else 0
            if cut >= s - 1:
                continue
            for level, v in enumerate(path):
                for b in range(max(v.start, cut), min(v.parent, prior) + 1):
                    if prior > b and qp.raw(A[prior][b]) <= W:
                        continue
                    if any(
                        not relative and q >= b for e in W for _, _, relative, q in e
                    ) and not (W[0] == qp.atoms(d.K(b)) and all(not e for e in W[1:])):
                        continue
                    if any(
                        qp.raw(A[i][b]) <= W
                        for i in range(b + 1, v.last + 1)
                        if not any(A[i][b + 1 :])
                    ):
                        continue
                    R = _remaining(visible[b], b, W)
                    shifted = translate((R,) + visible[b + 1 : v.last + 1], b, t - b)
                    B = c[:k] + shifted[0]
                    ensure(c <= B, "恢复首列过小")
                    if c != B:
                        continue
                    ensure(
                        A[t][:b] == A[b] and qp.raw(A[t][b]) == W, "真实恢复截面不等"
                    )
                    if j + 1 == len(G) or G[j + 1][0][0] != t:
                        continue
                    yield (level, b, t, k), G[: j + 1] + shifted[1:]


def check(y, *, steps=True, verify_input=True):
    P = Projection(tuple(y), check=verify_input)
    G = P.raw()
    c = Counter()
    for visible, path, V, K in private(P, G, da.positions(P, 0, P.N)):
        s = len(visible)
        c["frames"] += 1
        while True:
            ensure(
                ordered(d.rows(op.encode(visible + V))), "可见前缀的反列或三角式失败"
            )
            final = V == K
            for (l, b, t, k), X in positions(visible, path, V):
                c["comparisons"] += 1
                if l + 1 < len(path):
                    c["deep"] += 1
                if t > s:
                    c["later"] += 1
                if K > X:
                    c["needed_normalization"] += 1
                    ensure(K <= _local(X, s), f"整层比较失败 {(l, b, t, k)}")
                if final:
                    c["final"] += 1
                    if V[t - s :] > X[t - s :]:
                        ensure(
                            V[t - s :] <= _local(X[t - s :], t),
                            f"后段比较失败 {(l, b, t, k)}",
                        )
            if final:
                break
            if not steps:
                V = K
                continue
            A = da.synthetic(V, s)
            g = d.shortest(A)
            ensure(g, "尚有差异但没有回投")
            V = da.native(d.change(A, g, allow_gap=qp.allow_gap), s)
            c["edits"] += 1
    return c


if __name__ == "__main__":
    import sys

    from low import parse_y

    for word in sys.argv[1:]:
        print(word, dict(check(parse_y(word))))
