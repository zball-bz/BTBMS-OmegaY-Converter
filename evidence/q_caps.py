"""Check model of open q-profiles and lower embeddings across q-cap normalization."""

import sys
from collections import Counter
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from low.static_norm import (
    change,
    normalize,
    ordered,
    parents,
    rows,
    scan,
    shortest,
    standard,
    top,
)

M = (2,)
D = (3,)


def e(p):
    return p, ()


def d(p):
    return ((p, M),)


def packet(g):
    if not g or g[:2] != ((), ((0, D),)):
        return False
    if not ordered(g):
        return False
    A = rows(g)
    for i, c in enumerate(A[2:], 2):
        if c[0] not in (((),), ((), ())) or c[1]:
            return False
        if top(c) > (M,):
            return False
        if top(c) == (M,) and c[0] != ((), ()):
            return False
        if not top(c[2:]):
            if c[0] != ((), ()) or i + 1 >= len(g) or g[i + 1] != d(i):
                return False
    return True


def terminal(g):
    return (
        g
        and len(g[-1]) == 2
        and g[-1][0][0] > 1
        and g[-1][0][1] == ()
        and g[-1][1] == e(0)
    )


def cap(g, h=(1, 100)):
    return g[:-1] + (g[-1][:1], ((len(g) - 1, h),))


def verify(g):
    assert packet(g)
    G = rows(g)
    stat = Counter()
    while True:
        h = shortest(G)
        a = parents(G)
        if h is None:
            break
        assert h[0] > 1, (a, h)
        A = change(G, h)
        b = parents(A)
        assert packet(b), ("outside", a, h, b)
        if terminal(a):
            assert terminal(b), ("last q lost", a, h, b)
            if h[3] + 1 == len(a):
                stat["last"] += 1
                assert normalize(cap(b), verify=True) <= normalize(
                    cap(a), verify=True
                ), (
                    "end",
                    a,
                    b,
                )
            else:
                stat["early"] += 1
                assert parents(change(rows(cap(a)), h)) == cap(b), (
                    "weak commutation",
                    a,
                    h,
                    b,
                )
        G = A
    if terminal(a):
        stat["active"] += 1
        C = cap(a)
        assert standard(rows(C)), ("noncanon", a, C, scan(rows(C)))
        assert C == normalize(cap(g), verify=True) < a, (
            g,
            a,
            C,
            normalize(cap(g), verify=True),
        )
    elif a[-1][0][1] == M:
        stat["omega"] += 1
    if len(g) >= 4 and g[-1] == d(len(g) - 2) and g[-2] != (e(0), e(0)):
        h = (1, 77)

        def replace(t):
            return t[:-1] + (((len(t) - 2, h),),)

        assert a[-1] == d(len(a) - 2)
        assert normalize(replace(g), verify=True) == replace(a)
        stat["Gcap"] += 1
    stat["total"] += 1
    return stat


def sample(n=150, caplen=10):
    R = Random(345098)
    stats = Counter()
    for k in range(n):
        g = ((), ((0, D),), (e(0), e(0)), d(2))
        for j in range(R.randint(2, caplen)):
            U = [i for i in range(2, len(g)) if rows(g)[i][0] == ((), ())]
            if not U:
                break
            if R.random() < 0.05:
                g += ((e(0), e(0)), d(len(g)))
                continue
            a = R.choice(U)
            if R.random() < 0.5:
                a = U[-1]
            c = R.choice(
                [
                    (e(a),),
                    (e(a), e(0)),
                    (e(a), e(a)),
                    (e(a), e(a), e(a)),
                    d(a),
                    ((a, (1, R.randint(1, 6))),),
                ]
            )
            if packet(g + (c,)):
                g += (c,)
        for x in range(2, len(g)):
            t = g + ((e(x), e(0)),)
            if packet(t):
                stats.update(verify(t))
        stats.update(verify(g))
    print(stats)


if __name__ == "__main__":
    sample(*map(int, sys.argv[1:]))
