"""在最低档以前的实表上核实每个高付款点的真实来源、未开放同出口和保护界。

两类输入。Y 从相对数字独立取样，BT 取长内价和真实下支后作交叉检查。
"""

from collections import Counter, defaultdict
from low.native_bt import _key, _copy, _word
from full import template_self as ts, weak_y as w
from . import (
    graded_static as st,
    graded_letters as g,
    graded_letters_caps as cap,
    graded_named as names,
)
from . import pulse_caps as pc, graded_coordinates as co, graded_gate as gg
from .graded_allocate import path_of
from .graded_origin import Trace
from .graded_old_limit import stop as Ybound, first_at_least
from .graded_seam import matching
from .graded_frontier import width, divide
from . import graded_frontier as frr
from .move_caps import _first


def rest(r, Q):
    D = ()
    for j, (p, b) in enumerate(r):
        D = pc.raise_grade(D, b)
        if D > Q:
            return r[j:]
    return ()


def canonical(c, z, path):
    """在同一条次行链上给两裸以后的付款父及各高度中的外名编号。"""
    start = min(2, next((i for i, (u, b) in enumerate(c) if b), len(c)))
    rank = {s: j for j, s in enumerate(path)}
    return tuple(
        (rank[p], co.remap(pc.price(b, z), rank.__getitem__)) for p, b in c[start:]
    )


def body(t, q, path):
    rank = {s: j for j, s in enumerate(path)}
    return co.remap(_key(t, q), rank.__getitem__)


def bhigh(t, q):
    return t[: pc._high(t, 0, q, pc.SINGLE, q + 1)]


def shorttree(r, m):
    """单独办理一份原公用头以下的低接，头本身暂用一枚首裸阻止重复办理。"""
    T = g.get(False, False).tree(g.Tree(r), m)
    z = r.k // 2 + 1
    S = tuple(range(z))
    out = []
    g.put_b(out, z, z - 1, S, T)
    if out[0][0][1]:
        out[0] = ((z - 1, ()),) + out[0]
    prev = tuple(S[: i + 1] for i in S)
    un = st.low(tuple(out), True, prev)
    return canonical(un[0], z, S), body(bhigh(un[1:], z), z, S)


def getreal(trace):
    y = trace.a.y
    A = trace.A
    A.fees = {}
    origin = {}
    index = defaultdict(list)
    for j in trace.T:
        if j + 1 == len(A) or A[j + 1][j] < g.B:
            continue
        p = path_of(A, j)
        t = g.ychild(y, A, j, g._stop(y, j + 1, y[j]), p)
        v = shorttree(t.tip, len(ts.leaves(False, trace.a.h)))
        index[v].append(j)
        origin[j] = v
    return origin, index


def raw(h):
    T = g.yread(h)
    f = g.get(False, False)
    return g._decode(g.bwrite(tuple(f.tree(r, len(ts.leaves(False, h))) for r in T)))


def seq(t, old=(), paths=(), depth=0):
    """访问当前可见栈上的各个公用位置，含任意深的真内价。"""
    for i, c in enumerate(t):
        z = len(paths)
        paths = st.append(paths, c) if z else names.ROOT
        H = t[i + 1 : st._end(t, i + 1, z)]
        old += ((c, H, depth),)
        if z and paths[z]:
            yield z, old, paths
        for p, h in c:
            if h:
                yield from seq(h, old, paths, depth + 1)


def visible(t, q, k):
    """q 的第 k 棵实际露出直接孩子，从 0 起计，私段与隐藏入口不占名次。"""
    y, a = t.a.y, t.A
    f = a.stop.get(q, q + 1)
    while f < len(y) and y[f] > y[q]:
        if f in a.omit:
            f = a.stop[f]
            continue
        if k == 0:
            return f
        f = g._stop(y, f + 1, y[f])
        k -= 1
    return None


