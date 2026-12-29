"""三裸与其后的高档上界，不作等号判定。"""

from collections import Counter
from random import Random

from experimental import cross_three as c
from full.normal_y import normalize
from low.native_bt import bt_step, reachable


def endpoints(dmax=7, nmax=3):
    s = Counter()
    for D in range(1, dmax + 1):
        E = c.gr.decode(((), ((0, (D, ())),), ((1, c.o.bare), (1, c.o.bare))))
        assert c.bt_standard(E)
        nose = (1, 2, 4) + c.unit(D)
        between = normalize(c.raw(D) + (D + 17,))
        prev = ()
        for j in range(D + 1):
            Y, B = c.standards(D, j)
            assert prev < Y
            if j == 0:
                assert Y < between
            if j == 1:
                assert between < Y
            prev = Y
            assert c.bt_standard(B) and B < E and reachable(E, B)
            s["ends"] += 1
            for n in range(nmax + 1):
                q = c.branch(D, j, n, True)
                assert q.B == c.gr.encode(bt_step(B, n + 2))
                assert q.real() == c.w.step(nose + (D + 12 + j,), n, check=False)
                s["entries"] += 1
    print(dict(s), flush=True)


def test(K=75, dmax=3, seed=58959, cert=8):
    r = Random(seed)
    s = Counter()
    for i in range(K):
        D = r.randint(1, dmax)
        j = r.choice((0, r.randint(1, D), D))
        n = r.randint(0, 4)
        a = c.branch(D, j, n, i % cert == 0)
        hist = []
        for l in range(48):
            if not a.y or len(a.y) > 65:
                break
            y = a.real()
            k = r.choice((0, 0, 0, 0, 1, 1, 2)) if len(y) < 49 and max(y) < 10**8 else 0
            hist.append(k)
            check = i % cert == 0 and l < 25
            try:
                z, kind = a.run(k, check)
            except Exception:
                print(
                    "FAIL",
                    i,
                    D,
                    j,
                    n,
                    hist,
                    y,
                    a.y,
                    a.credit,
                    a.low,
                    a.f,
                    a.S.path,
                    c.o.disp(a.B)[:260],
                    flush=True,
                )
                raise
            s[kind] += 1
            s["true"] += check
            s["steps"] += 1
            s["depth"] = max(s["depth"], max(map(len, z.S.path), default=0))
            a = z
    print(dict(s), flush=True)


if __name__ == "__main__":
    import sys

    {"endpoints": endpoints, "test": test}[sys.argv[1]](*map(int, sys.argv[2:]))
