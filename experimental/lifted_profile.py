"""验证带固定早号的直接树后体阈值、满付上界和真后裔迁移。"""

from collections import Counter
from functools import lru_cache
from random import Random

from experimental import direct_profile as dp
from experimental import lifted_checks as lc
from experimental import lifted_tree as lt
from experimental import m_open as op
from full import grades as bt
from low.native_bt import _prefix, _word, bt_step


@lru_cache(8192)
def short(S, d, a, n):
    if not S:
        return ()
    z = lt.LiftedTree(d, S, a)
    if n > 0:
        t = bt.step(z.compact(), n + int(a > 0 and dp.tail(S) == (a + 1,)))
    else:
        t = z.compact()
    return t[1][0][1][1][1:]


def load(S, d, a, n, x, v):
    return bt._move(short(S, d, a, n), lambda i: v if i == 0 else i + x - 2)


def hit(S, d, a, x, v, t):
    if t >= load(S, d, a, 0, x, v):
        return None
    j = 0
    while j <= len(t) + sum(map(len, t)) + 2 and t >= load(S, d, a, j + 1, x, v):
        j += 1
    return j if not t >= load(S, d, a, j + 1, x, v) else None


def verify(z, b, res):
    d, a = z.d, z.first
    allR = tuple(set(dp.family(z.rows)))

    def walk(F, prior):
        bank = list(prior)
        st = len(bank)
        for j, c in enumerate(F):
            x = st + j
            end = j + 1
            while end < len(F) and F[end] and F[end][0][0] >= x:
                end += 1
            t = F[j + 1 : end]
            own = ()
            for i, (p, h) in enumerate(c):
                own = op.add(own, bt.key(h, x))
                for R, kind, B, l, v, skip in bank[p]:
                    if p >= st and x <= p + skip:
                        continue
                    if kind == "+":
                        assert own < B, (z, b, p, x, B, own)
                        continue
                    assert own <= B, (z, b, p, x, B, own)
                    if own == B:
                        res["full"] += 1
                        assert i == len(c) - 1
                        if kind == "a":
                            u = hit(R[-1][1], d, a, x, v, t)
                            assert u is not None and u <= l, (z, b, R, x, p, v, u, l)
                        elif t >= load(R[:-1], d, a, 0, x, v):
                            u = hit(R, d, a, x, v, t)
                            assert u is not None and u < l, (z, b, R, x, p, v, u, l)
            checks = []
            for R in allR:
                H = R[:-1]
                W, G = R[-1]
                for v in range(x):
                    if not load(H, d, a, 0, x, v) <= t < load(R, d, a, 0, x, v):
                        continue
                    l = hit(R, d, a, x, v, t)
                    if G:
                        kind = "a"
                        P = W
                    elif not W[-1]:
                        kind = "z"
                        P = W[:-1]
                    else:
                        if l is None:
                            raise AssertionError((R, z, b, x, v, t))
                        kind = "+"
                        P = W[:-1] + (W[-1] - 1,) * (l + 1)
                    B = (
                        (op.named(v, d),)
                        + (((a, ()),) if a else ())
                        + tuple((j, ()) for j in P)
                    )
                    if own > B:
                        continue
                    assert l is not None, (R, x, v, t, z, b)
                    checks.append((R, kind, B, l, v, dp.width(H)))
                    res[kind] += 1
            bank.append(checks)
            for p, h in c:
                if h[1]:
                    walk(h[1], bank)

    walk(b, ())


def test(count=100, mx=1, depth=10):
    rng = Random(1245)
    res = Counter()
    for d in range(mx + 1):
        for a in range(d + 1):
            for u in lc.inputs(rng, count, d, a):
                z = lt.LiftedTree(d, u.rows, a)
                b = z.bt()
                h = []
                for _ in range(depth):
                    if not b:
                        break
                    n = rng.randint(0, 2)
                    h.append(n)
                    b = bt_step(b, n)
                    if len(tuple(_word(b))) > 100:
                        b = _prefix(b, rng.randint(10, 70))
                    try:
                        verify(z, bt.encode(b, check=False), res)
                    except Exception:
                        print("FAIL", z, h)
                        raise
                    res["terms"] += 1
    print(dict(res), flush=True)


if __name__ == "__main__":
    import sys

    test(*map(int, sys.argv[1:]))
