"""多类私段与递归普通列的次序和复原。"""

from __future__ import annotations

from collections import Counter
from random import Random

from convert import pair
from full import weak_y as w
from full.embedding import bt_standard
from full.normal_y import normalize
from low.native_bt import show_bt

from .direct_words import valid
from .marked_trees import Family
from .mixed_roots import Chart, Row


def schema(rng, d, count=4):
    def word():
        k = rng.randint(0, d)
        if not k:
            return (0,) * rng.randint(3, 7)
        return (k,) + tuple(
            sorted([rng.randint(0, k) for _ in range(rng.randint(0, 2))], reverse=True)
        )

    while True:
        R = sorted({word() for i in range(rng.randint(2, count + 1))}, reverse=True)
        if len(R) >= 2:
            break
    y = []
    for i, w0 in enumerate(R):
        r = tuple(y[: rng.randint(0, i)]) if rng.randrange(3) or i + 1 == len(R) else ()
        y.append((w0, r))
        if not rng.randrange(6):
            y.append((w0, ()))
    if not any(q for _, q in y):
        y[-1] = y[-1][0], (y[0],)
        if not valid(tuple(y), (0, 0)):
            y.pop()
    return tuple(y)


def chart(rng, d, power=False):
    V = (None, None, (), (1,), (1, 2), (1, 1))
    E = ((), (1,), (1, 1), (1, 2)) if power else ((),)
    a = [Row(d, rng.choice(V), rng.choice(E))]
    if rng.randrange(2):
        a.append(Row(d + rng.randrange(3), rng.choice(V), rng.choice(E)))
    return Chart(tuple(sorted(a, key=Row.key, reverse=True)))


def samples(d, N, seed=2355, power=False):
    rng = Random(seed)
    for i in range(N):
        L = schema(rng, d)
        H = chart(rng, d, power)
        y = Family(H, L)
        b = y.convert(lambda a: pair("y", a)[1])
        yield y, b


def orders(d, N, seed=2355, power=False, active=False):
    st = Counter()
    z = {}
    for i, (y, b) in enumerate(samples(d, N, seed, power)):
        try:
            q = b.bt()
            if not bt_standard(q):
                st["outside"] += 1
                continue
            u = y.y()
            if not w.standard(u):
                raise ValueError("not standard")
            if not i % 3:
                assert normalize(y.raw(), shortcuts=False) == u
            b1 = Family.read(True, b.d, q)
            y1 = Family.read(False, y.d, u)
            assert (
                b1
                and y1
                and b1.convert(lambda t: pair("bt", t)[0]).y() == u
                and y1.convert(lambda t: pair("y", t)[1]).bt() == q
            ), (b1, y1)
            if active:
                assert pair("bt", q, roundtrip=True)[0] == u
                assert pair("y", u, roundtrip=True)[1] == q
            if q in z:
                assert z[q] == u
            z[q] = u
            st["count"] += 1
            st["max"] = max(st["max"], len(u))
        except Exception:
            print("FAIL", d, i, y, show_bt(q), u, flush=True)
            raise
    data = sorted(z)
    for a, b in zip(data, data[1:]):
        assert z[a] < z[b], (a, b, z[a], z[b])
    st["distinct"] = len(z)
    print(d, power, st)


if __name__ == "__main__":
    import sys

    orders(*map(int, sys.argv[1:]))
