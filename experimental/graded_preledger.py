"""核对低接前的换父。检查全费前段、精确地址、旧低价和组上界。"""

from collections import Counter

from full import template_self as ts
from full import weak_y as w
from low.native_bt import _word, show_bt

from . import graded_ledger as l
from . import graded_letters as g
from . import graded_static as ph
from . import graded_letters_checks as src
from . import graded_support as support


def nominal(v):
    d = w.degree(v.h)
    return g.up(d) if d else v.a


def position(stack, q, b, W, F, st, enter=True, target=None):
    """根据已经收过的末地址 b、累计 W 和曾见低费 F 校验在 q 上的下一行。"""
    r = stack[q]
    C = l.FLOOR
    i = 0
    while i < len(r.slots) and r.slots[i].h <= b:
        v = r.slots[i]
        if not w.degree(v.h):
            assert F.get(v.h) == v.a, ("low price", q, b, v)
        C = l.add(C, nominal(v))
        i += 1
    assert l.le(C, W), ("early", q, b, C, W)
    if r.cap:
        assert l.le(W, r.cap)
    if i < len(r.slots):
        v = r.slots[i]
        m = v.p
        d = w.degree(v.h)
        assert g.fee_less(W, l.add(C, nominal(v))), ("beyond", q, v, W)
        if not d:
            assert W == C
            return m, v.h
        lo = w.extend(v.h, q, 0)
    else:
        m = d = None
        lo = w.extend((), q, 0)
    if b < lo:
        assert W == C
        return m, lo
    assert g.fee_less(C, W)
    if not enter:
        return m, None
    a = F[lo]
    D = l.klass(a)
    assert D and (d is None or D <= d) and a == g.up(D - 1, g.highest(q + 1))
    j = 0
    X = l.add(C, a)
    while j < D and l.hstep(lo, j + 1) <= b:
        j += 1
        X = l.add(X, g.up(j))
    assert j < D
    Y = l.add(X, g.up(j + 1))
    assert l.le(X, W) and g.fee_less(W, Y), ("skipped", q, j, D)
    if target is not None and (d is None or D < d):
        assert l.le(target, l.add(C, g.up(D))), ("group bound", q, D, d, W, target)
        st["bounded"] += 1
    st["inside"] += 1
    return m, l.hstep(lo, j + 1)


def check(stack, row, st):
    W = l.FLOOR
    b = ()
    F = {}
    last = len(stack) - 1
    targets = {}
    total = W
    for p, a in row.raw:
        total = l.add(total, a)
        targets[p] = total
    for v in row.slots:
        q = last
        while q != v.p:
            x, _ = position(stack, q, b, W, F, st, False)
            assert x is not None and x < q
            st["gross"] += 1
            r = l.charged(stack, q, W)
            y = r[0][0] if r else None
            if y != x:
                st["special"] += 1
                assert W == stack[q].cap
                position(stack, x, b, W, F, st)
                while x != y:
                    nxt, _ = position(stack, x, b, W, F, st)
                    r1 = l.charged(stack, x, W)
                    assert r1 and r1[0][0] == nxt and nxt is not None
                    x = nxt
            assert y is not None and v.p <= y
            if y != v.p:
                position(stack, y, b, W, F, st)
            q = y
        _, nxt = position(stack, q, b, W, F, st, True, targets[q])
        assert nxt == v.h, ("next", q, b, v.h, nxt)
        if not w.degree(v.h):
            F[v.h] = v.a
        W = l.add(W, v.a)
        b = v.h
        last = q
        st["tokens"] += 1


def visit(stack, t, st):
    use = stack[: t.tip.k // 2 + 1]
    if t.tip.k % 2:
        raw, hi = t.tip.core
        row = l.station(use, raw, False, st)
        check(use, row, st)
        l.charge_routes(use, row, st)
        l.actual_routes(use, row, st)
        l.contract(use, t, row, st)
        for _, w0 in raw:
            for v in g.split(w0)[1].kids:
                visit(use, v, st)
        for v in hi:
            visit(use + (row,), v, st)
    else:
        for w0 in l.yy.names(t.tip.core):
            for v in w0.kids:
                visit(use[:-1], v, st)
    for v in t.low.kids:
        visit(use, v, st)


def phase(t):
    return ph.upper(t)


def cases(d, n, seed, mode):
    if mode == 0:
        return src.corpus(d, n, seed)
    if mode == 1:
        return support.cases(d, n, seed)
    if mode == 2:
        return src.words(d, n, n)
    if mode == 3:
        from .graded_frozen import family

        return family(d)
    if mode == 4:
        from .domain_checks import extensions

        return extensions(src.lower(d), n)
    if mode == 5:
        from .graded_hidden import pair

        return (t for j in range(1, d + 1) for i in range(1, j + 1) for t in pair(j, i))
    if mode == 6:
        from .graded_turn import term

        return (
            term(j, k, e, m)
            for j in range(2, d + 1)
            for k in range(1, n + 1)
            for e in range(1, j)
            for m in range(1, 4)
        )
    raise ValueError(mode)


def audit(d=1, n=80, seed=971, mode=0, limit=100, after=500):
    st = Counter()
    f = g.get(True)
    for t in cases(d, n, seed, mode):
        if (
            not all(t[1:])
            or any(c in [((0, ()),), ((0, ()), (0, ()))] for c in t[1:])
            or len(tuple(_word(t))) > limit
        ):
            continue
        h = support.canonical(True, g._encode(t))
        t = g._decode(h)
        v = phase(t)
        if len(tuple(_word(v))) > after:
            continue
        try:
            for r in g.bread(g._encode(v)):
                visit((l.ROOT,), f.tree(r, len(ts.leaves(True, h))), st)
        except Exception:
            print("FAIL", show_bt(t), flush=True)
            raise
        st["total"] += 1
    return st


if __name__ == "__main__":
    import sys

    print(audit(*map(int, sys.argv[1:])))
