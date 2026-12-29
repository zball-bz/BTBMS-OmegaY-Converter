"""逐层核对每一次全额向新父、原父及跳过若干父的转付。"""

from collections import Counter
from functools import lru_cache
from random import Random

from experimental import direct_profile as dp
from experimental import lifted_back_checks as lb
from experimental import m_open as op
from experimental import same_chain as sc
from experimental import same_chain_checks as tests
from full import grades as bt
from low.native_bt import _prefix, _word, bt_step


@lru_cache(20000)
def fixture(obj, v):
    if obj.lifted:
        z = obj.base
        return lb.price(z.d, z.first, v), sc.ll.lt.priced(z.before, z.d, z.first, v, 1)
    z = obj.base
    V = z.V
    F = tuple(sc.ol.steps(z.rows))[-1][:-1]
    return tuple((k, ()) for k in V), bt._move(
        bt.encode(((),) + dp.target(F), check=False)[1:], lambda x: x + 1
    )


def heights(V, j):
    return tuple(op.unkey(j, h) for h in V)


@lru_cache(30000)
def shape(V, y, m, b, n):
    # m 次向紧前号付 U，b 为第一次付款以前的固定列数。
    r = y
    out = []
    for i in range(m):
        x = r + 1 + (b if not i else 0)
        out.append(tuple((r, h) for h in heights(V, x) + (bt.BARE,)))
        anchor = r
        r = x
    for i in range(n):
        out.append(tuple((r, h) for h in heights(V, r + 1)) + ((anchor, bt.BARE),))
        r += 1
    return tuple(out)


def satellite(V, x, y, j):
    return tuple(
        tuple((r, h) for h in heights(V, r + 1)) + ((y, bt.BARE),)
        for r in range(x, x + j)
    )


def check(o, b, n, s):
    def walk(f, previous):
        bank = list(previous)
        start = len(previous)
        for i, c in enumerate(f):
            u = i + start
            T = f[i + 1 : lb.stop(f, i + 1, u)]
            key = lb.rel(T, u)
            q = ()
            claims = []
            for j, (p, h) in enumerate(c):
                q = op.add(q, bt.key(h, u))
                s["fees"] += 1
                for V, chain, keys, ell, skip in bank[p]:
                    if p >= start and u - p <= skip:
                        continue
                    if q < V:
                        continue
                    if q > V:
                        assert q == V + (bt.BARE,) and ell is None and j + 1 == len(c)
                        continue
                    s["exact"] += 1
                    s["mixed"] += int(c[0][0] != p)
                    tail = c[j + 1 :]
                    if not tail:
                        assert key < keys[0]
                        s["empty"] += 1
                        continue
                    r = tail[0][0]
                    assert tail == ((r, bt.BARE),) and r in chain, (
                        o,
                        n,
                        c,
                        p,
                        chain,
                        ell,
                    )
                    if r == p:
                        assert ell is None
                        nxt = len(chain)
                        if nxt == o.extra:
                            assert T <= satellite(V, u, p, n)
                            k = n
                        else:
                            assert T <= shape(V, u, o.extra - nxt, 0, n)
                            k = None
                        claims.append((V, chain + (u,), keys + (key,), k, 0))
                        s["fresh"] += 1
                    elif ell is not None and r == chain[-2]:
                        assert ell > 0
                        assert T <= satellite(V, u, r, ell - 1)
                        claims.append(
                            (V, chain[:-1] + (u,), keys[:-1] + (key,), ell - 1, 0)
                        )
                        s["steady"] += 1
                    else:
                        t = chain.index(r)
                        assert key < keys[t + 1], (o, n, chain, keys[t + 1], key)
                        s["lower"] += 1
                        s["jump"] += int(t + 2 < len(chain))
            if q:
                for v in range(u) if o.lifted else (0,):
                    V, H = fixture(o, v)
                    if V != q:
                        continue
                    G = bt._move(H, lambda k: k + u - 1 if k > 0 else k)
                    if o.lifted:
                        # 偏移只移动内部号，唯一的早号不动。
                        G = sc.ll.lt.priced(o.base.before, o.base.d, o.base.first, v, u)
                    if G <= T <= G + shape(V, u, o.extra, len(G), n):
                        claims.append((V, (u,), (key,), None, len(G)))
                        s["roots"] += 1
            bank.append(claims)
            for p, (d, f1) in c:
                if f1:
                    walk(f1, bank)
            s["positions"] += 1

    walk(b, ())


def test(count=260, dmax=2, steps=16, limit=5, seed=58861):
    rng = Random(seed)
    s = Counter()
    items = list(tests.pool(rng, 30, dmax))
    items += [sc.ll.Loop(i, r) for i in range(dmax + 1) for r in range(i + 1)] * 14
    for i in range(count):
        try:
            o = sc.SameChain(rng.choice(items), rng.randint(1, limit))
        except ValueError:
            continue
        n = rng.randint(0, 4)
        b = o.actual(n)
        for j in range(steps):
            if not b:
                break
            s["tables"] += 1
            check(o, bt.encode(b, check=False), n, s)
            b = bt_step(b, rng.choice((0, 0, 0, 1, 1, 2, 3)))
            if len(tuple(_word(b))) > 100:
                b = _prefix(b, rng.randrange(20, 90))
    print(dict(s), flush=True)


if __name__ == "__main__":
    import sys

    test(*map(int, sys.argv[1:]))
