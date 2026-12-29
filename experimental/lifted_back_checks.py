"""晚旧根的两列循环。检验真实支、同层上界、低段改进和晚端试验位置。"""

from collections import Counter
from functools import lru_cache
from random import Random

from experimental import lifted_back as lb
from experimental import m_open as op
from experimental.m_packets import A, cap
from full import grades as bt
from full import weak_y as w
from full.normal_y import normalize
from low.native_bt import _prefix, _word, bt_step


def one(i, k=0):
    return w.extend((), i, k)


def stop(f, j, p):
    return next((k for k in range(j, len(f)) if not f[k] or f[k][0][0] < p), len(f))


def rel(t, x):
    return bt.key((0, t), x)[1]


def price(d, a, v):
    return (op.named(v, d),) + (((a, ()),) if a else ())


@lru_cache(32000)
def bound(d, a, v, y, n):
    return lb.block(d, a, v, y, n)


@lru_cache(16000)
def profile(d, a, v, y, t, n):
    if t > bound(d, a, v, y, n):
        return None
    active = []
    cut = 0
    while cut < len(t):
        x = y + cut + 1
        if t[cut] != tuple((y, h) for h in lb.stem(d, a, v, x) + (bt.BARE,)):
            break
        k = stop(t, cut + 1, x)
        F = t[cut + 1 : k]
        for j, c in enumerate(F):
            if c[0][0] != x:
                continue
            assert c[0][1] == bt.BARE
            if len(c) > 1:
                assert c[1][0] <= v
                if c[1][0] == v:
                    assert n > 0
                    z = x + j + 1
                    u = 1
                    while u < len(c) and c[u][0] == v:
                        u += 1
                    P = bt.strength(c[:u], z)
                    assert P <= price(d, a, v)
                    if P == price(d, a, v):
                        assert u == len(c)
                        assert F[j + 1 : stop(F, j + 1, z)] <= bound(d, a, v, z, n - 1)
        active.append(rel(F, x))
        cut = k
    assert all(i >= j for i, j in zip(active, active[1:]))
    E = tuple(active)
    ell = 0
    if cut < len(t):
        x = y + cut + 1
        c = t[cut]
        assert c <= tuple((y, h) for h in lb.stem(d, a, v, x))
        if c == tuple((y, h) for h in lb.stem(d, a, v, x)):
            F = t[cut + 1 : stop(t, cut + 1, x)]
            assert rel(F, x) < rel(t, y), (d, a, v, y, n, t, F, rel(t, y), rel(F, x))
            H = profile(d, a, v, x, F, n)
            assert H[0] <= E
            if H[0] == E:
                ell = H[1] + 1
    return E, ell, cut


def verify(item, b, n, s):
    d, a = item.d, item.first

    def walk(f, prior):
        stack = list(prior)
        start = len(stack)
        for j, c in enumerate(f):
            y = start + j
            t = f[j + 1 : stop(f, j + 1, y)]
            s["positions"] += 1
            q = ()
            for k, (p, h) in enumerate(c):
                q = op.add(q, bt.key(h, y))
                s["fees"] += 1
                for v, z in stack[p]:
                    if start <= p and y - p <= z[2]:
                        assert c == tuple(
                            (p, h) for h in lb.stem(d, a, v, y) + (bt.BARE,)
                        )
                        s["exception"] += 1
                        continue
                    assert q <= price(d, a, v), (b, n, d, a, v, p, y, c, z)
                    if q == price(d, a, v):
                        assert k + 1 == len(c)
                        e = profile(d, a, v, y, t, n)
                        assert e is not None and e[:2] < z[:2]
                        s["strict"] += 1
                        s["E_drop"] += int(e[0] < z[0])
            views = []
            for v in range(y):
                if q > price(d, a, v):
                    continue
                r = profile(d, a, v, y, t, n)
                if r is not None:
                    views.append((v, r))
                    s["readable"] += 1
                    s["high"] += len(r[0])
                    s["nonempty"] += sum(bool(a) for a in r[0])
            stack.append(views)
            for p, (u, f1) in c:
                if f1:
                    walk(f1, stack)

    walk(b, ())


