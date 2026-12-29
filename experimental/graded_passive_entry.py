"""在双裸头中只准用较早名。覆盖 graded_passive_entry.md 的一裸边界。"""

from math import comb

from full import double_code as dc
from full import template_self as ts
from full import weak_y as wy
from low.native_bt import show_bt

from . import graded_letters as g
from .graded_ledger import Invalid
from .graded_scope import Scope


def _check(n, i):
    if not 0 <= i < n:
        raise ValueError("参数要求 0 ≤ i < n")


def _f(k):
    return 1 + comb(k + 2, 2)


def _x(k):
    return k + 3 + comb(k + 3, 3)


def pair(n, i):
    _check(n, i)
    z = _x(n) + _f(n) + 1
    v = z + _f(n) + 2
    y = (1, 2) + tuple(map(_x, range(n + 1))) + (z, v, v + _f(i + 1))
    b = ((),) + tuple(g.bare(j, j, j) for j in range(n))
    b += g.bare(n, n), g.bare(n + 1, n + 1), g.bare(n + 2, i, i)
    return y, b


def code(n, i, more=False):
    _check(n, i)

    def atom(j, kids=(), reps=1):
        word = ((j, g.EMPTY),) * reps
        return g.Tree(g.Tip(2 * j + 1, (word, kids)))

    w = g.Packet((atom(i, reps=1 + int(more)),))
    t = g.Tree(g.Tip(2 * n, (1, 2, 4, 7, g.yy.Weak(7, w))))
    for j in reversed(range(n)):
        t = atom(j, (t,))
    return (t,)


def raw_columns(f):
    a = g.WriteTable(wy.encode((1, 2, 4)))
    a.axes = {2: (g.L, g.B)}
    a.fees = {2: (g.UNIT, g.UNIT)}
    a.holders = {}
    a.shared = {}
    a.primary = {}
    a.signal = {}
    g.put_y(a, 2, (2,), f[0])
    return tuple(a)


def check(n, i):
    y, b = pair(n, i)
    h = y[2:]
    t = code(n, i)
    assert wy.standard(y) and g.bt_standard(b)
    assert ts.stable(False, h) and dc.decode(False, (h,)) == y
    Scope().apply(t)
    assert raw_columns(t) == wy.encode(y)
    assert g.ywrite(t) == h and g.yread(h) == t
    assert g.predict(y) == b and g.invert(b) == y
    if i == 0:
        return 0
    a = code(n, i, True)
    try:
        Scope().apply(a)
    except Invalid as exc:
        assert exc.args[0] == "hidden backbone"
    else:
        raise AssertionError("漏掉首裸路径上界")
    c = raw_columns(a)
    row = c[-1]
    sender = i + 3
    assert wy.pairs(row[sender - 1]) == ((sender - 1, 0),)
    assert row[:sender][::-1] > c[sender][::-1]
    try:
        wy.decode(c)
    except ValueError as exc:
        assert str(exc) == "非有序表"
    else:
        raise AssertionError("末列本应不合法")
    bad = b[:-1] + (b[-1] + g.bare(i),)
    assert not g.bt_standard(bad)
    return 1


def audit(nmax=20):
    yes = no = 0
    for n in range(1, nmax + 1):
        prev = None
        for i in range(n):
            no += check(n, i)
            yes += 1
            y, b = pair(n, i)
            if prev:
                assert y > prev[0] and b > prev[1]
            prev = (y, b)
    return {"accepted": yes, "rejected": no}


if __name__ == "__main__":
    import sys

    if sys.argv[1:2] == ["audit"]:
        print(audit(*map(int, sys.argv[2:])))
    else:
        args = tuple(map(int, sys.argv[1:])) or (2, 1)
        y, b = pair(*args)
        print(*y, sep=",")
        print(show_bt(b))
        print("附加一笔的反例", bool(check(*args)))
