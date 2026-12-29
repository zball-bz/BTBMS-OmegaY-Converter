"""单列混合次数和整组重复的逐项比对。"""

from __future__ import annotations

from collections import Counter
from random import Random

from convert import pair
from full import grades as gr
from full.calibrated import locate
from full.embedding import bt_standard
from full.normal_y import normalize
from low.native_bt import _prefix, _word, bt_step

from .mixed_roots import Chart, Row
from .mixed_roots_checks import samples
from .root_diagonal import Tagged
from .root_stairs_checks import scan


def tables(d, N, seed=874):
    rng = Random(seed)

    def shift(c, u):
        return Chart(tuple(Row(a.d + u, a.material, a.exponent) for a in c.rows))

    for y, b in samples(d, N):
        u = rng.randint(1, 3)
        v = (u,) + tuple(
            sorted(
                [rng.randrange(u + 1) for _ in range(rng.randint(1, 3))], reverse=True
            )
        )
        yield Tagged(shift(y, u), v), Tagged(shift(b, u), v)


def orders(d, N):
    z = {}
    for a, q in tables(d, N):
        t = a.y()
        t1 = q.bt()
        if not bt_standard(t1):
            continue
        assert t == normalize(a.raw(), shortcuts=False)
        assert Tagged.read(False, a.d, t) == a, (a, t)
        assert Tagged.read(True, a.d, t1) == q, (q, t1)
        assert locate(False, t) == locate(True, t1)
        assert pair("y", t, roundtrip=True)[1] == t1
        assert pair("bt", t1, roundtrip=True)[0] == t
        if t in z:
            assert z[t] == t1
        z[t] = t1
    assert sorted(z.values()) == [z[v] for v in sorted(z)]
    assert len(set(z.values())) == len(z)
    print(d, N, len(z), flush=True)


def lower(d, N, seed=1907):
    rng = Random(seed)
    st = Counter()
    for _, b in tables(d, N, seed):
        prices = []
        for row in b.chart.rows:
            h = (row.d, row.material)
            if not prices or prices[-1][:2] != h:
                prices.append(h + ((),))
            prices[-1] = h + (prices[-1][2] + (gr.encode(row.exponent, check=False),),)
        t = b.bt()
        if not bt_standard(t):
            continue
        n = rng.randint(1, 4)
        a = bt_step(t, n)
        if b.levels[-1]:
            r = b.levels[:-1] + (b.levels[-1] - 1,) * n
            m = bt_step(Tagged(b.chart, r + (0,)).bt(), 1)
            dep = 1
            assert a == m[: len(a)]
            st["positive"] += 1
        else:
            r = b.levels[:-1]
            dep = n
            m = a
        model = gr.encode(m, check=False)
        for _ in range(40):
            if not a:
                break
            try:
                scan(gr.encode(a, check=False), model, r, b.d, prices, dep, st)
            except Exception:
                print("FAIL", b, n, a, flush=True)
                raise
            st["tables"] += 1
            a = bt_step(a, rng.choice((0, 0, 1, 1, 1, 2, 2)))
            size = len(tuple(_word(a)))
            if size > 590:
                break
            if size > 170 or size > 10 and rng.randrange(11) == 0:
                a = _prefix(a, rng.randrange(1, size))
    print(d, st, flush=True)


if __name__ == "__main__":
    import sys

    d, N = map(int, sys.argv[1:3])
    lower(d, N)
    if len(sys.argv) == 3:
        orders(d, N)
