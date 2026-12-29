"""从公式独立生成首截保护的三族原项及末数加一的反例。

包根可用 python3 -B -m experimental.audit_gate_families，或设 PYTHONPATH 为包目录。
family 的 n=m=0 为有限高段的例子，n>0 为重复低片，m>0 为重数改变的嵌套。
私段用普通 Y 值表示。只用有限 ε 叶的康托尔式重装 BT 普通价。
"""

from collections import Counter
from itertools import pairwise
from math import comb

from experimental import graded_first_local as local
from experimental import graded_last_atom as first
from experimental import graded_letters as g
from experimental import graded_static as ph
from experimental import physical_reverse_checks as rev
from experimental.graded_origin import Trace
from experimental.graded_trial_cut import Cut
from experimental.graded_typed_cut import Cut as PaidCut
from experimental.physical_image import supports
from full import graft_y, ordinal_y
from full import template_self as ts
from full import weak_y as wy
from low.native_bt import _copy, show_bt


def triples(m):
    return tuple(90 * i + j for i in range(m) for j in (78, 116, 130))


def weak(z, value, start):
    """用外层真实号挂起一份已给的 BT 普通值。"""
    return tuple(g.bare(z) if not col else _copy((col,), 0, start)[0] for col in value)


def atom_order(bt, f):
    ops = g.tw if bt else g.yy
    for name in ops.names(ts.raw(bt, f)):
        for e in ts.ep.leaves(ts.ep.cnf(name, ts.side(bt))):
            yield ts.index(bt, e)


def small(m, hi=1, lo=0):
    """两份 E 一份 e，另一端 m+1 份 E 一份 e。"""
    assert m >= 1 and hi > lo >= 0

    def tail(r, i):
        return (r + 1,) + (r + 3,) * (i + 1)

    f = (
        (4, 11, 16)
        + tail(16, hi)
        + (15, 22, 9, 26, 41)
        + tail(41, hi)
        + (40,)
        + triples(m)
        + tail(26 + 90 * m, lo)
    )
    E, e = (ts.epsilon(True, i) for i in (hi, lo))

    def J(z):
        return (g.bare(z, z),) * 2 + weak(z, E, z + 3)

    def C(z, j):
        end = weak(z + 1, e, z + 2) if j == 1 else (((z + 1, C(z + 2, j - 1)),),)
        return (((z, ()), (0, J(z + 1))),) + end

    b = ((), ((0, J(1)),), ((1, C(2, m)),))
    return f, b


def check_small(m, hi, lo):
    f, b = small(m, hi, lo)
    h = g._encode(b)
    assert g.bt_standard(b) and ts.stable(False, f)
    assert tuple(atom_order(False, f)) == (hi, hi, lo)
    assert tuple(atom_order(True, h)) == (hi,) * (m + 1) + (lo,)
    assert g.get(False).head(f) == h and g.get(True).head(h) == f
    for i in (lo, hi):
        u = first.cut(False, f, ts.epsilon(False, i))
        v = first.cut(True, h, ts.epsilon(True, i))
        assert (u == f) == (v == h) == (i == lo)
        assert g.get(False).head(u) == v and g.get(True).head(v) == u


def frame(m, c, d, h):
    """按保留位置的底树深度直接算数，三次低片另用最低增量 h。"""
    stack, out = [], []
    for v in (4, 11, 16, 15, 22, 9, 26, 41, 40) + triples(m):
        while stack and stack[-1] >= v:
            stack.pop()
        x = v + c + d * len(stack)
        stack.append(v)
        out.append(x)
        if v in (16, 41):
            out.append(x + h)
    out.append(out[-2] + h)
    return tuple(out)


