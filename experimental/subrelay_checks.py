"""可变档下的逐点回读与真实覆盖。"""

from collections import Counter
from itertools import combinations_with_replacement
from random import Random

from full import weak_y as w
from full.embedding import bt_standard
from full.normal_y import normalize
from low.native_bt import bt_step

from . import subrelay as ac
from .diagonal import Point


def endpoints(degree=4, copies=3, length=2):
    stats = Counter()
    for d in range(2, degree + 1):
        for levels in ((d + 1,), (d + 2, d + 1), (d + 1, d + 1), (d + 2, d + 1, d + 1)):
            for r in range(copies + 1):
                for k in range(1, d):
                    q = ac.Crest(levels, r, k)
                    specs = [q]
                    for m in range(1, length + 1):
                        for seq in combinations_with_replacement(range(k + 1), m):
                            specs.append(ac.Cascade(levels, r, k, seq[::-1]))
                            if seq[0]:
                                specs.append(ac.Cascade(levels, r, k, seq[::-1], False))
                    for v in specs:
                        y, t, b = v.y(), v.raw(), v.bt()
                        assert w.standard(y) and bt_standard(b)
                        assert y == normalize(t, shortcuts=False)
                        assert ac.to_bt(y) == b and ac.to_y(b) == y
                        for mode, z in ((True, b), (False, y)):
                            assert ac.locate_cascade(mode, z, Point(levels, r), k) == (
                                v,
                                True,
                            )
                        stats["apex" if v == q else "rows"] += 1
                        if v != q and v.plus:
                            continue
                        for n in range(1, 4):
                            if v == q:
                                ds = (k,) * n
                                u = n + 1
                            else:
                                ds = v.inner[:-1] + (v.inner[-1] - 1,) * n
                                u = n
                            p = ac.Cascade(levels, r, k, ds)
                            assert w.step(t, n, check=False) == p.raw()
                            assert bt_step(b, u) < p.bt() <= bt_step(b, u + 1)
                            stats["branches"] += 1
    return stats


def transport(N=8, F=0.05, seed=2027):
    rng = Random(seed)
    C = Counter()
    for d in range(2, 5):
        for levels in [(d + 1,), (d + 2, d + 1), (d + 1, d + 1), (d + 2, d + 1, d + 1)]:
            for r in range(4):
                for s in range(1, d):
                    for length in (1, 2):
                        for sub in combinations_with_replacement(range(s + 1), length):
                            for pos in (False, True):
                                if not pos and not sub[0]:
                                    continue
                                q = ac.Cascade(levels, r, s, sub[::-1], pos)
                                y = q.raw()
                                if max(y) > 10**13:
                                    continue
                                assert q.y() == normalize(y, shortcuts=False), (
                                    q,
                                    y,
                                    q.y(),
                                    normalize(y, shortcuts=False),
                                )
                                assert bt_standard(q.bt())
                                C["pairs"] += 1
                                if not pos:
                                    for n in (1, 2):
                                        s0 = ac.Cascade(
                                            levels,
                                            r,
                                            s,
                                            sub[::-1][:-1] + (sub[0] - 1,) * n,
                                        )
                                        z = w.step(y, n, check=False)
                                        assert z == s0.raw(), (q, n, z, s0.raw())
                                        assert q.run(n) < s0.bt() <= q.run(n + 1)
                                    continue
                                for _ in range(N):
                                    n = rng.randrange(3)
                                    if len(y) > 12 or max(y) > 10**8:
                                        n = 0
                                    f, b = ac.initial(q, n, check=rng.random() < F)
                                    C["starts"] += 1
                                    for j in range(10):
                                        if not f.y:
                                            break
                                        if (
                                            len(f.y) > 24
                                            or max(f.y) > 10**10
                                            or rng.random() < 0.27
                                        ):
                                            end = rng.randrange(
                                                1, min(len(f.y) + 1, 21)
                                            )
                                            f = ac.Chart(f.y[:end], q, f.offset)
                                            b = b[: f.width]
                                        if max(f.y) > 10**11:
                                            break

                                        def step(c, b, n):
                                            try:
                                                hard = rng.random() < F
                                                C["moves"] += 1
                                                C["hard"] += int(hard)
                                                z, t = ac.descend(c, b, n, check=hard)
                                                return z, t
                                            except Exception:
                                                print("ERR", q, c.y, n, flush=True)
                                                raise

                                        if f.y[-1] > 2 and rng.random() < 0.45:
                                            cap = rng.randint(
                                                max(2, f.y[-1] - 7), f.y[-1]
                                            )
                                            while f.y[-1] > cap:
                                                z, t = step(f, b, 1)
                                                f = ac.Chart(
                                                    z.y[: len(f.y)], q, f.offset
                                                )
                                                b = t[: f.width]
                                        n = (
                                            rng.choice([1, 1, 1, 2])
                                            if max(f.y) < 10**7
                                            else 1
                                        )
                                        f, b = step(f, b, n)

    return C


if __name__ == "__main__":
    import sys

    print(globals()[sys.argv[1]](*map(int, sys.argv[2:])))
