"""同根后续多列的数值和语法检验。"""

from collections import Counter
from random import Random

from convert import pair
from full import weak_y as w
from full.embedding import bt_standard
from full.normal_y import normalize
from low.native_bt import show_bt

from .marked_flat import Pattern
from .mixed_roots import Chart, Row
from .root_stairs_checks import allgrades


def words(m, rng, num=3):
    S = []
    for _ in range(rng.randint(2, num)):
        k = rng.randint(0, m)
        row = (k,) + tuple(
            sorted(
                [rng.randint(0, k) for _ in range(rng.randint(int(not S), 2))],
                reverse=True,
            )
        )
        if not k:
            row = (0,) * rng.randint(3, 6)
        S.append(row)
    return tuple(sorted(S, reverse=True))


def tables(d, N, seed=864, mode=0):
    rng = Random(seed)
    V = [None, None, (), (1,), (1, 2)]
    if mode == 0:

        def heads():
            for i in range(N):
                A = [Row(d, rng.choice(V))]
                if rng.randrange(2):
                    A += [Row(rng.randrange(d + 1), rng.choice(V))]
                Y = Chart(tuple(sorted(A, key=Row.key, reverse=True)))
                yield Y, Y.convert(lambda u: pair("y", u)[1])
    else:

        def heads():
            for y, b in allgrades(
                max(1, d),
                N,
            ):
                t = rng.randint(0, 2)

                def lift(h):
                    return Chart(
                        tuple(Row(c.d + t, c.material, c.exponent) for c in h.rows[:3])
                    )

                yield lift(y), lift(b)

    for y, b in heads():
        s = words(y.rows[-1].d, rng)
        if len(s[0]) == 1:
            s = (s[0] + (0,),) + s[1:]
        yield Pattern(y, s), Pattern(b, s)


def run(d, N, mode=0, active=1, seed=864):
    st = Counter()
    z = {}
    for i, (a, q) in enumerate(tables(d, N, seed, mode)):
        try:
            r = a.raw()
            t = a.y()
            b = q.bt()
            if not bt_standard(b):
                st["invalid"] += 1
                continue
            st["max"] = max(st["max"], len(t))
            assert normalize(r, shortcuts=False) == t
            assert w.standard(t)
            assert Pattern.read(True, a.d, b) == q
            assert Pattern.read(False, a.d, t) == a
            try:
                v = pair("bt", b, roundtrip=True)[0]
            except ValueError:
                if active:
                    raise
                st["open"] += 1
            else:
                assert v == t, (t, v)
                st["known"] += 1
            assert t not in z or z[t] == b
            z[t] = b
        except Exception:
            print("error", a, q, r, t, show_bt(b), flush=True)
            raise
    assert sorted(z.values()) == [z[x] for x in sorted(z)] and len(
        set(z.values())
    ) == len(z)
    st["distinct"] = len(z)
    print(d, mode, st)


if __name__ == "__main__":
    import sys

    run(*map(int, sys.argv[1:]))
