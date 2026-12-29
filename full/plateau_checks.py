"""检验整个正复制行，含整数端点、直接降末、反读、默认双向程序以及各段整串真支。"""

from __future__ import annotations

from collections import Counter
from random import Random

from experimental.ridge_line import RidgeLine
from low.native_bt import bt_step

from . import grades as gr
from . import raw_steps as raw
from . import weak_y as w
from .copied_digit import DigitRow, bill, end_letter, tariff
from .embedding import bt_standard
from .plateau import Plateau, Run


def check_last(z, a):
    g = z.g
    f = z.form()
    if z.c > z.ceiling:
        if z.tip:
            return f == z.base.limit().form()
        return (DigitRow(z.levels, z.r), z.c) == DigitRow.recognize(f)
    if f[:-1] != z.base.form():
        return False
    if z.c == 1:
        return not f[-1]
    if not g:
        return f[-1] == ((0, end_letter(z.r + 1, z.c - 2)),)
    if z.tip:
        return f[-1] == ((g, gr.BARE),)
    column = a[-1]
    assert not any(column[g + 1 :]) and column[g]
    s = w.bad_root(column)
    reduced = raw.step(a, 1)[len(a) - 1]
    x = z.r + 1
    fee = lambda i: tariff(reduced[i], z.D - 1, g - 1, g)
    if s == g:
        cost = fee(g)
        e = 0
        if w.root(reduced[g]) == g:
            e = w.degree(reduced[g]) + 1
            cost = cost[:-1]
            if cost and cost[-1] == (e - 1, -1):
                cost = cost[:-1]
        row = bill(cost, g, x) + ((g, end_letter(x, e)),)
    else:
        row = ()
        W = ()
        for i in range(g, s - 1, -1):
            v = fee(i)
            if v <= W:
                continue
            j = next((u for u in range(len(W)) if v[u] != W[u]), len(W))
            row += bill(v[j:], i, x)
            W = v
        row += ((s, gr.BARE),)
    return row == f[-1]


def sampled(z, n):
    if not n:
        return range(1, z.maximum + 1)
    r = Random(371 * z.D + z.r)
    return sorted(
        {min(z.maximum, max(1, i + j)) for i in z.top for j in (-1, 0, 1, 2)}
        | {r.randint(1, z.maximum) for _ in range(n)}
    )


def sweep(D, r, n=0, route=True):
    from convert import _derive

    st = Counter()
    prev = ()
    p = Plateau(D, r, 1)
    assert not w.standard(p.y()[:-1] + (p.maximum + 1,))
    for c in sampled(p, n):
        z = Plateau(D, r, c)
        y, f = z.y(), z.form()
        assert prev < f and Plateau.from_form(f) == Plateau.from_y(y) == z
        a = w.encode(y)
        assert check_last(z, a)
        if r == 1:
            assert f == RidgeLine(D + 2, c).form()
        b = gr.decode(f)
        assert w.standard(y) and bt_standard(b)
        assert z.neighbors(True, b) == z.neighbors(False, y) == (z, None)
        if route:
            assert _derive(False, y)[0] == b and _derive(True, b)[0] == y
            st["routes"] += 1
        if z.tip and 1 <= z.g <= z.r:
            for m in (2, 3, 5):
                h = Run(D, r, z.g, m)
                assert w.step(y, m - 1) == h.y()
                assert bt_step(b, m - 1) == h.bt()
                assert Run.read(False, h.y()) == Run.read(True, h.bt()) == h
                if route:
                    assert (
                        _derive(False, h.y())[0] == h.bt()
                        and _derive(True, h.bt())[0] == h.y()
                    )
                st["runs"] += 1
        prev = f
        st["terms"] += 1
    return st


def big():
    st = Counter()
    for D, r in [(10**5, 1), (10**23, 2), (10**17, 4), (10**48, 5), (4, 9), (53, 8)]:
        p = Plateau(D, r, 1)
        prev = ()
        for c in sampled(p, 52):
            z = Plateau(D, r, c)
            f = z.form()
            assert f > prev and Plateau.from_form(f) == z
            prev = f
            st["large"] += 1
    return st


if __name__ == "__main__":
    import sys

    if sys.argv[1:]:
        print(sweep(*map(int, sys.argv[1:])))
    else:
        s = Counter()
        for D, r in [(j, 1) for j in range(1, 8)] + [
            (1, 2),
            (1, 3),
            (2, 2),
            (2, 3),
            (3, 2),
            (2, 4),
            (3, 4),
            (7, 3),
        ]:
            a = sweep(D, r, 600 if r >= 4 or D == 7 and r == 3 else 0)
            print(D, r, a, flush=True)
            s.update(a)
        s.update(big())
        print(s)
