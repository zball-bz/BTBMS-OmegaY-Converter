"""同额链与实际支逐项对照。"""

from collections import Counter
from random import Random

from experimental import lifted_checks as inp
from experimental import lifted_shelf as ls
from experimental import outer_loop_checks as outer
from experimental import same_chain as sc
from experimental import second_diagonal as sd
from experimental.m_packets import cap
from full.normal_y import normalize
from low.bridge import to_BT


def pool(rng, how, m):
    for d in range(m + 1):
        for k in range(d + 1):
            yield sc.ll.Loop(d, k)
            for h in inp.inputs(rng, how, d, k):
                if h.rows[-1:] != (ls.leaf,):
                    yield sc.ll.Loop(d, k, h.rows)
    for rows in sorted(set(outer.samples(rng, how, m))):
        try:
            yield sc.ol.OuterLoop(rows)
        except ValueError:
            continue


def ports(obj, s):
    a = sc.w.encode(obj.start(), check=False)
    t = sc.w.bad_root(a[-1])
    Q = sc.w.extend((), t, 0)
    S = max(a[t])
    y = sc.w.step(obj.raw(), 6, check=False)
    T = sc.w.encode(y, check=False)
    high = (t,) + tuple(range(len(a) - 1, len(a) + obj.extra - 2))
    assert len(high) == obj.extra
    late = tuple(range(len(y) - 7, len(y)))
    assert high[-1] < late[0] and S < Q
    for c in high:
        for x in late:
            assert T[x][c] == Q
        U = sc.w.encode(cap(y, c, Q, 1)[: len(y)], check=False)
        assert U[:-1] == T[:-1] and all(U[-1][x] >= S for x in late[:-1])
        s["high"] += 1
    for j, x in enumerate(late):
        assert all(T[x][p] == S for p in late[:j])
    s["stations"] += 1


def test(count=29, m=2, steps=10, nmax=5, seed=188623):
    rng = Random(seed)
    s = Counter()
    seen = {}
    for base in pool(rng, count, m):
        n = rng.randint(1, nmax)
        try:
            o = sc.SameChain(base, n)
        except ValueError:
            s["filtered"] += 1
            continue
        y = o.y()
        b = o.bt()
        assert sc.translate(y) == b and sc.translate(b, True) == y, (base, n)
        if y in seen:
            assert seen[y] == b
        seen[y] = b
        if o.lifted:
            assert normalize(o.raw()) == y
        s["lift" if o.lifted else "outer"] += 1
        if s["stations"] < 80:
            ports(o, s)
        i = rng.randint(0, 2)
        f = o.branch(i)
        for j in range(steps):
            if not f.y:
                break
            r = (
                rng.choice((0, 0, 0, 1, 2))
                if len(f.y) < 23 and max(f.y) < 2 * 10**6
                else 0
            )
            if o.lifted:
                f, k = f.move(r, check=j < 2)
                s[k] += 1
            else:
                f = f.step(r)
            s["steps"] += 1
    assert [seen[y] for y in sorted(seen)] == sorted(set(seen.values()))
    for d in range(m + 1):
        for a in range(d + 1):
            z = sd.SecondDiagonal(d, (0, 0), a)
            for n in range(1, nmax + 1):
                v = sc.SameChain(sc.ll.Loop(d, a), n)
                assert v.raw() == sc.w.step(z.raw(), n, check=False)
                assert v.bt() == z.run(n + 1)
                s["pair"] += 1
    for j in range(3, m + 6):
        V = (0,) * j
        x = sc.ol.OuterLoop((((1,), ()), (V, ((V + (0,), ()),))))
        for n in range(1, nmax + 1):
            o = sc.SameChain(x, n)
            assert to_BT(o.y()) == o.bt()
            s["low"] += 1
    print(dict(s), flush=True)


if __name__ == "__main__":
    import sys

    test(*map(int, sys.argv[1:]))
