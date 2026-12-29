"""闭高装入、直接读回和相对次序核对。"""

from full.embedding import bt_standard

from . import j_grade_closed as closed
from . import j_grade_names as names
from .j_grade_caps_checks import examples
from .j_mixed_rows_checks import _tree


def materials():
    yield ((),)
    yield ((), ())
    yield ((), ((0, ()),))
    yield ((), ((0, ()), (0, ())))
    for i in (1, 2, 3):
        yield _tree((0,), (i,))
    for i in (1, 2):
        yield _tree((0, 1), (i, i))


def cases(size=3, grade=4):
    for kind, b in examples(size, grade, 1):
        if kind:
            continue
        high = len(b[-1][0][1]) - 1
        if high < 1 or any(len(c[0][1]) <= high for c in b[1:]):
            continue
        for d in range(1, high + 1):
            before = (high,) if d < high else ()
            for n in (0, 1):
                g = names._target(b, n, 0, before, d)
                p = g[-1][-1][0]
                for t in materials():
                    h = closed._height(len(b) - 1, d, t)
                    z = g[:-1] + (g[-1][:-1] + ((p, h),),)
                    if bt_standard(z):
                        yield z


def audit(size=3, grade=4):
    prev = ()
    count = 0
    for b in sorted(cases(size, grade)):
        y = closed.invert(b)
        assert y > prev and closed.predict(y) == b
        prev = y
        count += 1
    return count


if __name__ == "__main__":
    print(audit())
