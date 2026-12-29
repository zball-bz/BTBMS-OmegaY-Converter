"""分离末行工作层及包围它的末高度。输出的是局部归纳条件的检查结果。"""

from __future__ import annotations

from dataclasses import dataclass

from full import embedding as emb
from full import weak_y as wy

from . import activated, deep_alias, frame, ordinary_check, special_check
from .alias_check import Unsupported, ensure
from .ladder import Y_TOP, predict
from .ordinary_check import Inspect


@dataclass(frozen=True)
class Work:
    kind: str
    chain: tuple
    root: int
    term: tuple


def sites(P):
    chain = set()
    for i in sorted(P.rates, reverse=True):
        h, s, j = P.rates[i]
        if not s and (j == P.N or j in chain and j in P.hidden):
            chain.add(i)
    return sorted(chain)


def locate(y):
    y = tuple(y)
    ensure(y and y < Y_TOP and y[-1] > 1 and wy.standard(y), "需要本段的标准极限词")
    P = Inspect(y)
    P.raw()
    t = P.N - 1
    chain = sites(P)
    root = P.mark[t]
    if root < 0:
        root = P.parents[t][-1]
        kind = "ordinary"
    else:
        f = P.cover[t][root]
        if P.rates[f][1]:
            kind = "active"
        else:
            ensure(chain and chain[-1] == f, "末标记的工作层无法识别")
            chain.pop()
            kind = "special"
    chain = tuple(chain)
    V = frame.scene(Inspect, y, chain)
    if chain and (root not in V.vis or V.vis[root] < V.base):
        kind = "loaned" if kind == "special" else "exterior"
    elif chain and kind == "ordinary" and root == t - 1 and len(P.parents[t]) == 1:
        i = chain[-1]
        if P.parents[root] and P.parents[root][0] == i and P.mark[root] == P.mark[i]:
            grp = range(i + 1, root + 1)
            if all(
                P.parents[j] and P.parents[j][0] == i and P.mark[j] == P.mark[i]
                for j in grp
            ):
                kind = "roots"
    return Work(kind, chain, root, predict(y, check=False))


def single_roots(y, site):
    """只有空副根和最后一条首行边。展开后私段会多出一枚计数空根。"""
    i = site.chain[-1]
    L = frame.scene(Inspect, y, site.chain)
    G = L.layers[-1]
    a = G.start - 1
    b = len(y) - 2 - i
    ensure(
        b > 0 and G.pre == (((a, ()),),) * b + (((a + b, ()),),), "不是末副根的一行子式"
    )
    ensure(G.pre == G.norm, "根序改变")
    z = wy.step(y, 2, check=False)
    P = Inspect(z)
    P.raw()
    ensure(P.rates[i][0] == (((P.N, ()),),) * (b + 3), "补根数量不符")


def inspect(y, *, native=True):
    y = tuple(y)
    site = locate(y)
    if native:
        ensure(emb.bt_standard(site.term), "端点未通过可达性")
    if site.kind == "exterior":
        try:
            deep_alias.check(y)
        except Unsupported:
            from . import alias_bracket

            alias_bracket.check(y)
        return site
    if site.kind == "loaned":
        from . import loaned

        loaned.check(y, site.chain, native=native)
        return site
    if site.kind == "roots":
        single_roots(y, site)
    else:
        m = {"ordinary": ordinary_check, "special": special_check, "active": activated}[
            site.kind
        ]
        m.check(y, native=False, chain=site.chain)
    return site


if __name__ == "__main__":
    import sys

    from low import parse_y, show_bt

    for src in sys.argv[1:]:
        try:
            v = inspect(parse_y(src))
            print(src, "→", show_bt(v.term), v.kind, "内层深度", len(v.chain))
        except (Unsupported, ValueError) as e:
            print("未覆盖", src, str(e))
