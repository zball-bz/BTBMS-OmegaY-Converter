"""最大同步族计数、独立的两端判据及小形状逐个检验。"""

from __future__ import annotations

from collections import Counter
from itertools import combinations
from math import comb

from full import grade_order_y as yr
from full import grades as gr

from . import grade_gap as gp
from . import grade_gap_marks as marks
from . import grade_gap_paths as paths
from . import grade_pair as pair
from . import graded_letters as g
from . import record_catalogue as cat
from .grade_minimal import Minimal


def count(n, r, check_bt=False):
    c = Counter()
    c["length"] = n
    c["rank"] = r
    for rec in cat.basic(n, r):
        c["types"] += 1
        for j in range(min(2, r) + 1):
            for chosen in combinations((0, 1), j):
                levels = chosen + tuple(range(2, r - j + 2))
                y = pair.fill(yr.move(rec, levels.__getitem__))
                M = tuple(marks.blocked(y))
                if check_bt:
                    b = g.predict(y)
                    assert tuple(paths.blocked(b, check=False, verify=True)) == M, (
                        y,
                        b,
                        M,
                    )
                    assert gp.b_levels(gr.encode(b, check=False)) <= set(levels) | {
                        0,
                        1,
                    }
                    c["bt"] += 1
                free = r - j - len(M)
                c["patterns"] += 1
                c["marked"] += 2 ** (r - j)
                c["minimal"] += 2 ** len(M)
                c[f"blocked {len(M)}"] += 1
                for m in range(len(M) + 1):
                    c[f"dim {free + m}"] += comb(len(M), m)
    return c


def all_ranks(n, verify=0):
    st = Counter()
    for r in range(comb(n + 1, 3) + 1):
        t = count(n, r, verify)
        print(dict(t), flush=True)
        del t["length"], t["rank"]
        st.update(t)
    print("total", n, dict(sorted(st.items())))
    return st


def verify(n=3):
    found = Counter()
    for k in range(n + 1):
        for a in cat.points(k):
            y = yr.restore(a)
            b = gr.encode(g.predict(y))
            z, x = Minimal.from_y(y)
            assert (z, x) == Minimal.from_bt(b)
            assert z.match_y(y) == z.match_bt(b) == x
            assert z.bt(x) == b and z.y(x) == y
            for j in (0, 1, 2):
                m = tuple(i + j for i in range(z.dimension))
                u = z.y(m)
                assert pair.predict(u) == z.bt(m)
                assert Minimal.from_bt(z.bt(m)) == (z, m)
            found[z] += 1
    print(len(found), Counter(z.dimension for z in found), Counter(found.values()))


if __name__ == "__main__":
    import sys

    what, *args = sys.argv[1:]
    q = tuple(map(int, args))
    if what == "verify":
        verify(*q)
    elif what == "count":
        print(dict(count(*q)))
    elif what == "all":
        all_ranks(*q)
    else:
        raise ValueError("选择 verify、count 或 all")
