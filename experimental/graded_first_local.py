"""故意把原生上界抬高，在 Y 自身的次行结构中核对第一次越界。

不用换侧，不在失败词或局部试写上调用较小头的跨侧解释。
"""

from collections import Counter
from dataclasses import replace
from random import Random
from full import weak_y as w
from . import graded_gate as gg, graded_letters as g
from .graded_origin import Trace, paid
from .graded_frontier import divide, rest, width
from .graded_shift import clip
from .graded_old_limit import stop
from .graded_scope import Scope
from .graded_trial_cut import Cut
from .graded_seam import matching
from .graded_successor import moved_successor, good


def move(r, q, d):
    """公共表 2,3,... 同时插 d 个号。价内真外名也按这个表移动。"""

    def num(p):
        return p + d if p >= q else p

    def series(f):
        return g.Packet(tuple(tree(t) for t in f.kids), f.v)

    def tree(t):
        tip = t.tip
        if tip == g.DELTA.kids[0].tip or tip.k // 2 < q:
            return t
        if tip.k % 2:
            e, h = tip.core
            core = (tuple((num(p), series(v)) for p, v in e), tuple(tree(z) for z in h))
        else:
            core = tuple(
                replace(a, name=series(a.name)) if isinstance(a, g.yy.Weak) else a
                for a in tip.core
            )
        return g.Tree(g.Tip(2 * num(tip.k // 2) + tip.k % 2, core), series(t.low))

    return series(r)


def interval(t, i, end=None):
    y = t.a.y
    if end is None:
        end = g._stop(y, i + 1, y[i])
    return g.ypacket(y, t.A, i + 1, end, y[i], tuple(range(2, i + 1)))


def high(rows, i, s):
    out = []
    for t in rows.kids:
        if t.tip.k != 2 * i + 1:
            break
        V = (g.EMPTY, g.EMPTY)
        for p, h in t.tip.core[0]:
            if p != i:
                break
            V = g.fee_add(V, (h,))
        if not g.fee_less(s, V):
            break
        out.append(t)
    return g.Packet(tuple(out))


def sign(h, x):
    """费用末部是否达到早号 x 的最低 K。"""
    return g.packets(False, g.split(h)[1], g.highest(x - 1))


def port(T, s):
    for p, h, V in paid(T):
        if V == s:
            return False
        if g.fee_less(s, V):
            for j, f in enumerate(s):
                b = sign(f, p)
                if b > 0:
                    return True
                if b == 0:
                    tail = s[j + 1 :]
                    return len(tail) > 1 or bool(
                        tail and (tail[0] == g.EMPTY or g.split(tail[0])[1] != g.EMPTY)
                    )
            return False
    return True


def reversed_projection(t, q, z, X, c):
    A = t.A
    d = z - q
    C = max(A[z][q:])
    for v in range(z, X):
        r = v - d
        if not (
            r in A.mark
            and A.mark[r] < q
            and A.orig[r] > C
            and (r == q or A[r][q] >= g.P)
        ):
            continue
        if r not in t.T or v not in t.T:
            continue
        assert v in A.mark and A.mark[r] == A.mark[v] and A.orig[r] == A.orig[v]
        R = g.amount(t.a.y, A, r, tuple(range(2, r)))
        S = g.amount(t.a.y, A, v, tuple(range(2, v)))
        assert gg.compare(clip(R, q), clip(S, z)) <= 0, ("projection", r, v, R, S)
        c["projection"] += 1
        c["projection_cut"] += int(clip(R, q) != R or clip(S, z) != S)
        c["later_source"] += int(r > q)
        c["long"] += int(len(R) > 1 or len(S) > 1)
        f = r + 1
        c["private_source"] += int(f in A.owner and f not in A.plus and A.owner[f] == r)
        if v + 1 == X:
            c["first_at_X"] += 1


def relay_path(t, q, z, pre, s, c):
    """按实际父追 G 的路径，允许 T 在最高首件之后跳过一次。"""
    v = pre[-1][0]
    u = v
    while u > q:
        Gross = rest(gg.gate_charge(t.a.R[u], t.a.rate), s)
        assert Gross and Gross[0][0] >= q
        Real = rest(t.T[u], s)
        p = Real[0][0] if Real else -1
        c["steps"] += 1
        if p != Gross[0][0]:
            assert u == v and u in t.A.mark and stop(t, u) == s
            assert any(
                parent == Gross[0][0] and W == s for parent, _, W in paid(t.T[u])
            )
            c["skipped"] += 1
            c["skipped_nonempty"] += int(p >= 0)
        u = Gross[0][0]
    assert u == q
    if q > 2 and q in t.A.mark:
        S = stop(t, q)
        assert S is None or g.fee_less(s, S)


def audit(h, q, z, X, c):
    """X 是第一处失败，h 允许在它以后还有真正的后文。"""
    y = (1, 2) + h
    t = Trace(h)
    A = t.A
    d = z - q
    assert z < X <= z + d and gg.largest(A, z) == q
    assert A[z + 1][z] >= g.P
    if q > 2 and q not in t.T or z not in t.T:
        c["elsewhere"] += 1
        return
    reversed_projection(t, q, z, X, c)
    pre = divide(gg.gate_charge(t.a.R[z], t.a.rate), q)[0]
    raw, U = divide(t.T[z], q)
    V = t.T.get(q, ())
    assert pre == raw
    s = width(pre)
    relay_path(t, q, z, pre, s, c)
    assert U == rest(V, s), ("nonmatching", s, U, rest(V, s))
    l = any(sign(b, q) >= 0 for b in s)
    direct = not l and port(V, s)
    F = next(
        k for k in range(q + 1, z + 1) if (k == z or A[z][k]) and t.a.R[k][0][1] == q
    )
    m = next((a for a in matching(t, q, F) if a[3] == s and a[-1] == z), None)
    assert direct == (m is not None), ("port", q, z, F)
    sup = y[:z] + (y[z] + 1,)
    assert good(sup, q)
    star = moved_successor(y, q, z)
    assert good(star, z)
    plus = Trace(sup[2:])
    image = Trace(star[2:])
    assert plus.T.get(q, ()) == V, ("rise q", q, z)
    assert image.T[z] == t.T[z], ("rise z", q, z)
    S = interval(plus, q)
    W = interval(image, z)
    M = interval(t, q)
    N = interval(t, z)
    assert W == move(S, q - 2, d), ("rise", q, z)
    assert g.packets(False, S, M) > 0 and g.packets(False, N, W) >= 0, ("order", q, z)
    if direct:
        assert m[5] == m[6]
        assert high(S, q - 2, s) == S
        assert Cut(False, q - 2, s, Counter())(S.kids) == (S.kids, False)
        Q = high(M, q - 2, s)
        Z = high(N, z - 2, s)
        assert g.packets(False, Z, W) >= 0 and g.packets(False, S, Q) > 0
        b = Cut(False, z - 2, s, c)(Z.kids)[0]
        assert g.packets(False, g.Packet(b), move(Q, q - 2, d)) > 0, ("cut", q, z)
        c["direct"] += 1
        c["private"] += int(F < z)
    else:
        assert g.packets(False, N, move(M, q - 2, d)) > 0, ("body", q, z)
        c["late" if l else "row"] += 1
    c["tested"] += 1
    c["root"] += int(q == 2)
    c["adjacent"] += int(z == q + 1)
    c["first"] += int(X == z + 1)
    c["end"] += int(X == z + d)
    c["after"] += int(X + 1 < len(y))
    c["not_global"] += int(not good(sup, 2))
    c["star_not_global"] += int(not good(star, 2))


def active(y, X):
    """所有到 X 以前仍相等的返回。包括较短期和非最大根。"""
    A, P = w._unpack(y[:X] + (1,), False)
    out = []
    for z in range(3, X):
        for q in range(2, z):
            if A[z][:q] != A[q]:
                continue
            d = z - q
            if all(A[r] == w._copy(P, A, A[r - d], q, d) for r in range(z + 1, X)):
                B = w._save(P, w._copy(P, A, A[X - d], q, d))
                out.append((d, -z, B, q, z))
    return A, out


def more(y, rate, rng):
    for k in range(rate):
        p = rng.choice([u for u in y[3:] if u <= y[-1]])
        jump = rng.choice([1, 3, 4, 5]) if k % 3 else rng.choice([4, 5, 7])
        last = y[-1]
        bound = last + min(5, rng.randrange(3, 10))
        nxt = rng.choice(
            (last, last + jump, last + 1, last + 3, last + 4, p, p + 3, p + 4, bound)
        )
        y += (nxt,)
    return y


def trial(y, rng, depth, c):
    # 有意改变 X 的数值及其以后的位置，但在 X 以前保留真表。
    X = len(y)
    A, points = active(y, X)
    if not points:
        return
    for _, _, b, q, z in points:
        if q != gg.largest(A, z) or A[z][q] < g.P or A[z][2] < g.P:
            continue
        for delta in (1, rng.randint(2, 7)):
            m = b + delta
            d, neg, b0, i, v = min(p for p in points if p[2] < m)
            if (i, v) != (q, z):
                continue
            assert gg.largest(A, v) == i and X <= v + d, ("period", y, i, v, d, X)
            c["crossed"] += sum(X > u + t and m > p for t, a, p, j, u in points)
            success = y + (m,)
            for n in (0, rng.randint(1, depth)):
                y1 = more(success, n, rng)
                h = y1[2:]
                try:
                    w._unpack(y1 + (1,), False, adaptive=True)
                except w._Compress:
                    c["long_profile"] += 1
                    continue
                try:
                    body = g.yread(h)
                    Scope().apply(body)
                    if g.ywrite(body) != h:
                        c["not_rewritten"] += 1
                        continue
                except (
                    ValueError,
                    IndexError,
                    KeyError,
                    StopIteration,
                    ArithmeticError,
                    RuntimeError,
                    AssertionError,
                ):
                    c["not_local"] += 1
                    continue
                c["raised"] += int(delta > 1)
                try:
                    audit(h, q, z, X, c)
                except Exception:
                    print("failed", h, q, z, X, c, flush=True)
                    raise


def tests(first=11, n=500, seed=158, depth=6):
    from . import bridge_audit as bridge

    c = Counter()
    rng = Random(seed)
    for h in bridge.heads(first, n, seed, 17):
        y = (1, 2) + h
        trial(y, rng, depth, c)
        c["prefixes"] += 1
    return c


if __name__ == "__main__":
    import sys

    print(tests(*map(int, sys.argv[1:])))
