"""单个末别名的有限搬移检查。参见 alias_y.md 与 alias_transport.md。

只验证给定极限点的局部充分条件，不证明所有更小源式的等秩性。
可从项目根运行 python3 -m experimental.alias_check 1,3,4,7,8,2,5,9,16,23,27
"""

from __future__ import annotations

from dataclasses import dataclass

from full import embedding as emb
from full import weak_y as wy
from full.fan import cover
from low.native_bt import bt_step, show_bt
from low.static_norm import rise

from . import canonical_scope as cs
from . import dynamic_norm as d
from . import open_price as op
from . import query_price as qp
from .activate import rooted, translate
from .canonical_scope import fields
from .ladder import Y_TOP, Projection


def replace_height(G, H):
    return G[:-1] + (G[-1][:-1] + ((G[-1][-1][0], H),),)


class Unsupported(ValueError):
    """当前输入不通过这一组充分条件。不能据此判定投影错误。"""


def ensure(condition, tag):
    if not condition:
        raise Unsupported(tag)


def outer_map(P):
    mp = {}
    pos = 0
    while pos < P.N:
        if pos not in P.hidden:
            mp[pos] = len(mp)
        pos = P.rate(pos)[2] if pos in P.main else pos + 1
    return mp


def guard(P, S, A0, A1):
    u = P.N - 1
    F = u - 2
    M = u - 1
    ensure(F in P.main and P.mark[u] < 0 and len(P.parents[u]) >= 2, "pattern")
    a = P.mark[F]
    q = P.parents[u][-1]
    k = len(P.parents[u]) - 1
    ensure(
        P.mark[M] == a
        and P.parents[M][:2] == (F, a)
        and P.parents[M][-1] == a
        and not P.active(M, 0),
        "secondary",
    )
    ensure(P.parents[u][0] == M and q <= a and (P.parents[u][1] < a or k == 1), "alias")
    ensure(P.cover[M] == P.cover[u] and not P.active(u, 0), "bottom")
    price, full, j = P.rate(F)
    ensure(not full and j == P.N and len(price) == 1, "event")
    ensure(k <= len(P.parents[q]) and P.names[q][:k] == P.names[u][:k], "common rows")
    ensure(
        all(P.parents[z] and P.parents[z][0] >= q for z in range(q + 1, P.N)), "root"
    )
    ensure(q not in P.main or P.rate(q)[1], "root saturated")
    ensure(all(P.price(q, j) == P.price(u, j) for j in range(k)), "width")
    mp = outer_map(P)
    x, _t, r, _Q, _W, _B = view(S)
    ensure(q in mp and mp[q] == r, "name")
    z = next(reversed(mp))
    ensure(z in (F, F - 1) and (z == F or F in P.hidden), "slot")
    ensure(P.mark[z] < 0 or z == F, "sector")
    K = P.parents[z]
    p = K[-1]
    ensure(P.price(z, len(K) - 1) == price, "carrier")
    cap = S[x][-1][1]
    lo = bottom(S)[x][-1][1]
    for j in range(len(K) - 2, -1, -1):
        if K[j] != p:
            break
        h = P._attach(((p, P.price(z, j)),), x, mp)[0][1]
        ensure(h < lo or h >= cap, "absorption")
    T = A0.raw()
    X = A1.raw()
    ensure(r < len(T) - 1 and T[: r + 1] == S[: r + 1] and rooted(T, r), "zero")
    ensure(compatible(S, X), "one")
    ensure(opening(S, T, True) == X, "head")
    for G in (T, S):
        A = rows(G)
        ensure(
            all(
                A[j][r] > d.ONE for j in range(r + 1, len(A)) if not any(A[j][r + 1 :])
            ),
            "strong",
        )
    ensure(A1.parents[u] == P.parents[u][:-1] + P.parents[q][k:], "seam parents")
    ensure(A1.names[u] == P.names[q] and A1.mark[u] == P.mark[q], "seam labels")
    h = wy.peak(wy.encode(P.y, check=False)[-1])
    ensure(wy.degree(h) == 0, "ordinary")
    if P.mark[q] >= 0:
        ensure(h < wy.extend((), P.mark[q], 1), "before high")
    return T, X


