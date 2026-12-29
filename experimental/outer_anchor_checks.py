"""只取首个逆投影时的失败，以及加入每片弱区最大 ε 叶后的最小起点。"""

from __future__ import annotations

from collections import Counter
from itertools import product

from full import strong as st
from full import template_y_weak as tw
from full import weak_y as wy


def visible(z):
    return z[: next((i for i in range(2, len(z)) if z[i] in (2, 3)), len(z))]


def names(y):
    return tuple(tw.names(tw.thin_code(y, check=False)))


def check(d, stats=None):
    R = st.BASE
    t = R + tuple(d)
    A, P = wy.packed(t, False)
    if not st._internal(t, A, P):
        return None
    h = R + st._demand(A, P, 2)
    leaves = names(t)
    s = max((h,) + tuple(visible(z) for z in leaves))
    assert not Counter(names(h)) - Counter(leaves), (d, h, leaves, names(h))
    assert all(a < d for a in st.pieces(h) if a[0] == 4), (d, h)
    assert st.standard(s), (d, h, s, leaves)
    c = st.truncate(s, d)
    assert st.least(d) == c and st.standard(c + tuple(d)), (d, h, s, c)
    if stats is not None:
        stats["internally legal"] += 1
        stats["uses weak name"] += int(bool(leaves))
        stats["weak correction"] += int(s != h)
        stats["nonstandard projection"] += int(not st.standard(h))
    return h, s, c


def run(length=5, bound=14):
    stats = Counter()
    for b in (5, 6, 7, 8, 12, 20, 50, 100, 500, 10**6):
        d = (4, 8, 9, b + 7)
        t = (1, 2, b)
        assert check(d) == ((1, 2, 4, 5, b + 3), t, t)
    for k in range(length):
        for rest in product(range(5, bound + 1), repeat=k):
            stats["tried"] += 1
            check((4,) + rest, stats)
        print(k + 1, stats, flush=True)
    return stats


if __name__ == "__main__":
    import sys

    run(*map(int, sys.argv[1:]))
