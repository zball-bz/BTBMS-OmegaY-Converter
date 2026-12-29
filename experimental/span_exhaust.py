from .span import *
from collections import Counter


def terms(root, d):
    if not d:
        return
    for j in range(8, 2 * root[-1] + 2):
        a = root + (j,)
        if not s.py.internal((1, 2) + a):
            break
        yield a
        yield from terms(a, d - 1)


def walk(root=(4, 9, 17), d=4):
    c = Counter()
    old = None
    for y in terms(root, d):
        c["n"] += 1
        if not s.stable(False, y):
            continue
        c["self"] += 1
        v = s.rename(False, y, {t: s.epsilon(False, i) for i, t in enumerate(s.leaves(False, y))})
        try:
            b = translate(v)
            assert translate(b, True) == v
            if not s.leaves(False, y):
                if old is not None and b <= old:
                    raise ValueError(("order", old, b))
                old = b
        except:
            print("FAIL", v, flush=True)
            raise
    return c


if __name__ == "__main__":
    for q in (15, 16, 17, 18, 19):
        print(q, walk(root=(4, 9, q), d=3), flush=True)
