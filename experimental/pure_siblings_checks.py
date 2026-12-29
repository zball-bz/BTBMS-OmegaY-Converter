from collections import Counter
from random import Random

from experimental.pure_siblings_cover import enter, o


def run(K=40, deg=1, seed=729, allcert=False):
    r = Random(seed)
    S = Counter()
    for i in range(K):
        m = r.randint(2, 4)
        d = tuple(sorted((r.randint(1, deg + 1) for j in range(m)), reverse=True))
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


def force():
    s = Counter()
    for d in (
        (2, 1),
        (3, 2),
        (3, 1),
        (3, 3, 1),
        (4, 2, 1),
        (4, 3, 2, 1),
        (3, 2, 2, 1),
        (2, 2, 1, 1),
        (3, 1, 1, 1),
    ):
        for r in (len(d),):
            for i in (0, 1, 2):
                a = enter(d, i, True)
                t = []

                def pay(n, cert):
                    nonlocal a
                    t.append(n)
                    u, k = a.run(n, check=cert)
                    s[k] += 1
                    s["checks"] += cert
                    a = u

                try:
                    pay(0, False)
                    pay(0, False)
                    pay(1, True)
                    j = max(x for x, (v, f) in enumerate(a.hats) if v)
                    while len(a.y) > j + 1:
                        pay(0, False)
                    assert len(a.hats[-1][0]) == r - 1 and len(a.S.path[-1]) == i
                    s["multi"] += i > 0
                    pay(1, True)
                    while len(a.y) > j + 1:
                        pay(0, False)
                    if r > 2:
                        pay(2, True)
                    assert a.y
                except Exception:
                    print(
                        "FAIL",
                        d,
                        r,
                        i,
                        t,
                        a.y,
                        a.f,
                        a.hats,
                        a.S.path,
                        a.real(),
                        o.disp(a.B)[:320],
                        flush=True,
                    )
                    raise
    print(dict(s), flush=True)


def words(count=200, deg=6, seed=136):
    from itertools import combinations_with_replacement

    from experimental import pure_siblings as ps
    from full import calibrated as cal
    from full import weak_y as w
    from full.normal_y import normalize
    from low.native_bt import bt_step

    R = Random(seed)
    seen = {}
    c = Counter()
    for v in range(1, 5):
        for r in combinations_with_replacement(range(1, deg + 1), v):
            q = ps.Group(r[::-1])
            assert ps.Group.read(q.bt(), True) == q == ps.Group.read(q.y())
            assert normalize(q.raw()) == q.y()
            assert ps.translate(q.bt(), True) == q.y() and ps.translate(q.y()) == q.bt()
            seen[q.bt()] = q.y()
            c["pure"] += 1
    pool = (
        (),
        (1,),
        (1, 1),
        (1, 2),
        (1, 2, 1),
        (1, 2, 2),
        (1, 2, 3),
        (1, 2, 4),
        (1, 3),
        (1, 3, 3),
    )
    for i in range(count):
        p = tuple(
            sorted(
                ((R.randint(1, deg), R.choice(pool)) for _ in range(R.randint(1, 4))),
                reverse=True,
            )
        )
        if i % 3 == 0:
            p = p[:-1] + ((p[-1][0], ()),)
        end = bool(i % 3 == 0 and (len(p) == 1 or p[-2][0] > p[-1][0]))
        b = tuple((j, cal.predict(t) if t else ()) for j, t in p)
        B = ps.build(True, b, end)
        q = ps.build(False, p, end)
        assert q == normalize(ps.raw(p, end))
        assert ps.read(True, B) == (b, end) and ps.read(False, q) == (p, end)
        assert ps.translate(B, True) == q and ps.translate(q) == B
        seen[B] = q
        c["mixed"] += 1
        c["cross"] += end
        if end:
            ry = ps.raw(p, end)
            y1 = ry[:-1]
            f = ps.unit(p[-1][0])[0]
            x = len(B) - 2
            b1 = B[:-1]
            for k in range(3):
                assert y1 == w.step(ry, k, check=False)
                assert b1 == bt_step(B, k)
                y1 = ry[:-1] + tuple(a + f - 1 for a in y1[1:])
                b1 = B[:-1] + ps.attach(x, b1)
                c["crosssteps"] += 1
    assert [seen[b] for b in sorted(seen)] == sorted(set(seen.values()))
    c["distinct"] = len(seen)
    print(dict(c), flush=True)


if __name__ == "__main__":
    import sys

    {"run": run, "words": words, "force": force}[sys.argv[1]](*map(int, sys.argv[2:]))
