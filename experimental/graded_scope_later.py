"""末低费补出一整份私价时，仍需照顾内部片的早发出者。"""

from collections import Counter
from full.embedding import bt_standard
from . import graded_letters as g, graded_static as ph
from .graded_scope import Scope
from .graded_ledger import Invalid
from .physical_low_image import check_low
from .physical_reverse_checks import Outside, scan


def table(d, k, correct):
    if d < 1 or k < 0:
        raise ValueError("需要 d≥1 和 k≥0")

    def pure(u, n):
        return (((u, ()), (u, ())),) * n

    x = 3 + d
    end = (
        ((3, ()), (0, pure(x, d - 1) + (((x, ()), (0, ())),)))
        if correct
        else ((3, ()), (0, ()), (0, ()))
    )
    h = pure(3, d - 1) + (end,) + (((3, ()),),) * k
    return ((), ((0, pure(1, d)),), ((1, pure(2, d)),), ((2, ()), (1, h)))


def test(d, k):
    bad = table(d, k, False)
    right = table(d, k, True)

    def typed(a):
        X = g.bread(g._encode(a))
        return tuple(g.get(True).tree(v, 0) for v in X)

    assert bt_standard(bad) and bt_standard(right)
    check_low(bad, Counter())
    check_low(right, Counter())
    assert ph.low(bad[1:], True) == bad[1:] and ph.low(right[1:], True) == right[1:]
    Z = typed(bad)
    R = typed(right)
    h = g.ywrite(Z)
    assert h == g.ywrite(R) and g.yread(h) == R
    try:
        Scope().apply(Z)
    except Invalid as e:
        assert e.args[0] == "early release"
    else:
        raise ArithmeticError("第一份副列的降费误收")
    Scope().apply(R)
    try:
        scan(bad, Counter())
    except Outside as e:
        assert e.args[0] == "fixed"
    else:
        raise ArithmeticError("三裸门未发现提前接触")
    scan(right, Counter())
    s = ((), (), ())
    A = bad[1:]
    assert ph.cover(A, 0, s, ((0,),)) == table(d, 0, False)[1:]
    assert ph.cover(right[1:], 0, s, ((0,),)) == right[1:]
    assert ph.inflate(right) == right and ph.inflate(bad) != bad
    a = g.invert(bad)
    b = g.invert(right)
    assert a < b and g.predict(a) == bad and g.predict(b) == right
    return h


def tests(d=6, n=5):
    total = 0
    for j in range(1, d + 1):
        for k in range(1, n + 1):
            try:
                test(j, k)
            except Exception:
                print("failure", j, k, flush=True)
                raise
            total += 1
    return total


if __name__ == "__main__":
    import sys

    print(tests(*map(int, sys.argv[1:])))