def actual_edges(t, old, paths, z, P):
    """同时核对第一裸的角色和高直接孩子在原生高段内的序号。"""
    for j, vtx in enumerate(paths[z][1:], 1):
        W = P[j]
        C, H, depth = old[vtx]
        if W not in t.T:
            return False
        # 高头由低片压成 ε 名或装入私价时，首裸可以换挂点，
        # 但它不能因此长成一根给同一父至少两裸的直接高枝。
        if not C[0][1] and (len(C) < 2 or C[1][0] != C[0][0]):
            if t.a.R[W][0][1] == t.a.R[W][1][1]:
                return False
            continue
        q = paths[z][j - 1]
        Q = P[j - 1]
        cq, Hq, dq = old[q]
        assert q == C[0][0] and dq == depth
        k = sum(v[0][0] == q for v in Hq[: vtx - q - 1])
        F = visible(t, Q, k)
        if F is None:
            return False
        if st.low_gate(C, vtx, cq) is None:
            if W != F:
                return False
        elif (
            F not in t.T or W != visible(t, F, 0) or t.T[W] != ((F, g.EMPTY),) + t.T[F]
        ):
            return False
    return True


def controls(t, z, old, paths, Z, c):
    """同时查首个 ≥Q 已到的实父，已用尽的转空也参加。"""
    C, H, depth = old[z]
    T = t.T
    A = t.A
    S = path_of(A, Z) + (Z,) if Z is not None else ()
    for j, ((p, h), Q) in enumerate(zip(C, pc.weights(C, z))):
        if Q <= pc.BASE or j + 1 < len(C) and C[j + 1][0] == p:
            continue
        r = C[j + 1][0] if j + 1 < len(C) else -1
        U = cap.data(C[j + 1 :], z)
        u = p
        while u > r:
            dr = rest(cap.data(old[u][0], u), Q)
            target = dr[0][0] if dr else -1
            if target == r:
                assert U <= dr, ("path", u, z, j)
                c["transitions"] += 1
                if r < 0:
                    c["empty"] += 1
                break
            assert target > r
            u = target
        x = p
        while x > r:
            X = S[paths[z].index(x)] if S else None
            Cx, Hx, dx = old[x]
            assert paths[x] and Hx and Hx[0][0][0] == x, ("entry", z, j, x)
            assert pc._force(Hx[0], x, x + 1) >= Q, ("ceiling", z, j, x)
            gx = st.line(Cx, x)
            assert not gx.mark or gx.mark[1] >= Q
            D = rest(cap.data(Cx, x), Q)
            if U == D:
                late = not all(cap.earlier(h0, x) for h0 in Q)
                noport = late or (
                    st.port(Cx, x, Q) is None and (not gx.mark or gx.mark[1] != Q)
                )
                if noport:
                    assert _key(H, z) < _key(Hx, x), ("bad_exit", z, j, x, H, Hx)
                    c["oldexit"] += 1
                    if dx < depth:
                        c["vertical"] += 1
                    if x < p:
                        c["passed"] += 1
                    if Z is not None:
                        W, R = T[Z], T.get(X, ())
                        P0, U0 = divide(W, X)
                        s0 = width(P0)
                        assert frr.rest(R, s0) == U0, ("rawexit", z, Z, x, X)
                        u = P0[-1][0]
                        while u > X:
                            u = first_at_least(T[u], s0)
                        assert u == X, ("rawpath", z, Z, x, X)
                        b = Ybound(t, Z)
                        if b is None or g.fee_less(s0, b):
                            assert A[Z][:X] == A[X], ("return", z, Z, x, X)
                            C0 = max(A[Z][X:])
                            b0 = A[Z][X]
                            assert C0 < t.a.pr[X].take(t.a.pr[X].mass(b0) + 1)[0]
                            assert (w.root(b0) == X) == late, ("late", z, Z, x, X)
                            c["late" if late else "old"] += 1
                            if gg.largest(A, Z) != X:
                                c["nonmax"] += 1
                        else:
                            c["immediate"] += 1
                        if dx < depth:
                            c["active_vertical"] += 1
                elif (
                    Q > pc.BASE
                    and p == x
                    and C[0][0] == x
                    and st.port(Cx, x, Q) is not None
                    and Z is not None
                ):
                    i0 = next(
                        (
                            u
                            for u in range(X + 1, Z + 1)
                            if (u == Z or A[Z][u]) and t.a.R[u][0][1] == X
                        ),
                        None,
                    )
                    e = T[Z]
                    s0 = width(divide(e, X)[0])
                    m = next(
                        (v for v in matching(t, X, i0) if v[3] == s0 and v[-1] == Z),
                        None,
                    )
                    assert m is not None, ("gate", x, z, X, Z)
                    if pc._high(Hx, 0, x, Q, x + 1) == z - x - 1:
                        assert gg.largest(A, Z) == X, ("first gate", x, z, X, Z)
                        c["first_gate"] += 1
                    c["gate"] += 1
            x = next((a for (a, b), s in zip(Cx, pc.weights(Cx, x)) if s >= Q), -1)


