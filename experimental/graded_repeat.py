"""在需要保留旧价的根下，比较固定回父和逐次换父。"""

from collections import Counter
from random import Random

from full.embedding import bt_standard
from low.native_bt import _copy, show_bt

from . import graded_frozen as family
from . import graded_letters as g


def repeated(n=1, nested=False, **kw):
    """n 从一开始。nested=False 使用同一早父，True 把它也移向下一副本。"""
    if n < 1:
        raise ValueError
    a, b = family.pair(**kw)
    block = b[len(a) :]
    return a + tuple(
        c
        for j in range(n - 1)
        for c in _copy(block, 2 if nested else 3, j * len(block))
    )


def incoming(d=1, n=5, seed=225, count=40):
    rng = Random(seed)
    st = Counter()
    pts = {}
    for i in range(count):
        kw = dict(
            d=d,
            j=rng.randint(0, d),
            k=rng.randint(1, 3),
            m=rng.randint(1, 4),
            l=rng.randint(1, d),
            gap=rng.randint(1, 2),
            extra=rng.randint(0, 1),
        )
        for nested in (False, True):
            first = None
            delta = None
            for k in range(1, n + 1):
                t = repeated(k, nested, **kw)
                if not bt_standard(t):
                    st["outside"] += 1
                    break
                if t not in pts:
                    try:
                        y = pts[t] = g.invert(t)
                        assert g.predict(y) == t
                    except Exception:
                        print("failure", kw, k, nested, show_bt(t), flush=True)
                        raise
                y = pts[t]
                if not nested:
                    if k == 1:
                        first = y
                    elif k == 2:
                        if y[: len(first)] != first or len(y) == len(first):
                            raise ArithmeticError((kw, k, show_bt(t), first, y))
                        delta = y[len(first) :]
                    else:
                        if y != first + delta * (k - 1):
                            raise ArithmeticError((kw, k, show_bt(t), first, delta, y))
                        st["same_parent"] += 1
    prev = ()
    for t, y in sorted(pts.items()):
        if y <= prev:
            raise ArithmeticError((show_bt(t), y, prev))
        prev = y
        st["terms"] += 1
        st["max_length"] = max(st["max_length"], len(y))
        st["max_digit"] = max(st["max_digit"], max(y))
    return st


def example(n=6):
    for nested in (False, True):
        for k in range(1, n + 1):
            t = repeated(k, nested)
            y = g.invert(t)
            assert g.predict(y) == t
            print("new" if nested else "fixed", k, len(y), y[-8:])


if __name__ == "__main__":
    import sys

    if len(sys.argv) == 1:
        example()
    else:
        print(incoming(*map(int, sys.argv[1:])))
