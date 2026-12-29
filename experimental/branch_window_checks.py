"""同时核对两个原生步、级的出现、混合路径、数位多项式以及最早可同步的起点。"""

from __future__ import annotations

from collections import Counter
from itertools import product
from random import Random

from full import grade_order_y as yr
from full import grades as gr
from full import weak_y as w
from low.native_bt import bt_step

from . import branch_window as win
from . import grade_gap as gp
from . import grade_pair as pair
from . import graded_letters as g
from .grade_gap_checks import raw
from .high_slice_checks import cases


def on_y(y, st, n, c):
    after = w.step(y, n)
    old = pair.levels(yr.encode(y))
    new = pair.levels(yr.encode(after))
    assert new <= old | {v - 1 for v in old if v}
    for k in range(2, max(old)):
        if k in old:
            continue
        q = lambda x: x + c * (x >= k)
        assert yr.rename(after, q) == w.step(yr.rename(y, q), n), (y, n, c, k)
        st["moves Y"] += 1
        st["predecessor"] += int(k in new)
    st["samples Y"] += 1


def on_b(b, st, n, c):
    z = gr.encode(b)
    u = gr.step(z, n)
    assert gr.decode(u) == bt_step(b, n)
    old = {0} | set(gp.active(z))
    new = {0} | set(gp.active(u))
    assert new <= old | {v - 1 for v in old if v}
    for k in range(2, max(old)):
        if k in old:
            continue
        q = lambda x: x + c * (x >= k)
        p = gp.move_bt(z, q)
        r = gp.move_bt(u, q)
        assert gr.step(p, n) == r
        assert gr.decode(r) == bt_step(gr.decode(p), n)
        st["moves BT"] += 1
        st["new lower"] += int(k in new)
    st["samples BT"] += 1


def single(d=6, count=350, seed=306):
    st = Counter()
    rng = Random(seed)
    for y in cases(d + 2, 8, count, seed, False):
        on_y(y, st, rng.randint(0, 3), rng.randint(1, 8))
    for b in raw(d, count, seed, 12):
        on_b(b, st, rng.randint(0, 3), rng.randint(1, 8))
    return st


def inspect(f, x, st, *, native=True, poly=False):
    z = f.evaluate(x)
    b = z[0].b
    y = z[0].y
    for i, (u, n) in enumerate(f.route, 1):
        if u == "Y":
            y = w.step(y, n)
        else:
            b = gr.step(b, n)
        if native:
            if u == "Y":
                b = gr.encode(g.predict(y))
            else:
                y = g.invert(gr.decode(b))
        elif u == "Y":
            b = pair.predict(y)
        else:
            y = pair.invert(b)
        assert z[i] == win.State(y, b), (f, x, i, z[i], y, b)
        st["checked " + u] += 1
    if poly:
        pol = f.polynomial()
        assert pol(x) == z[-1].y
        q = tuple(j + 1000000 for j in range(len(x)))
        assert pol(q) == f.evaluate(q, check=False)[-1].y
        st["polynomials"] += 1
    return z


def mixed(depth=2, breadth=1, c=1, poly=0, direct=1):
    st = Counter()
    d = depth + 1 if direct else 2 * depth + 1
    history = set()
    for h in range(depth + 1):
        for route in product(product("BY", range(breadth + 1)), repeat=h):
            source = win.start(d + c)
            u, x = win.Window.build(source, route, depth=depth, direct=direct)
            assert x == (c,) and u.thresholds == ((2,) if direct else (2 + depth // 2,))
            z = inspect(u, x, st, poly=poly and len(u.states[-1].y) < 31)
            history.add((u.states[-1].y, u.states[-1].b, z[-1].y, z[-1].b))
            v, y = win.Window.build(source, route, direct=False)
            assert v.evaluate(y) == z
            st["paths"] += 1
            st["shorter path"] += int(u.width > v.width)
    ordered = sorted(history)
    for a, b in zip(ordered, ordered[1:]):
        assert all(x < y for x, y in zip(a, b)), (a, b)
    st["distinct ends"] = len(ordered)
    return st


def earliest(depth=3, breadth=1):
    st = Counter()
    for h in range(depth + 1):
        for route in product(product("BY", range(breadth + 1)), repeat=h):
            d, ks, a = win.least(route)
            if all(v == ("B", 0) for v in route):
                assert d == h + 1
            for c in (2, 7):
                z = tuple(win.trace(win.start(d + c), route))
                for k in ks:
                    assert all(
                        x.move(lambda t: t + c * (t >= k)) == y for x, y in zip(a, z)
                    )
            st["paths"] += 1
            st[f"first {d}"] += 1
    return st


def double(depth=2):
    st = Counter()
    w0 = win.sharp(depth)[0]
    for template in (
        "(0)(1^(2,2){12},1^(2,2){6})",
        "(0)(1^(2,2){11}(2,1),1^(2,2){6},1)",
        "(0)(1^(2,2){11}(2,1^(14,14){6}))",
    ):
        b = gp.parse_bt(template)
        assert sorted(gp.b_levels(b)) == [0, 1, 6, 12]
        if w0 != 6:
            b = gp.move_bt(b, lambda t: t * w0 // 6 if t > 1 else t)
        for route in product(product("BY", range(2)), repeat=depth):
            u, x = win.Window.build(b, route, depth=depth)
            assert x == (0, 0)
            inspect(u, (2, 3), st, native=False)
            st["paths"] += 1
    return st


if __name__ == "__main__":
    import sys

    mode, *q = sys.argv[1:]
    print(
        {"single": single, "mixed": mixed, "least": earliest, "double": double}[mode](
            *map(int, q)
        )
    )