def low_bounds(t, z, old, paths, matches, index, c):
    C, H, depth = old[z]
    for k in (1, 2):
        if len(C) <= k or any(h for _, h in C[:k]) or C[k][0] >= C[k - 1][0]:
            continue
        W = ((),) * k
        p = C[k - 1][0]
        r = C[k][0]
        U = cap.data(C[k:], z)
        x = p
        while x > r:
            D = rest(cap.data(old[x][0], x), W)
            assert D
            if D[0][0] == r:
                break
            x = D[0][0]
        assert U <= D
        if U != D:
            continue
        key = "one" if k == 1 else "two"
        c[key] += 1
        X, bodyX, sub = old[x]
        assert paths[x] and _key(bhigh(H, z), z) <= _key(bhigh(bodyX, x), x)
        if k == 2:
            assert _key(bhigh(H, z), z) < _key(bhigh(bodyX, x), x)
        if depth != sub:
            c[key + "_vertical"] += 1
        if not matches:
            continue
        if k == 2:
            for Z in matches:
                Y = path_of(t.A, Z)[paths[z].index(x)]
                assert t.A[Z][:Y] == t.A[Y] and t.A[Z][Y] == g.B
            c["two_lift"] += 1
        else:
            s = canonical(X, x, paths[x][:-1]), body(bhigh(bodyX, x), x, paths[x][:-1])
            X0 = index[s]
            assert X0
            if any(
                Y < Z and t.A[Z][Y] == g.L and t.A[Z][:Y] == t.A[Y]
                for Y in X0
                for Z in matches
            ):
                c["one_lift"] += 1
            elif set(X0).intersection(matches):
                c["one_repeat"] += 1
            else:
                if any(
                    t.a.R[Y][0][1] == t.a.R[Z][0][1]
                    and t.A[Y][:-1] == t.A[Z][: Y - 1]
                    and t.a.y[Y] == t.a.y[Z]
                    for Y in X0
                    for Z in matches
                    if Y < Z
                ):
                    c["one_sibling"] += 1
                else:
                    c["one_heads"] += 1


def doors(t, x, old, paths, c):
    """核对门的未补首截、补齐后的固定性和直接投影。"""
    C, H, depth = old[x]
    if not bhigh(H, x):
        return
    gx = st.line(C, x)
    data = (C,) + H
    for s in st.local_list(data, 0, x):
        R = st.port(C, x, s)
        if R is None or not gx.mark and cap.pure_top(data, 0, x, gx) == s:
            continue
        k = pc._high(H, 0, x, s, x + 1)
        high = H[:k]
        fixed = st.cover(high, x, s, paths)
        assert fixed == high, ("fixed", x, s)
        c["fixed"] += 1
        if cap.cutthrough(high, x, s) != high:
            c["close"] += 1
        if k == len(H) or H[k] != cap.target(s, x, R, x, x + 1 + k):
            continue
        y = x + 1 + k
        V = H[k + 1 : pc._high(H, k + 1, y, s, x + 1)]
        pre = cap.cutthrough(high, x, s)
        end = cap.cutthrough(V, y, s)
        P, seen = _first(_copy(V, y, x + 1 - y), x)
        assert _key(end, y) <= _key(pre, x), ("cut", x, s)
        assert st.cover(st.close(P, paths), x, s, paths) <= high, ("charge", x, s)
        c["protect"] += 1
        if V:
            c["nonempty"] += 1
        if seen:
            c["firstold"] += 1
        if depth:
            c["innerprotect"] += 1