def words(D, t, n, m, values):
    assert D >= t >= 1 and n >= 0 and m >= 0 and not n * m
    assert n or m or D > t
    assert all(wy.standard(x) for x in values)
    assert all(a >= b for a, b in pairwise(values))

    def W(r):
        return tuple(x for v in values for x in graft_y.weak((r,), v))

    if m:
        u = frame(m, 2 * D + 9, D + 3, 4)
        v = frame(m, 2 * D + t + 25, D + 7, 8)
    elif n:
        u = (13 + 2 * D,) + (19 + 3 * D, 23 + 3 * D) * n
        v = (29 + t + 2 * D,) + (39 + t + 3 * D, 47 + t + 3 * D) * n
    else:
        u = v = ()
    y = (1, 2, 4, 8 + D) + u + (8 + t,) + W(13 + t) + (12 + t,)
    z = len(y) - 1
    y += (20 + t + D,) + v + (20 + 2 * t,) + W(29 + 2 * t) + (28 + 2 * t,)
    absolute = (1, D + 2, D + 3, 2, D + 4, 2 * D + 7) + y[2:] if n or m else None
    return y, z, 4 + len(u), absolute


def private_value(values):
    b = ordinal_y.concat(*(ordinal_y.exp_omega(v) for v in values))
    return b if values and values[0] else (1,) + b


def tables(D, t, n, m, values, raised=False, extra=(), pure=False):
    """原表、低接前、低接后。末数加一时只给两张临时表。"""
    b = g.bare

    def flat(values):
        return ts.map_cnf(values, False, lambda e: ts.epsilon(True, ts.index(False, e)))

    B = flat(private_value(values))
    higher = flat(private_value(values + extra)) if extra else B + ((),)

    def L(u, j):
        return (b(u, u),) * j

    def K(u, x):
        return L(u, D - 1) + (b(u, x),)

    def a(u, rise=False):
        return L(u, t - 1) + weak(u, higher if rise else B, u + t)

    def group(x, gap):
        # gap=0 是截到第一个 a，1 是完整的 a,a，2 是升一后的 a†。
        def last(z):
            if pure:
                if gap == 0:
                    return ((x, L(z, t - 1) + (b(z, x),)),)
                if gap == 2:
                    return ((x, L(z, t) + (b(z),)),)
                return ((x, L(z, t)), (x, L(z, t - 1) + (b(z),)))
            return ((x, a(z, gap == 2)),) * (1 + (gap == 1))

        v = x + 1
        if not (m or n):
            return (((x, L(v, D - 1) + (b(v),)),),)
        out = [((x, K(v, x)),) + ((x, L(v, D - 1)),) * (D > 1) + ((x, ()),), b(v, v)]
        if n:
            for i in range(1, n + 1):
                r = v + 2 * i
                out.extend(
                    (
                        b(x + 2, x + 2),
                        ((r, ()),) + (last(r + 1) if i == n else ((x, K(r + 1, x)),)),
                    )
                )
        else:

            def H(z):
                return L(z, 2) + (((z, ()), (x, K(z + 3, x))),)

            def C(z, j):
                tail = (
                    ((z + 1, ()),) + last(z + 2)
                    if j == 1
                    else ((z + 1, C(z + 2, j - 1)),)
                )
                return ((z, ()), (x + 2, H(z + 1))), tail

            out.extend((((x + 2, H(x + 3)),), ((x + 3, C(x + 4, m)),)))
        return tuple(out)

    cut = group(0, 0)
    y = 1 + len(cut)

    if pure:
        R = None if raised else ((),) + group(0, 1)
        U = ((),) + cut + (((0, L(y, t)),),) + group(y, 2 if raised else 1)
        return R, U, U

    def old(x):
        u = x + y
        if raised and extra:
            return group(x, 2) + (((x, a(u, True)),), ((u, ()), (x, a(u + 1)), (x, ())))
        if raised:
            return group(x, 2) + (() if m or n else (((x, a(u, True)),),))
        return group(x, 1) + (((x, a(u)),) * 2, ((u, ()), (x, a(u + 1)), (x, ())))

    front = ((),) + cut + (((0, a(y)),),)
    U = front + old(y)
    T = front + (((y, ()), (0, a(y + 1))),) + old(y + 1)
    R = None if raised else ((),) + old(0)
    return R, U, T


