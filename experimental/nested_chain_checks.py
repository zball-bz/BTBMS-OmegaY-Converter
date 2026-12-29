"""在任意深的内外右路同时取若干同费位置。"""

from collections import Counter
from random import Random

from experimental import nested_chain as nc
from experimental import outer_loop_checks as outer
from full.normal_y import normalize
from low.bridge import to_BT


def examples(count, m, rng):
    for V in ((0,), (1,), (2,), (2, 1), (1, 0), (0, 0, 0), (2, 0)):
        J = (((V[0] + 1,), ()),)
        for k in range(1, 4):
            r = J * 2 + ((V, J + ((V + (0,), ()),)),)
            if not nc.dt.valid(r):
                continue
            for F in ((), ((V + (0, 0), ()),), J):
                a = (F,) * k
                if V[0] or len(V) >= 3:
                    yield nc.dt.Direct(r), a
                yield nc.lt.LiftedTree(V[0] + 1, r), a
    for j in range(1, m + 2):
        V = (1,) + (0,) * j
        u = V + (0,)
        rows = (((2,), ()), (V, (((1, 1), ()), (u, ()))))
        for i in range(j - 1, -1, -1):
            rows = (((2 + j - i,), ()), (V[: i + 1], rows))
        for k in (1, 2, 3):
            for tree in (nc.dt.Direct(rows), nc.lt.LiftedTree(j + 1, rows)):
                for E in ((((u + (0,), ()),),) * k, ((),) * k):
                    yield tree, E
    for H in sorted(set(outer.samples(rng, count, m))):
        P = tuple(nc.ol.steps(H))
        V = P[-2][-1][0]
        limit = H[0][0][0]
        pool = [(), ((V + (0, 0), ()),), ((V + (0, 0, 0), ()),)]
        for _ in range(3):
            x = rng.choice(H)
            if x[0] > V + (0,) and nc.dt.valid((x,), V + (0,)):
                pool.append((x,))
        x = tuple(
            sorted([rng.choice(pool) for _ in range(rng.randint(1, 5))], reverse=True)
        )
        yield nc.dt.Direct(H), x
        d = limit + rng.randint(0, 1)
        a = rng.choice((0, d))
        tree = nc.lt.LiftedTree(d, H, a)
        yield tree, x


def test(count=35, m=2, steps=12, seed=6653):
    rng = Random(seed)
    s = Counter()
    seen = {}
    for A, E in examples(count, m, rng):
        try:
            t = nc.NestedChain(A, E)
        except ValueError:
            s["filtered"] += 1
            continue
        y = t.y()
        b = t.bt()
        assert nc.translate(y) == b and nc.translate(b, True) == y, (y, t)
        if t.lift:
            assert normalize(t.raw()) == y
        if y in seen:
            assert seen[y] == b
        seen[y] = b
        s["lifted" if t.lift else "outer"] += 1
        s["nested"] += int(len(tuple(nc.ol.steps(A.rows))) > 2)
        s["rich"] += int(any(E))
        s["long"] += int(len(E) > 1)
        n = rng.randint(0, 2)
        f = t.branch(n)
        for j in range(steps):
            if not f.y:
                break
            q = f.real() if t.lift else f.y
            r = rng.choice((0, 0, 1, 1, 2)) if len(q) < 29 and max(q) < 10**6 else 0
            if t.lift:
                f, kind = f.move(r, check=j < 2)
                s[kind] += 1
            else:
                f = f.step(r)
            s["moves"] += 1
    assert [seen[y] for y in sorted(seen)] == sorted(set(seen.values()))
    for k in range(3, 7):
        V = (0,) * k
        R = (((1,), ()), (V, (((1,), ()), (V + (0,), ()))))
        A = nc.dt.Direct((((1,), ()),) + R)
        for i in range(1, 4):
            t = nc.NestedChain(A, (((V + (0, 0), ()),),) * i)
            assert to_BT(t.y()) == t.bt()
            s["low"] += 1
    print(dict(s), flush=True)


if __name__ == "__main__":
    import sys

    test(*map(int, sys.argv[1:]))
