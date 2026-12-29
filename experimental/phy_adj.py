"""最低插入保持本门固定点，连同内价上一个严格区间的两端复核。"""

from collections import Counter

from experimental import graded_letters_caps as c
from experimental import graded_static as g
from experimental import pulse_caps as pc
from experimental.move_caps import _first
from experimental.physical_image import inverse
from experimental.physical_old_nominal import terms
from experimental.physical_reverse_checks import cells, scan
from full.embedding import bt_standard
from low.native_bt import _copy

if __package__:
    from .outer_bt_examples import I, audit_table, bare
else:
    from outer_bt_examples import I, audit_table, bare


def inspect(v, Q, x, s, R, st):
    a = v.path
    y = x + 1
    B = c.target(s, x, R, x, y)
    b = g.append(a, B)

    def section(A):
        T = g.intro(A, x, s, R, y, a)[1:]
        U = _copy(A, x, 1)
        r = g.bare(A, a)
        W = pc._last(_copy(r, x, 1), x, s, x + 2) if r else ()
        H = c.cutthrough(T, y, s)
        assert H >= W
        assert g.close(H, b) == T
        assert T <= U
        assert g.cover(T, y, s, b) == T
        assert g.cover(U, y, s, b) == U
        assert g.close(_first(T, x)[0], a) == g.close(_first(U, x)[0], a) == A
        st["lowering"] += T < U
        st["min.chain"] += T > W
        st["raw.fix.diff"] += H < T
        return T

    j = pc._high(Q, 1, x, s, x)
    A = Q[1:j]
    D = g.cover(A, x, s, a)
    section(D)
    st["root"] += 1
    if j == len(Q) or Q[j] != c.target(s, x, R, x, x + j):
        return
    k = pc._high(Q, j + 1, x + j, s, x)
    if k == j + 1:
        return
    V = _copy(Q[j + 1 : k], x + j, 1 - j)
    P = g.close(_first(V, x)[0], a)
    L = g.cover(P, x, s, a)
    T = section(L)
    assert T <= V <= _copy(P, x, 1)
    J = c.cutthrough(V, y, s)
    Y = g.close(J, b)
    assert T <= Y <= _copy(L, x, 1)
    assert g.close(_first(Y, x)[0], a) == L
    assert g.close(_first(J, x)[0], a) == L
    st["real V"] += 1
    st["strict middle"] += T < Y < _copy(L, x, 1)
    st["right gap"] += Y < _copy(L, x, 1)
    st["left gap"] += T < Y


def check(t, st):
    for v, _ in cells(t):
        x = v.x
        if not v.path[x] or not v.body:
            continue
        Q = (v.c,) + v.body
        for s in g.local_list(Q, 0, x):
            R = g.port(v.c, x, s)
            if R is not None and s != v.pure:
                inspect(v, Q, x, s, R, st)


def pair(d, n, st):
    assert d >= 1 and n >= 1

    def pure(z):
        return (bare(z, z),) * d

    def outer(z):
        return pure(z) + (bare(z),)

    def inner(z, u):
        return pure(z)[:-1] + (bare(z, u),)

    A = (((0, outer(1)),), ((1, inner(2, 0)),))
    first = (((0, pure(3)),),)
    body = (((3, outer(4)),),)

    def tail(x):
        return (((4, inner(5, x)),),) + (bare(5),) * n

    lower = I + A + first + body + tail(0)
    upper = I + A + first + body + tail(3)
    raw = I + A + (bare(2),) * n
    audit_table(lower)
    audit_table(raw)
    assert bt_standard(lower) and not bt_standard(upper)
    assert bt_standard(raw)
    assert lower < upper and lower < raw
    assert g.wave(lower, None, False) == lower and g.wave(raw, None, False) == raw
    assert g.post(lower) == lower and g.post(raw) == upper
    assert inverse(lower) == lower and inverse(upper) == raw
    check(lower, st)
    check(upper, st)
    q = 0
    s = (c.L(d),)
    R = g.port((), 0, s)
    assert R == ()
    a = g.names.ROOT
    inserted = g.intro(A, q, s, R, q + 1, a)[1:]
    shifted = _copy(A, 0, 1)
    assert g.cover(A, q, s, a) == A
    for t, o in [(lower, 0), (upper, 3)]:
        V = _copy(t[4:], 3, -2)
        h = c.cutthrough(V, 1, s)
        p = g.close(_first(V, 0)[0], a)
        assert g.cover(p, 0, s, a) == A
        if o == 0:
            assert inserted < V < shifted and h == V and p == A
        else:
            assert inserted < shifted < V and h == shifted and p > A
    st["paired thresholds"] += 1


def fixed_room(d, j, st):
    assert d >= j > 0

    def pure(t, k):
        return (bare(t, t),) * k

    def K(t, x, k):
        return pure(t, k - 1) + (bare(t, x),)

    def H(t):
        return pure(t, d) + (bare(t, 0, 0),)

    def source(t):
        return ((0, H(t)), (0, pure(t, j)))

    def secondary(t):
        return ((1, K(t, 0, d)), (1, ())) + source(t)

    def reply(t, x):
        return ((x, H(t)), (0, K(t, x, j)))

    B = I + (source(1), secondary(2))
    T = I + (source(1), reply(2, 1), secondary(3), reply(4, 3))
    audit_table(B)
    assert bt_standard(B)
    assert g.wave(B, None, False) == T
    assert g.wave(T, None, True) == B
    scan(T, Counter(), "top")
    gate = (c.ref(0, d - 1), ())
    a = g.paths(T[1:2], g.names.ROOT)
    R = g.port(source(1), 1, gate)
    assert R is not None
    A = (reply(2, 1),)
    assert g.cover(A, 1, gate, a) == A
    assert g.act(T, 1, 1, gate, a, False) == T
    assert g.act(T, 1, 1, gate, a, True) == T
    t = g.intro(A, 1, gate, R, 2, a)
    assert t[0] == secondary(2)
    assert t[1] == ((2, H(3)), (0, K(3, 1, j)))
    bp = g.line(t[0], 2).mark
    assert bp and c.target(bp[1], bp[0], bp[2], 2, 3, True) == reply(3, 2) > t[1]
    assert g.cover(t[1:], 2, gate, g.append(a, t[0])) == t[1:]
    st["formal endpoint below required minimum"] += 1


def run():
    st = Counter()
    for e in [(1, 1), (1, 4), (2, 3), (19, 25)]:
        pair(*e, st)
    for d, k, r, l in [(1, 0, 1, 1), (1, 1, 2, 2), (2, 3, 4, 1), (5, 7, 5, 2)]:
        _, T, U = terms(d, k, r, l)
        check(T, st)
        check(U, st)
    for d, j in [(1, 1), (2, 1), (2, 2), (7, 4), (19, 12)]:
        fixed_room(d, j, st)
    return st


if __name__ == "__main__":
    print(run())
