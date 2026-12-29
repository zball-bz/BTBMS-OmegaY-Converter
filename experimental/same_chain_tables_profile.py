from collections import Counter
from random import Random

from experimental import lifted_back_checks as lb
from experimental import m_open as op
from experimental import same_chain_tables as st
from experimental.same_chain_tables_checks import samples
from full import grades as bt
from low.native_bt import _prefix, _word, bt_step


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
                for v, V, chain, keys, ell, skip in bank[p]:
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
                        if nxt == o.k:
                            assert T <= o.final(u, p, v, n)
                            G = st.lt.priced(o.tail, o.d, o.first, v, u)
                            if T < G:
                                s["exit"] += 1
                                continue
                            k = n
                        else:
                            assert T <= o.suffix(nxt, u, v, n)
                            G = st.lt.priced(o.blocks[nxt], o.d, o.first, v, u)
                            if T < G:
                                s["exit"] += 1
                                continue
                            k = None
                        claims.append((v, V, chain + (u,), keys + (key,), k, len(G)))
                        s["fresh"] += 1
                    elif ell is not None and r == chain[-2]:
                        assert ell > 0
                        assert T <= o.final(u, r, v, ell - 1)
                        G = st.lt.priced(o.tail, o.d, o.first, v, u)
                        if T < G:
                            s["exit"] += 1
                            continue
                        claims.append(
                            (
                                v,
                                V,
                                chain[:-1] + (u,),
                                keys[:-1] + (key,),
                                ell - 1,
                                len(G),
                            )
                        )
                        s["steady"] += 1
                    else:
                        t = chain.index(r)
                        assert key < keys[t + 1], (o, n, chain, keys[t + 1], key)
                        s["lower"] += 1
                        s["jump"] += int(t + 2 < len(chain))
            if q:
                for v in range(u):
                    V = lb.price(o.d, o.first, v)
                    if q > V:
                        continue
                    G = st.lt.priced(o.blocks[0], o.d, o.first, v, u)
                    if G <= T <= o.suffix(0, u, v, n):
                        claims.append((v, V, (u,), (key,), None, len(G)))
                        s["roots"] += 1
            bank.append(claims)
            for p, (d, f1) in c:
                if f1:
                    walk(f1, bank)
            s["positions"] += 1

    walk(b, ())


def test(count=90, dmax=2, steps=16, seed=5218):
    rng = Random(seed)
    s = Counter()
    for d in range(dmax + 1):
        for a in range(d + 1):
            for F in samples(rng, count, d, a):
                try:
                    o = st.Tables(d, a, F[:-1], F[-1])
                except ValueError:
                    continue
                s["cases"] += 1
                n = rng.randint(1, 3)
                b = o.actual(n)
                for _ in range(steps):
                    if not b:
                        break
                    s["charts"] += 1
                    check(o, bt.encode(b, check=False), n, s)
                    b = bt_step(b, rng.randint(0, 2))
                    if len(tuple(_word(b))) > 120:
                        b = _prefix(b, rng.randrange(22, 110))
    print(dict(s), flush=True)


if __name__ == "__main__":
    import sys

    test(*map(int, sys.argv[1:]))