def family(D, t, n=0, m=0, values=(), verbose=False, extra=()):
    assert not m or D >= 3
    y, z, F, absolute = words(D, t, n, m, values)
    d = z - 2
    X = len(y) - 1
    assert X == z + d and local.good(y, 2) and ts.stable(False, y[2:])
    A, P = wy.packed(y + (1,), False)
    assert all(A[j] == wy._copy(P, A, A[j - d], 2, d) for j in range(z + 1, X + 1))
    h = y[:-1] + (y[-1] + 1,)
    assert not local.good(h, 2)
    _, controls = local.active(h, X)
    assert min(c for c in controls if c[2] < h[-1])[3:] == (2, z)
    if m:
        check_small(m, 1, 0)
        check_small(m, 7, 3)
    value = private_value(values)
    a = g.up(t - 1, g.Packet((), value))
    above = g.up(t - 1, g.Packet((), value + (1,)))
    s = (a,)
    c = Counter()
    # 两份材料上的首截和星号试件均先在 Y 本侧比较。
    trace, alt = Trace(y[2:]), Trace(h[2:])
    assert trace.T[F] == ((2, a),) and trace.T[z] == ((F, g.EMPTY), (2, a))
    assert trace.T[F + d] == ((z, a), (z, a))
    assert alt.T[F + d] == ((z, above),)
    if n or m:
        assert trace.T[F - 1][-1] == (2, a)
        assert trace.T[F - 1 + d][-2:] == ((z, a), (z, a))
        assert alt.T[F - 1 + d][-1] == (z, above)
    high = local.high(local.interval(trace, 2), 0, s)
    moved = local.move(high, 0, d)
    before = local.high(local.interval(trace, z), d, s)
    after = local.high(local.interval(alt, z), d, s)
    assert len(high.kids) == 1 and len(before.kids) == 2
    assert g.packets(False, before, moved) > 0 and g.packets(False, after, moved) > 0
    for rule in (Cut, PaidCut):
        assert rule(False, d, s, c)(before.kids) == (moved.kids, True)
        assert rule(False, d, s, c)(after.kids) == (after.kids, False)
    local.audit(h[2:], 2, z, X, c)
    assert c["private"] == c["direct"] == 1
    # 直接按公式检查真实原项和末数加一的临时表，不对临时首截调用换算器。
    examples = [(y, False, ()), (h, True, ())]
    if extra:
        # 同一个失败点。末端再接若干真实副列和低接，先前的收费随之改变。
        assert n or m
        assert extra[0] and all(wy.standard(v) for v in extra)
        assert all(a0 >= b0 for a0, b0 in pairwise(values + extra))
        suffix = tuple(x for v in extra for x in graft_y.weak((h[-1],), v))
        long_case = y[:-1] + suffix + y[-1:]
        assert long_case[: X + 1] == h
        extra_trace = Trace(long_case[2:])
        new_price = g.up(t - 1, g.Packet((), private_value(values + extra)))
        assert g.packets(False, new_price, above) > 0
        assert extra_trace.T[F - 1 + d][-1] == (z, new_price)
        assert extra_trace.T[F + d] == ((z, new_price),)
        assert extra_trace.T[len(long_case) - 1] == (
            (F + d, g.EMPTY),
            (z, a),
            (z, g.EMPTY),
        )
        direct = local.high(local.interval(extra_trace, z), d, s)
        for rule in (Cut, PaidCut):
            lowered, hit = rule(False, d, s, c)(direct.kids)
            assert hit
            assert g.packets(False, moved, g.Packet(lowered)) < 0
            assert g.packets(False, g.Packet(lowered), direct) < 0
        local.audit(long_case[2:], 2, z, X, c)
        examples.append((long_case, True, extra))
        c["continued"] += 1
    for data, raised, more in examples:
        bound = 1 + max(
            (ts.index(False, u) for u in ts.leaves(False, data[2:])), default=-1
        )
        R, U, T = tables(D, t, n, m, values, raised, more)
        assert ((),) + ph.low(U[1:]) == T
        assert ((),) + ph.low(T[1:], True) == U
        Z = g.yread(data[2:])
        local.Scope().apply(Z)
        assert g.ywrite(Z) == data[2:]
        priced = tuple(g.get(False).tree(v, bound) for v in Z)
        assert g._decode(g.bwrite(priced)) == T, (
            D,
            t,
            n,
            m,
            values,
            raised,
            show_bt(T),
            show_bt(g._decode(g.bwrite(priced))),
        )
        assert g.bread(g._encode(T)) == priced
        for cell, stack in rev.cells(U):
            rev.b_test(cell, stack, c)
        try:
            rev.scan(U, Counter())
            assert not raised
        except rev.Outside as err:
            assert raised and err.args[0] == "project"
            c["project refused"] += 1
        if raised:
            continue
        assert g.bt_standard(R)
        assert ph.upper(R) == U and ph.inflate(R) == T and ph.deflate(T) == R
        assert g._decode(g.get(False).head(y[2:])) == R
        assert g.get(True).head(g._encode(R)) == y[2:]
        if absolute:
            assert wy.standard(absolute)
            assert not wy.standard(absolute[:-1] + (absolute[-1] + 1,))
            assert g.predict(absolute) == R and g.invert(R) == absolute
            c["absolute pairs"] += 1
        if verbose:
            print("Y", absolute if absolute else y[2:])
            print("BT", show_bt(R))
    c["families"] += 1
    c["low repayments"] += len(values)
    return c


