"""单标列与整列交替，直接互核、原生逐支覆盖。"""

from collections import Counter
from itertools import combinations_with_replacement
from random import Random

from experimental import mixed_siblings as h
from experimental.mixed_siblings_cover import enter, o
from full import calibrated as cal
from low.native_bt import bt_step, show_bt


def words(num=200, d=6, seed=3357):
    r = Random(seed)
    s = Counter()
    seen = {}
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

    def unit(P, kind, end=False):
        bpars = tuple((a, cal.predict(t) if t else ()) for a, t in P)
        try:
            B = h.build(True, bpars, end)
        except ValueError:
            s["bt_invalid"] += 1
            return
        y = h.build(False, P, end)
        if not h.read(False, y) == (P, end):
            s["unread"] += 1
            if s["unread"] <= 5:
                print("miss", P, end, y, show_bt(B)[:120], h.read(False, y), flush=True)
        else:
            assert h.translate(y) == B and h.translate(B, True) == y
            s["roundtrip"] += 1
        assert h.read(True, B) == (bpars, end)
        if B in seen:
            assert y == seen[B]
        seen[B] = y
        if end:
            x = len(B) - 2
            X = h.raw(P, end)
            v = X[:-1]
            w = B[:-1]
            f = h.header(P[-1][0])[0]
            for j in range(3):
                assert h.w.step(X, j, check=False) == v
                assert bt_step(B, j) == w
                s["cross"] += 1
                v = X[:-1] + tuple(i + f - 1 for i in v[1:])
                w = B[:-1] + h.ps.attach(x, w)
        s[kind] += 1

    for k in range(1, 5):
        for u in combinations_with_replacement(range(1, d + 1), k):
            p = tuple((a, ()) for a in u[::-1])
            unit(p, "basic")
            if k == 1 or p[-2] > p[-1]:
                unit(p, "end", True)
    for i in range(num):
        t = tuple(
            sorted(
                ((r.randint(1, d), r.choice(pool)) for j in range(r.randint(1, 5))),
                reverse=True,
            )
        )
        if i % 3 == 0:
            t = t[:-1] + ((t[-1][0], ()),)
        end = i % 3 == 0 and (len(t) < 2 or t[-2][0] > t[-1][0])
        unit(t, "weak", end)
    prev = None
    for b in sorted(seen):
        if prev and seen[prev] >= seen[b]:
            print("ORDER", show_bt(prev), seen[prev], show_bt(b), seen[b], flush=True)
            raise ValueError
        prev = b
    assert not s["unread"]
    print(num, d, seed, len(seen), dict(s), flush=True)


def run(K=40, deg=1, seed=729, allcert=False):
    r = Random(seed)
    S = Counter()
    for i in range(K):
        m = r.randint(2, 4)
        d = tuple(sorted((r.randint(1, 2 * deg + 2) for j in range(m)), reverse=True))
        n = r.randint(0, 2)
        hist = []
        z = enter(d, n, False)
        for j in range(50):
            if not z.y:
                break
            if len(z.real()) >= 120:
                break
            ell = (
                0
                if len(z.y) > 19 or len(z.real()) >= 49 or max(z.real()) > 10**9
                else r.choice((0, 0, 0, 0, 1, 1, 2))
            )
            cert = allcert or i % 21 == 0 and j < 18
            hist.append(ell)
            S["inside"] += int(bool(z.S.path[-1]) and bool(z.hats[-1][0]))
            try:
                y, kind = z.run(ell, check=cert)
            except Exception:
                print(
                    "fail",
                    i,
                    d,
                    m,
                    n,
                    hist,
                    z.y,
                    z.hats,
                    z.levels,
                    z.f,
                    z.S.path,
                    z.real(),
                    o.disp(z.B)[:280],
                    flush=True,
                )
                raise
            S[kind] += 1
            S["steps"] += 1
            S["cert"] += cert
            z = y
    print(K, deg, seed, dict(S), flush=True)


if __name__ == "__main__":
    import sys

    {"run": run, "words": words}[sys.argv[1]](*map(int, sys.argv[2:]))
