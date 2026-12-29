"""原生返回端点抽样、全树穷举及三类附高算法的独立对照。"""

from collections import Counter
from random import Random

from full import weak_y as w
from low.native_bt import _word

from . import flat_shift as f
from . import graded_letters as g
from . import graded_static as ph
from . import high_slice as hx
from . import naked_reverse as nr


def limit(y):
    a, p = w.packed(y + (1,), False)
    n = len(y)
    return min(
        (
            w._save(p, w._copy(p, a, a[n - z + i], i, z - i))
            for z in range(1, n)
            for i in range(z)
            if a[z][:i] == a[i]
            and all(
                a[j] == w._copy(p, a, a[j - z + i], i, z - i) for j in range(z + 1, n)
            )
        ),
        default=None,
    )


def cases(d, width, n, seed, n2=True, shave=0):
    rng = Random(seed)
    l = 3 if n2 else 2
    for i in range(n):
        y = (1, d)
        m = width if i % 2 else rng.randint(4, width)
        for a in range(2, m):
            lim = limit(y)
            if lim < l:
                break
            k = rng.choice(y[1:])
            r = rng.choice(y[1:])
            lo = max(l, lim - 5)
            q = rng.choice(
                [lim] * 8
                + [y[-1] + 1] * 2
                + [lim - 1] * 3
                + [y[-1] + 2, r, k + 1, k + 2, k + r, k, k, k * 2]
                + [rng.randint(l, lim)] * 3
                + [rng.randint(lo, lim), rng.randint(max(l, lim * 2 // 3), lim)]
            )
            if i % 9 == 3:
                q = rng.choice([lim, lim, lim, lim, lim, lim - 1])
            if i % 9 == 4:
                q = rng.choice([lim, lim, rng.randint(lo, lim)])
            if i % 9 == 5:
                q = rng.choice([lim, lim, k, k + 1])
            if q < l or q > lim:
                q = lim
            if q > 20000000:
                q = rng.choice([l, k, k + 1, min(1000000, lim)])
            y += (min(q, lim),)
        assert w.standard(y), y
        yield y
        if i % 11 < shave and y[-1] > l:
            z = y
            for k in range(2):
                Y = w.step(z, rng.randrange(1, 4))
                if (
                    len(Y) > max(25, width * 2)
                    or max(Y) > 50000000
                    or 1 in Y[1:]
                    or n2
                    and 2 in Y
                ):
                    break
                yield Y
                z = Y


def enum(y, k, top):
    yield y
    if not k:
        return
    for q in range(3, min(limit(y), top) + 1):
        yield from enum(y + (q,), k - 1, top)


def shape(t):
    for i, c in enumerate(t[1:], 1):
        if f.fee(c, c[0][0]) <= f.TWO:
            assert len(c) == 1 and i == len(t) - 1 and c[0][0] > 0 and c[0][1] == f.BARE


def test(mode, d, width, n, seed=0, shave=0):
    st = Counter()
    if mode not in ("enum", "read", "all", "lift", "shift"):
        raise ValueError(mode)
    source = (
        enum((1, d), width, n)
        if mode == "enum"
        else cases(d, width, n, seed, mode != "lift", shave)
    )
    for y in source:
        try:
            if mode == "lift":
                hx.compare(y, st, deep=True)
            else:
                a = hx.compact(hx.read(y, check=False, terminal=True, stats=st))
                assert nr.short(a, st) == y
                if mode in ("shift", "all"):
                    h = f.layer(a, False, True)
                    b = f.layer(h, True, True)
                    for v in a, h, b:
                        shape(v)
                    assert (
                        f.layer(b, True, False) == h and f.layer(h, False, False) == a
                    )
                    t = f.expand(b)
                    assert f.compress(t) == b
                    assert ph.wave(t, None, False) == f.expand(h) and ph.upper(
                        t
                    ) == f.expand(a)
                    assert ph.upper(f.expand(a), True) == t
                    assert ph.low(f.expand(a)[1:]) == f.expand(a)[1:]
                    st["post"] += int(h != a)
                    st["top"] += int(b != h)
                    st["largest"] = max(st["largest"], len(tuple(_word(t))))
                if mode == "all":
                    assert nr.invert(t) == y and hx.no_two(y) == t
                    assert g.invert(t) == y and g.predict(y) == t
                st["terms"] += 1
        except Exception:
            print("failed", y, flush=True)
            raise
        st["max_digit"] = max(st["max_digit"], max(y))
    return st


if __name__ == "__main__":
    import sys

    print(test(sys.argv[1], *map(int, sys.argv[2:])))
