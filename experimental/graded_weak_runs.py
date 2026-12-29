"""相同真实低片而末款不同的一族。见 graded_weak_runs.md。"""

from __future__ import annotations

from collections import Counter

from full import double_code as dc
from full import strong, weak_y
from full import template_self as ts
from low.native_bt import show_bt

from . import graded_letters as g
from . import graded_letters_caps as caps
from . import graded_static
from .graded_scope import Scope


def pair(n=1, k=2, e=0):
    if n < 1 or k < 1 or not (0 <= e <= n):
        raise ValueError("需 n,k≥1，0≤e≤n。")

    def delta(z, i):
        return caps.K(z, z) * i

    def old(z):
        return delta(z, n - 1) + caps.K(z, 0)

    x = ((0, old(1)),)
    if n > 1:
        x += ((0, delta(1, n - 1)),)
    x += ((0, ()),)
    b = [(), x, ((1, ()), (1, ()))]
    for j in range(1, k + 1):
        u = 2 * j + 1
        b.append(((2, ()), (2, ())))
        if j < k:
            b.append(((u, ()), (0, old(u + 1))))
        elif e:
            b.append(((u, ()), (0, delta(u + 1, e - 1) + caps.I(u + 1))))
        else:
            b.append(((u, ()), (0, ()), (0, ())))
    h = (4, n + 8, 2 * n + 13) + (3 * n + 19, 3 * n + 23) * k
    if e:
        h += (8 + e,)
    y = (1, n + 2, n + 3, 2, n + 4, 2 * n + 7) + h
    return y, tuple(b)


def check(n, k, e):
    y, b = pair(n, k, e)
    assert weak_y.standard(y) and g.bt_standard(b)
    h = y[6:]
    assert ts.stable(False, h)
    assert strong.least(h) == (1, 2, n + 4, 2 * n + 7)
    assert dc.decode(False, (h,)) == (1,) + y[3:]
    H = g.yread(h)
    assert len(H) == 1
    assert g.ywrite(H) == h
    Scope().apply(H)
    d = H[0].tip.core[1][0].tip
    marks = tuple(g.yy.names(d.core))
    assert len(marks) == k
    pos = g.up(n - 1, g.highest(1))
    last = g.up(e - 1, g.Packet((), (1,))) if e else g.EMPTY
    assert tuple(w.kids[0].tip.core[0] for w in marks) == (((0, pos),),) * (k - 1) + (
        ((0, last),),
    )
    f, ids = g.old.pack(False, d, 0)
    assert len(ids) == 1 + (k > 1)
    assert f == (4,) + (7, 8, 10, 10) * (k - 1) + (7, 8, 10)
    assert graded_static.inflate(b) == b and graded_static.deflate(b) == b
    assert g.predict(y) == b and g.invert(b) == y
    return len(y), len(b)


def audit(orders=4, length=5):
    stats = Counter()
    previous = ()
    for n in range(1, orders + 1):
        for k in range(1, length + 1):
            for e in range(n + 1):
                y, b = pair(n, k, e)
                ny, nb = check(n, k, e)
                if previous:
                    assert previous[0] < y and previous[1] < b
                previous = (y, b)
                stats["pairs"] += 1
                stats["Y"] = max(ny, stats["Y"])
                stats["BT"] = max(nb, stats["BT"])
    return dict(stats)


if __name__ == "__main__":
    import sys

    if len(sys.argv) > 1 and sys.argv[1] == "audit":
        print(audit(*map(int, sys.argv[2:])))
    else:
        y, b = pair(*map(int, sys.argv[1:]))
        print(",".join(map(str, y)))
        print(show_bt(b))
