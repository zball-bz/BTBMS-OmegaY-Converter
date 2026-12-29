"""从两侧作混合读写、闭稿互换和逐层付款核验。"""

from __future__ import annotations

from collections import Counter
from random import Random

from convert import pair
from full import grades as gr
from full import weak_y as w
from full.embedding import bt_standard
from full.normal_y import normalize
from low.native_bt import _prefix, _word, bt_step

from . import root_powers as powers
from .mixed_roots import Chart, Row
from .root_forest_checks import scan


def samples(d, N, seed=861):
    rng = Random(seed)
    es = [(), (1,), (1, 1), (1, 2), (1, 2, 2), (1, 2, 4), (1, 3)]
    table = {a: pair("y", a)[1] for a in es}
    for _ in range(N):
        v = []
        for i in range(rng.randint(2, 6)):
            k = d if not i else rng.randrange(d)
            v.append(
                Row(k, rng.choice(es) if rng.randrange(2) else None, rng.choice(es))
            )
        q = Chart(tuple(sorted(v, key=Row.key, reverse=True)))
        yield q, q.convert(table.__getitem__)


def orders(d, N, seed=861):
    data = {}
    st = Counter()
    for y, b in samples(d, N, seed):
        x = y.y()
        v = b.bt()
        assert bt_standard(v) and w.standard(x)
        assert normalize(y.raw(), shortcuts=False) == x
        assert Chart.read(True, d, v) == b
        assert Chart.read(False, d, x) == y
        assert x == pair("bt", v, roundtrip=True)[0]
        assert v == pair("y", x, roundtrip=True)[1]
        if v in data:
            assert data[v] == x
        data[v] = x
        st["tests"] += 1
        if y.rows[-1].named and not y.rows[-1].exponent:
            # t^- 的每一份回放
            t = y.raw()
            z = t[:-2]
            r = y.rows[-1].d
            for i in range(3):
                u = w.step(t, i, check=False)
                assert w.step(t, i + 1, check=False) == z + tuple(h + r + 13 for h in u)
                assert bt_step(v, i + 1) == powers.add_closed(
                    r, b.bt()[:-1], bt_step(v, i)
                )
                st["replay"] += 1
    assert len(data) == len(set(data.values()))
    assert sorted(data.values()) == [data[x] for x in sorted(data)]
    st["unique"] = len(data)
    print(d, st)


def lower(d, N, seed=895):
    st = Counter()
    rng = Random(seed)
    for _, b in samples(d, N, seed):
        end = b.rows[-1].d
        prices = []
        for r in b.rows:
            h = (r.d, r.material)
            if not prices or prices[-1][:2] != h:
                prices.append(h + ((),))
            prices[-1] = h + (prices[-1][2] + (gr.encode(r.exponent, check=False),),)
        t = Chart(b.rows + (Row(end, ()),)).bt()
        assert bt_standard(t)
        b0 = rng.randrange(1, 5)
        a = bt_step(t, b0)
        for _ in range(36):
            if not a:
                break
            try:
                scan(gr.encode(a, check=False), end, prices, b0, st)
            except Exception:
                print("FAIL", b, b0, a, flush=True)
                raise
            st["tables"] += 1
            a = bt_step(a, rng.choice((0, 0, 1, 1, 1, 2, 2)))
            size = len(tuple(_word(a)))
            if size > 620:
                break
            if size > 120 or size > 10 and rng.randrange(10) == 0:
                a = _prefix(a, rng.randrange(1, size))
    print(d, st)


if __name__ == "__main__":
    import sys

    d, N = map(int, sys.argv[1:])
    orders(d, N)
    lower(d, N)
