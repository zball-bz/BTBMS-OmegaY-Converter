"""在压缩的每一层检查末切的付款分流，包括由中途发送者转入的情形。"""

from collections import Counter
from functools import lru_cache
from random import Random

from experimental import lifted_checks as sample
from experimental import lifted_loop as ll
from experimental import lifted_shelf as ls
from experimental import m_open as op
from experimental.lifted_back_checks import price, rel, stop
from full import grades as bt
from low.native_bt import _prefix, _word, bt_step


@lru_cache(24000)
def active(obj, v, z, n):
    return ll.lt.priced(obj.before + (ls.leaf,), obj.d, obj.first, v, z) + ll.cycle(
        obj.d, obj.first, v, z, z + ll.lt.dt.width(obj.before) + 1, n
    )


def check(obj, F, n, s):
    d, a = obj.d, obj.first
    H = ll.lt.dt.width(obj.before)

    def walk(f, l):
        bank = list(l)
        start = len(l)
        for i, c in enumerate(f):
            j = start + i
            T = f[i + 1 : stop(f, i + 1, j)]
            q = ()
            claims = []
            s["positions"] += 1
            for m, (p, h) in enumerate(c):
                q = op.add(q, bt.key(h, j))
                s["payments"] += 1
                Y, Z = bank[p]
                for v, B, y, Ty, ell in Y + Z:
                    if p == y and start <= p and j - p <= H:
                        s["skip"] += 1
                        continue
                    if q < B:
                        continue
                    if q > B:
                        assert p == y and q == B + (bt.BARE,) and m and m + 1 == len(c)
                        continue
                    if p != y:
                        assert ell >= 1
                    s["exact"] += 1
                    s["transfer"] += int(p != c[0][0])
                    if len(c) == m + 1:
                        assert rel(T, j) < Ty, (obj, F, c, p, j, v, y, T)
                        s["early"] += 1
                        continue
                    assert c[m + 1 :] == ((y, bt.BARE),), (p, y, j, c)
                    if p != y:
                        ell -= 1
                    assert T <= ll.cycle(d, a, v, y, j, ell), (
                        d,
                        a,
                        F,
                        c,
                        p,
                        j,
                        v,
                        y,
                        T,
                    )
                    s["remain"] += 1
                    s["second"] += int(p != y)
                    claims.append((v, B, y, Ty, ell))
            roots = []
            if q and q[0][1]:
                for v in range(j):
                    B = price(d, a, v)
                    if q != B:
                        continue
                    if (
                        ll.lt.priced(obj.before, d, a, v, j)
                        <= T
                        <= active(obj, v, j, n)
                    ):
                        roots.append((v, B, j, rel(T, j), n))
                        s["roots"] += 1
            bank.append((roots, claims))
            for p, (k, F1) in c:
                if F1:
                    walk(F1, bank)

    walk(F, ())


def test(count=450, dmax=2, depth=22, seed=14803):
    rng = Random(seed)
    s = Counter()
    pool = []
    for d in range(dmax + 1):
        for a in range(d + 1):
            pool.extend(
                ll.Loop(d, a, z.rows)
                for z in sample.inputs(rng, 70, d, a)
                if z.rows[-1:] != (ls.leaf,)
            )
            pool.extend([ll.Loop(d, a)] * 12)
    for i in range(count):
        obj = rng.choice(pool)
        n = rng.randrange(5)
        c = obj.actual(n)
        for j in range(depth):
            if not c:
                break
            check(obj, bt.encode(c, check=False), n, s)
            s["charts"] += 1
            c = bt_step(c, rng.choice((0, 0, 0, 1, 1, 2, 3)))
            l = len(tuple(_word(c)))
            if l > 125:
                c = _prefix(c, rng.randrange(25, 120))
    print(dict(s))


if __name__ == "__main__":
    import sys

    test(*map(int, sys.argv[1:]))