def view(S):
    x = len(S) - 1
    if x < 1 or not S[-1]:
        raise ValueError("terminal empty")
    H = S[-1][-1][1]
    if len(H) != 1 or len(H[0]) < 2 or H[0][0] != (x, ()) or H[0][-1][1]:
        raise ValueError("not elementary alias")
    D = H[0]
    t = x + 1
    r = D[-1][0]
    Q = D[:-1]
    if r >= x:
        raise ValueError("not outer")
    W = ()
    for _, h in Q:
        W = rise(W, tuple(op.atoms(h, t)))
    w = ()
    j = 0
    for i, (_, h) in enumerate(S[r]):
        w = rise(w, tuple(op.atoms(h, r)))
        if w > W:
            break
        j = i + 1
    B = Q + translate((S[r][j:],), r, t - r)[0]
    return x, t, r, Q, W, B


def opening(S, C, normal=False):
    x, t, r, _Q, _W, B = view(S)
    if r >= len(C) - 1 or not rooted(C, r):
        raise ValueError("empty or unrooted body")
    H = (B,) + translate(C[r + 1 :], r, t - r)
    if normal:
        H = cs.scope(H, x)
    return replace_height(S, H)


def bottom(S):
    _x, t, _r, _Q, _W, B = view(S)
    return replace_height(S, (B, ((t, ()),)))


def rows(G):
    V = op.encode(G)
    A = d.rows(V)
    ensure(d.parents(A) == V and qp.eligible(A), "horizontal syntax")
    return A


def native(A):
    return op.native(d.parents(A))


def opened_rows(S, C):
    H = opening(S, C)[-1][-1][1]
    t = len(S)
    B = op.encode(((),) * t + H)
    P = cs.prefix(B, t)
    G = d.parents(P) + B[t:]
    A = d.rows(G)
    if d.parents(A) != G or not d.admissible(A):
        raise ValueError("inner syntax")
    return A


def apply(A, g):
    a, w, h, x, _v, f = g
    if d.gate(A, a + w) != (a, w, h):
        raise ValueError("gate")
    if not d.from_raised_prefix(A, f, a + w):
        raise ValueError("unreachable")
    for j in range(a + w + 1, x + 1):
        m = a + (j - a - 1) // w * w
        E = d.copy(A, a, m, A[j - m + a])
        if j < x and E != A[j]:
            raise ValueError("unstable interval")
        if j == x and not d.higher(A[j], E):
            raise ValueError("no excess")
    tr = []
    Z = d.change(A, g, tr, qp.allow_gap)
    if tr[0][-1] == "split" or len(tr[0]) < 4:
        raise Unsupported("split or sibling")
    return Z, tuple(tr[0][1:])


def typ(S, g, tr):
    a, _w, _h, x, v, _f = g
    X, _t, r, _Q, _W, _B = view(S)
    node = "prefix" if x < X else "end"
    region = (
        "r<a"
        if r < a
        else "r=a"
        if r == a
        else "r<v"
        if r < v
        else "r=v"
        if r == v
        else "r>v"
    )
    return (node, region, *tr)


def compatible(S, T):
    _x, t, r, _Q, _W, B = view(S)
    if not T or not T[-1]:
        return False
    H = T[-1][-1][1]
    return (
        len(H) >= 2
        and H[0] == B
        and H[1][0][0] == t
        and all(c[0][0] >= t for c in H[1:])
        and all(p < r or p >= t for p in fields(H[1:]))
        and T == replace_height(S, H)
    )