def two_boundaries():
    for y in ((1, 2, 4, 8, 16), (1, 2, 4, 9, 8, 17, 16)):
        z = (len(y) + 1) // 2
        t = Trace(y[2:])
        s = (g.EMPTY,) * 3
        assert wy.standard(y) if len(y) == 5 else local.good(y, 2)
        A = local.high(local.interval(t, 2), 0, s)
        V = local.high(local.interval(t, z), z - 2, s)
        C = local.move(A, 0, z - 2)
        assert len(V.kids) == 1 + len(A.kids) and g.packets(False, V, C) > 0
        assert Cut(False, z - 2, s, Counter())(V.kids) == (C.kids, True)
    # A_0 is too large if the leaf target is not excluded first.
    y = (1, 2, 4, 8, 15)
    assert wy.standard(y)
    t = Trace(y[2:])
    three = (g.EMPTY,) * 3
    assert t.T[3] == tuple((2, b) for b in three)
    assert t.T[4] == tuple((3, b) for b in three)
    short = Trace(y[2:] + (23,))
    assert short.A[5][4] == g.B
    assert g.packets(False, local.interval(t, 3), local.interval(short, 3)) < 0


def outer_threshold(D, t=1, m=2, values=()):
    """只在全局根的双裸比较改变准入。D=3 时首笔相等，下一笔才严格。"""
    from experimental.graded_gate import largest

    assert m and 1 <= t <= D
    y, _, _, absolute = words(D, t, 0, m, values)
    R, U, T = tables(D, t, 0, m, values)
    A, P = wy.packed(y + (1,), False)
    w = 4
    assert largest(A, w) == 2
    rhs = wy._copy(P, A, A[3], 2, w - 2)
    assert (A[w + 1][::-1] > rhs[::-1]) == (D < 3)
    assert (A[w + 1] == rhs) == (D == 3)
    if D == 3:
        assert A[w + 2][::-1] < wy._copy(P, A, A[4], 2, w - 2)[::-1]
    assert local.good(y, 2) == (D >= 3) and wy.standard(absolute) == (D >= 3)
    bound = 1 + max((ts.index(False, u) for u in ts.leaves(False, y[2:])), default=-1)
    G = g.yread(y[2:])
    local.Scope().apply(G)
    assert g.ywrite(G) == y[2:]
    p = tuple(g.get(False).tree(x, bound) for x in G)
    assert g._decode(g.bwrite(p)) == T
    rev.scan(U, Counter())
    assert ph.inflate(R) == T and ph.deflate(T) == R
    assert supports(R) == g.bt_standard(R) == (D >= 3)


def pure(D, t, m, rise=False):
    assert m > 0 and D >= 3 and 0 < t < D
    M = 3 + comb(t + 4, 3)
    X = 9 + t + M
    prefix = (1, 2, 4, 8 + D) + frame(m, 2 * D + 9, D + 3, 4) + (8 + t,)
    y = (
        prefix
        + (X + D,)
        + frame(m, 7 + t + 2 * M + 2 * D, M + D, M + 1)
        + (X + t + rise,)
    )
    return y, len(prefix) - 1


