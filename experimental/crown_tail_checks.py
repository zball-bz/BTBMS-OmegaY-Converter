"""混合根段后的闭价和外名。原始支、末组内部的充值，以及真实可达。"""

from collections import Counter
from random import Random

from experimental import crown_tail as k
from full import calibrated as cal
from full import weak_y as w
from low.native_bt import bt_step, reachable


def inputs(count, dmax, seed):
    r = Random(seed)
    pool = (
        (),
        (1,),
        (1, 1),
        (1, 2),
        (1, 2, 2),
        (1, 2, 3),
        (1, 2, 4),
        (1, 3),
        (1, 3, 3),
    )
    for j in range(count):
        d = r.randrange(dmax + 1)
        a = 2 * (d + 1)
        u = tuple(
            sorted(
                (
                    (r.randint(a, a + 5), r.choice(pool) if j % 3 else ())
                    for _ in range(r.randint(1, 3))
                ),
                reverse=True,
            )
        )
        if j % 5 == 0:
            u = ((a, ()),)
        y = r.choice(pool)
        b = tuple((i, cal.predict(t) if t else ()) for i, t in u)
        yield d, u, b, y, cal.predict(y) if y else ()


def test(count=70, dmax=2, seed=3372):
    score = Counter()
    seen = {}
    for d, t, r, y, b in inputs(count, dmax, seed):
        for u, v in [(None, None), (y, b)]:
            X = k.build(False, t, d, u)
            A = k.build(True, r, d, v)
            assert k.read(True, A) == (r, d, v)
            p = k.read(False, X)
            if p != (t, d, u):
                print("miss", d, t, u, p, X, flush=True)
                score["miss"] += 1
            else:
                assert k.translate(X) == A and k.translate(A, True) == X
                score["round"] += 1
            assert X not in seen or seen[X] == A
            seen[X] = A
            score["samples"] += 1
        X = k.crown(t, d)
        A = k.root(r, d)
        S = k.material(t, d, (1,))
        for j in range(3):
            assert w.step(X, j, check=False) == S
            S = k.material(t, d, S)
            assert k.install(r, d, bt_step(A, j)) == bt_step(A, j + 1)
            score["level"] += 1
        y0 = k.material(t, d, k.thin(y) + (1,))
        A0 = k.install(r, d, (b if any(b) else ((),) + b) + ((),))
        h = len(k.mx.bform(r))
        cost = k.install(r, d, b if any(b) else ((),) + b)[-1][0][1]
        for j in range(3):
            a = bt_step(A0, j)
            assert a[-1] == ((0, cost),) * (j + 1)
            start = w.step(y0, j, check=False)
            C = w.encode(start, check=False)
            H = w.extend((), 2, d + 1)
            q = next(
                i
                for i in range(len(C) - 1, -1, -1)
                if C[i] and len(C[i]) > 2 and C[i][2] == H and not any(C[i][3:])
            )
            assert q == len(k.mx.raw(t))
            width = q - 2 + 1 + len(k.thin(y))
            assert len(C) == 2 + (j + 1) * width
            for i in range(1, j + 1):
                p = 2 + width * i
                assert C[p][p - width] == w.extend((), p - width, 0)
                assert C[p][q + (i - 1) * width] == w.extend((), 0, 0)
                assert C[p + q - 2][p] == w.extend((), p, d + 1)
                score["copy"] += 1
            if j == 1 and len(k.mx.bform(r)) <= 6:
                source = bt_step(A0, 10)
                drop = source[:-1] + (source[-1][:-1] + ((0, ()),),)
                b0 = bt_step(drop, 4)
                assert reachable(source, b0)
                for g in range(4):
                    assert b0[h * g + 1][0][0] == g * h
                    assert b0[h * (g + 1)][0][0] == g * h
                score["native"] += 1
        score["words"] += 1
    assert [seen[x] for x in sorted(seen)] == sorted(set(seen.values()))
    score["unique"] = len(seen)
    print(dict(score), flush=True)


def release(count=24, dmax=3, seed=183):
    from experimental.mixed_siblings_cover import Stage
    from full import grades as gr

    score = Counter()
    for d, t, r, y, v in inputs(count, dmax, seed):
        G = tuple(u for u, _ in r)
        b = v if any(v) else ((),) + v
        H = k.install(G, d, b + ((),))
        S = bt_step(H, 8)
        E = S[:-1] + (S[-1][:-1] + ((0, ()),),)
        U = bt_step(E, 4)
        a = len(G) + 1
        P = U[: 3 * a]
        assert reachable(S, P)
        q = Stage(
            (1, 2, 4),
            d,
            gr.encode(P),
            (0, a, 2 * a),
            (0, 0, 0),
            (((), 0), ((), 0), (G, 1)),
            (0, 0, d),
            (3, 4, 0),
        )
        q.check(True)
        assert q.real() == k.mx.raw(G)
        for j in (0, 1):
            x, h = q.run(j, check=True)
            score[h] += 1
            assert x.real() == w.step(k.mx.raw(G), j, check=False)
        score["terms"] += 1
    print(dict(score), flush=True)


if __name__ == "__main__":
    import sys

    {"test": test, "release": release}[sys.argv[1]](*map(int, sys.argv[2:]))