def ports(obj, s):
    p, q, g, h = 1, 2, 3, 4
    d, a = obj.d, obj.first
    y = w.step(obj.raw(), 19, check=False)
    markers = [(5 + 2 * j, 6 + 2 * j) for j in range(8)]
    reserve = list(range(21, len(y)))
    ordinary = []
    first = []

    def verify():
        table, profiles = w.packed(y, check=False)
        L = one(0)
        S = one(p, a)
        assert table[q][p] >= one(p, d + 1) and table[g][q] >= one(p, d + 1)
        for j, (t, r) in enumerate(markers):
            assert table[r][t] >= one(t)
            for z in (t, r):
                assert table[z][p] >= S
                for b in (q, g, h):
                    assert table[z][b] >= L
                for u, v in markers[:j]:
                    assert table[z][u] >= L and table[z][v] >= L
                for z1 in reserve:
                    assert table[z1][z] >= L
        t, r = markers[2]
        for x in ordinary:
            assert table[t][x] >= S and table[r][x] >= S and profiles[x].floor(S) == S
            for k in range(a):
                assert profiles[x].floor(w.extend(S, x, k)) == w.extend(S, x, k)
                s["boundary"] += 1
        for j, jj in first:
            assert table[jj][j] >= one(j, d + 1)
            for i in (p, t, r):
                assert table[i][jj] >= A(j, jj, d, d)
        s["stations"] += 1
        s["maxlen"] = max(s["maxlen"], len(y))
        return table

    def bump(c, H, via):
        nonlocal p, q, g, h, y, markers, reserve, ordinary, first
        before = verify()
        delta = len(y) - 1 - c
        y = cap(y, c, H, 1, via)

        def f(i):
            return i + delta if i >= c else i

        p, q, g, h = map(f, (p, q, g, h))
        markers = [(f(t), f(r)) for t, r in markers]
        ordinary = list(map(f, ordinary))
        first = [(f(i), f(j)) for i, j in first]
        reserve = list(map(f, reserve[:-1]))
        y = y[: reserve[-1] + 1]
        after = verify()
        for i in range(len(before) - 1):
            for j, v in enumerate(before[i]):
                assert after[f(i)][f(j)] == w.moved(v, c, delta)
                s["moved"] += 1

    verify()
    for j in range(2):
        t, r = markers[2]
        bump(t, one(t), r)
        ordinary.append(t)
        verify()
    oldq = q
    bump(q, one(p, d + 1), g)
    oldp = p
    bump(p, one(p, d + 1), q)
    first.append((oldp, oldq))
    before = verify()
    t, r = markers[2]
    # 全时失败的受界见证可移入定义址以前，且新的组不丢失。
    a1 = w.encode(cap(y, t, one(t), 1, r)[: len(y)], check=False)
    assert a1[:-1] == before[:-1] and all(a1[-1][j] >= one(p, a) for j in ordinary)
    # 良序门按晚一组问，两个算术控制对新缝均有最低行。
    t, r = markers[5]
    a1 = w.encode(cap(y, t, one(t), 1, r)[: len(y)], check=False)
    assert a1[:-1] == before[:-1] and all(a1[-1][j] >= one(0) for j in markers[3])
    s["ports"] += 1


def test(count=180, dmax=2, steps=18, seed=16458):
    rng = Random(seed)
    s = Counter()
    cases = [lb.LiftedBack(d, a) for d in range(dmax + 1) for a in range(d + 1)]
    for obj in cases:
        assert normalize(obj.raw()) == obj.y()
        assert w.standard(obj.y())
        t = obj.y()[8]
        a = obj.first
        c = t + 4 + a * (a + 4) * (a + 5) // 6
        assert obj.y()[9:] == (c, c + a + 3)
        assert lb.translate(obj.y()) == obj.bt()
        assert lb.translate(obj.bt(), True) == obj.y()
        for n in range(5):
            assert bt_step(obj.bt(), n) == obj.actual(n)
            s["syntax"] += 1
        ports(obj, s)
    for i in range(count):
        obj = rng.choice(cases)
        n = rng.randrange(5)
        b = obj.actual(n)
        for j in range(steps):
            if not b:
                break
            verify(obj, bt.encode(b, check=False), n, s)
            s["tables"] += 1
            b = bt_step(b, rng.choice((0, 0, 1, 1, 2, 3)))
            m = len(tuple(_word(b)))
            if m > 110:
                b = _prefix(b, rng.randrange(24, 100))
        A = obj.branch(n)
        for j in range(steps):
            if not A.y or len(A.y) > 21:
                break
            A, m = A.move(rng.choice((0, 0, 1, 1, 2)), check=i % 4 == 0)
            s[m] += 1
            s["moves"] += 1
            s["cert"] += int(i % 4 == 0)
    print(dict(s), flush=True)


if __name__ == "__main__":
    import sys

    test(*map(int, sys.argv[1:]))