def audit(h, c):
    """全价额和整个高子树按次行支撑同时匹配，禁止将不同原位置拼成一条链。"""
    t = Trace(h)
    T0 = raw(h)
    T = ((),) + st.low(T0[1:], True)
    origin, index = getreal(t)
    c["changed"] += int(T0 != T)
    A = t.A
    doors(t, 0, (((), T[1:], 0),), ((0,),), c)
    for z, old, paths in seq(T):
        C, H, depth = old[z]
        if not bhigh(H, z):
            low_bounds(t, z, old, paths, (), index, c)
            controls(t, z, old, paths, None, c)
            continue
        seen = {}
        for q in paths[z]:
            if not q:
                continue
            Cq, Hq, _ = old[q]
            if not bhigh(Hq, q):
                continue
            seen[q] = (
                canonical(Cq, q, paths[q][:-1]),
                body(bhigh(Hq, q), q, paths[q][:-1]),
            )
        locs = index[seen[z]]
        matches = []
        for i in locs:
            P = path_of(A, i) + (i,)
            if len(P) != len(paths[z]):
                continue
            if all(
                origin.get(P[k]) == seen[q] for k, q in enumerate(paths[z]) if q in seen
            ):
                if not actual_edges(t, old, paths, z, P):
                    c["edge_reject"] += 1
                    continue
                matches.append(i)
        assert matches, ("unsupported", z)
        low_bounds(t, z, old, paths, matches, index, c)
        for k, i in enumerate(matches):
            # 每次验证一整条链。另一份同头原件若也通过实边核对，
            # 仍独立验算，但物理查询只计一次。
            controls(
                t,
                z,
                old,
                paths,
                i if pc._force(H[0], z, z + 1) > pc.BASE else None,
                c if k == 0 else Counter(),
            )
        doors(t, z, old, paths, c)
        c["high"] += 1
        if len(matches) > 1:
            c["multi"] += 1
        if depth:
            c["deep"] += 1


def from_bt(d, n, seed, mode, limit=54):
    from . import graded_support as sup, graded_letters_checks as grc

    for t in (sup.cases if mode == "inside" else grc.corpus)(d, n, seed):
        if (
            any(c == ((0, ()),) or c == ((0, ()), (0, ())) for c in t)
            or not all(t[1:])
            or len(tuple(_word(t))) > limit
        ):
            continue
        h = sup.canonical(True, g._encode(t))
        if not ts.stable(True, h):
            continue
        z = g._decode(h)
        pre = st.upper(z)
        post = ((),) + st.low(pre[1:])
        F = g.get(True, False)
        nodes = g.bread(g._encode(post))
        y = g.ywrite(tuple(F.tree(k, len(ts.leaves(True, h))) for k in nodes))
        assert ts.py.internal((1, 2) + y)
        assert raw(y) == post and ((),) + st.low(post[1:], True) == pre
        yield y


def tests(mode="y", d=10, n=300, seed=198):
    if mode not in ("y", "inside", "branches"):
        raise ValueError(mode)
    source = (
        (h for h in gg.samples(d, n, seed) if not ts.leaves(False, h))
        if mode == "y"
        else from_bt(d, n, seed, mode)
    )
    c = Counter()
    for h in source:
        try:
            audit(h, c)
        except Exception:
            print("failure", h, flush=True)
            raise
        c["terms"] += 1
    return c


if __name__ == "__main__":
    import sys

    print(tests(sys.argv[1], *map(int, sys.argv[2:])))
