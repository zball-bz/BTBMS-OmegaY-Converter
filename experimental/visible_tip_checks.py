"""有私表的末次正重复。可见位置的层号、严格改价、真支和原生可达。"""

from collections import Counter
from random import Random

from experimental import right_plateau as rp
from experimental import visible_tip as ct
from full import grades as bt
from full import weak_y as w
from full.normal_y import normalize
from low.native_bt import reachable


def samples(rng, count, degree):
    for i in range(count):
        e = rng.randint(1, degree)
        length = rng.randint(0, 2)
        W = tuple(
            sorted((rng.randint(e, degree) for _ in range(length)), reverse=True)
        ) + (e,)
        h = W[0]
        depth = rng.randint(2, 4)
        prev = []
        if rng.randrange(2):
            P = W[:-1]
            if not P and h > 1:
                P = (h - 1,)
            if P:
                prev = [((((h + depth + 2,), ()),), P)]
        early = []
        for j in range(depth - 1):
            t = h + depth - j
            G = (((t,), ()),)
            if i % 3:
                G += (((t - 1,), (((t - 1, 0), ()),)),)
            early.append((G, W))
        if i % 2 == 0:
            G = (((h + 1,), ()),)
        if i % 3 == 0:
            G = (((h + 1,), ()), (W + (1,), ()))
        if i % 5 == 0:
            G = (((h + 1,), ()), (W + (0,), ()))
        if i % 4 == 0:
            G = tuple((W + (j,), ()) for j in range(e, -1, -1))
            if i % 8 == 0:
                G = G[:1]
            early = [(G, W)] * (depth - 1)
        T = rp.path(prev + early + [(G, W)])
        D = T[0][0][0]
        yield T, None, 0
        yield T, D, rng.choice((0, D, D - 1))


def inputs(rng, count, degree):
    for T, D, a in samples(rng, count, degree):
        try:
            yield ct.Tip(T, D, a)
        except ValueError:
            continue


def test(count=42, degree=3, trials=2, steps=17, seed=73190):
    rng = Random(seed)
    s = Counter()
    seen = {}
    for z in inputs(rng, count, degree):
        y, b = z.y(), z.bt()
        assert ct.translate(y) == b and ct.translate(b, True) == y
        if max(y) < 10**6:
            assert normalize(z.raw()) == y
            s["norm"] += 1
        assert y not in seen or seen[y] == b
        seen[y] = b
        s["terms"] += 1
        s["normalized"] += int(len(z.y()) != len(z.raw()) + 3 * int(z.inner))
        s["lifted"] += int(z.inner)
        s["private"] += int(bool(z.rows[:-1]))
        s["deeper"] += int(z.rows[-1][0] != z.W)
        assert z._lay()[0] == w.encode(z.raw(), check=False)
        for j in range(trials):
            n = rng.randrange(4)
            cert = j == 0 and n <= 1 and len(y) <= 16 and max(y) < 100000
            q = z.branch(n, cert)
            if cert:
                s["entry"] += 1
            for l in range(steps):
                if not q.y:
                    break
                actual = q.real() if z.inner else q.y
                if len(actual) > 29 or max(actual) > 10**6:
                    break
                k = rng.choice((0, 0, 0, 1, 1, 2))
                verify = cert and l < 2
                if z.inner:
                    a, kind = q.move(k, check=verify)
                else:
                    if len(q.b) > 75:
                        break
                    if q.cert != verify:
                        q = ct.oc.State(q.y, q.b, q.units, q.conf, verify)
                    a = q.step(k)
                f = lambda x: bt.decode(x.B) if z.inner else x.b
                if verify:
                    assert reachable(f(q), f(a))
                    s["native"] += 1
                assert w.step(actual, k, check=False) == (a.real() if z.inner else a.y)
                q = a
                s["steps"] += 1
    assert [seen[y] for y in sorted(seen)] == sorted(set(seen.values()))
    from experimental.direct_user import Visit
    from full.chain_mass import direct

    for D in range(1, 5):
        x = direct((D,), 1)
        for k in range(D + 1):
            v = x[:2] + (x[-1] + 1 + k, x[-1])
            t = ct.Tip.read(False, v)
            ref = Visit(v[1], k, v[-1])
            assert v == ref.y() and t.bt() == ref.bt()
            s["direct_user"] += 1
    print(dict(s), flush=True)


if __name__ == "__main__":
    import sys

    test(*map(int, sys.argv[1:]))
