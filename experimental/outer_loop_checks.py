"""同额末裸的右路入口、往返、上界步及真实支付。"""

from collections import Counter
from random import Random

from experimental import direct_checks as dc
from experimental import direct_profile as dp
from experimental import direct_words as dt
from experimental import outer_loop as ol
from low.bridge import to_BT
from low.native_bt import _prefix, _word, bt_step


def samples(rng, c, m):
    """显式构造若干右路，再将一般直接树的右路上某一枚实位置改成这种末叶。"""
    for l in range(c):
        v = tuple(
            sorted([rng.randint(0, m) for _ in range(rng.randint(1, 5))], reverse=True)
        )
        if not v[0] and len(v) < 3:
            continue
        H = (((v[0] + 1,), ()),)
        u = (v + (0,), ())
        r = (v, (u,))
        yield H + (r,)
        yield H + ((v, ((v + (0, 0), ()), u)),)
        H2 = (((v[0] + 2,), ()),)
        if len(v) > 1:
            p = v[:-1]
            yield H2 + ((p, H + ((v, (u,)),)),)
    for y in dc.probes(rng, c * 10, m + 3):
        z = dt.read(y)
        Q = tuple(ol.steps(z.rows))
        for i, T in enumerate(Q):
            v, F = T[-1]
            if not v[0] and len(v) < 3:
                continue
            R = T[:-1] + ((v, F + ((v + (0,), ()),)),)
            for d in Q[:i][::-1]:
                R = d[:-1] + ((d[-1][0], R),)
            if dt.valid(R):
                yield R


def cycle(u, x, p, n):
    return tuple(
        tuple((x + i, dt.dm._L(x + i + 1, k)) for k in u) + ((p, ()),) for i in range(n)
    )


def full(u, x, b):
    return tuple((x, dt.dm._L(b, k)) for k in u + (0,))


def verify(z, b, n, s):
    V = z.V
    C = tuple((d, False) for d in V)
    U = C + ((0, False),)
    parts = tuple(ol.steps(z.rows))
    F = parts[-1][:-1]
    G = dp.target(F)
    threshold = G + (full(V, 0, 1 + len(G)),) + cycle(V, len(G) + 1, 0, n)
    whole = bt_step(z.bt(), n)
    startbounds = []
    a = 0
    for S in parts[:-1]:
        k = dt.width(S[:-1])
        stop = next(
            (j for j in range(a + 1, len(whole)) if not whole[j] or whole[j][0][0] < a),
            len(whole),
        )
        startbounds.append(
            (
                dp.target(S[:-1]),
                dp.rel(whole[a + 1 : stop], a),
                tuple((d, False) for d in S[-1][0]),
            )
        )
        a += k + 1
    assert dp.rel(whole[a + 1 :], a) == threshold

    def walk(f, l):
        bank = list(l)
        start = len(l)
        for i, c in enumerate(f):
            j = start + i
            stop = next(
                (k for k in range(i + 1, len(f)) if not f[k] or f[k][0][0] < j), len(f)
            )
            T = dp.rel(f[i + 1 : stop], j)
            s["positions"] += 1
            claims = []
            own = ()
            for k, (p, own) in enumerate(dp.prices(c, j)):
                s["payments"] += 1
                rules, Y, Z = bank[p]
                for skip, limit, i0 in rules:
                    if start <= p and j - p <= skip:
                        continue
                    assert own <= limit
                    if own == limit:
                        assert k + 1 == len(c)
                        top = (
                            threshold
                            if i0 + 1 == len(startbounds)
                            else startbounds[i0 + 1][1]
                        )
                        assert T <= top
                        s["outer_match"] += 1
                for y, Ty, ell in Y + Z:
                    if p == y and start <= p and j - p <= len(G):
                        continue
                    if own < C:
                        continue
                    if own > C:
                        assert p == y and own == U and k and k + 1 == len(c)
                        continue
                    if p != y:
                        assert ell >= 1
                    s["exact"] += 1
                    s["transfer"] += int(p != c[0][0])
                    if len(c) == k + 1:
                        assert T < Ty, (z, b, c, p, j, y, T, Ty)
                        s["early"] += 1
                        continue
                    assert c[k + 1 :] == ((y, ()),), (p, y, j, c)
                    if p != y:
                        ell -= 1
                    assert T <= dp.rel(cycle(V, j, y, ell), j), (z, b, c, p, j, y, T)
                    s["remain"] += 1
                    s["second"] += int(p != y)
                    claims.append((y, Ty, ell))
            roots = []
            if own == C and G <= T <= threshold:
                roots.append((j, T, n))
                s["roots"] += 1
            rules = []
            for k, (h, t, cost) in enumerate(startbounds):
                if own <= cost and h <= T <= t:
                    rules.append((len(h), cost, k))
            bank.append((rules, roots, claims))
            for p, F1 in c:
                if F1:
                    walk(F1, bank)

    walk(b, ())


def test(count=80, m=3, steps=15, seed=4263):
    rng = Random(seed)
    s = Counter()
    order = {}
    for rows in sorted(set(samples(rng, count, m))):
        try:
            x = ol.OuterLoop(rows)
        except ValueError:
            s["filtered"] += 1
            continue
        y = x.y()
        b = x.bt()
        assert ol.translate(y) == b and ol.translate(b, True) == y
        order[y] = b
        n = rng.randint(0, 3)
        st = x.branch(n)
        s["cases"] += 1
        s["nested"] += int(len(tuple(ol.steps(rows))) > 2)
        if not x.V[0]:
            s["bare"] += 1
        elif not x.V[-1]:
            s["mixed"] += 1
        else:
            s["positive"] += 1
        for j in range(steps):
            if not st.y:
                break
            m1 = (
                rng.choice((0, 0, 1, 1, 2))
                if max(st.y) < 10**7 and len(st.y) < 25
                else 0
            )
            st = st.step(m1)
            s["moves"] += 1
        c = bt_step(b, n)
        for k in range(steps):
            if not c:
                break
            verify(x, c, n, s)
            s["charts"] += 1
            c = bt_step(c, rng.choice((0, 0, 1, 2, 3)))
            l = len(tuple(_word(c)))
            if l > 110:
                c = _prefix(c, rng.randint(24, 95))
    assert [order[y] for y in sorted(order)] == sorted(set(order.values()))
    for i in range(3, 8):
        V = (0,) * i
        r = ol.OuterLoop((((1,), ()), (V, ((V + (0,), ()),))))
        assert to_BT(r.y()) == r.bt()
        s["low"] += 1
    print(dict(s))


if __name__ == "__main__":
    import sys

    test(*map(int, sys.argv[1:]))