def checker(S, C):
    details = []
    flags = []
    temp = ()
    i = 0
    fast = 2048 + 64 * len(S)

    def note(k):
        flags.append((k, temp))

    while True:
        x, t, r, Q, W, B = view(S)
        if not compatible(S, C):
            raise Unsupported("shape")
        if not rooted(S, r) or not rooted(C, r):
            note("rooted")
        if list(fields(C[-1][-1][1]))[-1] < x:
            note("terminal exterior")
        E = {u for u in fields(C[r + 1 :] + S[r + 1 :] + (B,)) if u < r}
        A = rows(S)
        g = d.latest(A) if i < fast else d.shortest(A)
        if not g:
            break
        a, w, h, j, v, f = g
        Z, tr = apply(A, g)
        temp = typ(S, g, tr)
        Spr = native(Z)
        xx, _tt, rr, _QQ, _WW, _BB = view(Spr)
        if j == x:
            if tr[0:2] == ("direct", "minimal"):
                if not (r < a or r >= v):
                    note("end direct location")
                if r >= v and any(a <= u < v for u in E):
                    note("end support")
                if r == v and qp.raw(h[:-1]) > W:
                    note("end weak")
            elif tr[0:2] == ("direct", "keep"):
                if not (r == v and qp.raw(h[:-1]) > W):
                    note("end strong")
                if len(B) == len(Q) or not a <= B[len(Q)][0] < v:
                    note("end restored")
            elif tr[0:2] == ("gap", "minimal"):
                if r != a or qp.raw(h[:-1]) <= W:
                    note("end gap")
            elif tr[0:2] == ("gap", "keep"):
                if r > a:
                    note("end earlier")
            else:
                note("other")
        if r > a and (j < x or tr[1] == "keep"):
            l = d.child(A, j, a) if tr[1] == "keep" else j + 1
            if r < l:
                note("root lost")
            if any(f + 1 <= u < l for u in E):
                note("prefix support")
        if r <= a and rr != r:
            note("early moved")
        if j == x and r >= v and tr[1] == "minimal" and rr != r + a - v:
            note("late projection")
        if r > a and (j < x or tr[1] == "keep") and rr != r + xx - x:
            note("tail shift")
        try:
            D, trD = apply(rows(C), g)
        except ValueError as e:
            note("base " + str(e))
            break
        Cpr = native(D)
        if not compatible(Spr, Cpr):
            note("new shape")
        try:
            L, trL = apply(rows(bottom(S)), g)
            if trD != trL:
                note("lower action")
            if native(L) != bottom(Spr):
                note("lower head")
        except ValueError as e:
            note("lower " + str(e))
        expect = tr
        if j == x and tr[:2] == ("direct", "keep"):
            expect = ("gap", *tr[1:])
        if j == x and tr[:2] == ("gap", "minimal"):
            expect = ("direct", *tr[1:])
        if trD != expect:
            note("incompatible action")
        if a >= r:
            if a == r and qp.raw(d.move(h[:-1], r, t - r)) < W:
                note("below Q")
            try:
                I = opened_rows(S, C)
                gi = (
                    a + t - r,
                    w,
                    d.move(h, r, t - r),
                    j + t - r,
                    v + t - r,
                    f + t - r,
                )
                _Inew, trI = apply(I, gi)
                if trD != trI:
                    note("inner action")
            except ValueError as e:
                note("inner " + str(e))
        details.append(temp)
        i += 1
        S = Spr
        C = Cpr
    ensure(not flags, str(flags[:2]))
    return S, C, tuple(details)


@dataclass(frozen=True)
class AliasTrace:
    y: tuple
    upper: tuple
    first: tuple
    first_cover: int
    rewrites: tuple


def check(y):
    """检查一次 Y 付费和整个水平搬移路径，另验真实端点与第一支。"""
    y = tuple(y)
    ensure(len(y) >= 4 and y < Y_TOP, "outside the projection interval")
    P = Projection(y)
    S = P.raw()
    A0 = Projection(wy.step(y, 0, check=False), check=False)
    A1 = Projection(wy.step(y, 1, check=False), check=False)
    _, C = guard(P, S, A0, A1)
    upper, first, steps = checker(S, C)
    ensure(
        upper == qp.normalize(S, True) and first == qp.normalize(C, True),
        "normal forms",
    )
    ensure(emb.bt_standard(upper) and emb.bt_standard(first), "native standardness")
    ensure(
        bt_step(upper, 0) <= first < upper and first < opening(upper, first), "window"
    )
    return AliasTrace(y, upper, first, cover(upper, first)[0], steps)


if __name__ == "__main__":
    import sys

    for term in sys.argv[1:]:
        source = tuple(int(x) for x in term.replace("，", ",").split(","))
        try:
            out = check(source)
        except ValueError as err:
            print(term, "未通过局部条件", err)
        else:
            print(term, "→", show_bt(out.upper))
            print("第一支", show_bt(out.first))
            print("最小覆盖下标", out.first_cover, "水平搬移步数", len(out.rewrites))
