"""同一旧号套在 k 层真价时的两端精确式和可装起点。"""

from collections import Counter
from itertools import chain

from experimental import graded_letters as g
from experimental.strong_crown import crown, open_crown
from full import double_code as dc
from full import strong as st
from full import template_self as s
from full import weak_y as w

if __package__:
    from .outer_bt_examples import A, H_of, I, audit_table, bare, covered, shift, weak
    from .outer_y_reverse import direct
else:
    from outer_bt_examples import A, H_of, I, audit_table, bare, covered, shift, weak
    from outer_y_reverse import direct


def train(k, triple, step, cut):
    if k == 1:
        return ()
    return tuple(
        chain.from_iterable(tuple(x + i * step for x in triple) for i in range(k - 1))
    ) + (cut + (k - 2) * step,)


def U(k):
    return (1, 2) + train(k, (5, 13, 21), 19, 23) + (5, 8, 10)


def F(k):
    return (4,) + train(k, (9, 22, 35), 31, 39) + (9, 14, 16)


def raw(k):
    return (1, 3, 4) if k == 1 else (1, 3, 8, 9)


def upper_tail(bt, with_value):
    if not bt:
        return (1, 2, 4, 4, 2, 4) if with_value else (1, 2, 4)
    return I + (A, A, bare(0), bare(3, 3)) if with_value else I + (A,)


def upper_y(k, with_value):
    return F(k)[:-1] + tuple(13 + v for v in upper_tail(False, with_value)[1:])


def upper_b(k, with_value):
    def fee(n, x):
        return (
            weak(x, upper_tail(True, with_value))
            if n == 1
            else (((x, ()), (1, fee(n - 1, x + 1))),)
        )

    return (A, ((1, fee(k, 2)),))


def forest(k, bt, with_value):
    v = g.Packet((), upper_tail(bt, with_value))
    for _ in range(k):
        v = g.Packet((g.Tree(g.Tip(1, (((0, v),), ()))),))
    return v.kids


def verify_upper(k, with_value):
    for bt in (False, True):
        old = s.epsilon(bt, 0)
        if bt:
            entry = covered(k, old if with_value else ())
        else:
            entry = F(k) + ((15, 17) if with_value else ())
        base = upper_b(k, with_value) if bt else upper_y(k, with_value)
        u = s.lift(bt, entry)
        assert u == s.Lift((base,), (old,) if with_value else (), (s.unit(bt),))
        assert not s.stable(bt, entry) and s.stable(bt, base)
        assert s.unpack(bt, u) == entry
        Q = forest(k, bt, with_value)
        assert g.build(bt, Q) == base
        assert g.unpack(bt, base) == Q
        if bt:
            r = g._decode(base)
            audit_table(r)
            assert g.inflate(r) == r == g.deflate(r)
    B, Y = upper_b(k, with_value), upper_y(k, with_value)
    assert g.Front(False).head(Y) == B
    assert g.Front(True).head(B) == Y


def pair(k, m):
    H = H_of(k)
    B = covered(k, H_of(m))
    Y = F(k) + tuple(t + 13 for t in U(m)[1:])
    s0 = max(k, m)
    p = H_of(s0)
    D = p + shift(B, 1, 1)
    W = raw(s0) + U(s0)[1:] + Y
    assert dc.least(True, B) == p
    assert dc.least(False, Y) == U(s0)
    assert direct(Y) == U(k)[2:]
    assert st.standard(U(s0) + Y)
    assert all(m0[-1] <= p for m0 in audit_table(I + B, postpone=True))
    assert audit_table(I + B, postpone=True)[0][3] == H
    assert max(m0[-1] for m0 in audit_table(I + B, postpone=True)) == p
    assert open_crown(W) == U(s0) + Y
    for bt, E, f, d in ((True, D, covered(s0), B), (False, U(s0) + Y, F(s0), Y)):
        z = (f, d) if k < m else (d,)
        assert dc.encode(bt, E) == z
        assert dc.decode(bt, z) == E
        assert dc.admissible(bt, (d,)) == (k >= m)
        assert s.leaves(bt, d) == ((H_of(m),) if bt else (raw(m) + U(m)[1:],))
    assert g.predict(W) == D
    assert g.invert(D) == W
    return W, D


def base(k):
    H = H_of(k)
    u = U(k)
    Y = raw(k) + u[1:]
    assert st.standard(u) and w.standard(Y)
    assert crown(u) == Y and open_crown(Y) == u
    assert dc.lift(False, u) == F(k)
    assert dc.lift(True, H) == covered(k)
    assert g.predict(Y) == H and g.invert(H) == Y


def run():
    count = Counter()
    for k in (1, 2, 3, 5, 8):
        base(k)
        count["base"] += 1
        for both in (False, True):
            verify_upper(k, both)
            count["upper"] += 1
        for m in sorted({max(1, k - 1), k, k + 1}):
            pair(k, m)
            count["installed"] += 1
    for k, m in ((2, 7), (6, 1), (8, 2)):
        pair(k, m)
        count["installed"] += 1
    return count


if __name__ == "__main__":
    print(run())
