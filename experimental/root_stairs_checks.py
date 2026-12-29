"""裸列降阶。查正式两侧求值、末键深度、同出口转接、全部高度内的实际槽。"""

from __future__ import annotations

from collections import Counter
from random import Random

from convert import pair
from full import grades as gr
from full.calibrated import locate
from full.embedding import bt_standard
from full.normal_y import normalize
from low.native_bt import _prefix, _word, bt_step

from .mixed_roots import Chart
from .mixed_roots_checks import samples
from .root_forest_checks import border, create, o
from .root_stairs import Stairs


def allgrades(d, N):
    if d:
        yield from samples(d, N)
        return
    for y, b in create(0, N):
        v = Chart.from_bt(b.bt())
        if v:
            u = v.convert(lambda b: pair("bt", b)[0])
            yield u, v


def orders(d, N, active=True):
    z = {}
    for i, (y, b) in enumerate(allgrades(d, N)):
        a = Stairs(y, i % 5 + 3)
        q = Stairs(b, a.k)
        t = a.y()
        t1 = q.bt()
        if not bt_standard(t1):
            continue
        assert t == normalize(a.raw(), shortcuts=False)
        assert Stairs.read(False, d, t) == a, (a, t)
        assert Stairs.read(True, d, t1) == q, (q, t1)
        assert locate(False, t) == locate(True, t1)
        if active:
            assert pair("y", t, roundtrip=True)[1] == t1
            assert pair("bt", t1, roundtrip=True)[0] == t
        if t in z:
            assert z[t] == t1
        z[t] = t1
    assert sorted(z.values()) == [z[v] for v in sorted(z)]
    assert len(set(z.values())) == len(z)
    print("order", d, N, len(z), flush=True)


def scan(f, model, r, d, prices, depth, st, anc=(), path=()):
    start = len(anc)
    stack = list(anc)
    width = len(model) // (depth + 1)
    C = (gr.BARE,) * r if isinstance(r, int) else tuple((e, ()) for e in r)
    for i, c in enumerate(f):
        x = start + i
        t = next(
            (j for j in range(i + 1, len(f)) if not f[j] or f[j][0][0] < x), len(f)
        )
        T = f[i + 1 : t]
        n, cap = border(x, T, d, prices, 0, st)
        high = -1
        if n >= width - 1:
            limit = gr._move(model[1:], lambda p: p + x)
            assert T <= limit
            if n == width - 1 and T[:n] == limit[:n]:
                high = 0
                for k in range(1, depth + 1):
                    if T < limit[: (k + 1) * width - 1]:
                        break
                    high = k
                cap = C + (gr.BARE,)
                st["full"] += 1
                st["internal"] += bool(start)
        stack.append((n, cap, high, gr.strength(c, x)))
        W = ()
        for p, h in c:
            W = o.add(W, gr.key(h, x))
            u, b, H, A = stack[p]
            pos = x if p >= start else path[p]
            if p < pos <= p + u:
                st["fixed"] += 1
            else:
                assert W < b, (x, p, W, b, u, c)
                st["paid"] += 1
                if H >= 0 and A <= C and W == C:
                    assert W == gr.strength(c, x)
                    if high >= 0:
                        assert H > high
                        st["edges"] += 1
                        st["mixed"] += c[0][0] != p
            if h[1]:
                scan(
                    h[1],
                    model,
                    r,
                    d,
                    prices,
                    depth,
                    st,
                    stack,
                    path[:start] + (x,) * (i + 1),
                )


def lower(d, N, seed=1104):
    rng = Random(seed)
    st = Counter()
    for _, b in allgrades(d, N):
        prices = []
        for row in b.rows:
            h = (row.d, row.material)
            if not prices or prices[-1][:2] != h:
                prices.append(h + ((),))
            prices[-1] = h + (prices[-1][2] + (gr.encode(row.exponent, check=False),),)
        k = rng.randint(3, 8)
        t = Stairs(b, k).bt()
        if not bt_standard(t):
            continue
        dep = rng.randint(1, 4)
        a = bt_step(t, dep)
        model = gr.encode(a, check=False)
        for _ in range(40):
            if not a:
                break
            try:
                scan(gr.encode(a, check=False), model, k - 1, d, prices, dep, st)
            except Exception:
                print("FAIL", b, k, dep, a, flush=True)
                raise
            st["tables"] += 1
            a = bt_step(a, rng.choice((0, 0, 1, 1, 1, 2, 2)))
            size = len(tuple(_word(a)))
            if size > 630:
                break
            if size > 170 or size > 10 and rng.randrange(11) == 0:
                a = _prefix(a, rng.randrange(1, size))
    print(d, st, flush=True)


if __name__ == "__main__":
    import sys

    d, N = map(int, sys.argv[1:3])
    lower(d, N)
    if len(sys.argv) < 4:
        orders(d, N)