def pure_check(D, t, m, verbose=False):
    y, z = pure(D, t, m)
    d = z - 2
    full = (1, D + 2, D + 3, 2, D + 4, 2 * D + 7) + y[2:]
    bad, _ = pure(D, t, m, True)
    assert wy.standard(full)
    assert not wy.standard(full[:-1] + (full[-1] + 1,))
    assert local.good(y, 2) and not local.good(bad, 2)
    A, P = wy.packed(y + (1,), False)
    assert all(A[j] == wy._copy(P, A, A[j - d], 2, d) for j in range(z + 1, len(y)))
    c = Counter()
    X = len(y) - 1
    local.audit(bad[2:], 2, z, X, c)
    s = (g.up(t),)
    o = Trace(y[2:])
    r = Trace(bad[2:])
    assert o.T[z - 1][-1] == (2, g.up(t - 1, g.highest(1)))
    assert o.T[X - 1][-2:] == ((z, s[0]), (z, g.up(t - 1, g.Packet((), (1,)))))
    assert r.T[X - 1][-1] == (z, g.up(t, g.Packet((), (1,))))
    left = local.high(local.interval(o, 2), 0, s)
    target = local.high(local.interval(o, z), d, s)
    raised = local.high(local.interval(r, z), d, s)
    shifted = local.move(left, 0, d)
    assert (
        g.packets(False, target, shifted) > 0 and g.packets(False, raised, shifted) > 0
    )
    for rule in (Cut, PaidCut):
        assert rule(False, d, s, c)(target.kids) == (shifted.kids, True)
        assert rule(False, d, s, c)(raised.kids) == (raised.kids, False)
    original, U0, T0 = tables(D, t, 0, m, (), pure=True)
    assert g.bt_standard(original)
    assert g.predict(full) == original and g.invert(original) == full
    assert ph.upper(original) == ph.inflate(original) == U0 == T0
    assert ph.deflate(T0) == original
    for v, mode in ((y, "full"), (bad, "raised")):
        allowed = g.yread(v[2:])
        local.Scope().apply(allowed)
        assert g.ywrite(allowed) == v[2:]
        _, U, _ = tables(D, t, 0, m, (), raised=mode == "raised", pure=True)
        T = g._decode(g.bwrite(tuple(g.get(False).tree(x, 0) for x in allowed)))
        assert U == T, (mode, show_bt(T), show_bt(U))
        for cell, stack in rev.cells(U):
            rev.b_test(cell, stack, c)
        try:
            rev.scan(U, Counter())
            assert mode == "full"
        except rev.Outside as err:
            assert mode == "raised" and err.args[0] == "project"
            c["project refused"] += 1
    if verbose:
        print(full, show_bt(original))
    c["pure pairs"] += 1
    return c


def tests():
    two_boundaries()
    E = lambda i: ts.epsilon(False, i)
    out = Counter()
    for d in range(1, 5):
        outer_threshold(d, d, 3, (E(4), E(1), ()))
        out["outer threshold"] += 1
    for D, t, n, m, V in (
        (3, 1, 0, 0, ()),
        (6, 2, 0, 0, (E(2), E(0), E(0), (1,), ())),
        (1, 1, 1, 0, ()),
        (1, 1, 2, 0, (E(0),)),
        (4, 3, 6, 0, (E(3), E(1), ())),
        (8, 6, 20, 0, (E(7), E(4), E(4), E(0), (1,), ())),
        (4, 1, 0, 1, ()),
        (4, 1, 0, 2, ()),
        (4, 4, 0, 3, (E(2),)),
        (5, 3, 0, 5, (E(4), E(0), ())),
        (4, 2, 0, 14, (E(8), E(4), E(0), ())),
    ):
        extra = ()
        if n == 1:
            extra = ((1,),)
        if m == 2:
            extra = (E(3),)
        if m == 3:
            extra = (E(1), E(1), (1,), ())
        out += family(D, t, n, m, V, extra=extra)
    for D, t, m in (
        (3, 1, 1),
        (3, 2, 2),
        (4, 1, 3),
        (6, 5, 5),
        (10, 7, 2),
        (13, 12, 4),
    ):
        out += pure_check(D, t, m)
    return out


if __name__ == "__main__":
    print(tests())
