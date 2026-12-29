"""从实地址和三档中间表复算两种零支，不用 Y 末段的多项式先造真实行。"""

from __future__ import annotations

from collections import Counter
from itertools import combinations_with_replacement

from full import double_code as dc
from full import template_self as ts
from full import weak_y as w
from low.native_bt import _copy

from . import graded_bell as bell
from . import graded_bell_zero as zero
from . import graded_letters as g
from . import graded_letters_caps as caps
from . import graded_static as ph


class Rows(g.WriteTable):
    def __init__(self):
        super().__init__(w.encode((1, 2, 4)))
        self.last = {}

    def put(self, *items):
        t = [()] * len(self)
        for q, h in items:
            g.grant(self, t, q, h)
        self.append(tuple(t))
        return len(self) - 1

    def principal(self, Q, ns, kind):
        d = len(ns)
        chain = [Q]
        for n in ns:
            q = chain[-1]
            chain.append(self.put((q, w.extend((), q, n))))
        z = self.put((chain[-1], g.B))
        t = self.put((z, g.B))

        def last(u, j):
            q = chain[j]
            price = w.extend((), q, 0)
            if j == 0:
                if kind == "second":
                    price = w.extend((), 2, ns[0] - 1)
                elif kind == "middouble":
                    price = g.B
                elif kind == "final":
                    q, price = 1, g.B
            return self.put((u, g.L), (q, price))

        point = last(t, d - 1)
        for i in range(d - 1, 0, -1):
            q = chain[i]
            F = self.put((q, w.extend((), q, ns[i])))
            U = self.put((F, g.L), (q, w.extend((), q, 1)))
            point = last(U, i - 1)
        return point


def direct(ns):
    ns = bell.indices(ns)
    b = ns[0] - 1
    a = Rows()
    if b:
        a.principal(2, ns, "ordinary")
        J = w.extend((), 2, b)
        X = a.put((2, J))
        W = a.principal(X, ns, "second")
        V = a.put((W, J))
        E = a.put((V, g.L), (W, J if b == 1 else w.extend(J, W, 1)))
        a.put((E, g.L), (W, g.B))
        for q, target in [(2, X), (X, W), (W, V), (V if b == 1 else 2, E)]:
            assert _latest(a, target) == q
    else:
        if len(ns) > 1:
            a.principal(2, ns, "middouble")
        a.principal(2, ns, "final")
    h = w.decode(tuple(a))[2:]
    return h


def _latest(a, k):
    return max(j for j in range(k) if a[k][:j] == a[j])


def replace_last(t, base, extra):
    z = base + len(t) - 1
    c = t[-1]
    p, h = c[-1]
    if h:
        v = replace_last(h, z + 1, extra)
        return t[:-1] + (c[:-1] + ((p, v),),)
    if extra:
        assert c == g.bare(z - 1, 0)
        return t[:-1] + (g.bare(z - 1), g.bare(z, z))
    assert len(c) == 2 and c[0] == c[1]
    return t[:-1] + (g.bare(c[0][0], 0),)


def target(ns):
    ns = bell.indices(ns)
    U = bell.compact(ns, ())
    a = ns[0]
    if a == 1:
        other = replace_last(U, 0, True)
        if len(ns) == 1:
            return other
        return U + _copy(other[1:], 1, len(U) - 1)
    first = replace_last(U, 0, False)
    return first + (bell.D(len(U), 0, (a - 1,)),) + _copy(U[1:], 0, len(U))


def physical(ns, st):
    ns = bell.indices(ns)
    B = zero.bt_branch(ns)
    a = ns[0]
    h = dc.encode(True, B)[0]
    if a == 1:
        assert not ts.stable(True, h)
        lev = ts.lift(True, h)
        assert lev.high == (ts.unit(True),) and len(lev.word) == 1
        h = lev.word[0]
    assert ts.stable(True, h)
    A = g._decode(h)
    raw = ph.wave(A, None, False)
    extra = 0

    def trace(before, i, q, s, after, stack, back):
        nonlocal extra
        if q == 0 and a > 1 and s == (caps.L(a - 1),):
            assert before == bell.compact(ns, ())
            extra += 1
        else:
            assert s in [tuple(caps.L(k) for k in ns[:j]) for j in range(1, len(ns))]
        st["post changes"] += 1

    modified = ph.post(raw, False, trace)
    assert modified == target(ns)
    assert ph.low(modified[1:]) == modified[1:]
    assert extra == int(a > 1)
    st["extra"] += extra
    st["two siblings"] += int(a == 1 and len(ns) > 1)


def audit(n=4, d=4):
    st = Counter()
    for depth in range(1, d + 1):
        for rev in combinations_with_replacement(range(1, n + 1), depth):
            ns = rev[::-1]
            try:
                h = direct(ns)
                assert h == zero.last_zero(ns)
                assert w.standard(zero.y_branch(ns))
                physical(ns, st)
                st["total"] += 1
            except Exception:
                print("FAIL", ns, flush=True)
                raise
    print(dict(st), flush=True)


if __name__ == "__main__":
    import sys

    audit(*map(int, sys.argv[1:]))
