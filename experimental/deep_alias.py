"""任意层数的末别名检查。参见 deep_alias.md 和 multipart.md。

此处重新取得价格计算的有限前缀，核对一条具体输入的充分条件。
不检查所有较小源词，不对任意嵌套价格主张保秩。
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache

from full import embedding as emb
from full import weak_y as wy
from full.fan import cover
from low.native_bt import bt_step, show_bt
from low.static_norm import rise

from . import canonical_scope as cs
from . import dynamic_norm as d
from . import open_price as op
from . import query_price as qp
from .activate import translate
from .alias_check import AliasTrace, Unsupported, apply, replace_height
from .alias_check import ensure as need
from .canonical_scope import fields
from .ladder import Y_TOP, Projection


@lru_cache(maxsize=30000)
def path(S):
    H = S
    j = -1
    pos = []
    levels = []
    while True:
        levels.append(H)
        j += len(H)
        pos.append(j)
        if not H or not H[-1]:
            raise ValueError("empty route")
        if not H[-1][-1][1]:
            break
        H = H[-1][-1][1]
    l = len(pos) - 1
    r = H[-1][-1][0]
    if r in pos:
        raise ValueError("owner return")
    k = next(i for i, t in enumerate(pos) if t > r)
    if k == l:
        raise ValueError("terminal ordinary")
    return tuple(levels), tuple(pos), r, k


def take(S, k):
    base = -1
    H = S
    for i in range(k):
        base += len(H)
        H = H[-1][-1][1]
    return base, H


def fill(S, n, H):
    if n == 0:
        return H
    return replace_height(S, fill(S[-1][-1][1], n - 1, H))


@lru_cache(maxsize=30000)
def view(S):
    P, V, r, k = path(S)
    base = -1 if not k else V[k - 1]
    x = V[-2]
    t = V[-1]
    Q = P[-1][-1][:-1]
    if not Q or (Q[0][1] and len(P[-1]) == 1):
        raise ValueError("invalid opening lead")
    if Q[0][1]:
        need(
            all(p < t - 1 or p >= t for _a, h in Q for p in fields(h)),
            "synthetic head bound",
        )
    W = ()
    for _, h in Q:
        W = rise(W, tuple(op.atoms(h, t)))
    R = P[k][r - base - 1]
    w = ()
    j = 0
    for i, (_, h) in enumerate(R):
        w = rise(w, tuple(op.atoms(h, r)))
        if w > W:
            break
        j = i + 1
    B = Q + translate((R[j:],), r, t - r)[0]
    return x, t, r, Q, W, B


def opening(S, C, normal=False):
    P, _V, r, k = path(S)
    x, t, r, _Q, _W, B = view(S)
    b, D = take(C, k)
    off = r - b - 1
    if (
        off < 0
        or off >= len(D) - 1
        or not all(c and c[0][0] >= r for c in D[off + 1 :])
    ):
        raise ValueError("empty or unrooted")
    if D[: off + 1] != P[k][: off + 1]:
        raise ValueError("no shared root")
    H = (B,) + translate(D[off + 1 :], r, t - r)
    if normal:
        if len(P[-1]) == 1:
            H = cs.scope(H, x)
        else:
            A = synthetic(H, t)
            H = native(d.normalize_table(A, allow_gap=qp.allow_gap), t)
    return fill(S, len(P) - 1, P[-1][:-1] + H)


def bottom(S):
    _x, t, _r, _Q, _W, B = view(S)
    P = path(S)[0]
    return fill(S, len(P) - 1, P[-1][:-1] + (B, ((t, ()),)))


def compatible(S, C):
    _x, t, r, _Q, _W, B = view(S)
    P, _V, _, _ = path(S)
    _y, D = take(C, len(P) - 1)
    if D[: len(P[-1]) - 1] != P[-1][:-1]:
        return False
    D = D[len(P[-1]) - 1 :]
    return (
        len(D) > 1
        and D[0] == B
        and fill(S, len(P) - 1, P[-1][:-1] + D) == C
        and all(c and c[0][0] >= t for c in D[1:])
        and all(p < r or p >= t for p in fields(D[1:]))
    )


def positions(P, i, j, private=False, omit=False):
    out = []
    k = i
    while k < j:
        if k not in P.hidden and not (omit and k == i + 1):
            out.append(k)
        if k in P.main and not (private and k == i):
            k = P.rate(k)[2]
        else:
            k += 1
    need(k == j, "cross")
    return tuple(out)


def body(P, i):
    """对实际未饱和的主标记，取其私段在局部标准化以前的表。"""
    a = P.mark[i]
    j = i + 1
    Z = []
    pos = []
    stop = P.rates[i][2]
    while j < stop:
        k = j + 1
        t = P.end[j]
        off = len(Z)
        need(P.mark[j] == a and P.parents[j][0] == i and P.parents[j][1] == a, "packet")
        use = k < t and len(P.parents[k]) > 1
        omit = use and P.folded_leaf(k)
        pos.extend(positions(P, j, t, True, omit))
        if use:
            q = P.parents[k][1]
            charge = ((q, ()),) if q == a else P.column(k, skip=1)
            head = ((P.N, ()),) + P._attach(charge, P.N + 1 + off, {})
            tail = P.emit(j, t, offset=off, omit=omit)
            Z.append(head)
            Z.extend(tail[1:])
        else:
            Z.extend(P.emit(j, t, offset=off))
        j = t
    need(j == stop and len(Z) == len(pos), "offset")
    return tuple(Z), tuple(pos)


@dataclass
class Layer:
    level: int
    owner: int
    start: int
    pre: tuple
    norm: tuple
    positions: tuple
    mp: dict


def active_layers(P):
    """所有能沿着最后一条借价边到达实际词尾的未饱和主标记。"""
    ends = {P.N}
    owners = []
    for i in sorted(P.rates, reverse=True):
        _h, full, after = P.rates[i]
        if full or after not in ends:
            continue
        owners.append(i)
        if i in P.hidden:
            need(
                P.mark[i - 1] < 0
                and P.names[i - 1]
                and P.names[i - 1][-1] == P.mark[i]
                and P.active(i - 1, len(P.parents[i - 1]) - 1),
                "loan",
            )
            ends.add(i)
    return tuple(reversed(owners))


def carrier(P, frame, f):
    """返回实际持价者和写入高度的可见列。首个混合孩子可能占用副列头。"""
    z = frame.positions[-1]
    if z == f:
        return z, z
    need(f in P.hidden, "unhidden loan")
    if z == f - 1:
        return z, z
    w = f - 1
    need(
        frame.level > 0
        and z + 1 == w
        and P.end[z] == f
        and P.end[w] == f
        and P.parents[w][0] == z
        and len(P.parents[w]) > 1
        and P.rates[frame.owner][2] == f,
        "omitted carrier",
    )
    return w, z


def peel(y, limit=None, *, projection=None):
    """恢复各层的保留位置表和价格。与实际递归计算逐层比对。"""
    P = projection if projection is not None else Projection(tuple(y), check=False)
    T = P.raw()
    layers = [Layer(0, -1, 0, T, T, positions(P, 0, P.N), {})]
    mp = {}
    chain = active_layers(P)
    for k, i in enumerate(chain[:limit]):
        prev = layers[-1]
        mp = mp | {q: prev.start + j for j, q in enumerate(prev.positions)}
        prev.mp = mp
        P.busy.add(i)
        Z, pos = body(P, i)
        H = P.rates[i][0]
        need(cs.scope(Z, P.N) == H, "improper restore")
        x = mp[prev.positions[-1]]

        def subst(r, x=x, mp=mp):
            return x + r - P.N if r >= P.N else mp[r]

        V = cs.remap(Z, subst)
        W = cs.remap(H, subst)
        need(prev.pre[-1][-1][-1] == W, "terminal attachment")
        need(cs.scope(V, x) == W, "renumber")
        layers.append(Layer(k + 1, i, x + 1, V, W, pos, mp))
    P.busy.clear()
    return P, layers


def expose(layers, i):
    T = layers[0].pre
    for k in range(1, i + 1):
        T = fill(T, k, layers[k].pre)
    return T


def synthetic(G, s):
    U = op.encode(((),) * s + G)
    if s:
        P = cs.prefix(U, s)
        U = d.parents(P) + U[s:]
    A = d.rows(U)
    if d.parents(A) != U or not d.admissible(A):
        raise ValueError("illegal local presentation")
    virtual = {e for c in A[:s] for w in c for e in w}
    for c in A[s:]:
        for i, w in enumerate(c):
            for e in w:
                if e in virtual:
                    continue
                for z, u, W in qp.constraints(e, i):
                    need(z == u or qp.raw(A[u][z]) > W, "local query")
    return A


def native(A, s):
    return op.native(((),) * s + d.parents(A)[s:])[s:]


def chain(S, D, i, trace):
    """在第 i 层做一次完整的双表搬移。trace 中的第一项是 i 与根层之差。"""
    P, V, r, j = path(S)
    l = len(P) - 1
    s = V[i - 1] + 1 if i else 0

    def Aof(X):
        a, H = take(X, i)
        need(s == a + 1, "level moved")
        return synthetic(H, s)

    fast = 2048 + 64 * len(P[i])
    step = 0
    while True:
        P, V, r, k = path(S)
        x = V[i]
        need(j == k, "root level changed")
        _, t, r, Q, W, B = view(S)
        need(compatible(S, D), "shape")
        _b0, C = take(D, i)
        G = P[i]
        rv = r + (0 if not k else -V[k - 1] - 1)
        need(all(c and c[0][0] >= r for c in P[k][rv + 1 :]), "rooted")
        tail_name = list(fields(C[-1][-1][1]))[-1]
        need(tail_name >= x or tail_name < r, "terminal support")
        E = set()
        if i == k:
            E = {z for z in fields(C[rv + 1 :] + G[rv + 1 :] + (B,)) if z < r}
        elif i < k:
            E = {z for z in fields(C[-1][-1][1] + G[-1][-1][1]) if z < x}
        A = Aof(S)
        g = d.latest(A) if step < fast else d.shortest(A)
        step += 1
        if not g:
            break
        a, w, h, y, v, f = g
        need(a >= s and h != d.ONE, "unexpected gate")
        Z, tr = apply(A, g)
        T, dt = apply(Aof(D), g)
        J, jt = apply(Aof(bottom(S)), g)
        Spr = fill(S, i, native(Z, s))
        Dpr = fill(D, i, native(T, s))
        SP, VV, rr, kk = path(Spr)
        need(kk == k and len(SP) == len(P), "upper scope")
        xx = VV[i]
        need(compatible(Spr, Dpr), "new shape")
        need(
            dt == jt and fill(bottom(S), i, native(J, s)) == bottom(Spr), "lower action"
        )
        expect = tr
        if trace is not None:
            trace.append(
                (
                    i - k,
                    "prefix" if y < x else "end",
                    "low"
                    if r < a
                    else "root"
                    if r == a
                    else "middle"
                    if r < v
                    else "clone"
                    if r == v
                    else "late",
                    *tr[:2],
                )
            )
        if y == x:
            if tr[:2] == ("direct", "minimal"):
                need(r < a or r >= v, "direct root")
                need(tail_name != v or h[:-1] <= d.ONE, "last name shadow")
                need(r < v or not any(a <= z < v for z in E), "end support")
                need(r != v or qp.raw(h[:-1]) <= W, "end weak")
            elif tr[:2] == ("direct", "keep"):
                need(r == v and qp.raw(h[:-1]) > W, "end strong")
                need(len(B) > len(Q) and a <= B[len(Q)][0] < v, "restored")
                expect = ("gap", *tr[1:])
            elif tr[:2] == ("gap", "minimal"):
                need(r == a and qp.raw(h[:-1]) > W, "end gap")
                expect = ("direct", *tr[1:])
            elif tr[:2] == ("gap", "keep"):
                need(dt == jt == tr, "early exposure")
            else:
                raise ValueError("other terminal action")
        need(dt == expect, "incompatible action")
        if r > a and (y < x or tr[1] == "keep"):
            b1 = d.child(A, y, a) if tr[1] == "keep" else y + 1
            need(r >= b1 and not any(f + 1 <= z < b1 for z in E), "lost old supports")
            need(rr == r + xx - x, "late rename")
        if r <= a:
            need(rr == r, "early rename")
        if y == x and r >= v and tr[1] == "minimal":
            need(rr == r + a - v, "late projection")
        if i == k and a >= r:
            if a == r:
                need(qp.raw(d.move(h[:-1], r, t - r)) >= W, "below Q")
            H = take(opening(S, D), l)[1][len(P[-1]) - 1 :]
            I = synthetic(H, t)
            gg = a + t - r, w, d.move(h, r, t - r), y + t - r, v + t - r, f + t - r
            _, it = apply(I, gg)
            need(it == dt, "inner action")
        S, D = Spr, Dpr
    return S, D


def price_seq(P, chain, x, k):
    old = P.busy.copy()
    try:
        P.busy.update(chain)
        return tuple(P.price(x, z) for z in range(k))
    finally:
        P.busy = old


def verify_prefix(L, D, Z, duplicate=False, links=1):
    """多列末高度先保留整条前缀，只在原停止列以前做同一批编辑。"""
    l = len(L) - 1
    S = expose(L, l)
    T = expose(D, l)
    need(path(S)[2:] == path(expose(L, l - 1))[2:], "root changed in prefix")
    V = opening(S, Z)
    s = L[-1].start
    if links > 1:
        # 先消去首孩子的单位重复，再逐枚收回其同高根的满连。
        P, VV, r, _k = path(S)
        t = VV[-1]
        W = ()
        for _, H in op.encode(((),) * t + (P[-1][-1][:-1],))[-1]:
            W = rise(W, H)
        need(len(W) >= links and W[0] == d.K(r) and not any(W[1:]), "linked query")
        A = synthetic(take(V, l)[1], s)
        prices = ([d.ONE] if duplicate else []) + [
            W[: len(W) - links + j] for j in range(2, links + 1)
        ]
        for h in prices:
            need(d.end(A, t, h) == len(A) - 1, "weak body after link")
            need(not d.contains(h, t) and d.is_successor(h), "bad link grade")
            B = d.split(A, t, h, len(A) - 1, qp.allow_gap)
            need(B[-1] == d.copy(B, t, t + 1, A[-1]), "corrected link tip")
            A = B
            t += 1
        need(fill(V, l, native(A, s)) == T, "linked body")
        T = V
    elif duplicate:
        # 把首混合孩子在原位产生的一次单位分列撤销。
        P, VV, _r, _k = path(S)
        t = VV[-1]
        m = len(P[-1]) - 1
        H = take(V, l)[1]
        Z0 = translate((H[m][1:],) + H[m + 1 :], t, 1)
        clone = H[: m + 1] + (((t, ()),) + Z0[0],) + Z0[1:]
        need(fill(V, l, clone) == T, "copied clone")
        T = V
    else:
        need(V == T, "copied prefix")
    while True:
        G = take(S, l)[1]
        A = synthetic(G, s)
        g = d.shortest(A)
        if not g:
            break
        need(g[0] >= s, "premature controller")
        Anew, trace = apply(A, g)
        if g[3] < len(A) - 1 or trace[:2] in (("cross", "keep"), ("gap", "keep")):
            Tnew, tr2 = apply(synthetic(take(T, l)[1], s), g)
            need(trace == tr2, "different prefix move")
            S = fill(S, l, native(Anew, s))
            T = fill(T, l, native(Tnew, s))
        else:
            # 在停止列投影。真实后体由逐列延长的直接返回搬回。
            a, w, h, _z, v, f = g
            need(
                v == a + w and h[:-1] and not any(A[v][a + 1 :]),
                "indirect terminal return",
            )
            need(trace[:2] == ("direct", "minimal"), "nonminimal terminal return")
            pre = take(T, l)[1][: len(G)]
            C, tr2 = apply(synthetic(pre, s), g)
            # 头后还有非空体，第一轮必须留。仅截到头时的旧锚修正
            # 可以改变“留/短”，此处只需准确回投并比较到 f。
            need(
                tr2[0] == "direct" and tr2[2] == "paste", "early difference at new head"
            )
            S = fill(S, l, native(Anew, s))
            T = opening(S, Z)
            target = take(T, l)[1][: f + 1 - s]
            need(native(C, s)[: f + 1 - s] == target, "shortened head")
        need(opening(S, Z) == T, "different transported prefix")
    need(S == expose(L, l - 1), "inner upper")
    need(compatible(S, T), "inner lower")


def high_ledger(P, F, G, q, u):
    """在第一份和第二份上核对额外行组只在同父段中出现，且由下一枚饱和高价抹去。"""
    k = len(P.parents[q])
    w = u - q
    packet = P.names[u][k:]
    need(k >= 1 and packet and packet[0] == q and P.mark[q] < 0, "high packet")
    need(
        F.parents[u] == P.parents[u] and F.names[u] == P.names[u] and F.mark[u] < 0,
        "high seam",
    )
    need(F.active(u, k) and F.price(u, k) == F.K(q), "seam price")

    def shift(z):
        return z if z < q else z + w

    for j in range(q + 1, F.N):
        t = shift(j)
        a = F.parents[j]
        names = F.names[j]
        expected = tuple(shift(p) for p in a)
        labels = tuple(shift(p) for p in names)
        if q in names:
            need(
                names[k] == q and F.active(j, k) and F.price(j, k) == F.K(q),
                "old packet price",
            )
            expected = expected[:k] + (expected[k],) * len(packet) + expected[k:]
            labels = labels[:k] + packet + labels[k:]
            need(
                G.active(t, k + len(packet)) and G.price(t, k + len(packet)) == G.K(u),
                "new packet price",
            )
        need(
            expected == G.parents[t]
            and labels == G.names[t]
            and shift(F.mark[j]) == G.mark[t],
            "shifted rows",
        )
        need(
            F.width[j] == G.width[t] and (j in F.hidden) == (t in G.hidden),
            "shifted chain",
        )
        need((j in F.main) == (t in G.main), "shifted owner")
        if j in F.main:
            _, full, end = F.rate(j)
            if F.mark[j] == q:
                need(full, "earlier unsaturated main")
            need(G.rate(t)[1:] == (full, shift(end)), "shifted private extent")
        if j > u and q in names:
            need(len(a) > k + 1, "missing next group")


def guards(P, L, D):
    y = P.y
    u = len(y) - 1
    F = L[-1].owner
    a = P.mark[F]
    M = next(
        (
            j
            for j in reversed(range(F + 1, u))
            if P.parents[j]
            and P.parents[j][0] == F
            and P.mark[j] == a
            and P.end[j] == P.N
        ),
        -1,
    )
    need(M > F, "terminal packet")
    l = len(L) - 1
    chain = tuple(z.owner for z in L[1:])
    need(
        l
        and chain[-1] == F
        and F in P.main
        and (u not in P.hidden or P.mark[u] >= 0)
        and len(P.parents[u]) >= 2,
        "pattern",
    )
    high = P.mark[u] >= 0
    q = P.mark[u] if high else P.parents[u][-1]
    d0 = len(P.parents[q]) if high else len(P.parents[u]) - 1
    need(
        P.mark[M] == a
        and P.parents[M][:2] == (F, a)
        and P.parents[M][-1] == a
        and not P.active(M, 0),
        "secondary",
    )
    first = u
    if high:
        while first > M + 1 and P.width[first - 1] == P.width[first] + 1:
            first -= 1
    links = u - first + 1
    if first == M + 1:
        need(
            P.parents[first][0] == M
            and q <= a
            and (P.parents[first][1] < a or d0 == 1),
            "alias",
        )
    else:
        need(P.end[M] == P.N and first in L[-1].positions and q < a, "exposed terminal")
        need(len(P.parents[M + 1]) > 1 and P.parents[M + 1][1] < a, "earlier head")
    need(not P.active(u, 0), "bottom")
    _price, full, k = P.rate(F)
    need(not full and k == P.N, "event")
    need(d0 <= len(P.parents[q]) and P.names[q][:d0] == P.names[u][:d0], "common rows")
    need(all(P.parents[z] and P.parents[z][0] >= q for z in range(q + 1, P.N)), "root")
    need(q not in P.main or P.rate(q)[1], "root saturated")
    j = next((i for i, z in enumerate(L) if q in z.positions), l)
    need(j < l and not (j and q == L[j].positions[0]), "placeholder")
    r = L[j].mp[q]
    need(price_seq(P, chain[:j], q, d0) == price_seq(P, chain[:l], u, d0), "width")
    h = wy.peak(wy.encode(P.y, check=False)[-1])
    if high:
        need(q < a and h == wy.extend((), q, 1) and P.width[u] == 1, "high")
        need(P.rate(P.cover[u][q])[1], "high saturation")
    else:
        need(wy.degree(h) == 0, "ordinary")
    if P.mark[q] >= 0:
        need(h < wy.extend((), P.mark[q], 1), "before high")
    for i in range(l):
        f = L[i + 1].owner
        z, site = carrier(P, L[i], f)
        mp = L[i].mp
        need(P.mark[z] < 0 or z == f, "holder role")
        K = P.parents[z]
        p = K[-1]
        prices = price_seq(P, chain[:i], z, len(K))
        need(prices[-1] == P.rate(f)[0], "carrier")
        cap = L[i].pre[-1][-1][1]
        lo = take(bottom(expose(L, i)), i)[1][-1][-1][1]
        for t in range(len(K) - 2, -1, -1):
            if K[t] != p:
                break
            h = P._attach(((p, prices[t]),), mp[site], mp)[0][1]
            if lo <= h < cap:
                need(not high and l == 1 and i == j == 0, "early absorption")
                first_lower = D[0].pre[-1][-1][1]
                need(h < first_lower < cap, "unstable absorption")
                T0, C0 = expose(L, 0), expose(D, 0)
                need(
                    compatible(T0, C0) and C0 < opening(T0, C0, True),
                    "first lower bound",
                )
    if high:
        A = D
        P1 = Projection(wy.step(y, 1, check=False), check=False)
        P1.raw()
        P2, follow = peel(wy.step(y, 2, check=False), limit=l)
        high_ledger(P, P1, P2, q, u)
    else:
        _P0, A = peel(wy.step(y, 0, check=False), limit=j)
        follow = D
    Z = expose(A, j)
    T = expose(L, l - 1)
    C = expose(follow, l - 1)
    need(path(T)[2:] == (r, j), "visible")
    need(compatible(T, C), "one")
    need(opening(T, Z, True) == C, "head")
    if len(L[-1].pre) > 1 or links > 1:
        verify_prefix(L, follow, Z, first == M + 1, links)
    for H in [A[j], L[j], D[j]]:
        B = synthetic(H.pre, H.start)
        need(
            all(
                H.pre[b - H.start] and H.pre[b - H.start][0][0] >= r
                for b in range(r + 1, len(B))
            ),
            "zero roots",
        )
        need(
            all(
                B[b][r] > d.ONE for b in range(r + 1, len(B)) if not any(B[b][r + 1 :])
            ),
            "strong",
        )
    return j


def check(y):
    """逐层核对这一枚极限点。成功时返回上端、首支、首支覆盖下标和全部搬移类别。"""
    y = tuple(y)
    need(len(y) >= 4 and y < Y_TOP and wy.standard(y), "source")
    P, L = peel(y)
    u = P.N - 1
    l = len(L) - 1
    need(l >= 1 and L[-1].owner <= u - 2, "terminal branch")
    _P1, A = peel(wy.step(y, 1, check=False), limit=l)
    need(len(A) == len(L), "depth")
    j = guards(P, L, A)
    warm = None
    if P.mark[u] >= 0:
        warm = qp.normalize(A[0].pre, True)
        _, A = peel(wy.step(y, 2, check=False), limit=l)
        need(len(A) == len(L), "second depth")
    T = expose(L, l - 1)
    D = expose(A, l - 1)
    need(j == path(T)[3], "root scope")
    history = []
    for i in reversed(range(l)):
        need(T == expose(L, i), "upper precondition")
        need(D == expose(A, i), "lower precondition")
        T, D = chain(T, D, i, history)
    need(T == qp.normalize(L[0].pre, True), "upper normal form")
    need(D == qp.normalize(A[0].pre, True), "lower normal form")
    need(bt_step(T, 0) <= D < T and D < opening(T, D), "window")
    need(emb.bt_standard(T) and emb.bt_standard(D), "native standardness")
    if warm is not None:
        need(bt_step(T, 0) <= warm < T and opening(T, warm) == D, "first high branch")
        need(emb.bt_standard(warm), "first high output")
        D = warm
    return AliasTrace(y, T, D, cover(T, D)[0], tuple(history))


if __name__ == "__main__":
    import sys

    for term in sys.argv[1:]:
        source = tuple(int(x) for x in term.replace("，", ",").split(","))
        try:
            out = check(source)
        except (Unsupported, ValueError) as err:
            print(term, "未通过局部条件", err)
        else:
            print(term, "→", show_bt(out.upper))
            print("第一支", show_bt(out.first))
            print("最小覆盖下标", out.first_cover, "水平搬移步数", len(out.rewrites))
