"""逐层核对外名支付严格降低辅助表。这里不使用任何真实 BT 端点的标准性。"""

from __future__ import annotations

from dataclasses import dataclass

from full import weak_y as wy
from low.static_norm import check as ordered
from low.static_norm import top, winner

from . import deep_alias as da
from . import dynamic_norm as d
from . import open_price as op
from . import query_price as qp
from .alias_check import ensure
from .nested import locate


@dataclass(frozen=True)
class Certificate:
    depth: int
    root: int
    cut: int
    upper: tuple
    lower: tuple
    witness: tuple


def both(upper, lower, s):
    """在同一个有限模板族中，另留一档较小的对角字母。"""
    X = op.encode(((),) * s + upper)
    Y = op.encode(((),) * s + lower)
    marker = max((z[0] for C in X + Y for _, e in C for z in qp.atoms(e)), default=0)

    def tau(i, step=2):
        return ((1, (i, (marker + step, 0, 1, 0)), ()),)

    P = tuple(tuple(tau(i) for i in range(j)) for j in range(s))
    front = d.parents(P)
    A, B = d.rows(front + X[s:]), d.rows(front + Y[s:])
    for g, rows in [(X, A), (Y, B)]:
        ensure(d.parents(rows) == front + g[s:] and ordered(rows), "合成前缀不合格")
        for col in rows[s:]:
            for i, w in enumerate(col):
                for e in w:
                    if i < s and e == tau(i)[0]:
                        continue
                    for z, u, W in qp.constraints(e, i):
                        ensure(z == u or qp.raw(rows[u][z]) > W, "实际槽查询失败")
    return A, B, tau


def dominated(A, B):
    return len(A) <= len(B) and all(
        all(w <= z for w, z in zip(a, b, strict=True)) for a, b in zip(A, B)
    )


def witness(upper, lower, s, root):
    A, B, tau = both(upper, lower, s)
    t = len(A) - 1
    r, last = winner(A[-1])
    ensure(r == root and r < s - 1 and upper[-1][-1] == (r, ()), "终孔没有可复制的早根")
    ensure(A[:t] == B[:t] and len(B) > t and last[-1] == (), "恢复头以前并非同一层")
    w = last[:-1]
    new = A[r] + (w,) + A[t][r + 1 :]
    ensure(ordered(A[:t] + (new,)), "降低接缝不合法")
    # 第一份继承 r+1 列的 τ_t，先把它降为同父的较小对角价加一。
    ensure(
        d.copy(A[:t] + (new,), r, t, A[r + 1]) == new + (tau(t),), "未出现预期的对角槽"
    )
    cap = new + (tau(t, 1) + d.ONE,)
    ensure(ordered(A[:t] + (new, cap)) and cap[-1] < tau(t), "对角截面错误")
    # 在该槽再展开。每一步给出一列新对角，早侧大于所有实际用到的要求。
    D = A[:t] + tuple(
        new + tuple(tau(i, 1) for i in range(t, j)) for j in range(t, len(B))
    )
    ensure(ordered(D) and dominated(B, D), "下支未嵌入合成的有限对角表")
    return D


def certify(y, n, *, site=None):
    """核对这一对 (y,y[n]) 的严格序证书，要求所用私段都确实保留。"""
    y = tuple(y)
    if site is None:
        site = locate(y)
    ensure(site.kind == "exterior" and n >= 1, "需要外名支付的正支")
    depth = len(site.chain)
    _, up = da.peel(y, depth)
    _, dn = da.peel(wy.step(y, n, check=False), depth)
    ensure(
        [a.owner for a in up] == [b.owner for b in dn] and len(dn) == depth + 1,
        "层次改变",
    )
    a, b = up[-1], dn[-1]
    ensure(a.start == b.start and a.mp[site.root] == b.mp[site.root], "根号改变")
    D = witness(a.pre, b.pre, a.start, a.mp[site.root])
    ensure(b.norm < a.norm, "底层未严格降低")
    for i in reversed(range(depth)):
        u, v = up[i], dn[i]
        ensure(u.start == v.start and u.pre[:-1] == v.pre[:-1], "不在上层末列")
        A, B, _ = both(u.pre, v.pre, u.start)
        ensure(dominated(B, A) and top(B[-1]) < top(A[-1]), "外层最高强度未严格降低")
        if i:
            ensure(v.norm < u.norm, "上层的水平值未下降")
    S = qp.normalize(up[0].pre)
    C = qp.normalize(dn[0].pre)
    ensure(C < S, "最外层未降低")
    return Certificate(depth, a.mp[site.root], a.start + len(a.pre) - 1, S, C, D)


if __name__ == "__main__":
    import sys

    from low import parse_y, show_bt

    source = parse_y(sys.argv[1])
    n = int(sys.argv[2]) if len(sys.argv) > 2 else 2
    record = certify(source, n)
    print("工作层", record.depth, "早根", record.root, "停止列", record.cut)
    print(show_bt(record.lower), "<", show_bt(record.upper))
