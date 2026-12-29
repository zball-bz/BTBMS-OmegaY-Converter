"""先查内部，再独立核实外根比较。见 graded_provisional_cases.md。"""

from collections import Counter
from itertools import pairwise, product

from full import double_code as dc
from full import template_self as ts
from full import weak_y as w
from low.native_bt import show_bt

from . import graded_letters as g
from . import graded_static as ph
from . import graded_tail
from . import physical_reverse_checks as phys
from .graded_ledger import Invalid
from .graded_scope import Scope


def projection(bt, f, h):
    """只作纸面比较，逐次保留对照项及前面使用的全部旧下标。"""
    offset = max(
        (ts.index(bt, v) + 1 for v in ts.leaves(bt, f) + ts.leaves(bt, h)), default=0
    )
    while f and not ts.stable(bt, f):
        a = ts.lift(bt, f)
        if not a.word:
            return ()
        earlier = {ts.epsilon(bt, j): v for j, v in enumerate(a.old)}
        fresh = {
            ts.epsilon(bt, j + len(a.old)): ts.epsilon(bt, j + offset)
            for j in range(len(a.high))
        }
        offset += len(a.high)
        f = ts.rename(bt, dc.tree(bt, a.word[0]).head, earlier | fresh)
    return f


def failures(h):
    """首次失败在第几个位置。只查原生 2 即首数 4 及以后的根。"""
    A, P = w.packed((1, 2) + h, False)
    pending = []
    for z in range(3, len(A)):
        for i in range(2, z):
            if A[z][:i] != A[i]:
                continue
            for k in range(z + 1, len(A)):
                bound = w._copy(P, A, A[k - z + i], i, z - i)
                if A[k] == bound:
                    continue
                if A[k][::-1] > bound[::-1]:
                    pending.append((i, z, k))
                break
    return tuple(pending)


def tight(n=1, j=0, m=None):
    """m=None 为在同一末位改成相对差二。"""
    if n <= 0 or j < 0 or m is not None and m < 0:
        raise ValueError
    a = n + 8
    y = (4, a, a + 1) + (a + 3,) * (j + 1) + (8, 13, a + 12)
    y += (a + 17,) if m is None else (a + 13,) + (a + 15,) * (m + 1)

    def price(z):
        return (g.bare(z, z),) * (n - 1) + (g.bare(z),)

    b = ((), ((0, price(1)),), g.bare(1)) + (g.bare(2, 2),) * (j + 1)
    p = len(b)
    b += (g.bare(0, 0, 0), g.bare(p, p), ((p + 1, price(p + 2)),))
    b += (
        (g.bare(p + 2, p),)
        if m is None
        else (g.bare(p + 2),) + (g.bare(p + 3, p + 3),) * (m + 1)
    )
    return y, b


def trial(h, Z, t, events, st):
    assert all(i == 2 for i, _, _ in events)
    assert bool(not events) == ts.py.internal((1, 2) + h)
    assert g.yread(h) == Z
    size = max((ts.index(False, v) + 1 for v in ts.leaves(False, h)), default=0)
    f, _ = g.old.pack(False, t, size)
    dc.least(False, f)
    q = projection(False, f, h)
    assert (f < h) == (not events)
    if f >= h:
        assert q >= h, (h, f, q)
    tr = g.get(False)
    Z1 = tuple(tr.tree(t, size) for t in Z)
    T = g._decode(g.bwrite(Z1))
    U = ((),) + ph.low(T[1:], True)
    phys.scan(U, Counter())
    B = ph.upper(U, True)
    b = g._encode(B)
    assert ph.inflate(B) == T
    f1 = tr.head(f)
    q1 = projection(True, f1, b)
    if f1 >= b:
        assert q1 >= b, (h, f1, q1, b)
    assert (f >= h) == (f1 >= b), (h, f, f1, b)
    assert bool(not events) == g.bt_standard(B), (h, B)
    if events:
        st["outside"] += 1
    if q and q != f:
        st["lifted"] += 1
    st["cases"] += 1
    return B, f, q


def sharp(n=2, limit=4):
    st = Counter()
    for d in range(1, n + 1):
        for j in range(limit):
            for m in (*range(limit), None):
                h, b = tight(d, j, m)
                Z = g.yread(h)
                assert h == g.ywrite(Z)
                Scope().apply(Z)
                events = failures(h)
                assert bool(events) == (m is None or m > j)
                t = Z[1].tip.core[1][0].tip
                r, f, q = trial(h, Z, t, events, st)
                assert r == b, (h, show_bt(r), show_bt(b))
                if m is None:
                    a = d + 8
                    assert f == (4, a, a + 2)
                    assert q == (4, a, a + 1) + (a + 3,) * (j + 2)
                    assert ts.lift(False, f).word[0] < h < q
                    st["naive wrong"] += 1
    print("tight", dict(st), flush=True)


def inputs(bound):
    def pure(v):
        return g.Packet((), v)

    for n in range(1, 4):
        J = g.up(n - 1, g.highest(1))
        A = ((0, J),) + (((0, g.up(n - 1)),) if n > 1 else ()) + ((0, g.EMPTY),)

        def leaf(price):
            return g.Packet((g.Tree(g.Tip(1, (((0, price),), ()))),))

        one = pure((1,))
        charges = [g.EMPTY, one, J] + [pure(ts.epsilon(False, j)) for j in (0, 1, 3)]
        W = [None, g.highest(1), one, pure(ts.epsilon(False, 0)), leaf(J)]
        for c in charges:
            for a, b in product(
                range(7, bound + 1), [None] + list(range(7, bound + 1))
            ):
                if b and b > a:
                    continue
                for W0 in W if b else [leaf(c)]:
                    seq = (1, 2, 4, a)
                    if W0 is not None:
                        seq += (g.yy.Weak(a, W0),)
                    if b:
                        seq += (b, g.yy.Weak(b, leaf(c)))
                    d = g.Tree(g.Tip(2, seq))
                    yield (g.Tree(g.Tip(1, (A, (d,)))),)


def audit(bound=10):
    st = Counter()
    checked = {}
    for Z in inputs(bound):
        try:
            Scope().apply(Z)
        except Invalid:
            continue
        h = g.ywrite(Z)
        if h in checked or graded_tail.actual(h, False) == "*":
            continue
        events = failures(h)
        if not all(i == 2 for i, _, _ in events):
            continue
        t = Z[0].tip.core[1][0].tip
        try:
            b, _, _ = trial(h, Z, t, events, st)
        except Exception:
            print("FAIL", h, events, flush=True)
            raise
        checked[h] = b
    order = [checked[h] for h in sorted(checked)]
    assert all(a < b for a, b in pairwise(order))
    print("dual", dict(st), flush=True)


if __name__ == "__main__":
    import sys

    args = sys.argv[1:]
    if args[:1] == ["audit"]:
        audit(*map(int, args[1:]))
    elif args[:1] == ["sharp"]:
        sharp(*map(int, args[1:]))
    else:
        y, b = tight(*map(int, args))
        print(*y, sep=",")
        print(show_bt(b))
        print("内部越界", failures(y))
