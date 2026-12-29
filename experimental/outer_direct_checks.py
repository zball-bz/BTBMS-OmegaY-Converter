"""Structured boundary cases for outer_direct, against the package's original code."""

from collections import Counter

if __package__:
    from . import outer_direct as raw
else:
    import outer_direct as raw
from full import double_code as dc
from full import graft_y as gy
from full import ordinal_y as oy
from full import template_y_weak_epsilon as ep
from full import weak_y as w
from full.normal_y import normalize


def plus(a, b):
    return raw.add(a, b)


def exp(v):
    return raw.normal((v,))


def shapes():
    E = ep.Atom
    e0 = E((1, 2, 4))
    e9 = E((1, 2) + (4,) * 10)
    z = E((1, 3, 4, 2, 5, 8, 10))
    u = E((1, 3))
    h = E((1, 4))
    one = ((),)
    # Cases where comparison to the strong piece must look past an equal 2 or 3.
    for x in (e0, e9, u, z, h):
        yield x
        yield plus(x, x)
        yield plus(x, one)
        yield plus(plus(x, x), one)
        yield exp(plus(x, x))
        yield exp(plus(plus(x, x), x))
        yield exp(plus(exp(plus(x, x)), x))
        yield plus(exp(plus(x, x)), one)
        yield plus(exp(plus(x, x)), x)
    # A strictly smaller epsilon hidden well past the strongest one.
    for k in range(1, 6):
        low = e9
        for _ in range(k):
            low = exp(plus(low, e9))
        yield plus(plus(exp(plus(h, z)), exp(plus(z, u))), low)


def check_term(v, c):
    assert ep.valid_cnf(v)
    y = raw.expand(v)
    assert w.standard(y) and raw.cnf(y) == v
    t = raw.thin(v)
    assert gy.thin_standard(t)
    assert raw.thin_log(t) == v
    assert raw.crown(t) == oy.exp_omega(y)
    assert raw.cnf(y) == ep.cnf(y, "y")
    assert t == gy.thin_power(y) == gy._construct(y)
    assert raw.crown(t) == normalize(t, shortcuts=False)
    assert y == ep.restore_cnf(v, "y")
    for e in set(ep.leaves(v)):
        s = raw.strong(e)
        assert len(s) <= len(t) and raw.crown(s) == e
        assert all(len(u) < len(t) for u in dc.encode(False, s))
        c["leaves checked"] += 1
    c["terms checked"] += 1


def critical(e, h):
    # Raise by a tower to force h exact repeats of the first-3 comparison.
    v = ep.Atom(e)
    S = raw.strong(e)
    U = S
    for i in range(h):
        v = exp(plus(ep.Atom(e), v))
        t = raw.thin(v)
        assert t == S + tuple(k + 1 for k in U[1:])
        assert len(t) == 1 + (i + 2) * (len(S) - 1)
        assert U == t[: len(U)]
        assert gy.thin_standard(t) and raw.thin_log(t) == v
        Y = raw.crown(t)
        assert w.standard(Y) and raw.cnf(Y) == exp(v)
        U = t


def run():
    c = Counter()
    for y in [
        (1, 3, 4, 2, 5, 8, 10),
        (1, 4, 5, 2, 6, 11, 4, 10, 17, 27, 30, 26, 36, 49, 52, 8, 9, 11),
    ]:
        assert w.standard(y) and not gy.thin_standard(oy.thin(y))
        assert raw.cnf(y) == ep.Atom(y)
        assert raw.crown(raw.strong(y)) == y
        c["non-relative split"] += 1
    for y in ((1, 2, 3), (1, 2, 5, 3), (1, 2, 5, 2, 5), (1, 2, 5, 8, 2, 5, 8)):
        assert gy.thin_standard(y)
        assert raw.crown(y) == normalize(y)
        c["primary boundaries"] += 1
    for v in shapes():
        check_term(v, c)
    for e in ((1, 2, 4), (1, 3), (1, 3, 4, 2, 5, 8, 10)):
        critical(e, 12)
        c["long exact 3 seam"] += 1
    return c


if __name__ == "__main__":
    print(run())
