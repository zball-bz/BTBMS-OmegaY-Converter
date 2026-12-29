"""在公用次行栈上读各档候选。地址号只用栈名次，不构造 Y 整数词。"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from itertools import groupby, pairwise

from full import template_y_weak as yy
from full import weak_y as w

from . import graded_letters as g
from . import graded_letters_caps as levels
from .graded_projection import leading, project

EMPTY = g.EMPTY
FLOOR = (EMPTY, EMPTY)


class Invalid(ValueError):
    pass


def ensure(test, stage, *v):
    if not test:
        raise Invalid(stage, *v)


def cmp(a, b):
    return g.packets(False, a, b)


def le(A, B):
    return not g.fee_less(B, A)


def rowcmp(a, b):
    return g.old._lex(a, b, lambda x, z: g.old._cmp(x[0], z[0]) or cmp(x[1], z[1]))


def add(W, h):
    return g.fee_add(W, (h,))


def bill(q, U):
    return tuple((q, h) for h in U)


def klass(a):
    d, t = g.split(a)
    return d + int(t != EMPTY)


def ref(h, q):
    d, t = g.split(h)
    return g.up(d - 1, g.highest(q + 1)) if d and not t.kids and not t.v else h


@dataclass(frozen=True)
class Slot:
    p: int
    h: tuple
    a: object


@dataclass(frozen=True)
class Mark:
    H: tuple
    P: tuple
    upper: object


@dataclass(frozen=True)
class Row:
    raw: tuple = ()
    slots: tuple = ()
    offers: tuple = ()
    mode: str = "root"
    final: tuple = ()
    cap: tuple = ()
    debt: tuple = ()
    payload: tuple = ()

    @property
    def active(self):
        return self.mode in ("root", "old", "high", "low")


ROOT = Row()


def choices(source, q):
    ensure(source.active, "inactive", q)
    for s in source.slots:
        d = w.degree(s.h)
        if d:
            yield True, w.extend(s.h, q, 0), d
        else:
            yield False, s.h, s.a
    yield True, w.extend((), q, 0), None


def hstep(l, d):
    return levels.high_event(l, d) if d else l


def check_fee(l, h):
    b, t = g.split(h)
    if h == EMPTY:
        return
    p = w.root(l)
    ensure(t != EMPTY and cmp(t, g.highest(p + 1)) <= 0, "invalid private", p, b, t)
    if len(l) > 2:
        ensure(b + 1 <= l[-3][2], "overflow private", l, b)


def station(stack, raw, direct, st):
    n = len(stack)
    j = n - 1
    ensure(raw and all(0 <= u < n for u, _ in raw), "support", n)
    for (u, f), (v, e) in pairwise(raw):
        ensure(u > v or u == v and cmp(f, e) >= 0, "order")
    if direct:
        Q, T = leading(raw, j)
        presentations = []
        if Q:
            b = Q[-1]
            d, U = g.split(b)
            for o in stack[-1].offers:
                if (
                    U != EMPTY
                    and cmp(U, g.highest(j + 1)) <= 0
                    and cmp(b, o.upper) <= 0
                    and Q == add(o.P, b)
                ):
                    presentations.append((o, d, U))
        ensure(len(presentations) <= 1, "share tie", j)
        if presentations:
            o, d, U = presentations[0]
            ell = w.extend(o.H, j, 0)
            check_fee(ell, b)
            return Row(
                raw, mode="share", final=(ell, d + 1, d + 1, j), debt=T, payload=(b,)
            )

    slots = []
    low = {}
    offers = []
    W = FLOOR
    h0 = ()
    mark = ()
    bridge = ()
    stop = False
    groups = tuple(
        (q, tuple(h for _, h in group)) for q, group in groupby(raw, key=lambda z: z[0])
    )

    def event(p, h, f):
        nonlocal h0, W
        ensure(h > h0, "event", p, h, h0)
        if not w.degree(h):
            check_fee(h, f)
        slots.append(Slot(p, h, f))
        h0 = h
        W = add(W, f)
        if not w.degree(h):
            low[h] = f

    for k, (q, U) in enumerate(groups):
        target = g.fee_add(W, U)
        for fresh, loc, item in choices(stack[q], q):
            if W == target:
                break
            if not fresh:
                if loc <= h0:
                    continue
                if le(add(W, item), target):
                    event(q, loc, item)
                else:
                    rem = g.fee_minus(W, target)
                    ensure(
                        len(rem) == 1 and k + 1 == len(groups), "cheap middle", q, loc
                    )
                    event(q, loc, rem[0])
                continue
            limit = item
            if limit and hstep(loc, limit) <= h0:
                continue
            if loc > h0:
                first = g.fee_minus(W, target)[0]
                D = klass(first)
                if limit is not None:
                    D = min(limit, D)
                if not D:
                    event(q, loc, EMPTY)
                    ensure(W == target, "low and more", loc)
                    continue
                own = g.up(D - 1, g.highest(q + 1))
                v = first if not le(add(W, own), target) else own
                event(q, loc, v)
                if v != own:
                    ensure(W == target, "lower run", loc)
            else:
                ensure(loc in low, "missing low", q, loc)
                f = low[loc]
                D = klass(f)
                ensure(
                    D
                    and f == g.up(D - 1, g.highest(q + 1))
                    and (not limit or D <= limit),
                    "previous not full",
                    loc,
                    f,
                    limit,
                )
            if W == target:
                break
            for d in range(1, D + 1):
                h = hstep(loc, d)
                if h <= h0:
                    continue
                top = add(W, g.up(d))
                if g.fee_less(top, target) or top == target and k + 1 < len(groups):
                    offers.append(Mark(h, W, g.up(d - 1, g.highest(n + 1))))
                    event(q, h, g.up(d))
                else:
                    left = g.fee_minus(W, target)
                    R = bill(q, left) + tuple(
                        a for p, Z in groups[k + 1 :] for a in bill(p, Z)
                    )
                    f = left[0]
                    ensure(cmp(f, g.up(d)) <= 0, "debt cap", q, h)
                    ensure(f != g.up(d) or len(R) == 1, "full and more", q, h)
                    offers.append(Mark(h, W, ref(f, n)))
                    mark = (loc, D, d, q, W, R)
                    event(q, h, f)
                    stop = True
                if (
                    not stop
                    and W == target
                    and k + 1 < len(groups)
                    and direct
                    and q == j
                    and d < D
                ):
                    bridge = (loc, D, d, j)
                if stop or W == target:
                    break
            if stop:
                break
            ensure(W == target or D == limit, "past group", loc, D, limit)
        if stop:
            break
        ensure(W == target, "gap", q, U, h0)
    fields = (raw, tuple(slots), tuple(offers))
    if bridge:
        ensure(bridge[1] > bridge[2], "bridge")
        return Row(*fields, mode="turn", final=bridge)
    if mark:
        ell, D, d, q, P, R = mark
        ensure(q == w.root(ell), "issued")
        if direct and q == j and d < D:
            return Row(*fields, mode="lower", final=mark[:4], debt=R)
        cap = () if R[0][1] == g.up(d) else add(P, R[0][1])
        return Row(*fields, mode="high", final=mark[:4], cap=cap, debt=R)
    z = slots[-1]
    if z.a != EMPTY:
        ensure(not w.degree(z.h), "final cost")
        q = w.root(z.h)
        if direct and q == j:
            ensure(len(z.h) == 2, "free share", z.h)
            return Row(
                *fields,
                mode="private",
                final=(z.h, klass(z.a), klass(z.a), q),
                payload=(z.a,),
            )
        return Row(*fields, mode="low", final=(z.h, q), payload=(z.a,))
    return Row(*fields, mode="old", final=(z.h, w.root(z.h)), payload=(z.a,))


def charged(stack, t, Q):
    W = FLOOR
    for k, (p, h) in enumerate(stack[t].raw):
        W = add(W, h)
        if g.fee_less(Q, W):
            return stack[t].raw[k:]
    return ()


def charge_routes(stack, row, st):
    q = len(stack) - 1
    W = FLOOR
    for j, (u, a) in enumerate(row.raw):
        if u != q:
            x = q
            while True:
                remain = charged(stack, x, W)
                ensure(remain and remain[0][0] >= u, "unreachable", q, u)
                if remain[0][0] == u:
                    break
                x = remain[0][0]
            ensure(rowcmp(row.raw[j:], remain) <= 0, "overspend", q, u, x)
            st["steps"] += 1
        q = u
        W = add(W, a)
        if stack[q].cap:
            ensure(le(W, stack[q].cap), "cap", q, W, stack[q].cap)


def true_response(t, b):
    return tuple(s for s in t.slots if s.h > b)


def actual_routes(stack, row, st):
    if not row.active:
        return
    q = len(stack) - 1
    b = ()
    for j, e in enumerate(row.slots):
        if e.p != q:
            x = q
            while True:
                rest = true_response(stack[x], b)
                ensure(rest and rest[0].p >= e.p, "out actual", q, e.p, x, b)
                if rest[0].p == e.p:
                    break
                x = rest[0].p
            ensure(
                tuple(s.p for s in row.slots[j:]) <= tuple(s.p for s in rest),
                "actual order",
                q,
                x,
                e.p,
                b,
            )
            st["routes"] += 1
        q = e.p
        b = e.h


def strong(k):
    return k.tip.core[0] if k and k.tip.k % 2 else ()


def contract(stack, g0, row, st):
    raw, hi = g0.tip.core
    n = len(stack)
    f = hi[0] if hi else None
    if row.mode in ("share", "private", "turn", "lower"):
        ensure(not hi, "buried high", row.mode)
        x = g0.low.kids[0] if g0.low.kids else None
        Q = strong(x) if x and x.tip.k == 2 * n - 1 else ()
        if row.mode in ("turn", "lower"):
            must = row.mode == "turn" or row.debt[0][1] != EMPTY or len(row.debt) > 1
        else:
            must = bool(row.debt)
        if must:
            ensure(Q == raw, "handoff", row.mode, Q, raw)
        elif Q:
            ensure(rowcmp(Q, raw) <= 0, "low rank", row.mode)
        st["forced"] += int(must)
    elif row.mode == "high":
        R = row.debt
        _, _, e, q = row.final
        P = row.offers[-1].P
        T = strong(f) if f and f.tip.k == 2 * n + 1 else ()
        Y = project(P, T, n, q, e)
        if row.cap:
            target = bill(n, row.cap) + R[1:]
            ensure(rowcmp(T, target) <= 0, "limit")
            if len(R) > 1:
                p, v = target[-1]
                lower = target[:-1] + ((p, ref(v, n)),)
                ensure(rowcmp(lower, T) <= 0, "force response", lower, T)
        if Y != R:
            ensure(len(R) == 1 and R[0][1] != EMPTY, "wrong reply", Y, R)
            head = bill(n, add(P, ref(R[0][1], n)))
            ensure(rowcmp(T, head) <= 0, "too much", T, head)
            ensure(project(P, head, n, q, e) == R, "restage")
            st["latent"] += 1
        st["capped"] += int(bool(row.cap))


def walk(stack, tree, direct, st, inside=True):
    j = tree.tip.k // 2
    use = stack[: j + 1]
    ensure(len(use) == j + 1, "too deep", j, len(stack))
    if not tree.tip.k % 2:
        for w0 in yy.names(tree.tip.core):
            for g0 in w0.kids:
                walk(use[:-1], g0, False, st, inside)
        for kid in tree.low.kids:
            walk(use, kid, False, st, inside)
        return
    raw, hi = tree.tip.core
    row = station(use, raw, direct and len(use) == len(stack), st)
    charge_routes(use, row, st)
    actual_routes(use, row, st)
    contract(use, tree, row, st)
    st[row.mode] += 1
    if inside:
        for _, u in raw:
            for g0 in g.split(u)[1].kids:
                walk(use, g0, False, st, inside)
    for kid in hi:
        walk(use + (row,), kid, True, st, inside)
    for kid in tree.low.kids:
        walk(use, kid, False, st, inside)


def validate(forest, st=None, inside=True):
    if st is None:
        st = Counter()
    for root in forest:
        walk((ROOT,), root, True, st, inside)
    st["forests"] += 1
    return st


def check(h, st=None, inside=True):
    return validate(g.yread(h), st, inside)
